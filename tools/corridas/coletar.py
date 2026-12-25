#!/usr/bin/env python3
"""Coletor semanal do calendário de corridas do Saúde.ia.

Junta três coisas e grava data/corridas.json (lido pelo app, online e offline):
  1. data/corridas_base.json — base curada (Brasil + grandes provas do mundo), revisada à mão;
  2. fontes públicas automáticas — calendários oficiais publicados por órgãos públicos (hoje: Prefeitura de Porto Alegre);
  3. conferência dos sites oficiais — quando a página da prova publica dados estruturados (schema.org/Event em JSON-LD),
     usa preço e situação da inscrição de lá.

Regras de boa conduta: respeita robots.txt de cada site, identifica-se no User-Agent, espera entre pedidos ao mesmo site,
limita o número de pedidos por execução e nunca usa plataformas de inscrição ou agregadores que proíbem coleta.
Se uma fonte falhar, mantém as corridas que ela trouxe na execução anterior (o calendário não “some” por um erro).

Uso: python3 tools/corridas/coletar.py [--offline] [--hoje AAAA-MM-DD]
  --offline  não acessa a internet (só base curada + dados anteriores); usado nos testes.
"""
import argparse, datetime as dt, html, json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

from lugar import lugares

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'data' / 'corridas_base.json'
OUT = ROOT / 'data' / 'corridas.json'
TEMAS = ROOT / 'data' / 'temas.json'
UA = 'ATLAS-calendario-corridas/1.0 (+https://rmainardi.github.io/atlas-apps/; atlas.ecossistema@gmail.com)'
MAX_REQ = 80          # pedidos por execução, somando todos os sites
DELAY = 2.0           # segundos entre pedidos ao mesmo site
TIMEOUT = 25
JANELA = (-1, 400)    # dias antes/depois de hoje que entram no arquivo

PAISES = {'BR': 'Brasil', 'US': 'Estados Unidos', 'JP': 'Japão', 'GB': 'Reino Unido', 'DE': 'Alemanha', 'CL': 'Chile', 'AR': 'Argentina',
          'ZA': 'África do Sul', 'AU': 'Austrália', 'FR': 'França', 'ES': 'Espanha', 'PT': 'Portugal', 'IT': 'Itália', 'UY': 'Uruguai',
          'PY': 'Paraguai', 'PE': 'Peru', 'CO': 'Colômbia', 'MX': 'México', 'CA': 'Canadá', 'NL': 'Países Baixos'}
UFS = {'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO'}

# Calendários oficiais (órgãos públicos) que publicam tabelas abertas. Cada página traz cidade e estado fixos.
FONTES_TABELA = [
    {'nome': 'Prefeitura de Porto Alegre — calendário de corridas de rua', 'pais': 'BR', 'uf': 'RS', 'cidade': 'Porto Alegre',
     'urls': ['https://prefeitura.poa.br/smel/calendario-de-corridas-de-rua-2027', 'https://prefeitura.poa.br/smel/calendario-de-corridas-de-rua']},
]


# Listas oficiais em texto ("data | prova | local | organizador") e PDFs oficiais. O ano vem da própria data ou da fonte.
FONTES_TEXTO = [
    {'nome': 'Prefeitura de São Paulo (SEME) — corridas de rua apoiadas', 'pais': 'BR', 'uf': 'SP', 'cidade': 'São Paulo', 'tipo': 'html',
     'urls': ['https://prefeitura.sp.gov.br/web/esportes/w/corridas_de_rua/8722'],
     're': r'(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<y>\d{4})\s*\|\s*(?P<nome>[^|\n]{3,120}?)\s*\|\s*(?P<local>[^|\n]{2,120}?)\s*\|\s*(?P<org>[^|\n]{2,80})'},
    {'nome': 'Fundação de Esportes de Londrina — calendário oficial de provas pedestres', 'pais': 'BR', 'uf': 'PR', 'cidade': 'Londrina', 'tipo': 'pdf',
     'urls': ['https://fel.londrina.pr.gov.br/images/Calendario_Oficial_Provas_2027_FEL_CMTU.pdf', 'https://fel.londrina.pr.gov.br/images/Calendario_Oficial_Provas_2026_FEL_CMTU.pdf'],
     're': r'(?P<d>\d{1,2})/(?P<m>\d{1,2})\s*[–-]\s*(?P<nome>[^|\n]{3,120}?)\s*\|\s*(?P<local>[^|\n]{2,120}?)\s*\|\s*(?P<dist>[^|\n]{1,80}?)\s*\|\s*(?P<org>[^|\n]{2,80})'},
    {'nome': 'Sesc/RS — corridas pelo Rio Grande do Sul', 'pais': 'BR', 'uf': 'RS', 'cidade': None, 'cidade_no_nome': True, 'tipo': 'html',
     'site': 'https://www.sesc-rs.com.br/esporte/corridas/', 'urls': ['https://www.sesc-rs.com.br/esporte/corridas/'],
     're': r'(?P<nome>[^\n]{4,160}?)\s*Data:\s*(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<y>20\d\d)'},
]
ENVIADAS = ROOT / 'data' / 'corridas_enviadas.json'
MUN = ROOT / 'data' / 'municipios.json'


def norm(t):
    t = unicodedata.normalize('NFD', str(t or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def titulo(t):
    """Converte NOMES EM CAIXA ALTA para um formato legível, mantendo siglas curtas."""
    t = re.sub(r'\s+', ' ', html.unescape(str(t or ''))).strip()
    if t and t.upper() == t:
        mini = {'de', 'da', 'do', 'das', 'dos', 'e', 'a', 'o', 'em', 'na', 'no', 'ao', 'aos', 'à', 'às', 'com', 'para', 'pela', 'pelo', 'por', 'sem', 'um', 'uma'}
        out = []
        for i, w in enumerate(t.lower().split(' ')):
            if re.search(r'\d', w) and re.search(r'[a-z]', w) and not re.fullmatch(r'\d+[ºªa°]', w):
                out.append(w.upper())
            elif re.fullmatch(r'[0-9ºª°]+[ºª°]?', w) or re.fullmatch(r'\d+[ºªa°]', w):
                out.append(w)
            elif w in mini and i:
                out.append(w)
            elif len(w) <= 3 and w.isalpha() and w not in mini and w not in {'rua', 'run', 'paz', 'sol', 'mar', 'dia', 'fun', 'pet', 'day', 'kid', 'big', 'new', 'top', 'boa', 'bom', 'fé', 'luz', 'vem', 'vai', 'eu', 'nós', 'ele', 'ela', 'mãe', 'pai', 'avó', 'são', 'rio', 'sul', 'céu', 'ano', 'mês', 'lua', 'rei', 'gol', 'ser', 'mel'}:
                out.append(w.upper())
            else:
                out.append(w[:1].upper() + w[1:])
        t = ' '.join(out)
    return t


def ident(r):
    return norm(f"{r['data'][:7]} {r['nome']} {r.get('cidade', '')}").replace(' ', '-')[:90]


class Rede:
    """Acesso educado à internet: robots.txt, User-Agent, intervalo por site e limite de pedidos."""

    def __init__(self, offline=False):
        self.offline, self.n, self.last, self.robots = offline, 0, {}, {}

    def permitido(self, url):
        host = urllib.parse.urlsplit(url)
        base = f'{host.scheme}://{host.netloc}'
        if base not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                body = self._get(base + '/robots.txt', robots=True)
                rp.parse(body.splitlines() if body is not None else [])
                self.robots[base] = rp
            except urllib.error.HTTPError as e:
                # 404 = sem regras (permitido); 401/403/5xx = tratamos como não permitido.
                self.robots[base] = 'livre' if e.code == 404 else None
            except Exception:
                self.robots[base] = None
        rp = self.robots[base]
        if rp is None:
            return False
        return True if rp == 'livre' else rp.can_fetch(UA, url)

    def _get(self, url, robots=False):
        if self.offline:
            raise RuntimeError('modo offline')
        if self.n >= MAX_REQ:
            raise RuntimeError('limite de pedidos desta execução atingido')
        host = urllib.parse.urlsplit(url).netloc
        wait = DELAY - (time.time() - self.last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        self.n += 1
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.5', 'Accept-Language': 'pt-BR,pt;q=0.9'})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                raw = r.read(3_000_000)
                cs = r.headers.get_content_charset() or 'utf-8'
        finally:
            self.last[host] = time.time()
        try:
            return raw.decode(cs, 'replace')
        except LookupError:
            return raw.decode('utf-8', 'replace')

    def _get_bytes(self, url):
        if self.offline:
            raise RuntimeError('modo offline')
        if self.n >= MAX_REQ:
            raise RuntimeError('limite de pedidos desta execução atingido')
        host = urllib.parse.urlsplit(url).netloc
        wait = DELAY - (time.time() - self.last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        self.n += 1
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.read(15_000_000)
        finally:
            self.last[host] = time.time()

    def get(self, url):
        if not self.permitido(url):
            raise PermissionError(f'robots.txt não permite (ou não respondeu): {url}')
        return self._get(url)


class Tabelas(HTMLParser):
    """Extrai tabelas HTML como listas de linhas; cada célula vira {'t': texto, 'a': [links]}."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tabs, self.tab, self.row, self.cell, self.depth = [], None, None, None, 0

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.depth += 1
            if self.depth == 1:
                self.tab = []
        elif self.tab is not None and self.depth == 1:
            if tag == 'tr':
                self.row = []
            elif tag in ('td', 'th') and self.row is not None:
                self.cell = {'t': '', 'a': []}
            elif tag == 'a' and self.cell is not None:
                href = dict(attrs).get('href') or ''
                if href.startswith(('http://', 'https://')):
                    self.cell['a'].append(href)
            elif tag == 'br' and self.cell is not None:
                self.cell['t'] += ' '

    def handle_endtag(self, tag):
        if tag == 'table':
            if self.depth == 1 and self.tab is not None:
                self.tabs.append(self.tab)
                self.tab = None
            self.depth = max(0, self.depth - 1)
        elif self.tab is not None and self.depth == 1:
            if tag in ('td', 'th') and self.cell is not None and self.row is not None:
                self.cell['t'] = re.sub(r'\s+', ' ', self.cell['t']).strip()
                self.row.append(self.cell)
                self.cell = None
            elif tag == 'tr' and self.row is not None:
                if self.row:
                    self.tab.append(self.row)
                self.row = None

    def handle_data(self, d):
        if self.cell is not None:
            self.cell['t'] += d


def distancias(txt):
    out = []
    for m in re.finditer(r'(\d+(?:[.,]\d+)?)\s*(km|k\b|m\b)', txt.lower()):
        v = float(m.group(1).replace(',', '.'))
        if m.group(2) == 'm' and v >= 100:
            v = v / 1000
        if 0.1 <= v <= 400:
            out.append(round(v, 2))
    return sorted(set(out), reverse=True)


def hora(txt):
    m = re.search(r'(\d{1,2})(?:[:h](\d{2}))?\s*h?', txt or '')
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    return f'{h:02d}:{mi:02d}' if 0 <= h < 24 and 0 <= mi < 60 else None


def parse_tabela(html_txt, fonte, url):
    """Lê tabelas com cabeçalho DATA / NOME DO EVENTO (formato dos calendários de prefeituras)."""
    p = Tabelas()
    p.feed(html_txt)
    achadas = []
    for tab in p.tabs:
        if not tab:
            continue
        head = [norm(c['t']) for c in tab[0]]
        col = {}
        for i, h in enumerate(head):
            if h.startswith('data'):
                col.setdefault('data', i)
            elif h.startswith('hora') or h.startswith('horario'):
                col.setdefault('hora', i)
            elif 'nome' in h or 'evento' in h or 'prova' in h:
                col.setdefault('nome', i)
            elif h.startswith('dist') or 'percurso' in h:
                col.setdefault('dist', i)
            elif h.startswith('local'):
                col.setdefault('local', i)
            elif h.startswith('site') or 'inscri' in h or 'link' in h:
                col.setdefault('site', i)
        if 'data' not in col or 'nome' not in col:
            continue
        for row in tab[1:]:
            cel = lambda k: row[col[k]] if k in col and col[k] < len(row) else {'t': '', 'a': []}
            m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', cel('data')['t'])
            nome = cel('nome')['t']
            if not m or not nome:
                continue
            try:
                d = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
            except ValueError:
                continue
            links = cel('site')['a'] + cel('nome')['a']
            achadas.append({'nome': titulo(nome), 'data': d, 'hora': hora(cel('hora')['t']), 'pais': fonte['pais'], 'uf': fonte.get('uf'),
                            'cidade': fonte.get('cidade'), 'dist': distancias(cel('dist')['t']), 'local': titulo(cel('local')['t']) or None,
                            'site': links[0] if links else None, 'fonte': fonte['nome'], 'ref': url})
    return juntar_dias(achadas)


def juntar_dias(lista):
    """Junta linhas da mesma prova em dias seguidos (ex.: 21 km no sábado e 42 km no domingo)."""
    out = []
    for r in sorted(lista, key=lambda x: (norm(x['nome']), x['data'])):
        prev = out[-1] if out else None
        if prev and norm(prev['nome']) == norm(r['nome']) and (dt.date.fromisoformat(r['data']) - dt.date.fromisoformat(prev.get('fim') or prev['data'])).days <= 2:
            prev['fim'] = r['data']
            prev['dist'] = sorted(set((prev.get('dist') or []) + (r.get('dist') or [])), reverse=True)
            prev['site'] = prev.get('site') or r.get('site')
            continue
        out.append(dict(r))
    return out


def texto_de(raw, tipo):
    """Texto corrido de uma página HTML ou de um PDF (pdftotext, do pacote poppler-utils)."""
    if tipo == 'pdf':
        import subprocess, tempfile
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            f.write(raw if isinstance(raw, bytes) else raw.encode('latin-1', 'ignore'))
            f.flush()
            return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, timeout=60).stdout
    t = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', raw)
    t = re.sub(r'(?i)<br\s*/?>|</(p|li|div|tr|h\d)>', '\n', t)
    return html.unescape(re.sub(r'<[^>]+>', ' ', t))


def parse_texto(txt, fonte, url, ano=None):
    out = []
    if not ano:
        m0 = re.search(r'(20\d\d)', url)
        ano = int(m0.group(1)) if m0 else dt.date.today().year
    for m in re.finditer(fonte['re'], txt):
        g = m.groupdict()
        try:
            d = dt.date(int(g.get('y') or ano), int(g['m']), int(g['d'])).isoformat()
        except ValueError:
            continue
        nome = re.sub(r'\s+', ' ', g['nome']).strip(' -–')
        nome = re.sub(r'(?i)^.*acesse aqui', '', nome).strip(' -–:')
        if len(nome) < 3:
            continue
        cidade = municipio_no_nome(fonte['uf'], nome) if fonte.get('cidade_no_nome') else fonte.get('cidade')
        if not cidade:
            continue  # sem município não dá para filtrar por região: fica para a base curada
        out.append({**({'site': fonte['site']} if fonte.get('site') else {}), 'nome': titulo(nome), 'data': d, 'pais': fonte['pais'], 'uf': fonte.get('uf'), 'cidade': cidade,
                    'dist': distancias(g.get('dist') or nome), 'local': titulo(re.sub(r'\s+', ' ', g.get('local') or '').strip()) or None,
                    'org': re.sub(r'\s+', ' ', g.get('org') or '').strip() or None, 'fonte': fonte['nome'], 'ref': url})
    return juntar_dias(out)


_MUN = None
def coords(uf, cidade):
    global _MUN
    if _MUN is None:
        _MUN = {}
        try:
            for u, lst in json.loads(MUN.read_text(encoding='utf-8'))['m'].items():
                for nome, la, lo in lst:
                    _MUN[(u, norm(nome))] = (la, lo)
        except Exception:
            pass
    return _MUN.get((uf, norm(cidade)))


def municipio_no_nome(uf, nome):
    """Município citado no nome da prova (o mais longo, para “São José do Norte” ganhar de “São José”)."""
    coords(uf, '')
    n = f' {norm(nome)} '
    achados = [c for (u, c) in _MUN if u == uf and len(c) >= 5 and f' {c} ' in n]
    if not achados:
        return None
    alvo = max(achados, key=len)
    return next(x[0] for x in json.loads(MUN.read_text(encoding='utf-8'))['m'][uf] if norm(x[0]) == alvo)


def marcadores(r):
    """Etiquetas para filtrar: medalha (quando a fonte informa), noturna, trilha, kids e caminhada."""
    txt = norm(' '.join(str(x) for x in [r.get('nome'), r.get('local'), (r.get('inscricao') or {}).get('obs'), (r.get('preco') or {}).get('obs'), r.get('desc')] if x))
    tags = set(r.get('tags') or [])
    if re.search(r'\bmedalh', txt) or r.get('medalha'):
        tags.add('medalha')
    h = r.get('hora') or ''
    if re.search(r'\b(night|noturn|sunset|lua)\b', txt) or (h and h >= '17:00'):
        tags.add('noturna')
    if re.search(r'\b(trail|trilha|montanha|cross|off road)\b', txt):
        tags.add('trilha')
    if re.search(r'\b(kids|infantil|maratoninha)\b', txt):
        tags.add('kids')
    if re.search(r'\bcaminhad', txt):
        tags.add('caminhada')
    return sorted(tags)


def jsonld_eventos(html_txt):
    """Eventos schema.org (Event / SportsEvent) publicados pela própria página da prova."""
    evs = []
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_txt, re.S | re.I):
        try:
            data = json.loads(html.unescape(m.group(1).strip()))
        except Exception:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                if '@graph' in x:
                    stack.extend(x['@graph'] if isinstance(x['@graph'], list) else [x['@graph']])
                t = x.get('@type')
                tipos = t if isinstance(t, list) else [t]
                if any(str(k).endswith('Event') for k in tipos):
                    evs.append(x)
            elif isinstance(x, list):
                stack.extend(x)
    return evs


def preco_de(ev):
    offers = ev.get('offers')
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    vals, moeda, status = [], None, None
    for o in offers:
        if not isinstance(o, dict):
            continue
        for k in ('lowPrice', 'price', 'highPrice'):
            try:
                v = float(str(o.get(k)).replace(',', '.'))
                if 0 < v < 100000:
                    vals.append(v)
            except (TypeError, ValueError):
                pass
        moeda = moeda or o.get('priceCurrency')
        av = str(o.get('availability') or '')
        if 'SoldOut' in av:
            status = 'esgotadas'
        elif 'InStock' in av or 'LimitedAvailability' in av:
            status = status or 'abertas'
        elif 'PreOrder' in av or 'PreSale' in av:
            status = status or 'em breve'
    return (min(vals) if vals else None, max(vals) if vals else None, moeda, status)


def conferir_site(rede, r, log):
    """Lê o JSON-LD da página oficial; só usa dados de um evento com a mesma data (±3 dias)."""
    try:
        page = rede.get(r['site'])
    except Exception as e:
        log.append(f"site {r['site']}: {e}")
        return
    r['verificado'] = dt.date.today().isoformat()
    for ev in jsonld_eventos(page):
        sd = str(ev.get('startDate') or '')[:10]
        try:
            if abs((dt.date.fromisoformat(sd) - dt.date.fromisoformat(r['data'])).days) > 3:
                continue
        except ValueError:
            continue
        de, ate, moeda, status = preco_de(ev)
        if de:
            pr = r.setdefault('preco', {})
            pr.update({'de': de, 'moeda': moeda or pr.get('moeda') or ('BRL' if r['pais'] == 'BR' else None)})
            if ate and ate > de:
                pr['ate'] = ate
            pr['fonte'] = 'site oficial'
        if status:
            r.setdefault('inscricao', {})['status'] = status
        break


def limpar(r, hoje):
    if r.get('pais') == 'BR' and r.get('uf') and r.get('cidade') and not r.get('lat'):
        c = coords(r['uf'], r['cidade'])
        if c:
            r['lat'], r['lon'] = c
    for k in ('site', 'ref'):  # fontes às vezes trazem espaços e tabulações no link; um link ruim não pode derrubar a prova
        if r.get(k):
            u = re.sub(r'\s+', '', html.unescape(str(r[k])))
            u = 'https://' + u[7:] if u.startswith('http://') else u
            if ok_url(u):
                r[k] = u
            else:
                r.pop(k)
    r['tags'] = marcadores(r)
    r.pop('org', None)
    r = {k: v for k, v in r.items() if v not in (None, '', [], {})}
    r['paisNome'] = PAISES.get(r['pais'], r['pais'])
    if r.get('uf') and r['pais'] == 'BR' and r['uf'] not in UFS:
        r.pop('uf')
    r['id'] = ident(r)
    return r


def validar(r):
    assert isinstance(r.get('nome'), str) and 2 <= len(r['nome']) <= 140, r
    dt.date.fromisoformat(r['data'])
    if r.get('fim'):
        assert r['fim'] >= r['data'], r
    assert re.fullmatch(r'[A-Z]{2}', r['pais']), r
    for k in ('site', 'ref'):
        if r.get(k):
            assert ok_url(r[k]), r
    assert all(isinstance(x, (int, float)) and 0 < x <= 400 for x in r.get('dist', [])), r
    if 'lat' in r:
        assert -90 <= r['lat'] <= 90 and -180 <= r['lon'] <= 180, r
    assert all(re.fullmatch(r'[a-z0-9-]{2,120}', i) and i != r.get('id') for i in r.get('antes', [])), r  # identificadores que a prova já teve
    for k in ('abre', 'prazo'):
        if (r.get('inscricao') or {}).get(k):
            assert dt.date.fromisoformat(r['inscricao'][k]).isoformat() <= (r.get('fim') or r['data']), r
    preco = r.get('preco')
    if preco is not None:  # vai para a tela do app: só números e código de moeda
        assert isinstance(preco, dict), r
        for k in ('de', 'ate'):
            v = preco.get(k)
            assert v is None or (isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 10_000_000), r
        for l in preco.get('lotes', []):
            assert set(l) <= {'fim', 'de', 'ate'} and dt.date.fromisoformat(l['fim']) and l['de'] > 0 and l.get('ate', l['de']) >= l['de'], r
        if preco.get('origem'):
            assert preco['origem'].get('nome') and ok_url(preco['origem'].get('url', '')) and dt.date.fromisoformat(preco['visto']), r
        assert preco.get('moeda') is None or re.fullmatch(r'[A-Z]{3}', str(preco['moeda'])), r
    if r.get('verificado'):
        dt.date.fromisoformat(r['verificado'])


def ok_url(u):
    p = urllib.parse.urlparse(u)
    return p.scheme == 'https' and bool(p.netloc) and len(u) <= 300 and not re.search(r'[\s"<>]', u)


RESULTADOS = ROOT / 'data/resultados.json'
PERCURSOS = ROOT / 'data/percursos.json'
VALORES = ROOT / 'data/valores.json'
INSCRICOES = ROOT / 'data/inscricoes.json'
JANELA_RES = 60   # dias em que um resultado fica em “Resultados recentes”
RE_RES = re.compile(r'<a\b[^>]*href=["\'](https://[^"\'#\s]{8,300})["\'][^>]*>(.{0,200}?)</a>', re.I | re.S)


def situacao(r, hoje):
    """Situação da inscrição no dia, pelas datas do organizador: 'abre' e 'prazo'. O app novo calcula sozinho; isto mantém certas as versões antigas, que leem só o status."""
    i = r.get('inscricao') or {}
    if i.get('status') in ('esgotadas', 'encerradas'):
        return
    if i.get('prazo') and i['prazo'] < hoje.isoformat():
        i['status'] = 'encerradas'
    elif i.get('abre'):
        i['status'] = 'em breve' if i['abre'] > hoje.isoformat() else 'abertas'


def inscricoes(corridas, hoje):
    """Junta a situação da inscrição que o organizador informou (data/inscricoes.json), com a fonte e o dia em que foi vista."""
    itens = json.loads(INSCRICOES.read_text(encoding='utf-8'))['inscricoes'] if INSCRICOES.exists() else []
    n = 0
    for v in itens:
        assert set(v['inscricao']) <= {'status', 'abre', 'prazo', 'obs'} and ok_url(v['fonte']['url']) and dt.date.fromisoformat(v['visto']), v
        for r in corridas:  # prazo é de uma edição só: vale para a mesma data, e não para outra perto dela
            if norm(v['prova']) == norm(r['nome']) and norm(v['cidade']) == norm(r.get('cidade')) and v['data'] == r['data']:
                i = {**(r.get('inscricao') or {}), **v['inscricao']}
                if (r.get('inscricao') or {}).get('status') == 'esgotadas' and v['inscricao'].get('status') != 'esgotadas':
                    i['status'] = 'esgotadas'  # o site oficial disse depois que as vagas acabaram
                r['inscricao'] = {**i, 'origem': v['fonte'], 'visto': v['visto']}
                n += 1
    for r in corridas:
        situacao(r, hoje)
        validar(r)
    return n


def link_resultado(html_txt):
    """Procura no site oficial um link de resultado/classificação (texto do link)."""
    for href, txt in RE_RES.findall(html_txt or ''):
        t = norm(re.sub(r'<[^>]+>', ' ', txt))
        if re.search(r'\b(resultado|resultados|classificacao|results)\b', t) and not re.search(r'resultado (de|da) busca', t):
            return html.unescape(href)
    return None


def validar_res(x):
    assert re.fullmatch(r'[a-z0-9-]{2,120}', x['id']) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', x['data']), x
    assert isinstance(x['nome'], str) and 3 < len(x['nome']) <= 140, x
    f = x.get('fonte') or {}
    assert f.get('url', '').startswith('https://') and f.get('nome'), 'resultado sem fonte: ' + x['id']
    for v in x.get('vencedores', []):
        assert set(v) <= {'prova', 'sexo', 'nome', 'pais', 'tempo'} and v['sexo'] in ('M', 'F') and re.fullmatch(r'\d{1,2}:\d{2}(:\d{2})?', v['tempo']), v
    if x.get('oficial'):
        assert x['oficial'].startswith('https://'), x


def resultados(rede, antes, hoje, log, offline):
    """Curados (com vencedores) + provas que acabaram de acontecer, com o link de resultado do site oficial quando existir."""
    ini = (hoje - dt.timedelta(days=JANELA_RES)).isoformat()
    cur = json.loads(RESULTADOS.read_text(encoding='utf-8')).get('resultados', []) if RESULTADOS.exists() else []
    out = {x['id']: dict(x) for x in cur if ini <= x['data'] < hoje.isoformat()}
    chave = {(norm(x['nome'])[:30], x['data']) for x in out.values()}
    velhos = {x['id']: x for x in antes.get('resultados', []) if not x.get('vencedores')}
    for r in antes.get('corridas', []):
        if not (ini <= r['data'] < hoje.isoformat()) or (norm(r['nome'])[:30], r['data']) in chave:
            continue
        x = velhos.get(r['id']) or {k: r[k] for k in ('id', 'nome', 'data', 'pais', 'uf', 'cidade') if k in r}
        if r.get('site') and 'oficial' not in x and not offline and rede.n < MAX_REQ - 2:
            try:
                u = link_resultado(rede.get(r['site']))
                if u and ok_url(u):
                    x['oficial'] = u
            except Exception as e:
                log.append(f"resultado {r['id']}: {e}")
        if x.get('oficial') or r.get('site'):
            x.setdefault('fonte', {'nome': 'Site oficial da prova', 'url': x.get('oficial') or r['site']})
            out[x['id']] = x
    for k, x in velhos.items():  # resultados das semanas anteriores continuam até sair da janela
        if k not in out and ini <= x['data'] < hoje.isoformat() and (norm(x['nome'])[:30], x['data']) not in chave:
            out[k] = x
    lst = sorted(out.values(), key=lambda x: (x['data'], x['nome']), reverse=True)
    for x in lst:
        validar_res(x)
    return lst


def coletar(offline=False, hoje=None):
    hoje = hoje or dt.date.today()
    rede, log, fontes, todas = Rede(offline), [], [], []
    antes = {}
    if OUT.exists():
        try:
            antes = json.loads(OUT.read_text(encoding='utf-8'))
        except Exception:
            antes = {}
    base = json.loads(BASE.read_text(encoding='utf-8'))
    for r in base['corridas']:
        r = dict(r, fonte='Base MR (curada)')
        todas.append(r)
    fontes.append({'nome': 'Base MR (curada, revisada em ' + base.get('revisado', '') + ')', 'qtd': len(base['corridas']), 'ok': True})
    for f in FONTES_TABELA:
        achou, erro = [], None
        for url in f['urls']:
            try:
                achou += parse_tabela(rede.get(url), f, url)
            except Exception as e:
                erro = f'{url}: {e}'
                log.append(erro)
        if not achou:  # falhou: mantém o que esta fonte trouxe da última vez
            achou = [r for r in antes.get('corridas', []) if r.get('fonte') == f['nome']]
        fontes.append({'nome': f['nome'], 'url': f['urls'][0], 'qtd': len(achou), 'ok': erro is None and bool(achou), **({'erro': erro} if erro else {})})
        todas += achou
    for f in FONTES_TEXTO:
        achou, erro = [], None
        for url in f['urls']:
            try:
                if f['tipo'] == 'pdf':
                    if not rede.permitido(url):
                        raise PermissionError('robots.txt não permite (ou não respondeu)')
                    raw = rede._get_bytes(url)
                else:
                    raw = rede.get(url)
                achou += parse_texto(texto_de(raw, f['tipo']), f, url)
            except Exception as e:
                erro = f'{url}: {e}'
                log.append(erro)
        if not achou:
            achou = [r for r in antes.get('corridas', []) if r.get('fonte') == f['nome']]
        fontes.append({'nome': f['nome'], 'url': f['urls'][0], 'qtd': len(achou), 'ok': bool(achou), **({'erro': erro} if erro and not achou else {})})
        todas += achou
    if ENVIADAS.exists():
        env = json.loads(ENVIADAS.read_text(encoding='utf-8')).get('corridas', [])
        todas += [dict(r, fonte='Enviada pelo organizador (aprovada pelo MR)') for r in env]
        fontes.append({'nome': 'Provas enviadas por organizadores e aprovadas', 'qtd': len(env), 'ok': True})
    # sem duplicatas: mesma prova (nome parecido) na mesma cidade e na mesma data → fica a versão com mais informação
    uniq = {}
    for r in todas:
        k = (norm(r['nome'])[:40], norm(r.get('cidade', '')), r['data'])
        if k not in uniq or len(json.dumps(r)) > len(json.dumps(uniq[k])):
            uniq[k] = r
    # mesma prova com nomes diferentes em duas fontes (ex.: “101ª Corrida Int'l de São Silvestre”): mesma data e cidade e mesmas palavras-chave
    COMUNS = {'corrida', 'internacional', 'intl', 'maratona', 'meia', 'rua', 'run', 'running', 'edicao', 'etapa', 'circuito', 'prova'}
    def chave(r):
        return {w for w in re.findall(r'[a-z]{4,}', norm(r['nome'])) if w not in COMUNS}
    vals = sorted(uniq.values(), key=lambda r: (r.get('fonte') != 'Base MR (curada)', -len(json.dumps(r))))
    fica = []
    for r in vals:
        k = chave(r)
        if k and any(o['data'] == r['data'] and norm(o.get('cidade', '')) == norm(r.get('cidade', '')) and (lambda ko: ko and len(k & ko) / len(k | ko) >= 0.5)(chave(o)) for o in fica):
            continue
        fica.append(r)
    uniq = {i: r for i, r in enumerate(fica)}
    ini, fim = hoje + dt.timedelta(days=JANELA[0]), hoje + dt.timedelta(days=JANELA[1])
    lista = [r for r in uniq.values() if ini.isoformat() <= (r.get('fim') or r['data']) and r['data'] <= fim.isoformat()]
    if not offline:
        for r in lista:
            if r.get('site') and rede.n < MAX_REQ - 2:
                conferir_site(rede, r, log)
    prev = {x['id']: x for x in antes.get('corridas', [])}
    out = []
    for r in lista:
        r = limpar(r, hoje)
        if 'verificado' not in r and prev.get(r['id'], {}).get('verificado'):
            r['verificado'] = prev[r['id']]['verificado']
        validar(r)
        out.append(r)
    out.sort(key=lambda r: (r['data'], r['nome']))
    ids = [r['id'] for r in out]
    for i, r in enumerate(out):  # ids únicos
        if ids.count(r['id']) > 1:
            r['id'] = f"{r['id']}-{i}"
    return {'versao': 1, 'atualizado': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'janela': [ini.isoformat(), fim.isoformat()],
            'aviso': 'Datas, valores e inscrições podem mudar. Confira sempre no site oficial da prova.',
            'fontes': fontes, 'corridas': out, 'resultados': resultados(rede, antes, hoje, log, offline)}, log


def percursos(corridas):
    """Junta a cada prova o percurso traçado pela MR (tools/corridas/percurso.py), quando houver."""
    if not PERCURSOS.exists():
        return 0
    for r in corridas:  # prova mantida da coleta anterior (fonte fora do ar) já traz o percurso: sem isto, ele viria em dobro
        r.pop('percurso', None)
    n = 0
    for p in json.loads(PERCURSOS.read_text(encoding='utf-8'))['percursos']:
        assert re.fullmatch(r'[\x3f-\x7e]{10,6000}', p['ll']) and 2 <= len(p.get('alt', [0, 0])) <= 200 and p['fonte'] and all(ok_url(f['url']) for f in p['fonte']), p['prova']
        for r in corridas:
            if norm(r['nome']) == norm(p['prova']) and (not r.get('dist') or any(abs(d - p['km']) < .3 for d in r['dist'])):
                r['dist'] = r.get('dist') or [p['km']]  # calendário sem distância: vale a do percurso divulgado
                r.setdefault('percurso', []).append({k: v for k, v in p.items() if k != 'prova'})
                n += 1
    return n


def lote_do_dia(preco, hoje):
    """Lote que vale hoje; depois do último, fica o último (o app avisa que o prazo passou)."""
    lotes = sorted(preco.get('lotes') or [], key=lambda l: l['fim'])
    return next((l for l in lotes if l['fim'] >= hoje.isoformat()), lotes[-1] if lotes else None)


def valores(corridas, hoje=None):
    """Põe em cada prova o valor da inscrição achado pela MR (data/valores.json), sempre com a fonte e o dia em que foi visto.

    Preço lido no próprio site oficial (JSON-LD) vale mais e não é trocado. Prova sem valor encontrado fica sem preço.
    """
    hoje = hoje or dt.date.today()
    base = json.loads(BASE.read_text(encoding='utf-8'))
    refs = {(norm(b['nome']), b['data']): b['ref'] for b in base['corridas'] if b.get('preco') and b.get('ref')}
    itens = json.loads(VALORES.read_text(encoding='utf-8'))['valores'] if VALORES.exists() else []
    n = 0
    for r in corridas:
        if (r.get('preco') or {}).get('fonte') != 'site oficial':
            dia = dt.date.fromisoformat(r['data'])
            for v in itens:  # a data pode mudar alguns dias; outra edição ou outra cidade não serve
                if norm(v['prova']) == norm(r['nome']) and norm(v['cidade']) == norm(r.get('cidade')) and abs((dt.date.fromisoformat(v['data']) - dia).days) <= 45:
                    r['preco'] = {**v['preco'], 'origem': v['fonte'], 'visto': v['visto']}
                    l = lote_do_dia(r['preco'], hoje)
                    if l:  # versões antigas do app leem só de/ate
                        r['preco'].pop('ate', None)
                        r['preco'].update({k: l[k] for k in ('de', 'ate') if k in l})
                    break
            else:
                ref = refs.get((norm(r['nome']), r['data']))
                if r.get('preco') and ref and ok_url(ref):
                    r['preco'].update(origem={'nome': urllib.parse.urlsplit(ref).netloc.removeprefix('www.'), 'url': ref}, visto=base['revisado'])
        validar(r)
        n += bool(r.get('preco'))
    return n


def leva_tempo(antes, corridas):
    """A coleta refaz a lista; a previsão do tempo já buscada (tools/corridas/tempo.py) continua na mesma prova e na mesma data."""
    T = {(r['id'], r['data']): r['tempo'] for r in antes if r.get('tempo')}
    for r in corridas:
        if (r['id'], r['data']) in T:
            r['tempo'] = T[(r['id'], r['data'])]
    return len(T)


def temas(data):
    """Temas de datas (docs/TEMAS_DE_DATAS.md) vão junto do calendário: mudam sem publicar versão do app."""
    L = json.loads(TEMAS.read_text(encoding='utf-8')).get('temas', []) if TEMAS.exists() else []
    for t in L:
        if t.get('fora') is True:
            continue
        de, ate = dt.date.fromisoformat(t['de']), dt.date.fromisoformat(t['ate'])
        if de > ate or not 0 < len(t['titulo']) <= 40 or not 0 < len(t['texto']) <= 120:
            raise ValueError(f"tema com data ou texto fora do limite: {t['id']}")
    data.pop('temas', None)
    if L:
        data['temas'] = L
    return len(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--offline', action='store_true')
    ap.add_argument('--hoje')
    ap.add_argument('--so-percursos', action='store_true', help='só troca os percursos no calendário atual, sem coletar')
    ap.add_argument('--so-inscricoes', action='store_true', help='só atualiza a situação das inscrições no calendário atual, sem coletar')
    ap.add_argument('--so-valores', action='store_true', help='só atualiza os valores das inscrições no calendário atual, sem coletar')
    ap.add_argument('--so-temas', action='store_true', help='só atualiza os temas de datas no calendário atual, sem coletar')
    a = ap.parse_args()
    hoje = dt.date.fromisoformat(a.hoje) if a.hoje else None
    if a.so_temas:
        data = json.loads(OUT.read_text(encoding='utf-8'))
        print(f"{temas(data)} temas de datas")
        OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        return
    if a.so_valores:
        data = json.loads(OUT.read_text(encoding='utf-8'))
        print(f"{valores(data['corridas'], hoje)} provas com valor")
        OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        return
    if a.so_inscricoes:
        data = json.loads(OUT.read_text(encoding='utf-8'))
        print(f"{inscricoes(data['corridas'], hoje or dt.date.today())} provas com a situação da inscrição")
        OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        return
    if a.so_percursos:
        data = json.loads(OUT.read_text(encoding='utf-8'))
        print(f"{percursos(data['corridas'])} percursos")
        OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        return
    antes = json.loads(OUT.read_text(encoding='utf-8'))['corridas'] if OUT.exists() else []
    data, log = coletar(a.offline, hoje)
    leva_tempo(antes, data['corridas'])
    print(f"{temas(data)} temas de datas")
    print(f"{percursos(data['corridas'])} percursos")
    print(f"{valores(data['corridas'], hoje)} provas com valor")
    print(f"{inscricoes(data['corridas'], hoje or dt.date.today())} provas com a situação da inscrição")
    print(f"{lugares(data['corridas'])} provas com clima e relevo da cidade")
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f"{len(data['corridas'])} corridas · fontes: " + '; '.join(f"{f['nome']}={f['qtd']}{'' if f['ok'] else ' (ERRO)'}" for f in data['fontes']))
    for l in log:
        print('aviso:', l)
    if not data['corridas']:
        sys.exit('nenhuma corrida: algo está errado')


if __name__ == '__main__':
    main()
