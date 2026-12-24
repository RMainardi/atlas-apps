#!/usr/bin/env python3
"""Clima típico do mês e relevo da cidade de cada prova, junto do calendário (data/corridas.json).

Não usa internet: lê data/lugar_base.json, que já tem todos os municípios do Brasil. É chamado pela coleta semanal
(coletar.py) e pela previsão do tempo (tempo.py).

Cada prova no Brasil recebe  lugar = {"h": 3, "t": [21, 26, 30], "chuva": 2, "relevo": 1}
- h: hora local da primeira temperatura; as outras são 6 e 12 horas depois (médias de 1990 a 2019 no mês da prova)
- chuva: 0 pouca, 1 alguma, 2 bastante. Só a faixa: em milímetros, a fonte erra para menos no litoral do Nordeste
- relevo do centro da cidade: 0 plano, 1 com subidas leves, 2 com morros. Prova em trilha fica sem

Uso: python tools/corridas/lugar.py   (só atualiza o campo no calendário atual)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT, BASE = ROOT / 'data/corridas.json', ROOT / 'data/lugar_base.json'
FUSO = {'AC': 5, 'AM': 4, 'MT': 4, 'MS': 4, 'RO': 4, 'RR': 4}  # horas atrás do horário UTC; nos outros estados, 3


def faixa(v, a, b):
    return 0 if v < a else 1 if v < b else 2


def lugares(corridas, base=None):
    """Põe ou troca o campo "lugar" em cada prova; cidade que não está na base fica sem."""
    m = (base or json.loads(BASE.read_text(encoding='utf-8')))['m']
    n = 0
    for r in corridas:
        r.pop('lugar', None)
        c = m.get(r.get('uf'), {}).get(r.get('cidade')) if r.get('pais') == 'BR' else None
        if not c:
            continue
        i = int(r['data'][5:7]) - 1
        r['lugar'] = {'h': 6 - FUSO.get(r['uf'], 3), 't': [c[k][i] for k in range(3)], 'chuva': faixa(c[3][i], 50, 130)}
        if c[4] is not None and 'trilha' not in (r.get('tags') or []):
            r['lugar']['relevo'] = faixa(c[4], 1.5, 4)
        n += 1
    return n


if __name__ == '__main__':
    d = json.loads(OUT.read_text(encoding='utf-8'))
    print(f"{lugares(d['corridas'])} provas com clima e relevo da cidade")
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
