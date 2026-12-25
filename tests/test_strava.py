# Ciclo 113 — histórico do Strava (.zip) com dados fictícios: leitura no aparelho, sem duplicar e sem estourar o espaço.
# Executar após: python3 tools/build_web.py --repo dono/repositorio
import base64
import datetime as dt, functools, gzip, http.server, io, math, os, struct, sys, tempfile, threading, time, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
CHROME = os.environ.get('ATLAS_CHROMIUM') or None
ok, erros = 0, []


def check(cond, label):
    global ok
    assert cond, label
    ok += 1
    print('OK', label)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_address[1]}/site/web/saude.html'
UTC = dt.timezone.utc
MES = 'jan fev mar abr mai jun jul ago set out nov dez'.split()
TOPO = ('ID da atividade,Data da atividade,Nome da atividade,Tipo de atividade,Descrição da atividade,Tempo decorrido,Distância,'
        'Frequência cardíaca máxima,Esforço relativo,Deslocamento,Nota privada,Equipamento,Nome do arquivo,Peso do atleta,Peso da bicicleta,'
        'Tempo decorrido,Tempo de movimentação,Distância,Velocidade máxima,Velocidade média,Ganho de elevação')


def pontos(t0, n, passo=5, v=3.0, lat=-29.7, lon=-53.8):
    """Volta em círculo, a v m/s: [lat, lon, instante, altitude, batimentos]."""
    r, out = 300, []
    for i in range(n):
        a = v * passo * i / r
        out.append((lat + r * math.sin(a) / 111320, lon + r * math.cos(a) / (111320 * math.cos(math.radians(lat))), t0 + dt.timedelta(seconds=passo * i), 100 + 10 * math.sin(a), 140 + i % 20))
    return out


z = lambda t: t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def gpx(P):
    return ('<?xml version="1.0" encoding="UTF-8"?><gpx creator="StravaGPX" xmlns="http://www.topografix.com/GPX/1/1" xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"><metadata><time>' + z(P[0][2]) + '</time></metadata><trk><name>x</name><type>running</type><trkseg>'
            + ''.join(f'<trkpt lat="{a:.7f}" lon="{o:.7f}"><ele>{e:.1f}</ele><time>{z(t)}</time><extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{h}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions></trkpt>' for a, o, t, e, h in P) + '</trkseg></trk></gpx>').encode()


def tcx(P):
    # o Strava entrega TCX com espaços antes do cabeçalho XML
    return ('          <?xml version="1.0" encoding="UTF-8"?><TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities><Activity Sport="Biking"><Id>' + z(P[0][2]) + '</Id><Lap><Track>'
            + ''.join(f'<Trackpoint><Time>{z(t)}</Time><Position><LatitudeDegrees>{a:.7f}</LatitudeDegrees><LongitudeDegrees>{o:.7f}</LongitudeDegrees></Position><AltitudeMeters>{e:.1f}</AltitudeMeters><HeartRateBpm><Value>{h}</Value></HeartRateBpm></Trackpoint>' for a, o, t, e, h in P) + '</Track></Lap></Activity></Activities></TrainingCenterDatabase>').encode()


def fit(P, sport=1, gps=True, dist=0, grande=False, comprimido=False):
    """FIT mínimo: definição, registros (com campo de desenvolvedor) e sessão."""
    e = '>' if grande else '<'
    seg = lambda t: int(t.timestamp()) - 631065600
    semi = lambda x: round(x * 2 ** 31 / 180)
    b = b'\x60\x00' + (b'\x01' if grande else b'\x00') + struct.pack(e + 'H', 20) + b'\x05' + b'\xfd\x04\x86\x00\x04\x85\x01\x04\x85\x02\x02\x84\x03\x01\x02' + b'\x01\x00\x02\x00'
    if comprimido:
        b += b'\x41\x00' + (b'\x01' if grande else b'\x00') + struct.pack(e + 'H', 20) + b'\x04' + b'\x00\x04\x85\x01\x04\x85\x02\x02\x84\x03\x01\x02'
    for i, (a, o, t, alt, h) in enumerate(P):
        c = struct.pack(e + 'iiHB', semi(a) if gps else 0x7fffffff, semi(o) if gps else 0x7fffffff, round((alt + 500) * 5), h)
        b += bytes([0x80 | 1 << 5 | seg(t) & 31]) + c if comprimido and i else b'\x00' + struct.pack(e + 'I', seg(t)) + c + b'\x07\x07'
    el = int((P[-1][2] - P[0][2]).total_seconds())
    b += b'\x42\x00' + (b'\x01' if grande else b'\x00') + struct.pack(e + 'H', 18) + b'\x06' + b'\x02\x04\x86\x05\x01\x00\x07\x04\x86\x08\x04\x86\x09\x04\x86\x10\x01\x02'
    b += b'\x02' + struct.pack(e + 'IBIIIB', seg(P[0][2]), sport, el * 1000, el * 1000, dist * 100, 150)
    return struct.pack('<BBHI4sH', 14, 0x20, 2100, len(b), b'.FIT', 0) + b + b'\x00\x00'


def linha(i, t, nome, tipo, el, km, arq='', desc='', mv=None, gain=0, metros=None):
    q = lambda s: '"' + str(s).replace('"', '""') + '"'
    t = t.astimezone(UTC)
    data = f'{t.day} de {MES[t.month - 1]}. de {t.year}, {t:%H:%M:%S}'
    return ','.join([str(i), q(data), q(nome), q(tipo), q(desc), str(el), q(f'{km:.2f}'.replace('.', ',')), '', '', 'false', '', '', arq, '', '', f'{el}.0', f'{mv or el}.0', str(metros if metros is not None else km * 1000), '', '', str(gain)])


def pacote(nome, linhas, arqs, topo=TOPO, raiz='', extra=0):
    f = Path(tempfile.gettempdir()) / nome
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as p:
        p.writestr(raiz + 'profile.csv', 'x\n')
        if extra:
            p.writestr(raiz + 'media/video.mp4', os.urandom(extra), zipfile.ZIP_STORED)
        p.writestr(raiz + 'activities.csv', topo + '\n' + '\n'.join(linhas) + '\n')
        for k, v in arqs.items():
            p.writestr(raiz + k, v)
    return str(f)


def until(p, expr, s=20):
    fim = time.time() + s
    while time.time() < fim:
        if p.evaluate('()=>{try{return !!(' + expr + ')}catch{return false}}'):
            return
        time.sleep(.1)
    raise AssertionError('tempo esgotado: ' + expr + ' | ' + str(p.evaluate("document.getElementById('stb113')?.textContent")))


def abre_app(c):
    p = c.new_page()
    p.set_default_timeout(8000)
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.goto(URL)
    p.wait_for_selector('#atlas-overlay h1')
    for cb in p.locator('#atlas-overlay input[type=checkbox]').all():
        cb.check()
    p.get_by_role('button', name='Concordo e quero continuar').click()
    until(p, "typeof mutate==='function'&&window.ST113")
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-23',mods:[{sp:'run',obj:'prova',lvl:'ama'},{sp:'ride',obj:'saude',lvl:'ama'}]}})")
    return p


tela = "document.getElementById('stb113').textContent"
acts = "(state.act64?.acts||[])"


def painel(p):
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('a64more').click()}")
    p.wait_for_selector('#st113')


def importa(p, f, s=30):
    painel(p)
    p.set_input_files('#stf113', f)
    until(p, "document.querySelector('[data-st113=traz]')||document.querySelector('#stb113 [role=alert]')")
    antes = p.evaluate(tela)
    if p.locator('[data-st113=traz]').count():
        p.click('[data-st113=traz]')
        until(p, "['feito',''].includes(ST113.estado().s)", s)
    return antes, p.evaluate(tela)


D = lambda dias, h=9: dt.datetime(2025, 3, 10, h, 0, 0, tzinfo=UTC) + dt.timedelta(days=dias)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo', locale='pt-BR')
    p = abre_app(c)

    # ---------- leitura da lista ----------
    r = p.evaluate("()=>['5 de mar. de 2023, 10:22:33','Mar 5, 2023, 10:22:33 PM','5 mar 2023 10:22:33','05/03/2023 10:22:33','2023-03-05 10:22:33','31 de fev. de 2023, 10:00:00','','12 de dez. de 2024 12:05:00','Dec 12, 2024, 12:05:00 AM'].map(x=>{const v=ST113.data(x);return isNaN(v)?null:new Date(v).toISOString().slice(0,19)})")
    check(r == ['2023-03-05T10:22:33', '2023-03-05T22:22:33', '2023-03-05T10:22:33', '2023-03-05T10:22:33', '2023-03-05T10:22:33', None, None, '2024-12-12T12:05:00', '2024-12-12T00:05:00'], f'lista: datas em português, inglês e espanhol; data impossível é recusada {r}')
    r = p.evaluate("()=>['Corrida','Run','Corrida em trilha','Trail Run','Corrida virtual','Pedalada','Ride','Pedalada virtual','Virtual Ride','Caminhada','Trilha','Hike','Natação','Treinamento com pesos','Weight Training','Beach Tennis','Vôlei','Surfe','Tênis de mesa'].map(ST113.tipo)")
    check(r == ['run', 'run', 'run', 'run', 'run', 'ride', 'ride', 'ibike', 'ibike', 'walk', 'hike', 'hike', 'swim', 'workout', 'workout', 'btennis', 'volley', 'other', 'other'], f'lista: modalidades reconhecidas {r}')
    r = p.evaluate("()=>ST113.csv('\\ufeffa,b\\r\\n\"x, \"\"y\"\"\\nz\",2\\n')")
    check(r == [['a', 'b'], ['x, "y"\nz', '2']], 'lista: vírgula, aspas e quebra de linha dentro do campo')

    # ---------- importação ----------
    A = {k: pontos(D(i), 400) for i, k in enumerate(('gpx', 'tcx', 'fit', 'fitb', 'fitc'))}
    km = 5.98
    arqs = {'activities/1.gpx': gpx(A['gpx']), 'activities/2.tcx.gz': gzip.compress(tcx(A['tcx'])), 'activities/3.fit.gz': gzip.compress(fit(A['fit'])), 'activities/4.fit': fit(A['fitb'], grande=True),
            'activities/5.fit.gz': gzip.compress(fit(A['fitc'], comprimido=True)), 'activities/6.fit.gz': gzip.compress(fit(pontos(D(6), 300), gps=False, dist=4000)), 'activities/7.gpx': b'<gpx><trk><trkpt lat="1" lon="1"><time>quebrado'}
    L = [linha(1, D(0), 'Volta "boa" <img src=x onerror=window.__xss=1>', 'Corrida', 1995, km, 'activities/1.gpx', 'Linha 1\nLinha 2, com vírgula', gain=42), linha(2, D(1), 'Pedal', 'Pedalada', 1995, km, 'activities/2.tcx.gz'),
         linha(3, D(2), 'Fit', 'Corrida', 1995, km, 'activities/3.fit.gz'), linha(4, D(3), 'Fit grande', 'Corrida', 1995, km, 'activities/4.fit'), linha(5, D(4), 'Fit comprimido', 'Corrida', 1995, km, 'activities/5.fit.gz'),
         linha(6, D(6), 'Esteira', 'Corrida', 1495, 4, 'activities/6.fit.gz'), linha(7, D(7), 'Arquivo ruim', 'Corrida', 1800, 5, 'activities/7.gpx'), linha(8, D(8, 1), 'Musculação da noite', 'Treinamento com pesos', 3000, 0),
         linha(9, D(9), 'Piscina', 'Natação', 2400, 1500, metros=1500), linha(10, D(10), 'Sumido', 'Corrida', 1200, 3, '#error#'), linha(11, D(2), 'Fit repetido', 'Corrida', 1990, km), linha(12, D(12), 'Sem tempo', 'Corrida', 0, 0)]
    f = pacote('strava1.zip', L, arqs, extra=3_000_000)
    p.evaluate("()=>{window.__n=[];const o=window.fetch;window.fetch=(...a)=>{__n.push(String(a[0]));return o(...a)}}")
    saiu = []
    p.on('request', lambda q: saiu.append(q.url))
    antes, depois = importa(p, f)
    check('12 atividades encontradas' in antes and 'março de 2025' in antes, f'importar: mostra quantas achou antes de trazer ({antes[:90]})')
    check('10 atividades adicionadas' in depois and '1 já estava no app ou era repetida' in depois and '1 não tinha data ou duração' in depois and '1 veio sem o trajeto' in depois and 'modalidade' not in depois.split('Traz suas')[0] and p.evaluate("state.act64.acts.every(a=>MOD84.feito(a.sport))&&state.act64.acts.some(a=>!MOD84.show(a.sport))"), f'importar: resumo diz o que entrou e o que não {depois[:330]}')
    # o calendário de provas pode ser baixado nesta hora; fora ele, nenhum pedido de rede
    fora = [u for u in saiu if u.startswith('http') and not u.startswith(URL[:20]) and not (u.startswith('https://raw.githubusercontent.com/') and u.split('?')[0].endswith('.json'))]
    check(fora == [], f'importar: nada sai do aparelho {fora}')
    X = {a['name'].split(' <')[0]: a for a in p.evaluate(acts)}
    v = X['Volta "boa"']
    check(v['start'] == '2025-03-10T06:00:00' and v['notes'] == 'Linha 1\nLinha 2, com vírgula' and v['dist'] == 5980 and v['moving'] == 1995 and v['hr']['avg'] in (149, 150) and v['best'].get('5k'), 'importar: horário do lugar, nota, distância, tempo, batimentos e recorde')
    for n in ('Pedal', 'Fit', 'Fit grande', 'Fit comprimido'):
        q = p.evaluate("n=>{const a=state.act64.acts.find(x=>x.name===n),P=A64.unpackPts(a);return [P.length,P[0],a.sport,a.start]}", n)
        check(q[0] == 300 and abs(q[1][0] - A['fit'][0][0]) < 2e-4 and abs(q[1][1] - A['fit'][0][1]) < 2e-4 and abs(q[1][3] - 100) <= 1 and q[3].endswith('T06:00:00'), f'importar: trajeto e altitude certos em “{n}”')
    check(X['Pedal']['sport'] == 'ride' and X['Esteira']['dist'] == 4000 and not X['Esteira'].get('ll') and X['Esteira']['hr']['avg'] == 150, 'importar: corrida sem GPS entra com o resumo')
    check(X['Piscina']['sport'] == 'swim' and X['Piscina']['dist'] == 1500 and X['Musculação da noite']['start'] == '2025-03-17T22:00:00' and X['Musculação da noite']['dist'] == 0 and 'Sumido' in X and 'Arquivo ruim' in X, 'importar: piscina em metros, musculação sem distância e atividade sem arquivo')
    check(p.evaluate("(()=>{validate(JSON.parse(JSON.stringify(state)));return !window.__xss&&" + acts + ".every((a,i,L)=>!i||L[i-1].start<=a.start)})()"), 'importar: backup válido, em ordem e sem executar código do arquivo')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), 'importar: a tela cabe em 320px')
    antes, depois = importa(p, f)
    check('11 já estão no app' in antes and 'Nenhuma atividade nova' in depois and p.evaluate(acts + '.length') == 10, f'importar: o mesmo arquivo de novo não duplica nada ({antes[:120]})')

    # ---------- junto do que já existe ----------
    p.evaluate("()=>{const a=JSON.parse(JSON.stringify(state.act64.acts.find(x=>x.name==='Fit')));mutate(s=>{const w={...a,id:'relogio1',name:'Do relógio',src:'manual',hc:'Garmin',splits:[],best:{}};for(const k of ['ll','t','z','t0','imp'])delete w[k];s.act64.acts=[w,{...w,id:'mao1',name:'À mão',hc:undefined,start:'2025-03-13T20:00:00'}].map(x=>JSON.parse(JSON.stringify(x)))})}")
    antes, depois = importa(p, f)
    e = p.evaluate(acts + ".find(x=>x.id==='relogio1')")
    check('1 treino do relógio ganhou o mapa' in depois and e['name'] == 'Do relógio' and e['ll'] and e['hc'] == 'Garmin' and 'imp' not in e, 'importar: treino que veio do relógio não duplica e ganha o mapa')
    check(p.evaluate(acts + ".filter(x=>x.start.startsWith('2025-03-13')).length") == 1, 'importar: registro feito à mão no mesmo dia, com a mesma distância, não duplica')
    p.evaluate("()=>atlasShell.flush()")
    p.reload()
    until(p, "window.ST113&&" + acts + ".length>2")
    check(p.evaluate(acts + ".find(x=>x.id==='relogio1').ll.length>50"), 'importar: tudo continua depois de fechar o app')
    n = p.evaluate(acts + '.length')
    painel(p)
    p.click('[data-st113=rem]')
    check('As outras ficam' in p.evaluate(tela) and p.evaluate(acts + '.length') == n, 'remover: pede confirmação')
    p.click('[data-st113=tira]')
    check(sorted(p.evaluate(acts + '.map(x=>x.id)')) == ['mao1', 'relogio1'], 'remover: sai só o que veio do Strava')

    # ---------- arquivos errados e interrupções ----------
    ruim = Path(tempfile.gettempdir()) / 'ruim.zip'
    ruim.write_bytes(Path(f).read_bytes()[:200000])
    check('não baixou inteiro' in importa(p, str(ruim))[0], 'arquivo: cortado no meio é recusado com explicação')
    with zipfile.ZipFile(ruim, 'w') as q:
        q.writestr('foto.txt', 'x')
    check('Não achei a lista' in importa(p, str(ruim))[0], 'arquivo: outro .zip é recusado com explicação')
    g = pacote('strava2.zip', L[:3], arqs, topo='Activity ID,Activity Date,Activity Name,Activity Type,Activity Description,Elapsed Time,Distance,' + TOPO.split(',', 7)[7], raiz='export_123/')
    painel(p)
    p.set_input_files('#stf113', g)
    until(p, "document.querySelector('[data-st113=traz]')")
    check('3 atividades encontradas' in p.evaluate(tela), 'arquivo: lista em inglês e dentro de uma pasta também abre')
    p.evaluate("()=>{window.__st=A64.state;A64.state=()=>({})}")
    p.click('[data-st113=traz]')
    check('Termine e salve' in p.evaluate(tela) and p.evaluate(acts + '.length') == 2, 'importar: não começa com gravação em andamento')
    p.evaluate("()=>{A64.state=__st}")
    # os dois toques na mesma chamada: são só 3 atividades, e num computador lento tudo chegava antes do cancelamento
    p.evaluate("()=>{document.querySelector('[data-st113=traz]').click();document.querySelector('[data-st113=para]').click()}")
    p.wait_for_timeout(700)
    check(p.evaluate(acts + '.length') == 2, 'importar: cancelar não deixa nada pela metade')
    c.close()

    # ---------- histórico grande ----------
    c = b.new_context(viewport={'width': 390, 'height': 800}, timezone_id='America/Sao_Paulo', locale='pt-BR')
    p = abre_app(c)
    N = 1500
    arqs, L = {}, []
    for i in range(N):
        t = dt.datetime(2019, 1, 5, 9, 0, 0, tzinfo=UTC) + dt.timedelta(days=1.9 * i)
        t = t.replace(microsecond=0)
        if i % 3 == 0:
            arqs[f'activities/{i}.fit.gz'] = gzip.compress(fit(pontos(t, 1200, passo=3, lat=-29.7 + i * 1e-4)), 1)
        else:
            arqs[f'activities/{i}.fit.gz'] = gzip.compress(fit(pontos(t, 400, passo=9, lat=-29.7 + i * 1e-4)), 1)
        L.append(linha(i, t, f'Corrida {i}', 'Corrida', 3591, 10.77, f'activities/{i}.fit.gz'))
    f = pacote('strava3.zip', L, arqs)
    t0 = time.time()
    antes, depois = importa(p, f, 240)
    seg = time.time() - t0
    r = p.evaluate("async()=>{await atlasShell.flush();const n=Object.keys(localStorage).length;return {n:state.act64.acts.length,mapas:state.act64.acts.filter(a=>a.ll).length,usado:ST113.usado(),lim:ST113.LIM,aviso:!!document.getElementById('atlas-banner'),pts:A64.unpackPts(state.act64.acts.at(-1)).length}}")
    check(r['n'] == N and not r['aviso'] and r['usado'] <= r['lim'], f'grande: {N} atividades entram e cabem no aparelho ({seg:.0f} s, {r})')
    check('mapa' in depois.lower(), f'grande: a tela explica o que foi simplificado ({depois[:260]})')
    t = p.evaluate("()=>{const t=performance.now();mutate(s=>{s.act64.acts[0].notes='x'});return Math.round(performance.now()-t)}")
    check(t < 1500, f'grande: salvar continua rápido ({t} ms)')
    t0 = time.time()
    p.reload()
    until(p, "window.ST113&&" + acts + f".length==={N}")
    check(True, f'grande: o app abre com tudo depois de fechado ({time.time() - t0:.1f} s)')
    # sem espaço: guarda as mais recentes e avisa
    r = p.evaluate("()=>{const L=JSON.parse(JSON.stringify(state.act64.acts)),a=ST113.cabe(L,200000),s=a.L.reduce((n,x)=>n+ST113.peso(x),0);return [a.mapa,a.fora>0,a.L.length+a.fora,s<=200000,a.L[0].start>a.L.at(-1).start]}")
    check(r == ['recentes', True, N, True, True], f'grande: com pouco espaço ficam as mais recentes {r}')
    c.close()
    # Ciclo 229: arquivos do relógio, direto no app, sem passar pelo Strava
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo')
    p = abre_app(c)
    T = lambda d: dt.datetime(2026, 11, d, 10, 0, 0, tzinfo=UTC)
    arq = lambda n, x: {'name': n, 'mimeType': 'application/octet-stream', 'buffer': x if isinstance(x, bytes) else x.encode()}

    def solta(*L):
        painel(p)
        p.set_input_files('#a64file', list(L))
        until(p, "document.getElementById('a64file')?.value===''||!document.getElementById('a64file')")
        p.wait_for_timeout(300)
        return p.evaluate(f"()=>[{acts}.map(a=>[a.sport,a.dist,a.moving,a.hr?.avg||0,!!a.ll,a.src]),document.getElementById('a64dlg').textContent]")
    P = pontos(T(1), 400)
    A, txt = solta(arq('treino', fit(P, sport=1, dist=6010)))
    check(len(A) == 1 and A[0][:3] == ['run', 6010, 1995] and A[0][3] >= 140 and A[0][4] and 'Frequência cardíaca' in txt and 'Defina sua FC' not in txt, f'relógio: FIT sem extensão entra com mapa, batimentos e a distância do relógio {A}')
    A, txt = solta(arq('a.fit', fit(P, sport=1, dist=6010)))
    check(len(A) == 1 and 'já está registrada' in txt, 'relógio: o mesmo arquivo não entra duas vezes')
    A, txt = solta(arq('b.tcx', tcx(pontos(T(2), 400, v=7.0))), arq('c.gpx', gpx(pontos(T(3), 400))), arq('d.fit.gz', gzip.compress(fit(pontos(T(4), 400), sport=2))), arq('x.pdf', b'%PDF-1.4 nada'))
    check(sorted(a[0] for a in A) == ['ride', 'ride', 'run', 'run'] and all(a[3] >= 140 for a in A) and '3 atividades adicionadas. 1 arquivo não entrou: Este arquivo não é GPX, TCX nem FIT.' in txt, f'relógio: vários de uma vez, e o que não serve é explicado {A}')
    check(p.evaluate("document.getElementById('a64dlg').scrollWidth<=innerWidth"), 'relógio: a tela não alarga')
    z1 = Path(tempfile.gettempdir()) / 'garmin.zip'
    with zipfile.ZipFile(z1, 'w', zipfile.ZIP_DEFLATED) as k:
        k.writestr('123_ACTIVITY.fit', fit(pontos(T(5), 400), sport=1, gps=False, dist=5000))
    A, txt = solta(arq('garmin.zip', z1.read_bytes()))
    check(len(A) == 5 and ['run', 5000, 1995, 150, False, 'manual'] in A, f'relógio: o .zip da Garmin abre, e a corrida na esteira entra sem mapa {A}')
    A, txt = solta(arq('s.zip', Path(pacote('strava4.zip', [linha(1, T(6), 'x', 'Corrida', 600, 2)], {})).read_bytes()))
    check(len(A) == 5 and 'Histórico do Strava' in txt, 'relógio: o .zip do Strava é mandado para o lugar certo')
    # a atividade que veio do Health Connect sem mapa ganha o trajeto, e não uma cópia
    p.evaluate("()=>mutate(s=>{s.act64.acts=[{id:'hc1',sport:'run',name:'Do relógio',start:'2026-11-07T07:00:10',src:'manual',hc:'Garmin',gear:'',rpe:7,notes:'boa',dist:5900,moving:1990,elapsed:1990,gain:0,splits:[],best:{},hr:{avg:151,max:170,z:[0,0,0,0,0],n:0,fcmax:0}}]})")
    A, txt = solta(arq('e.fit', fit(pontos(T(7), 400), sport=1, dist=6000)))
    r = p.evaluate(f"()=>{{const a={acts}[0];validate(JSON.parse(JSON.stringify(state)));return [a.id,a.name,a.rpe,a.hr.avg,a.dist,a.splits.length]}}")
    check(len(A) == 1 and A[0][4] and r == ['hc1', 'Do relógio', 7, 151, 5900, 5], f'relógio: a atividade do Health Connect ganha o mapa e guarda o resto {A} {r}')
    # Ciclo 232: com a FC máxima definida, vem o tempo em cada zona (140 a 159 bpm de 200: zonas 2 e 3)
    p.evaluate("()=>mutate(s=>{s.act64.acts=[];s.hr69={...(s.hr69||{}),max:200}})")
    solta(arq('g.gpx', gpx(pontos(T(8), 400))), arq('t.tcx', tcx(pontos(T(9), 400))), arq('f.fit', fit(pontos(T(10), 400), sport=1)))
    r = p.evaluate(f"()=>{{validate(JSON.parse(JSON.stringify(state)));return {acts}.map(a=>[a.hr.fcmax,a.hr.z.reduce((x,y)=>x+y,0),a.hr.z])}}")
    check(len(r) == 3 and all(x[0] == 200 and abs(x[1] - 2000) <= 10 for x in r) and r[0][2] == r[1][2] == r[2][2], f'relógio: GPX, TCX e FIT trazem o mesmo tempo em cada zona {r}')
    c.close()
    # Ciclo 230: arquivo recebido pelo Compartilhar de outro app do Android
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo')
    p = abre_app(c)
    b64 = lambda x: base64.b64encode(x if isinstance(x, bytes) else x.encode()).decode()
    manda = "L=>{window.__s=L;window.AtlasNative={sharedCount:()=>__s.length,sharedFile:i=>__s[i]||'',sharedClear:()=>{__s=[]}};atlasShell.onShared()}"
    P = pontos(T(1), 400)
    p.evaluate(manda, [b64(fit(P, sport=1, dist=6010))])
    p.wait_for_selector('[data-a230=traz]')
    check(p.evaluate(acts + '.length') == 0 and p.evaluate("document.getElementById('a64dlg').scrollWidth<=innerWidth"), 'compartilhar: nada entra sem o toque em Importar')
    p.click('[data-a230=nao]')
    check(p.evaluate(acts + ".length===0&&__s.length===0&&!document.querySelector('#a64dlg').open"), 'compartilhar: Agora não esquece o arquivo')
    p.evaluate(manda, [b64(fit(P, sport=1, dist=6010))])
    p.click('[data-a230=traz]')
    until(p, acts + ".length===1&&/Frequência cardíaca/.test(document.getElementById('a64dlg').textContent)")
    check(p.evaluate('__s.length') == 0, 'compartilhar: a corrida entra e abre na tela')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate("()=>A64.startRec('run','')")
    p.evaluate(manda, [b64(gpx(pontos(T(3), 400))), '', b64('nada')])
    p.wait_for_timeout(1000)
    check(p.evaluate("!document.querySelector('[data-a230]')&&!!A64.state()"), 'compartilhar: espera o fim da gravação')
    p.evaluate("()=>{A64.state().pts=[];document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.state=()=>null}")
    p.wait_for_selector('[data-a230=traz]')
    p.click('[data-a230=traz]')
    until(p, acts + ".length===2&&/1 arquivo não abriu/.test(document.getElementById('a64msg').textContent)")
    t = p.inner_text('#a64msg')
    check('1 atividade adicionada.' in t and '1 arquivo não entrou' in t, f'compartilhar: com vários, diz o que entrou e o que não {t}')
    c.close()
    b.close()
srv.shutdown()
assert not erros, erros[:3]
print(f'RESUMO: {ok} verificações aprovadas')
