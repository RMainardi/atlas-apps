#!/usr/bin/env python3
"""Testes do coletor do calendário de corridas (sem internet)."""
import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'corridas'))
import coletar as C
n = 0
def ok(c, l):
    global n
    assert c, l; n += 1; print('OK', l)

POA = '''<html><body><h1>Calendário</h1><table class="x"><tbody>
<tr><td><strong>DATA:</strong></td><td>HORA:</td><td>NOME DO EVENTO:</td><td>DISTÂNCIA:</td><td>LOCAL:</td><td>SITE</td></tr>
<tr><td>31/12/2026</td><td>6:30h</td><td>MILHAS DA VIRADA</td><td>3,2km 8,04km 12,8km</td><td>PONTAL SHOPPING</td><td>SITE</td></tr>
<tr><td>13/02/2027</td><td>18h</td><td>CORRIDA LÍQUIDA 30 ANOS</td><td>5km 10km</td><td>PARQUE HARMONIA</td><td><a href="http://www.rseventosesportivos.com.br">SITE</a></td></tr>
<tr><td>05/06/2027</td><td>6h</td><td>MARATONA INTERNACIONAL DE PORTO ALEGRE</td><td>5km 10km 21km</td><td>BARRA SHOPPING</td><td><a href="http://maratonadepoa.com.br">SITE</a></td></tr>
<tr><td>06/06/2027</td><td>6h</td><td>MARATONA INTERNACIONAL DE PORTO ALEGRE</td><td>42km</td><td>BARRA SHOPPING</td><td><a href="http://maratonadepoa.com.br">SITE</a></td></tr>
<tr><td>21/08/2027</td><td>7h</td><td>MARATONA NB42K</td><td>5km 10km 21km</td><td>ORLA</td><td>SITE</td></tr>
<tr><td>xx</td><td></td><td>linha inválida</td><td></td><td></td><td></td></tr>
</tbody></table><table><tr><td>outra</td></tr></table></body></html>'''
F = C.FONTES_TABELA[0]
r = C.parse_tabela(POA, F, 'https://prefeitura.poa.br/x')
nomes = sorted(x['nome'] for x in r)
ok(len(r) == 4, f'tabela da prefeitura: 4 provas (a maratona de 2 dias vira uma): {nomes}')
mpa = next(x for x in r if x['nome'].startswith('Maratona Internacional'))
ok(mpa['data'] == '2027-06-05' and mpa['fim'] == '2027-06-06' and mpa['dist'] == [42, 21, 10, 5] and mpa['site'] == 'http://maratonadepoa.com.br', 'prova em dois dias junta datas, distâncias e site')
mv = next(x for x in r if x['nome'] == 'Milhas da Virada')
ok(mv['hora'] == '06:30' and mv['dist'] == [12.8, 8.04, 3.2] and mv['cidade'] == 'Porto Alegre' and mv['uf'] == 'RS' and mv['local'] == 'Pontal Shopping', 'hora, distâncias com vírgula, cidade/UF e local legível')
ok(any(x['nome'] == 'Maratona NB42K' for x in r) and any(x['nome'] == 'Corrida Líquida 30 Anos' for x in r), 'nomes em caixa alta ficam legíveis e siglas preservadas')

LD = '''<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Organization","name":"x"},{"@type":"SportsEvent","name":"Meia","startDate":"2027-07-18T06:00:00-03:00","offers":[{"@type":"Offer","price":"189.90","priceCurrency":"BRL","availability":"https://schema.org/InStock"},{"@type":"Offer","price":"249,90","priceCurrency":"BRL"}]}]}</script>'''
evs = C.jsonld_eventos(LD)
ok(len(evs) == 1 and C.preco_de(evs[0]) == (189.9, 249.9, 'BRL', 'abertas'), 'lê preço e situação da inscrição do JSON-LD do site oficial')

class FakeRede:
    n = 0
    def get(self, url): return LD
rr = {'nome': 'Meia', 'data': '2027-07-18', 'pais': 'BR', 'site': 'https://x'}
C.conferir_site(FakeRede(), rr, [])
ok(rr['preco'] == {'de': 189.9, 'moeda': 'BRL', 'ate': 249.9, 'fonte': 'site oficial'} and rr['inscricao']['status'] == 'abertas' and rr['verificado'], 'conferência do site atualiza preço e status')
rr2 = {'nome': 'Outra', 'data': '2027-09-01', 'pais': 'BR', 'site': 'https://x'}
C.conferir_site(FakeRede(), rr2, [])
ok('preco' not in rr2, 'evento de outra data no site não é usado')

data, log = C.coletar(offline=True, hoje=dt.date(2026, 12, 21))
cs = data['corridas']
ok(len(cs) >= 15 and all(c['data'] >= '2026-12-20' for c in cs), f'modo offline gera o calendário pela base curada ({len(cs)} provas)')
ok(cs == sorted(cs, key=lambda c: (c['data'], c['nome'])) and len({c['id'] for c in cs}) == len(cs), 'ordenado por data, ids únicos')
ok(all(c['paisNome'] for c in cs) and any(c['pais'] == 'JP' and c['paisNome'] == 'Japão' for c in cs), 'nome do país preenchido')
ok(all(c.get('uf') in C.UFS for c in cs if c['pais'] == 'BR'), 'estados brasileiros válidos')
ok(sum(1 for c in cs if 'lat' in c) >= len(cs) - 2, 'quase todas as provas com coordenadas (distância de você)')
ok(data['aviso'] and data['fontes'][0]['ok'], 'aviso e fontes no arquivo')
old = C.OUT.read_text(encoding='utf-8') if C.OUT.exists() else None
try:
    C.OUT.write_text(json.dumps({'corridas': [dict(mv, id='x', paisNome='Brasil', fonte=F['nome'])]}), encoding='utf-8')
    d2, _ = C.coletar(offline=True, hoje=dt.date(2026, 12, 21))
    ok(any(c['nome'] == 'Milhas da Virada' for c in d2['corridas']) and d2['fontes'][1]['ok'] is False, 'fonte fora do ar: mantém as provas da coleta anterior')
finally:
    if old is None: C.OUT.unlink()
    else: C.OUT.write_text(old, encoding='utf-8')
SP = '<div><p>Cronograma das Corridas de Rua de 2026 com o apoio da SEME:</p><p><strong>Maio</strong><br>30/05/2026 | TRICOLOR RUN | Estádio do Morumbi | Vega Sports</p><p>13/09/2026 | CORRIDA LIVE! RUN | Obelisco Ibirapuera | Instituto Eu Vivo Esporte<br>16/08/2026 | CORRIDA DE RUA SANTO RUN | Parque da Independência | Colégio Santo Agostinho</p></div>'
fsp = C.FONTES_TEXTO[0]
rs = C.parse_texto(C.texto_de(SP, 'html'), fsp, fsp['urls'][0])
ok([x['nome'] for x in sorted(rs, key=lambda x: x['data'])] == ['Tricolor Run', 'Corrida de Rua Santo Run', 'Corrida Live! Run'] and all(x['cidade'] == 'São Paulo' for x in rs), 'lista da Prefeitura de SP (data | prova | local | organizador)')
ok(next(x for x in rs if x['nome'] == 'Tricolor Run')['local'] == 'Estádio do Morumbi', 'local da prova da lista de SP')
LON = """Calendário Oficial de Provas Pedestres e Ciclísticas – Londrina 2026
25/01 – Track & Field Experience Running VS Gold | Av. Rio Branco | 4 km, 8 km e 11 km | MAPI Eventos
02/08 – Prime Run | Aterro do Lago Igapó | 4 km e 8 km | Piazzalunga Eventos
09/08 – Corrida do 30º BPM | Av. Saul Elkind | 4 km, 8 km e kids | 30º BPM"""
fl = C.FONTES_TEXTO[1]
rl = C.parse_texto(LON, fl, 'https://x/Calendario_Oficial_Provas_2026_FEL_CMTU.pdf')
tf = next(x for x in rl if x['nome'].startswith('Track'))
ok(len(rl) == 3 and tf['data'] == '2026-01-25' and tf['dist'] == [11, 8, 4] and tf['cidade'] == 'Londrina' and tf['uf'] == 'PR', 'calendário oficial de Londrina (PDF): ano pelo endereço, distâncias por prova')
ok(C.coords('RS', 'Bento Goncalves') and abs(C.coords('RS', 'Bento Gonçalves')[0] + 29.17) < 0.1 and C.coords('SP', 'Ribeirão Preto'), 'coordenadas dos municípios (IBGE) para o filtro de distância')
t = C.marcadores({'nome': 'POA Night Run', 'hora': '20:00', 'inscricao': {'obs': 'Kit com camiseta e medalha'}, 'local': 'Trilha do parque'})
ok(t == ['medalha', 'noturna', 'trilha'], f'etiquetas: medalha (quando a fonte diz), noturna, trilha: {t}')
import base64, aprovar as AP
code = 'ATLAS-PROVA:' + base64.urlsafe_b64encode(json.dumps({'v': 1, 'p': {'nome': 'Corrida da Colheita', 'data': '2027-03-14', 'uf': 'RS', 'cidade': 'Vacaria', 'dist': [10, 5], 'site': 'javascript:x', 'medalha': True, 'contato': 'nao@guardar'}}).encode()).decode().rstrip('=')
ap = AP.ler('Olá! ' + code + ' obrigado')
ok(ap['cidade'] == 'Vacaria' and 'site' not in ap and 'contato' not in ap and ap['medalha'] is True, 'aprovação lê o código enviado pelo app, descarta link inválido e o contato')
try:
    AP.ler('ATLAS-PROVA:' + base64.urlsafe_b64encode(json.dumps({'v': 1, 'p': {'nome': 'X', 'data': '2027-03-14', 'uf': 'RS', 'cidade': 'Cidade Inexistente'}}).encode()).decode())
    bad = False
except (AssertionError, SystemExit):
    bad = True
ok(bad, 'município fora da lista do IBGE é recusado')
base = json.loads(C.BASE.read_text(encoding='utf-8'))
for x in base['corridas']:
    C.validar(dict(x, id='t'))
ok(all(x.get('ref') for x in base['corridas']), 'base curada: toda prova tem a referência de onde veio a informação')
pag = '<nav><a href="https://x.com/busca">Resultado de busca</a><a href="https://cronometragem.com.br/prova/123">Resultados 2026</a></nav>'
ok(C.link_resultado(pag) == 'https://cronometragem.com.br/prova/123' and C.link_resultado('<a href="https://x/a">Inscrições</a>') is None, 'acha o link de resultado no site oficial da prova')
try:
    C.validar_res({'id': 'sem-fonte', 'nome': 'Prova sem fonte', 'data': '2026-11-01'}); semf = False
except AssertionError:
    semf = True
ok(semf, 'vencedor sem fonte (link) é recusado')
antes = {'corridas': [{'id': 'p1', 'nome': 'Corrida Teste', 'data': '2026-12-20', 'pais': 'BR', 'uf': 'RS', 'cidade': 'Pelotas', 'site': 'https://prova.com.br'}],
         'resultados': [{'id': 'p0', 'nome': 'Corrida Antiga', 'data': '2026-12-01', 'oficial': 'https://r.com/1', 'fonte': {'nome': 'Site oficial da prova', 'url': 'https://r.com/1'}}]}
rr = C.resultados(C.Rede(True), antes, C.dt.date(2026, 12, 22), [], True)
ok([x['id'] for x in rr][:3] == ['p1', 'p0', 'curitiba-2026'] and rr[2]['vencedores'][0]['nome'] == 'Aziz Ait', 'resultados recentes: prova que passou, semana anterior e vencedores curados com fonte')
rr = C.resultados(C.Rede(True), antes, C.dt.date(2027, 3, 1), [], True)
ok(rr == [], 'resultados saem depois de 60 dias')
for x in json.loads(C.RESULTADOS.read_text(encoding='utf-8'))['resultados']:
    C.validar_res(x)
ok(True, 'arquivo de vencedores válido')
jj = C.juntar_dias([{'nome': 'Corrida X', 'data': '2027-03-06', 'dist': [5]}, {'nome': 'Corrida X', 'data': '2027-03-07', 'dist': [10]}])
ok(len(jj) == 1 and jj[0]['fim'] == '2027-03-07' and jj[0]['dist'] == [10, 5] and not jj[0].get('site'), 'junta dias seguidos de fontes sem site (lista de SP)')
ok(C.titulo('SÃO SIVESTRINHA DO RIO') == 'São Sivestrinha do Rio' and C.titulo('CORRIDA DO 30º BPM') == 'Corrida do 30º BPM', 'nomes em caixa alta: São, Rio, siglas mantidas')
fs = next(f for f in C.FONTES_TEXTO if f['nome'].startswith('Sesc/RS'))
h = '<div><p><strong>4ª MEIA MARATONA CARAVAGGIO FARROUPILHA 2027</strong><strong> Data: 06/11/2027</strong><br>Regulamento: <a>acesse aqui</a> Inscrições: <a>acesse aqui</a></p><p>3ª CORRIDA VERÃO ALTO ASTRAL SÃO JOSÉ DO NORTE Data: 10/01/2027</p><p>ROCA RUN Data: 13/12/2026</p></div>'
r = C.parse_texto(C.texto_de(h, 'html'), fs, fs['urls'][0])
ok(sorted((x['cidade'], x['data']) for x in r) == [('Farroupilha', '2027-11-06'), ('São José do Norte', '2027-01-10')], 'Sesc/RS: lê nome e data, acha o município e ignora prova sem cidade: ' + str([(x['nome'], x['cidade']) for x in r]))
ok('trilha' not in C.marcadores({'nome': 'Rústica de Aniversário'}), 'rústica não é marcada como trilha')
x = C.limpar({'nome': 'Prova', 'data': '2027-03-13', 'pais': 'BR', 'uf': 'RS', 'cidade': 'Porto Alegre', 'site': 'https://a.com/x\t\t \t'}, None)
ok(x['site'] == 'https://a.com/x' and 'site' not in C.limpar({'nome': 'Prova', 'data': '2027-03-13', 'pais': 'BR', 'site': 'javascript:1'}, None), 'link com espaços invisíveis é limpo; link inválido sai sem derrubar a prova')
import math
d = {'corridas': [], 'temas': [1]}
C.temas(d)
ok(d.get('temas', []) == json.loads(C.TEMAS.read_text(encoding='utf-8'))['temas'], 'temas de datas: data/temas.json é válido e vai junto do calendário')
base = json.loads((C.ROOT / 'data/corridas_base.json').read_text(encoding='utf-8'))['corridas']
sm = C.coords('RS', 'Santa Maria')
def km(c):
    a, b = math.radians(c[0]), math.radians(sm[0]); x = math.sin((a - b) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(c[1] - sm[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))
perto = [x for x in base if x.get('uf') == 'RS' and km(C.coords('RS', x['cidade'])) <= 150]
ok(len(perto) >= 14 and all(x.get('ref', '').startswith('https://') for x in perto), f'{len(perto)} provas a até 150 km de Santa Maria, todas com fonte')
# valores das inscrições
H = dt.date(2026, 12, 23)
vals = json.loads(C.VALORES.read_text(encoding='utf-8'))['valores']
ok(all(C.ok_url(v['fonte']['url']) and v['fonte']['nome'] and dt.date.fromisoformat(v['visto']) and (v['preco'].get('gratis') is True or v['preco']['de'] > 0) for v in vals), f'valores: {len(vals)} itens, todos com fonte e dia em que foram vistos')
G = lambda **k: {'id': 'g', 'nome': 'Meia Maratona da Usina do Gasômetro', 'data': '2027-04-25', 'pais': 'BR', 'uf': 'RS', 'cidade': 'Porto Alegre', **k}
v = [G(), G(cidade='Pelotas'), G(data='2028-04-23'), G(nome='Prova sem valor'), G(preco={'de': 99, 'moeda': 'BRL', 'fonte': 'site oficial'})]
q = C.valores(v, H)
ok(q == 2 and v[0]['preco']['de'] == 200 and 'ate' not in v[0]['preco'] and v[0]['preco']['origem']['url'].startswith('https://'), 'valores: a prova recebe o lote do dia e a fonte')
ok(all('preco' not in x for x in v[1:4]) and v[4]['preco']['de'] == 99, 'valores: outra cidade, outra edição e prova sem valor ficam sem preço; site oficial não é trocado')
v = [G()]; C.valores(v, dt.date(2027, 1, 11)); a = v[0]['preco']['de']; C.valores(v, dt.date(2027, 4, 20))
ok(a == 220 and v[0]['preco']['de'] == 260, 'valores: o lote vira na data e, depois do último, fica o último')
for ruim in ({'de': 10, 'lotes': [{'fim': '2027-01-10', 'de': 'x'}]}, {'de': 10, 'origem': {'nome': 'x', 'url': 'javascript:1'}, 'visto': '2026-12-23'}):
    try: C.validar(G(preco=ruim)); passou = True
    except (AssertionError, TypeError): passou = False
    ok(not passou, 'valores: lote ou fonte com defeito é recusado')
# percurso das provas
import percurso as PC
v = [{'id': 'a', 'nome': 'Corrida Internacional de Sao Silvestre', 'dist': [15]}, {'id': 'b', 'nome': 'Maratona NB42K', 'dist': [42.0, 21.0, 5.0]}, {'id': 'c', 'nome': 'Outra', 'dist': [15]}]
C.percursos(v)
ok(len(v[0].get('percurso', [])) == 1 and [p['km'] for p in v[1].get('percurso', [])] == [42, 21] and 'percurso' not in v[2], 'percurso: entra só na prova e na distância certas')
L = [(-23.55868, -46.65969), (-23.56, -46.65), (-23.57, -46.655)]
ok(PC.codifica([(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]) == '_p~iF~ps|U_ulLnnqC_mqNvxq`@' and abs(PC.acumula(L)[-1] - 2224) < 40, 'percurso: traçado compacto no formato padrão e distância certa')
ok(PC.subidas([0, 1, 2, 1, 2, 1]) == (0, 0) and PC.subidas([0, 10, 5, 20]) == (25, 5), 'percurso: subidas ignoram o ruído da altitude')
base_p = json.loads((C.ROOT / 'data/percursos_base.json').read_text(encoding='utf-8'))['percursos']
ok(all(p['fonte'] and all(C.ok_url(f['url']) for f in p['fonte']) and p['edicao'] and p['conferido'] for p in base_p), 'percurso: toda prova tem fonte, edição e data de conferência')
KML = '<Placemark><name>5 KM</name><Polygon><LinearRing><coordinates>-51,-30,0 -51,-30.01,0 -51,-30,0</coordinates></LinearRing></Polygon></Placemark><Placemark><name>Ida</name><LineString><coordinates>-51,-30,0 -51,-30.02,0</coordinates></LineString></Placemark><Placemark><name>Desvio</name><LineString><coordinates>-51,-30.01,0 -51,-30.03,0 -51,-30.01,0</coordinates></LineString></Placemark><Placemark><name>Chegada</name><Point><coordinates>-51,-30,0</coordinates></Point></Placemark>'
pega, PC.pega = PC.pega, lambda *a, **k: KML
M = lambda *v: [round(-b * 100 - 3000) for b, _ in PC.mapa('x', voltas=list(v))]
ok(M({'linha': '5 KM'}) == [0, 1, 0] and M({'linha': 'Ida', 'ida_e_volta': True}) == [0, 2, 0] and M({'linha': '5 KM', 'desvio': 'Desvio'}, {'linha': '5 KM'}) == [0, 1, 1, 3, 1, 0, 0, 1, 0], 'percurso: mapa com um desenho por distância, ida e volta e volta com desvio')
PC.pega = pega
try: PC.com_desvio([(-30, -51), (-30.01, -51)], [(-30.5, -51), (-30.6, -51)]); passou = True
except ValueError: passou = False
ok(not passou, 'percurso: desvio longe do traçado é recusado')
tr = {(p['prova'], p['km']) for p in json.loads((C.ROOT / 'data/percursos.json').read_text(encoding='utf-8'))['percursos']}
D = dt.date
sit = lambda i, h: (lambda r: (C.situacao(r, D.fromisoformat(h)), r['inscricao'].get('status'))[1])({'inscricao': dict(i)})
ok([sit({'status': 'abertas', 'prazo': '2027-01-10'}, h) for h in ('2027-01-10', '2027-01-11')] == ['abertas', 'encerradas'] and [sit({'abre': '2027-01-10', 'status': 'em breve'}, h) for h in ('2027-01-09', '2027-01-10')] == ['em breve', 'abertas']
   and sit({'status': 'esgotadas', 'abre': '2027-01-01'}, '2027-02-01') == 'esgotadas' and sit({'prazo': '2027-01-10'}, '2027-01-01') is None, 'inscrição: a situação acompanha as datas do organizador')
ins = json.loads((C.ROOT / 'data/inscricoes.json').read_text(encoding='utf-8'))['inscricoes']
cal_i = {(r['nome'], r['data']) for r in json.loads((C.ROOT / 'data/corridas.json').read_text(encoding='utf-8'))['corridas'] if (r.get('inscricao') or {}).get('origem')}
ok(all((v['prova'], v['data']) in cal_i or v['data'] < D.today().isoformat() for v in ins), 'inscrição: toda situação da lista chegou à prova certa do calendário')
rep = [{'nome': r['nome'], 'dist': r.get('dist'), 'percurso': list(r['percurso'])} for r in json.loads((C.ROOT / 'data/corridas.json').read_text(encoding='utf-8'))['corridas'] if r.get('percurso')]
qtd = [len(r['percurso']) for r in rep]
C.percursos(rep)
ok(rep and qtd == [len(r['percurso']) for r in rep], 'percurso: prova mantida da coleta anterior não fica com o percurso em dobro')
cal_p = {r['nome'] for r in json.loads((C.ROOT / 'data/corridas.json').read_text(encoding='utf-8'))['corridas'] if r.get('percurso')}
ok(all((n, p['km']) in tr and n in cal_p for p in base_p if 'gpx' not in p for n in p.get('provas') or [p['prova']]), 'percurso: tudo o que está na base foi traçado e chegou ao calendário, em todas as etapas')
# tempo no dia da prova (sem internet: a resposta do serviço é inventada)
import tempo as T
def hora(t, g, mm=0.0, n=1): return {'time': t, 'data': {'instant': {'details': {'air_temperature': g, 'apparent_air_temperature': g + 2, 'wind_speed': 5.0, 'ultraviolet_index_clear_sky': 3.04}}, f'next_{n}_hours': {'summary': {'symbol_code': 'rain'}, 'details': {'precipitation_amount': mm}}}}
falso = {'properties': {'timeseries': [hora('2026-12-24T02:00:00Z', 18), hora('2026-12-24T03:00:00Z', 20), hora('2026-12-24T10:00:00Z', 24.04, 1.26), hora('2026-12-25T02:00:00Z', 22, 3, 6), hora('2026-12-25T03:00:00Z', 9)]}}
P = lambda **k: {'nome': 'X', 'cidade': 'X', 'pais': 'BR', 'uf': 'RS', 'data': '2026-12-24', 'lat': -30.0, 'lon': -51.0, **k}
hj, ag = dt.date(2026, 12, 23), dt.datetime(2026, 12, 23, 12, tzinfo=dt.timezone.utc)
ped = []
def fonte_falsa(la, lo): ped.append((la, lo)); return falso
v = [P(), P(lat=-30.001), P(uf='AM', lat=-3.1), P(data='2027-01-02', tempo={'em': 'x'}), P(data='2026-12-20', tempo={'em': 'x'}), P(pais='XX')]
q = T.juntar(v, hj, ag, fonte_falsa, 0)
ok(v[0]['tempo'] == {'em': '2026-12-23T12:00Z', 'h': [[0, 20, 22, 18, 0.0, 1, 'rain', 3.0], [7, 24.0, 26.0, 18, 1.3, 1, 'rain', 3.0], [23, 22, 24, 18, 3, 6, 'rain', 3.0]]}, 'tempo: só as horas do dia da prova, no horário da cidade')
ok([x[0] for x in v[2]['tempo']['h']] == [6, 22, 23] and len(ped) == 2 and q == (3, []), 'tempo: fuso do Amazonas certo e uma consulta por cidade')
ok(all('tempo' not in x for x in v[3:]), 'tempo: prova longe, passada ou sem fuso conhecido fica sem previsão')
antigo = {'em': '2026-12-22T00:00Z', 'h': [[7, 1, 1, 1, 0, 1, 'rain', None]]}
def caiu(*a): raise OSError('fora do ar')
w = [P(tempo=antigo)]; q = T.juntar(w, hj, ag, caiu, 0)
ok(w[0]['tempo'] == antigo and q[0] == 0 and len(q[1]) == 1, 'tempo: serviço fora do ar mantém a previsão anterior')
w = [P(tempo={'em': 'x', 'h': [[5, 1, 1, 1, 0, 1, 'rain', None], [7, 1, 1, 1, 0, 1, 'rain', None]]})]
T.juntar(w, dt.date(2026, 12, 24), dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc), lambda *a: {'properties': {'timeseries': falso['properties']['timeseries'][2:]}}, 0)
ok([x[0] for x in w[0]['tempo']['h']] == [5, 7, 23] and w[0]['tempo']['h'][1][1] == 24.0, 'tempo: no dia da prova, as horas que já passaram continuam')
nova = [{'id': 'a', 'data': '2026-12-24'}, {'id': 'b', 'data': '2026-12-25'}]
C.leva_tempo([{'id': 'a', 'data': '2026-12-24', 'tempo': antigo}, {'id': 'b', 'data': '2026-12-24', 'tempo': antigo}], nova)
ok(nova[0].get('tempo') == antigo and 'tempo' not in nova[1], 'tempo: a coleta semanal não apaga a previsão; prova que mudou de data perde a antiga')

# clima típico do mês e relevo da cidade (tools/corridas/lugar.py)
import lugar as G
b = {'m': {'RS': {'X': [[10] * 6 + [8] + [10] * 5, [14] * 12, [20] * 12, [49, 50, 130] + [100] * 9, 1.4]}, 'AC': {'Y': [[1] * 12, [2] * 12, [3] * 12, [0] * 12, 4.0]}}}
v = [{'pais': 'BR', 'uf': 'RS', 'cidade': 'X', 'data': '2027-07-01'}, {'pais': 'BR', 'uf': 'AC', 'cidade': 'Y', 'data': '2027-01-01'}, {'pais': 'BR', 'uf': 'RS', 'cidade': 'X', 'data': '2027-03-01', 'tags': ['trilha']},
     {'pais': 'BR', 'uf': 'RS', 'cidade': 'Sem', 'data': '2027-03-01', 'lugar': {'h': 3}}, {'pais': 'US', 'cidade': 'X', 'data': '2027-03-01'}]
ok(G.lugares(v, b) == 3 and v[0]['lugar'] == {'h': 3, 't': [8, 14, 20], 'chuva': 1, 'relevo': 0} and v[1]['lugar'] == {'h': 1, 't': [1, 2, 3], 'chuva': 0, 'relevo': 2}, 'lugar: mês da prova, fuso do estado, faixa de chuva e de relevo')
ok(v[2]['lugar'] == {'h': 3, 't': [10, 14, 20], 'chuva': 2} and 'lugar' not in v[3] and 'lugar' not in v[4], 'lugar: trilha não usa o relevo da cidade; cidade fora da base ou do Brasil fica sem')
b = json.loads(G.BASE.read_text(encoding='utf-8'))['m']; m = json.loads((G.ROOT / 'data/municipios.json').read_text(encoding='utf-8'))['m']
ok(all(c[0] in b[u] and [len(x) for x in b[u][c[0]][:4]] == [12] * 4 for u in m for c in m[u]), 'lugar: todos os municípios têm os 12 meses')

print(f'RESUMO: {n} verificações aprovadas')
