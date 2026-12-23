#!/usr/bin/env python3
"""Gera data/academias/: academias (ambiente fechado) do Brasil, em quadrados de 2 graus, para a tela Onde treinar.
Fonte: Overture Maps Foundation, tema Places. Só entram registros com licença CDLA Permissive 2.0 ou CC0 (Meta, Microsoft, AllThePlaces…).
Uso: python3 tools/locais/academias.py [--versao 2026-12-16.0]   (precisa de: pip install pyarrow)
Os arquivos vão dentro do app, que lê só os quadrados em volta do ponto escolhido. Detalhes em docs/LOCAIS_DE_TREINO.md."""
import argparse, json, math, re, sys, unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locais as L

DEST = L.ROOT / 'data/academias'
GRAU = 2
CONFIANCA = .75  # nota da Overture para a chance de o lugar existir
LICENCAS = {'CDLA-Permissive-2.0', 'CC0-1.0'}
# fora: outra atividade, quadra, loja e profissional que atende por conta própria (pessoa, não lugar)
FORA = re.compile(r'personal|consultoria|pilates|yoga|ioga|quiro|fisio|est[ée]tica|dan[çc]a|ballet|bal[ée]\b|jiu|judo|jud[ôo]|karat|muay|boxe|taekwon|capoeira|luta|artes marciais|nata[çc]|swim|hidro|futebol|society|beach|gin[áa]sio|quadra|est[áa]dio|loja|store|suplement|equipamento|online|condom[íi]nio|ao ar livre|terceira idade|melhor idade|academia da sa[úu]de|pra[çc]a|academia (brasileira|de letras|de pol[íi]cia|militar)|igreja|escola|\bprof\b|professor', re.I)
# só nomes de academia: um nome de pessoa pode ser alguém que atende em casa
DENTRO = re.compile(r'acad|fit|gym|gim|gin[áa]s|cross|trein|train|sport|esport|muscul|malha|body|corpo|physi|f[íi]sic|for[çc]a|forma|center|centro|studio|est[úu]dio|espa[çc]o|\bct\b|\bc\.t|box|life|vida|power|strong|iron|sa[úu]de|health|wellness|performance|moviment|energ|clube?\b|bio ?ritmo|bodytech|well', re.I)
RUA = re.compile(r'^((?:R|Rua|Av|Avenida|Al|Alameda|Tv|Travessa|Rod|Rodovia|Estr|Estrada|P[çc]a?|Pra[çc]a|Largo|Quadra|Q)\b\.?\s[^,;|]{2,45}),?\s*(?:n[ºo°.]*\s*)?(\d{1,5})\b', re.I)


def chave(n):
    n = unicodedata.normalize('NFD', n.casefold())
    n = re.sub(r'academia|studio|est[uú]dio|fitness|gym|unidade|[^a-z0-9 ]', '', ''.join(c for c in n if not unicodedata.combining(c)))
    return n.replace(' ', '')


def item(x):
    """Uma academia; None se não serve para sugerir."""
    n, s = L.nome((x['names'] or {}).get('primary')), (x['sources'] or [{}])[0]
    e = (x['addresses'] or [{}])[0] or {}
    if (x['taxonomy'] or {}).get('primary') != 'gym' or not n or len(n) > 60 or FORA.search(n) or not DENTRO.search(n):
        return None
    if (x['confidence'] or 0) < CONFIANCA or x['operating_status'] not in (None, 'open') or s.get('license') not in LICENCAS or e.get('country') not in (None, 'BR'):
        return None
    b = x['bbox']
    it = {'n': n, 'p': [round((b['ymin'] + b['ymax']) / 2, 5), round((b['xmin'] + b['xmax']) / 2, 5)]}
    m = RUA.match(' '.join((e.get('freeform') or '').split()))
    if m:
        it['e'] = f'{m[1].strip()}, {m[2]}'
        c = ' '.join((e.get('locality') or '').split())
        if 2 < len(c) <= 40:
            it['c'] = c
    return it


def limpar(rows, sedes):
    """Tira repetições (mesmo nome a menos de 300 m, ou mesmo endereço) e o que está longe de qualquer município do Brasil."""
    grade, visto, ends, out = defaultdict(list), defaultdict(list), set(), []
    for la, lo in sedes:
        grade[math.floor(la), math.floor(lo)].append((la, lo))
    for x in sorted(rows, key=lambda x: (-(x['confidence'] or 0), x['id'])):
        it = item(x)
        if not it:
            continue
        la, lo = it['p']
        if not any(L.km(la, lo, *s) <= L.PERTO_DE_CIDADE for i in (-1, 0, 1) for j in (-1, 0, 1) for s in grade[math.floor(la) + i, math.floor(lo) + j]):
            continue
        k, e = chave(it['n']) or it['n'].casefold(), (it['e'].casefold(), round(la, 1), round(lo, 1)) if 'e' in it else None
        if e in ends or any(L.km(la, lo, *v) < .3 for v in visto[k]):
            continue
        visto[k].append((la, lo))
        if e:
            ends.add(e)
        out.append(it)
    return out


def quadro(la, lo):
    return f'{math.floor(la / GRAU)}_{math.floor(lo / GRAU)}'


def gravar(itens, versao, dest=DEST):
    q = defaultdict(list)
    for it in sorted(itens, key=lambda i: (i['p'], i['n'])):
        q[quadro(*it['p'])].append(it)
    dest.mkdir(parents=True, exist_ok=True)
    for f in dest.glob('*.json'):
        f.unlink()
    for k, l in q.items():
        (dest / f'q{k}.json').write_text('[\n' + ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in l) + '\n]\n', encoding='utf-8')
    ind = {'fonte': 'Overture Maps Foundation, tema Places (overturemaps.org): Meta, Microsoft e outros. Licenças CDLA Permissive 2.0 (https://cdla.dev/permissive-2-0/) e CC0 1.0. Dados filtrados e resumidos pela MR.',
           'versao': versao, 'gerado': date.today().isoformat(), 'total': len(itens), 'grau': GRAU, 'q': sorted(q)}
    (dest / 'indice.json').write_text(json.dumps(ind, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--versao', default='')
    v = ap.parse_args().versao or L.ultima()
    import pyarrow.compute as pc
    rows = L.tabela(v, 'places', 'place', ['id', 'names', 'taxonomy', 'confidence', 'operating_status', 'sources', 'addresses', 'bbox'], pc.field('basic_category') == 'gym')
    m = json.loads((L.ROOT / 'data/municipios.json').read_text(encoding='utf-8'))['m']
    itens = limpar(rows, [(x[1], x[2]) for l in m.values() for x in l])
    ind = DEST / 'indice.json'
    antes = json.loads(ind.read_text(encoding='utf-8'))['total'] if ind.exists() else 0
    if len(itens) < max(5000, antes * .7):
        sys.exit(f'Só {len(itens)} academias (antes: {antes}). Nada foi trocado: confira a fonte.')
    q = gravar(itens, v)
    print(f'{len(itens)} academias em {len(q)} arquivos, versão {v}')


if __name__ == '__main__':
    main()
