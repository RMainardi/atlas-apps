#!/usr/bin/env python3
"""Aprova uma prova enviada pelo Saúde.ia (“Divulgar uma prova”) e a inclui em data/corridas_enviadas.json.

Uso:  python3 tools/corridas/aprovar.py "ATLAS-PROVA:..."     (cole o código que chegou por e-mail)
      python3 tools/corridas/aprovar.py --ver "ATLAS-PROVA:..."  (só mostra, sem gravar)
Antes de aprovar, confira no site/rede do organizador se a prova existe. O contato enviado não é gravado.
"""
import base64, datetime as dt, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coletar as C

CAMPOS = {'nome', 'data', 'fim', 'hora', 'pais', 'uf', 'cidade', 'local', 'dist', 'site', 'inscricao', 'preco', 'medalha', 'desc'}


def ler(codigo):
    m = re.search(r'ATLAS-PROVA:([A-Za-z0-9_-]+)', codigo)
    if not m:
        raise SystemExit('Código não encontrado: ele começa com ATLAS-PROVA:')
    b = m.group(1) + '=' * (-len(m.group(1)) % 4)
    d = json.loads(base64.urlsafe_b64decode(b).decode('utf-8'))
    if d.get('v') != 1 or not isinstance(d.get('p'), dict):
        raise SystemExit('Código de versão desconhecida.')
    r = {k: v for k, v in d['p'].items() if k in CAMPOS}
    r['pais'] = r.get('pais') or 'BR'
    dt.date.fromisoformat(r['data'])
    if r['pais'] == 'BR':
        assert r.get('uf') in C.UFS, 'UF inválida'
        assert C.coords(r['uf'], r.get('cidade', '')), 'município não encontrado na lista do IBGE'
    for k in ('site',):
        if r.get(k) and not str(r[k]).startswith(('https://', 'http://')):
            r.pop(k)
    if r.get('inscricao', {}).get('url') and not str(r['inscricao']['url']).startswith(('https://', 'http://')):
        r['inscricao'].pop('url')
    C.validar(dict(r, id='x'))
    return r


def main():
    args = [a for a in sys.argv[1:] if a != '--ver']
    if not args:
        raise SystemExit(__doc__)
    r = ler(' '.join(args))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if '--ver' in sys.argv:
        return
    data = json.loads(C.ENVIADAS.read_text(encoding='utf-8'))
    if any(C.norm(x['nome']) == C.norm(r['nome']) and x['data'] == r['data'] for x in data['corridas']):
        raise SystemExit('Essa prova já foi aprovada.')
    r['aprovado'] = dt.date.today().isoformat()
    data['corridas'].append(r)
    C.ENVIADAS.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('Aprovada. Ela entra no calendário na próxima coleta (ou rode o workflow à mão).')


if __name__ == '__main__':
    main()
