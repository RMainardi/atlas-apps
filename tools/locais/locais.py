#!/usr/bin/env python3
"""Gera data/locais.json: parques, pistas, ciclovias e academias ao ar livre do Brasil.
Fonte: OpenStreetMap (licença ODbL), lido do conjunto público da Overture Maps Foundation, sem sobrecarregar os servidores do OSM.
Uso: python3 tools/locais/locais.py [--versao 2026-12-16.0]   (precisa de: pip install pyarrow)
A lista vai dentro do app: a busca e a distância são feitas no aparelho, sem enviar a localização. Detalhes em docs/LOCAIS_DE_TREINO.md."""
import argparse, json, math, os, re, struct, sys, urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DEST = ROOT / 'data/locais.json'
BUCKET = 'overturemaps-us-west-2'
BR = (-74.1, -33.8, -34.7, 5.3)  # oeste, sul, leste, norte
PERTO_DE_CIDADE = 60  # km até a sede de um município: tira os países vizinhos e áreas sem ninguém por perto
PARQUE_MIN = 10_000  # m²: menor que isso é praça ou canteiro, pouco útil para treinar
PISTA_MIN = 150  # m de contorno
CICLOVIA_MIN = 1_000  # m somados
FECHADO = {'private', 'no', 'customers', 'members', 'residents', 'permit', 'military'}
NOME_RUIM = re.compile(r'canteiro|rotat[óo]ria|trevo|condom[íi]nio|residencial|clube|cemit[ée]rio|[áa]rea verde|sistema de lazer|[áa]rea institucional|\bAPP\b|desativad|em constru|\bescola\b|\bCTG\b|preserva[çc][ãa]o', re.I)


def km(a, b, c, d):
    r = math.radians
    h = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def wkb(b):
    """Lista de anéis ou linhas [(lon, lat), …]: só o contorno externo dos polígonos."""
    def ler(i):
        e = '<' if b[i] else '>'
        t, = struct.unpack_from(e + 'I', b, i + 1)
        i += 5
        t %= 1000
        if t == 1:
            return [[struct.unpack_from(e + '2d', b, i)]], i + 16
        if t == 2:
            n, = struct.unpack_from(e + 'I', b, i)
            v = struct.unpack_from(f'{e}{2 * n}d', b, i + 4)
            return [list(zip(v[::2], v[1::2]))], i + 4 + 16 * n
        if t == 3:
            q, = struct.unpack_from(e + 'I', b, i)
            i += 4
            aneis = []
            for _ in range(q):
                n, = struct.unpack_from(e + 'I', b, i)
                v = struct.unpack_from(f'{e}{2 * n}d', b, i + 4)
                aneis.append(list(zip(v[::2], v[1::2])))
                i += 4 + 16 * n
            return aneis[:1], i
        q, = struct.unpack_from(e + 'I', b, i)
        i += 4
        out = []
        for _ in range(q):
            g, i = ler(i)
            out += g
        return out, i
    return ler(0)[0]


def compr(l):
    return sum(km(a[1], a[0], b[1], b[0]) for a, b in zip(l, l[1:])) * 1000


def area_centro(aneis):
    """Área em m² e centro do maior contorno."""
    tot, melhor = 0, (0, None)
    for r in aneis:
        if len(r) < 4:
            continue
        ox, oy = r[0]
        fx, fy = 111320 * math.cos(math.radians(oy)), 110540
        p = [((x - ox) * fx, (y - oy) * fy) for x, y in r]
        s = cx = cy = 0
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            c = x0 * y1 - x1 * y0
            s += c
            cx += (x0 + x1) * c
            cy += (y0 + y1) * c
        if not s:
            continue
        a = abs(s) / 2
        tot += a
        if a > melhor[0]:
            melhor = (a, (oy + cy / (3 * s) / fy, ox + cx / (3 * s) / fx))
    return tot, melhor[1]


def amostra(linhas, n):
    pts = [p for l in linhas for p in l]
    passo = max(1, math.ceil(len(pts) / n))
    return [[round(y, 4), round(x, 4)] for x, y in pts[::passo]]


def nome(n):
    n = ' '.join((n or '').split())
    return n if 3 <= len(n) <= 90 and re.search(r'[^\W\d_]{3}', n) else ''


def area_item(x):
    """Um parque, pista ou academia; None se não serve para sugerir."""
    t, n, c = dict(x['source_tags'] or []), nome((x['names'] or {}).get('primary')), x['class']
    if t.get('access') in FECHADO or t.get('foot') in FECHADO or t.get('disused') == 'yes':
        return None
    fit = t.get('leisure') == 'fitness_station'
    if n and NOME_RUIM.search(n):
        return None
    aneis = wkb(x['geometry'])
    a, centro = area_centro(aneis)
    if not centro:
        y, z = aneis[0][len(aneis[0]) // 2][::-1]
        centro = (y, z)
    it = {'n': n, 'p': [[round(centro[0], 5), round(centro[1], 5)]]}
    if fit:
        it['t'] = 'g'
    elif c == 'track':
        esp = set(t.get('sport', '').split(';'))
        if not esp & {'running', 'athletics'} or t.get('athletics', 'running') not in ('running', 'yes'):
            return None
        if max(map(compr, aneis)) < PISTA_MIN:
            return None
        it['t'] = 'c'
        if t.get('surface'):
            it['s'] = t['surface']
    elif c == 'park' and n and a >= PARQUE_MIN:
        it['t'], it['a'] = 'p', round(a / 1e4, 1)
    elif c in ('national_park', 'state_park', 'nature_reserve', 'protected') and re.match(r'parque|floresta nacional', n, re.I) and a >= PARQUE_MIN:
        it['t'], it['a'] = 'u', round(a / 1e4, 1)
    else:
        return None
    if it.get('a', 0) >= 50:  # área grande: a distância conta até a borda mais perto, não só até o centro
        it['p'] += amostra(aneis, 12)
    if t.get('lit') == 'yes':
        it['l'] = 1
    return it


def ciclovias(rows):
    """Junta os trechos de mesmo nome que ficam a menos de 400 m um do outro."""
    por = defaultdict(list)
    for x in rows:
        n = nome((x['names'] or {}).get('primary'))
        if n and not NOME_RUIM.search(n):
            por[n].append(wkb(x['geometry'])[0])
    out = []
    for n, ls in por.items():
        pai = list(range(len(ls)))

        def raiz(i):
            while pai[i] != i:
                i = pai[i]
            return i
        pt = [(l[0], l[len(l) // 2], l[-1]) for l in ls]
        for i in range(len(ls)):
            for j in range(i):
                if raiz(i) != raiz(j) and min(km(a[1], a[0], b[1], b[0]) for a in pt[i] for b in pt[j]) < .4:
                    pai[raiz(i)] = raiz(j)
        g = defaultdict(list)
        for i, l in enumerate(ls):
            g[raiz(i)].append(l)
        for linhas in g.values():
            m = sum(map(compr, linhas))
            if m >= CICLOVIA_MIN:
                out.append({'n': n, 't': 'b', 'k': round(m / 1000, 1), 'p': amostra(linhas, 14)})
    return out


def limpar(itens, sedes):
    """Tira o que está longe de qualquer município do Brasil e as repetições."""
    grade = defaultdict(list)
    for la, lo in sedes:
        grade[math.floor(la), math.floor(lo)].append((la, lo))
    out, visto = [], defaultdict(list)
    for it in sorted(itens, key=lambda i: (not i['n'], -i.get('a', 0), -i.get('k', 0), i['n'], i['p'])):
        la, lo = it['p'][0]
        c = [s for i in (-1, 0, 1) for j in (-1, 0, 1) for s in grade[math.floor(la) + i, math.floor(lo) + j]]
        if not any(km(la, lo, *s) <= PERTO_DE_CIDADE for s in c):
            continue
        # mesma pista mapeada em raias, ou o mesmo parque desenhado duas vezes
        k = 'c' if it['t'] == 'c' else it['n'].casefold()
        raio = .15 if it['t'] == 'c' else .5
        if it['t'] in 'cpu' and any(km(la, lo, *v) < raio for v in visto[k]):
            continue
        visto[k].append((la, lo))
        out.append(it)
    return out


def gravar(itens, versao, dest=DEST):
    itens = sorted(itens, key=lambda i: (i['p'][0], i['t'], i['n']))
    cab = {'fonte': 'Dados © colaboradores do OpenStreetMap, licença ODbL 1.0 (https://www.openstreetmap.org/copyright). Obtidos via Overture Maps Foundation (overturemaps.org).',
           'versao': versao, 'gerado': date.today().isoformat()}
    linhas = ',\n'.join(json.dumps({a: b for a, b in i.items() if b != ''}, ensure_ascii=False, separators=(',', ':')) for i in itens)
    dest.write_text(json.dumps(cab, ensure_ascii=False)[:-1] + ',"l":[\n' + linhas + '\n]}\n', encoding='utf-8')


def ultima():
    u = f'https://{BUCKET}.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/'
    x = urllib.request.urlopen(u, timeout=60).read().decode()
    return max(re.findall(r'<Prefix>release/(\d{4}-\d{2}-\d{2}\.\d+)/</Prefix>', x))


def tabela(versao, tema, tipo, cols, filtro):
    """Lê do conjunto público só as colunas pedidas, no retângulo do Brasil."""
    import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs
    s3 = fs.S3FileSystem(anonymous=True, region='us-west-2', proxy_options=os.environ.get('HTTPS_PROXY') or None)
    F = pc.field
    caixa = (F('bbox', 'xmin') > BR[0]) & (F('bbox', 'xmax') < BR[2]) & (F('bbox', 'ymin') > BR[1]) & (F('bbox', 'ymax') < BR[3])
    d = ds.dataset(f'{BUCKET}/release/{versao}/theme={tema}/type={tipo}/', filesystem=s3, format='parquet')
    return d.to_table(columns=cols, filter=caixa & filtro).to_pylist()


def baixar(versao):
    import pyarrow.compute as pc
    a = tabela(versao, 'base', 'land_use', ['class', 'names', 'source_tags', 'geometry'],
               pc.field('class').isin(['park', 'track', 'recreation_ground', 'national_park', 'state_park', 'nature_reserve', 'protected']))
    b = tabela(versao, 'transportation', 'segment', ['names', 'geometry'], pc.field('class') == 'cycleway')
    return a, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--versao', default='')
    v = ap.parse_args().versao or ultima()
    a, b = baixar(v)
    m = json.loads((ROOT / 'data/municipios.json').read_text(encoding='utf-8'))['m']
    itens = limpar([i for i in map(area_item, a) if i] + ciclovias(b), [(x[1], x[2]) for l in m.values() for x in l])
    antes = len(json.loads(DEST.read_text(encoding='utf-8'))['l']) if DEST.exists() else 0
    if len(itens) < max(1000, antes * .7):
        sys.exit(f'Só {len(itens)} locais (antes: {antes}). Nada foi trocado: confira a fonte.')
    gravar(itens, v)
    tipos = defaultdict(int)
    for i in itens:
        tipos[i['t']] += 1
    print(f'{len(itens)} locais, versão {v}:', dict(tipos))


if __name__ == '__main__':
    main()
