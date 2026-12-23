#!/usr/bin/env python3
"""Percurso das provas: das ruas divulgadas ao traçado aproximado, com altitude.

Entrada: data/percursos_base.json (ruas em ordem, copiadas à mão da divulgação de cada prova, sempre com a fonte).
Saída:   data/percursos.json (traçado, altitude e subidas), que o coletar.py junta ao calendário que o app baixa.

O corredor não faz nada e o app não fala com nenhum serviço de mapa: tudo é calculado aqui, no computador da MR.
Serviços usados, em pouca quantidade: Overpass, API do OpenStreetMap e BRouter (dados do OpenStreetMap, licença ODbL; altitude SRTM) e OpenTopoData
(altitude SRTM, domínio público).

Uso: python tools/corridas/percurso.py [--so trecho-do-nome] [--cache pasta]
"""
import argparse, bisect, contextlib, hashlib, json, math, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE, SAIDA = ROOT / 'data/percursos_base.json', ROOT / 'data/percursos.json'
UA = 'calendario-corridas/1.0'  # rodado à mão, em pouca quantidade
TOLERANCIA = .04  # traçado com mais de 4% de diferença da distância da prova é recusado
CACHE, ULTIMO, TRAVA, UM = None, {}, threading.Lock(), threading.Lock()  # UM: o Overpass atende um pedido por vez


def pega(url, dados=None, texto=False):
    chave = CACHE / (hashlib.sha256((url + (dados or '')).encode()).hexdigest()[:24] + '.json') if CACHE else None
    if chave and chave.exists():
        t = chave.read_text(encoding='utf-8')
        return t if texto else json.loads(t)
    site = urllib.parse.urlsplit(url).netloc
    r = urllib.request.Request(url, data=dados.encode() if dados else None, headers={'User-Agent': UA})
    for vez in range(2):  # serviço gratuito e compartilhado: 2 s entre pedidos ao mesmo site e, se estiver cheio, espera mais
        with TRAVA:
            quando = ULTIMO[site] = max(time.time(), ULTIMO.get(site, 0) + 2 + vez * 6)
        time.sleep(max(0, quando - time.time()))
        try:
            with UM if 'overpass' in site else contextlib.nullcontext(), urllib.request.urlopen(r, timeout=45) as x:
                t = x.read().decode('utf-8')
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504) or vez == 1:
                raise
    d = t if texto else json.loads(t)
    if chave:
        chave.write_text(t, encoding='utf-8')
    return d


def metros(a, b):
    la, lb = math.radians(a[0]), math.radians(b[0])
    x = math.radians(b[1] - a[1]) * math.cos((la + lb) / 2)
    return 6371000 * math.hypot(lb - la, x)


def ruas(area, nomes):
    """Geometria das ruas citadas, dentro da área da prova: {nome: [linhas de pontos]}."""
    alvo = '|'.join(re.sub(r'([.()])', r'\\\\\1', n) for n in sorted(nomes))
    q = f'[out:json][timeout:60][bbox:{",".join(map(str, area))}];way["highway"]["name"~"^({alvo})$"];out tags geom;'
    d = pega('https://overpass-api.de/api/interpreter', 'data=' + urllib.parse.quote(q))
    out = {n: [] for n in nomes}
    for w in d['elements']:
        out.setdefault(w['tags']['name'], []).append([(p['lat'], p['lon']) for p in w['geometry']])
    falta = [n for n in nomes if not out[n]]
    if falta:
        raise ValueError('ruas não encontradas no mapa: ' + ', '.join(falta))
    return out


def densa(linhas, passo=12):
    pts = []
    for L in linhas:
        for a, b in zip(L, L[1:]):
            n = max(1, int(metros(a, b) / passo))
            pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
        pts.append(L[-1])
    return pts


def cruza(A, B, perto=None):
    """Ponto em que duas ruas se encontram; havendo mais de um, o mais próximo do ponto anterior."""
    P, Q = densa(A), densa(B)
    cand = []
    for p in P:
        q = min(Q, key=lambda z: (z[0] - p[0]) ** 2 + (z[1] - p[1]) ** 2)
        cand.append((metros(p, q), p))
    m = min(c[0] for c in cand)
    if m > 260:
        raise ValueError(f'ruas não se encontram (distância de {m:.0f} m)')
    bons = [c for c in cand if c[0] <= m + 15]
    return min(bons, key=lambda c: metros(c[1], perto) if perto else c[0])[1]


def pontos(p, R):
    """Lista de ruas -> pontos por onde a rota precisa passar."""
    out, ant, nomes = [], None, []
    for t in p['trajeto']:
        if isinstance(t, str):
            if ant:
                out.append(cruza(R[ant], R[t], out[-1] if out else None))
                nomes.append((out[-1], t))
            ant = t
        elif 'p' in t:
            out.append(tuple(t['p']))
            ant = t.get('rua', ant)
            if 'rua' in t:
                nomes.append((out[-1], t['rua']))
        elif 'entre' in t:  # no meio da quadra entre duas esquinas da mesma rua
            r, a, b = t['entre']
            x, y = cruza(R[r], R[a]), cruza(R[r], R[b])
            m = ((x[0] + y[0]) / 2, (x[1] + y[1]) / 2)
            out.append(min(densa(R[r]), key=lambda z: metros(z, m)))
            ant = r
            nomes.append((out[-1], r))
        elif 'esquina' in t:
            out.append(cruza(R[t['esquina'][0]], R[t['esquina'][1]], out[-1] if out else None))
            ant = t.get('rua', ant)
            nomes.append((out[-1], ant))
    p['_esquinas'] = nomes
    lim = [out[0]]
    for z in out[1:]:
        if metros(z, lim[-1]) > 15:
            lim.append(z)
    return lim


def caminho(p, L, D):
    """[km, rua] na ordem da prova. Em ruas repetidas, a posição segue adiante no traçado, nunca volta."""
    out, i = [], 0
    for q, nome in p['_esquinas']:
        j = min(range(i, len(L)), key=lambda k: metros(L[k], q) + (D[k] - D[i]) * .02)
        i = j
        if not out or out[-1][1] != nome:
            out.append([round(D[j] / 1000 * p['km'] / (D[-1] / 1000), 1), nome])
    return out


def rota(P, perfil='shortest'):
    linha = []
    for i in range(0, len(P) - 1, 12):
        trecho = P[i:i + 13]
        u = 'https://brouter.de/brouter?' + urllib.parse.urlencode({'lonlats': '|'.join(f'{b:.6f},{a:.6f}' for a, b in trecho), 'profile': perfil, 'alternativeidx': 0, 'format': 'geojson'})
        c = pega(u)['features'][0]['geometry']['coordinates']
        linha += [(q[1], q[0], q[2] if len(q) > 2 else None) for q in c][1 if linha else 0:]
    return linha


def altitude(L):
    """Altitude de um traçado que já veio pronto: um ponto a cada 100 m, mais ou menos (OpenTopoData, SRTM 30 m)."""
    D = acumula(L)
    n = min(400, max(40, int(D[-1] // 100)))
    q = [ponto_em(L, D, D[-1] * i / (n - 1)) for i in range(n)]
    out = []
    for i in range(0, n, 100):
        z = q[i:i + 100]
        r = pega('https://api.opentopodata.org/v1/srtm30m?locations=' + '|'.join(f'{a:.5f},{b:.5f}' for a, b in z))['results']
        out += [x['elevation'] or 0 for x in r]  # sobre a água o SRTM não tem valor
    return [(a, b, h) for (a, b), h in zip(q, out)]


def ponto_em(L, D, x):
    i = min(max(bisect.bisect_left(D, x), 1), len(D) - 1)
    f = (x - D[i - 1]) / ((D[i] - D[i - 1]) or 1)
    return tuple(L[i - 1][k] + (L[i][k] - L[i - 1][k]) * f for k in (0, 1))


def acumula(L):
    d = [0]
    for a, b in zip(L, L[1:]):
        d.append(d[-1] + metros(a, b))
    return d


def suaviza(L, D, passo=50, janela=200):
    """Altitude a cada 50 m, com média móvel: o relevo da cidade vem com ruído de prédios, viadutos e túneis."""
    tot, alt, j = D[-1], [], 0
    val = [(d, p[2]) for d, p in zip(D, L) if p[2] is not None]
    for k in range(int(tot // passo) + 1):
        x = k * passo
        while j < len(val) - 2 and val[j + 1][0] < x:
            j += 1
        (d0, a0), (d1, a1) = val[j], val[min(j + 1, len(val) - 1)]
        alt.append(a0 + (a1 - a0) * min(1, max(0, (x - d0) / ((d1 - d0) or 1))))
    n = janela // passo
    return [sum(alt[max(0, i - n):i + n + 1]) / len(alt[max(0, i - n):i + n + 1]) for i in range(len(alt))]


def subidas(alt, limiar=3):
    sobe = desce = 0
    ref = alt[0]
    for a in alt:
        if a - ref >= limiar:
            sobe += a - ref; ref = a
        elif ref - a >= limiar:
            desce += ref - a; ref = a
    return round(sobe), round(desce)


def simplifica(L, tol=7):
    """Douglas-Peucker em metros."""
    if len(L) < 3:
        return L
    k = math.cos(math.radians(L[0][0])) * 111320
    ax, ay, bx, by = L[0][1] * k, L[0][0] * 110574, L[-1][1] * k, L[-1][0] * 110574
    c = math.hypot(bx - ax, by - ay)
    m, i = 0, 0
    for j, p in enumerate(L[1:-1], 1):
        x, y = p[1] * k, p[0] * 110574
        d = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / c if c else math.hypot(x - ax, y - ay)
        if d > m:
            m, i = d, j
    return simplifica(L[:i + 1], tol)[:-1] + simplifica(L[i:], tol) if m > tol else [L[0], L[-1]]


def codifica(L):
    """Traçado compacto (polyline padrão, 5 casas), lido pelo app na tela "Percurso"."""
    out, pa, po = '', 0, 0
    for a, o in ((round(p[0] * 1e5), round(p[1] * 1e5)) for p in L):
        for v in (a - pa, o - po):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 32:
                out += chr((32 | v & 31) + 63); v >>= 5
            out += chr(v + 63)
        pa, po = a, o
    return out


def no_km(L, D, km):
    x = km * 1000
    i = next((i for i, d in enumerate(D) if d >= x), len(D) - 1)
    return L[i]


def em_ordem(T, janela=40):
    """Trechos na ordem da prova, com um ou outro fora do lugar: segue pelo primeiro que continua o caminho. None se sobrar buraco."""
    a, b = T[0], T[1] if len(T) > 1 else T[0]
    ini = a[::-1] if min(metros(a[0], q) for q in (b[0], b[-1])) < min(metros(a[-1], q) for q in (b[0], b[-1])) else a
    L, falta = list(ini), list(range(1, len(T)))
    while falta:
        g = [(min(metros(L[-1], T[k][0]), metros(L[-1], T[k][-1])), k) for k in falta[:janela]]
        d, k = next((x for x in g if x[0] < 5), min(g))
        if d > 70:
            return None
        L += T[k] if metros(L[-1], T[k][0]) <= metros(L[-1], T[k][-1]) else T[k][::-1]
        falta.remove(k)
    return L


def relacao(n):
    """Percurso já desenhado no OpenStreetMap: na ordem dos trechos ou, se ela falhar, sempre pelo mais próximo que falta."""
    E = pega(f'https://api.openstreetmap.org/api/0.6/relation/{n}/full.json')['elements']
    N = {e['id']: {'lat': e['lat'], 'lon': e['lon']} for e in E if e['type'] == 'node'}
    W = {e['id']: [N[k] for k in e['nodes']] for e in E if e['type'] == 'way'}
    M = [{**m, 'geometry': W.get(m['ref'])} if m['type'] == 'way' else {**m, **N.get(m['ref'], {})} for m in next(e for e in E if e['type'] == 'relation' and e['id'] == n)['members']]
    T = [[(q['lat'], q['lon']) for q in m['geometry']] for m in M if m['type'] == 'way' and m.get('geometry')]
    ini = next(((m['lat'], m['lon']) for m in M if m['type'] == 'node' and m.get('role') == 'start'), T[0][0])
    L = em_ordem(T)
    if L:
        return L
    L, falta, prox = [], list(range(len(T))), 0
    while falta:
        fim = L[-1] if L else ini
        i = min(falta, key=lambda k: (round(min(metros(fim, T[k][0]), metros(fim, T[k][-1])) / 5), abs(k - prox)))
        t = T[i] if metros(fim, T[i][0]) <= metros(fim, T[i][-1]) else T[i][::-1]
        if L and metros(L[-1], t[0]) > 250:
            raise ValueError(f'percurso com buraco de {metros(L[-1], t[0]):.0f} m, faltando {len(falta)} trechos')
        L += t
        falta.remove(i)
        prox = i + 1
    return L


def ida_e_volta(L):
    return L + L[-2::-1]


def com_desvio(L, E):
    """Volta com um trecho a mais: sai do traçado no ponto mais próximo do começo do desvio e retoma dali quando ele termina."""
    i = min(range(len(L)), key=lambda k: metros(L[k], E[0]))
    if max(metros(L[i], E[0]), metros(L[i], E[-1])) > 60:
        raise ValueError('o desvio não encosta no traçado')
    return L[:i + 1] + E + L[i + 1:]


def mapa(mid, linhas=None, voltas=None):
    """Mapa público do Google publicado pela prefeitura ou pela organização.

    Sem mais nada, a linha mais longa é o percurso. `linhas`: números das linhas, emendadas. `voltas`: para mapas com um desenho por
    distância, o nome de cada desenho na ordem da prova, com `ida_e_volta` (só a ida foi desenhada) ou `desvio` (trecho só daquela volta).
    """
    t = pega(f'https://www.google.com/maps/d/kml?mid={mid}&forcekml=1', texto=True)
    ler = lambda x: [tuple(map(float, q.split(',')[:2]))[::-1] for q in x.split()]
    if voltas:
        N = {}
        for m in re.findall(r'<Placemark>.*?</Placemark>', t, re.S):
            c = re.search(r'<(?:LineString|LinearRing)>.*?<coordinates>(.*?)</coordinates>', m, re.S)
            if c:
                N[re.search(r'<name>(.*?)</name>', m, re.S)[1].strip()] = ler(c[1])
        out = []
        for v in voltas:
            L = N[v['linha']]
            L = ida_e_volta(L) if v.get('ida_e_volta') else com_desvio(L, N[v['desvio']]) if 'desvio' in v else L
            out += L
        return out
    L = [ler(x) for x in re.findall(r'<LineString>.*?<coordinates>(.*?)</coordinates>', t, re.S)]
    return [q for i in linhas for q in L[i]] if linhas else max(L, key=lambda x: acumula(x)[-1])


def gpx(u):
    """Arquivo GPX publicado pela organização. Enquanto não estiver no ar, a prova fica sem percurso."""
    return [(float(a), float(b)) for a, b in re.findall(r'<(?:trkpt|rtept)\s+lat="([-\d.]+)"\s+lon="([-\d.]+)"', pega(u, texto=True))]


def monta(p):
    if 'relacao' in p or 'mapa' in p or 'gpx' in p:
        L = relacao(p['relacao']) if 'relacao' in p else mapa(p['mapa'], p.get('linhas'), p.get('voltas')) if 'mapa' in p else gpx(p['gpx'])
        L = L[::-1] if p.get('inverte') else L
        A = altitude(L)
    elif 'pontos' in p:  # rota do Google Maps divulgada pela organização: largada, passagens e chegada
        L = A = rota([tuple(q) for q in p['pontos']], p.get('perfil', 'shortest'))
    else:
        nomes = {t for t in p['trajeto'] if isinstance(t, str)}
        for t in p['trajeto']:
            if isinstance(t, dict):
                nomes |= set(t.get('entre', [])) | set(t.get('esquina', [])) | ({t['rua']} if 'rua' in t else set())
        L = A = rota(pontos(p, ruas(p['area'], nomes)), p.get('perfil', 'shortest'))
    D = acumula(L)
    dif = D[-1] / 1000 / p['km'] - 1
    erros = [(m['km'], m['n'], round(metros(no_km(L, D, m['km'] * D[-1] / 1000 / p['km']), m['p']))) for m in p.get('marcos', [])]
    alt = suaviza(A, acumula(A))
    sobe, desce = subidas(alt)
    n = 80
    am = [round(alt[round(i * (len(alt) - 1) / n)]) for i in range(n + 1)]
    out = {'prova': p['prova'], 'km': p['km'], 'edicao': p['edicao'], 'medido': round(D[-1] / 1000, 2), 'll': codifica(simplifica(L)), 'alt': am,
           'sobe': sobe, 'desce': desce, 'fonte': p['fonte'], 'conferido': p['conferido']}
    if p.get('altitude') is False:  # túnel, prédio ou morro ao lado da rua: o satélite não mede a rua, então não mostramos subidas
        for k in ('alt', 'sobe', 'desce'):
            del out[k]
    out['tipo'] = 'mapa' if 'mapa' in p or 'gpx' in p or 'pontos' in p else 'ruas' if 'trajeto' in p else 'osm'
    if p.get('_esquinas'):
        out['ruas'] = caminho(p, L, D)
    elif p.get('passa'):
        out['passa'] = p['passa']
    return out, dif, erros, L


def main():
    global CACHE
    a = argparse.ArgumentParser()
    a.add_argument('--so', default='')
    a.add_argument('--cache')
    a = a.parse_args()
    if a.cache:
        CACHE = Path(a.cache); CACHE.mkdir(parents=True, exist_ok=True)
    antes = {(x['prova'], x['km']): x for x in json.loads(SAIDA.read_text(encoding='utf-8'))['percursos']} if SAIDA.exists() else {}
    base = json.loads(BASE.read_text(encoding='utf-8'))['percursos']
    def faz(p):
        """Percursos prontos (um por prova: etapas com a mesma rota são traçadas uma vez só) e se deu certo."""
        provas, linhas = p.get('provas') or [p['prova']], []
        p, velhos = {**p, 'prova': provas[0]}, [antes[n, p['km']] for n in provas if (n, p['km']) in antes]
        if a.so and not any(a.so.lower() in n.lower() for n in provas):
            return velhos, True
        try:
            x, dif, erros, _ = monta(p)
        except Exception as e:  # sem resposta do serviço: fica o traçado anterior
            print(f"FALHA  {p['prova']} {p['km']} km: {type(e).__name__} {e}", flush=True)
            return velhos, False
        ok = abs(dif) <= TOLERANCIA
        linhas.append(f"{'OK     ' if ok else 'RECUSA '}{p['prova']} {p['km']} km: traçado {x['medido']} km ({dif:+.1%}), {'sobe %s m, desce %s m, altitude %s a %s m' % (x['sobe'], x['desce'], min(x['alt']), max(x['alt'])) if 'alt' in x else 'sem altitude confiável'}, {len(x['ll'])} letras")
        linhas += [f'        km {k}: {n}, a {m} m do traçado' for k, n, m in erros]
        print('\n'.join(linhas), flush=True)
        return [{**x, 'prova': n} for n in provas] if ok else [], ok
    with ThreadPoolExecutor(4) as f:
        feito = list(f.map(faz, base))
    out, ruim = [x for xs, _ in feito for x in xs], sum(not ok for _, ok in feito)
    SAIDA.write_text(json.dumps({'versao': 1, 'creditos': 'Mapa © colaboradores do OpenStreetMap (ODbL). Altitude estimada (SRTM), via BRouter e OpenTopoData.', 'percursos': out}, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    return 1 if ruim else 0


if __name__ == '__main__':
    sys.exit(main())
