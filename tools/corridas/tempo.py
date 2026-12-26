#!/usr/bin/env python3
"""Previsão do tempo no dia de cada prova, junto do calendário (data/corridas.json).

O corredor não envia nada: a MR consulta a previsão da cidade da prova e entrega pronta no mesmo arquivo público.
Fonte: MET Norway (CC BY 4.0), https://api.met.no. Vale para provas de hoje até 9 dias à frente.

Cada prova recebe  tempo = {"em": "2026-12-23T04:15Z", "h": [[hora, °C, sensação °C, vento km/h, chuva mm, horas de chuva, símbolo, UV], ...]}
- hora: hora local da prova (0 a 23); perto do dia a previsão é de hora em hora, longe dele é de 6 em 6 horas
- chuva mm: total previsto para as "horas de chuva" seguintes; UV: índice com céu limpo, ou null quando ainda não há

Uso: python tools/corridas/tempo.py [--hoje AAAA-MM-DD] [--arquivo CAMINHO]
"""
import argparse
import datetime as dt
import json
import os
import re
import time
import urllib.request
from pathlib import Path

from coletar import situacao
from lugar import lugares

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/corridas.json'
# a MET Norway pede que o programa se identifique; é o mesmo endereço público do app
UA = os.environ.get('MR_UA') or 'MR-calendario-corridas/1.0 (+https://www.instagram.com/mrgroup.ia; mrgroup.hub@gmail.com)'
URL = 'https://api.met.no/weatherapi/locationforecast/2.0/complete?lat={:.2f}&lon={:.2f}'
DIAS, MAX = 9, 40  # alcance da previsão e máximo de cidades por vez
BR = {'AC': -5, 'AM': -4, 'MT': -4, 'MS': -4, 'RO': -4, 'RR': -4}  # o Brasil não tem horário de verão
MUNDO = {'JP': 'Asia/Tokyo', 'GB': 'Europe/London', 'DE': 'Europe/Berlin', 'AU': 'Australia/Sydney', 'ZA': 'Africa/Johannesburg', 'CL': 'America/Santiago',
         'AR': 'America/Argentina/Buenos_Aires', 'UY': 'America/Montevideo', 'PT': 'Europe/Lisbon', 'ES': 'Europe/Madrid', 'FR': 'Europe/Paris', 'IT': 'Europe/Rome'}
EUA = {'Chicago': 'America/Chicago', 'Boston': 'America/New_York', 'Nova York': 'America/New_York'}


def fuso(r):
    """Fuso da cidade da prova; sem certeza, devolve None e a prova fica sem previsão."""
    if r.get('pais') == 'BR':
        return dt.timezone(dt.timedelta(hours=BR.get(r.get('uf'), -3)))
    nome = EUA.get(r.get('cidade')) if r.get('pais') == 'US' else MUNDO.get(r.get('pais'))
    if not nome:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(nome)
    except Exception:  # computador sem a tabela de fusos
        return None


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def resumo(d, dia, tz):
    """Só as horas do dia da prova, em horário local."""
    out = []
    for x in d['properties']['timeseries']:
        t = dt.datetime.fromisoformat(x['time'].replace('Z', '+00:00')).astimezone(tz)
        if t.date().isoformat() != dia:
            continue
        a = x['data'].get('instant', {}).get('details', {})
        if not num(a.get('air_temperature')):
            continue
        n, prox = (1, x['data'].get('next_1_hours')) if x['data'].get('next_1_hours') else (6, x['data'].get('next_6_hours'))
        prox = prox or {}
        mm = prox.get('details', {}).get('precipitation_amount')
        sim = str(prox.get('summary', {}).get('symbol_code', ''))
        uv = a.get('ultraviolet_index_clear_sky')
        sens = a.get('apparent_air_temperature')
        out.append([t.hour, round(a['air_temperature'], 1), round(sens if num(sens) else a['air_temperature'], 1), round((a.get('wind_speed') or 0) * 3.6),
                    round(mm, 1) if num(mm) else None, n if num(mm) else 0, sim if re.fullmatch(r'[a-z_]{3,40}', sim) else '', round(uv, 1) if num(uv) else None])
    out.sort(key=lambda v: v[0])
    return out


def pega(la, lo):
    with urllib.request.urlopen(urllib.request.Request(URL.format(la, lo), headers={'User-Agent': UA}), timeout=25) as r:
        return json.loads(r.read().decode('utf-8'))


def juntar(corridas, hoje, agora, buscar=pega, espera=1):
    """Atualiza a previsão das provas próximas e apaga a das que saíram do prazo. Sem resposta, fica a anterior."""
    fim, visto, n, erros = (hoje + dt.timedelta(days=DIAS)).isoformat(), {}, 0, []
    for r in corridas:
        if not hoje.isoformat() <= r['data'] <= fim:
            r.pop('tempo', None)
            continue
        tz = fuso(r)
        if not tz or not num(r.get('lat')) or not num(r.get('lon')):
            continue
        k = (round(r['lat'], 2), round(r['lon'], 2))
        if k not in visto:
            if len(visto) >= MAX:
                continue
            if visto:
                time.sleep(espera)
            try:
                visto[k] = buscar(*k)
            except Exception as e:
                visto[k] = None
                erros.append(f"{r['cidade']}: {type(e).__name__}")
        if not visto[k]:
            continue
        h = resumo(visto[k], r['data'], tz)
        if h and r['data'] == agora.astimezone(tz).date().isoformat():  # no dia, as horas que já passaram ficam da previsão anterior
            h = [v for v in r.get('tempo', {}).get('h', []) if v[0] < h[0][0]] + h
        if h:
            r['tempo'] = {'em': agora.strftime('%Y-%m-%dT%H:%MZ'), 'h': h}
            n += 1
    return n, erros


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--hoje')
    a.add_argument('--arquivo', default=str(OUT))
    a = a.parse_args()
    f, agora = Path(a.arquivo), dt.datetime.now(dt.timezone.utc)
    hoje = dt.date.fromisoformat(a.hoje) if a.hoje else (agora - dt.timedelta(hours=3)).date()
    d = json.loads(f.read_text(encoding='utf-8'))
    n, erros = juntar(d['corridas'], hoje, agora)
    lugares(d['corridas'])
    for r in d['corridas']:
        situacao(r, hoje)
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
    print(f'{n} provas com previsão do tempo')
    for e in erros:
        print('aviso: sem previsão para', e)


if __name__ == '__main__':
    main()
