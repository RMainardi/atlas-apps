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
ok(data['aviso'] and data['fontes'][0]['ok'], 'aviso e fontes no arquivo')
old = C.OUT.read_text(encoding='utf-8') if C.OUT.exists() else None
try:
    C.OUT.write_text(json.dumps({'corridas': [dict(mv, id='x', paisNome='Brasil', fonte=F['nome'])]}), encoding='utf-8')
    d2, _ = C.coletar(offline=True, hoje=dt.date(2026, 12, 21))
    ok(any(c['nome'] == 'Milhas da Virada' for c in d2['corridas']) and d2['fontes'][1]['ok'] is False, 'fonte fora do ar: mantém as provas da coleta anterior')
finally:
    if old is None: C.OUT.unlink()
    else: C.OUT.write_text(old, encoding='utf-8')
base = json.loads(C.BASE.read_text(encoding='utf-8'))
for x in base['corridas']:
    C.validar(dict(x, id='t'))
ok(all(x.get('ref') for x in base['corridas']), 'base curada: toda prova tem a referência de onde veio a informação')
print(f'RESUMO: {n} verificações aprovadas')
