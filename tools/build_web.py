#!/usr/bin/env python3
"""Gera os arquivos web empacotados em cada APK (build-web/<id>/www) e os sites de teste (site/) e de distribuição (build-web/public-site/).
Uso: python3 tools/build_web.py [--repo dono/repositorio] [--site-url https://...]
Não altera os HTML de origem em web/."""
import argparse, html, json, os, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self' blob: data:; frame-src 'self'; media-src 'self' blob:; "
       "font-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'none'")
# Saúde.ia: única exceção de rede — baixar o calendário público de corridas (data/corridas.json do próprio repositório).
RACES_ORIGIN = "https://raw.githubusercontent.com"
# Textos da fase de piloto substituídos na versão distribuída (dados reais protegidos pelo cofre).
TEXT = [
 ("-piloto-backup.json'", "-backup.json'"),
 ("Piloto local. Use dados fictícios. Não há IA conectada. A base ativa não é criptografada.",
  "Versão beta. Seus dados ficam só neste aparelho, cifrados. Não há IA conectada."),
 ("O backup JSON comum não é criptografado. Use dados fictícios.",
  "O backup JSON comum não é criptografado. Prefira o backup protegido e guarde o arquivo em local seguro."),
 ("Use apenas dados fictícios. Exporte o backup antes de trocar de arquivo ou aparelho.",
  "Seus dados ficam só neste aparelho, cifrados. Exporte o backup antes de trocar de aparelho."),
 ("Dados fictícios somente; não há conta, sincronização, IA conectada ou instalação automática.",
  "Versão beta. Não há conta, sincronização ou IA conectada; cada app guarda os dados só no aparelho, cifrados."),
 ("Use apenas dados fictícios; não há integração com ERP.", "Não há integração com ERP."),
 ("restaure apenas dados fictícios no piloto correspondente", "restaure o backup no aplicativo correspondente"),
 ("Laboratório local. Extraia todos os arquivos para a mesma pasta. ", ""),
 ("Central de aplicativos · ciclo 46", "Central de aplicativos"),
 ("Laboratório independente, sem migração automática de versões antigas.", "MR, versão beta. Seus dados ficam só neste aparelho."),
 ("Simulação com dados fictícios. Use identificadores", "Use identificadores"),
 ("<p>Conferências fictícias. O indicador", "<p>O indicador"),
 ("'pendencias-ficticias-'", "'pendencias-'"),
 ("Ex.: criar checklist fictício por contrato.", "Ex.: criar checklist por contrato."),
 ("Conferência fictícia", "Conferência"), ("Evidência / observação fictícia", "Evidência / observação"),
 ("Solicitação simulada", "Solicitação"), ("Adicionar checklist fictício", "Adicionar checklist"),
 (" Use dados fictícios.", ""),
 ("laboratório 0.6", "beta"),
 ("'Aprovações simuladas'", "'Aprovações'"), ("Aprovar simulação", "Aprovar"), ("Senha protege o arquivo, não a base ativa.", "A senha protege o arquivo de backup."),
 ("<small>Simulação: nenhuma ação externa ou aprovação automática.", "<small>Nenhuma ação externa ou aprovação automática."),
 ("'decisoes-simuladas.txt'", "'decisoes.txt'"), ("<p>Apenas simulação. Não altera solicitações nem envia ações externas.", "<p>Prévia: não altera solicitações nem envia ações externas."),
 ("Política simulada", "Política"), ("solicitações pendentes (simulação).", "solicitações pendentes (prévia)."),
 ("'Retomar fila simulada':'Pausar fila simulada'", "'Retomar fila':'Pausar fila'"),
 (" Aprovação apenas simulada: não executa agentes nem envia mensagens.", " O app não executa ações nem envia mensagens sozinho."),
]

def turma(cfg):
    """Servidor da Turma (docs/TURMA.md). Vazio: a Turma não aparece no app nem na política de privacidade."""
    t = cfg.get("turma") or {}
    if not t.get("url") and not t.get("key"):
        return None
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", t.get("url") or ""):
        raise ValueError("turma.url precisa ser o endereço do projeto, como https://abc.supabase.co")
    if not re.fullmatch(r"sb_publishable_[\w-]+", t.get("key") or ""):
        raise ValueError("turma.key precisa ser a chave pública (sb_publishable_...); a chave secreta nunca entra aqui")
    return {"url": t["url"], "key": t["key"]}

def apk_name(p):
    return p.get("apk") or f"atlas-{p['id']}.apk"


def package(cfg, p):
    """Código do app no Android. "package" no produto vale mais que o prefixo."""
    return p.get("package") or f"{cfg['packagePrefix']}.{p['id']}"


def transform(src, prod, cfg, site_url):
    t = src
    for a, b in TEXT:
        t = t.replace(a, b)
    n = t.count("<script>")
    assert n >= 1, prod["id"]
    t = t.replace("<script>", '<script type="text/atlas-app">')
    conf = {"product": {k: prod.get(k) for k in ("id", "name", "short", "color", "vault", "sensitive", "thirdParty", "keys", "tips", "welcome", "priority", "sign", "signTypes")},
            "products": [{k: p[k] for k in ("id", "name", "short", "file")} for p in cfg["products"]],
            "controller": cfg["controllerPublic"], "repo": cfg["repo"], "apk": apk_name(prod), "package": package(cfg, prod), "privacyEmail": cfg["privacyEmail"], "policyVersion": cfg["policyVersion"],
            "versionName": prod.get("versionName", cfg["versionName"]), "siteUrl": site_url}
    tm = turma(cfg) if prod["id"] == "saude" else None
    if tm:
        conf["turma"] = tm
        t = t.replace("Seus dados ficam só neste aparelho", "Fora da Turma, seus dados ficam só neste aparelho")
    csp = CSP.replace("connect-src 'self' blob: data:", "connect-src 'self' blob: data: " + RACES_ORIGIN) if prod["id"] == "saude" else CSP
    if tm:
        csp = csp.replace(RACES_ORIGIN, RACES_ORIGIN + " " + tm["url"])
    head = (f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            f'<meta name="theme-color" content="{prod.get("bar") or prod["color"]}"><link rel="stylesheet" href="atlas-shell.css">')
    assert t.count("<head>") == 1
    t = t.replace("<head>", "<head>" + head, 1)
    tail = ('<script type="application/json" id="atlas-config">' + json.dumps(conf, ensure_ascii=False).replace("</", "<\\/") +
            '</script><script src="atlas-shell.js"></script>')
    i = t.rfind("</body>")
    assert i > 0
    return t[:i] + tail + t[i:]

def policy(cfg):
    t = (ROOT / "shell/privacidade.html").read_text(encoding="utf-8")
    fora = "sem-turma" if turma(cfg) else "turma"
    t = re.sub(rf"<!--{fora}-->.*?<!--/{fora}-->", "", t, flags=re.S)
    t = re.sub(r"<!--/?(?:sem-)?turma-->", "", t)
    for k, v in {"{{CONTROLLER}}": cfg["controller"], "{{EMAIL}}": cfg["privacyEmail"], "{{POLICY}}": cfg["policyVersion"], "{{VERSION}}": cfg["versionName"]}.items():
        t = t.replace(k, html.escape(v))
    assert "{{" not in t
    return t

def site_page(cfg, site_url, apk_base, hub_apk_url):
    e = html.escape
    cards = []
    for p in cfg["products"]:
        apk = f"{apk_base}{apk_name(p)}" if apk_base else "#"
        if p["id"] == "hub" and hub_apk_url:
            apk = hub_apk_url
        cards.append(f'''<article id="{p['id']}" style="--c:{p['color']}"><h2>{e(p['name'])}</h2><p>{e(p['short'])}</p>
<p class="row"><a class="btn primary" href="{e(apk)}" download>Baixar para Android</a><a class="btn" href="web/{e(p['file'])}">Usar no navegador</a></p></article>''')
    invite = ("Conheça os apps gratuitos do MR: organização de finanças, saúde, estudos, rotina, casa e trabalho, "
              "com os dados guardados só no seu celular, de forma protegida. Baixe aqui: " + (site_url or ""))
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MR — ambiente de teste (não publicado)</title><meta name="robots" content="noindex">
<style>body{{font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:#f6f7f8;color:#1d2329}}main{{max-width:880px;margin:0 auto;padding:20px}}
header{{background:#24323f;color:#fff;padding:28px 20px}}header div{{max-width:880px;margin:0 auto}}h1{{margin:0 0 6px;font-size:28px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}}article{{background:#fff;border-radius:14px;padding:16px;border-top:6px solid var(--c)}}
article h2{{margin:0 0 4px;font-size:20px;color:var(--c)}}.row{{display:flex;flex-wrap:wrap;gap:8px}}.btn{{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #b9c0c7;color:#1d2329;text-decoration:none;font-weight:600;background:#fff}}
.btn.primary{{background:#24323f;color:#fff;border-color:transparent}}article .btn.primary{{background:var(--c)}}.card{{background:#fff;border-radius:14px;padding:16px;margin:18px 0}}ol li{{margin:6px 0}}small{{color:#5b6670}}
.btn:focus-visible{{outline:3px solid #f0b400;outline-offset:2px}}</style></head><body>
<header><div><h1>MR · ambiente de teste</h1><p>Aplicativos gratuitos para organizar a vida e o trabalho. Seus dados ficam só no seu celular, cifrados. Sem senha para lembrar, sem anúncios e sem cadastro.</p>
<p class="row"><a class="btn primary" style="background:#25d366;color:#08331a" href="https://wa.me/?text={e(__import__('urllib.parse').parse.quote(invite))}">Convidar pelo WhatsApp</a><a class="btn" href="privacidade.html">Privacidade e termos</a></p></div></header>
<main><p><strong>Versão de teste (beta) {e(cfg["versionName"])}.</strong> Instale apenas a partir desta página.</p><section class="grid">{"".join(cards)}</section>
<section class="card"><h2>Como instalar no Android</h2><ol><li>Toque em <strong>Baixar para Android</strong> no app desejado.</li><li>Abra o arquivo baixado. Se o Android pedir, permita que o navegador ou o WhatsApp <strong>instale apps desconhecidos</strong> (só para esta instalação).</li><li>Se aparecer um aviso do Play Protect, confira que o arquivo veio desta página e toque em <strong>Instalar mesmo assim</strong>.</li><li>Abra o app e aceite a política. Não é preciso criar conta nem senha. Se quiser, ligue no menu ☰ o desbloqueio pela digital ou PIN do celular.</li><li>Para atualizar, baixe a nova versão e instale por cima: os dados são mantidos.</li></ol>
<p><small>iPhone: use “Usar no navegador” e, no Safari, “Adicionar à Tela de Início”. No navegador os dados ficam naquele navegador; exporte backups com frequência.</small></p></section>
<section class="card"><h2>Privacidade</h2><p>Controlador: {e(cfg["controllerPublic"])} · Contato: <a href="mailto:{e(cfg["privacyEmail"])}">{e(cfg["privacyEmail"])}</a>. Os apps não têm servidor e não enviam seus dados pela internet. <a href="privacidade.html">Leia a política completa</a>.</p></section></main></body></html>'''

TRACK = ('<svg class="mr-track" viewBox="0 0 350 230" aria-hidden="true" focusable="false"><g fill="none">'
         '<path stroke="#1a2c50" stroke-width="30" d="M175 205H235A90 90 0 0 0 235 25H115A90 90 0 0 0 115 205Z"/>'
         '<g stroke="#3a5486" stroke-width="1.2"><path d="M175 220H235A105 105 0 0 0 235 10H115A105 105 0 0 0 115 220Z"/><path d="M175 210H235A95 95 0 0 0 235 20H115A95 95 0 0 0 115 210Z"/><path d="M175 200H235A85 85 0 0 0 235 30H115A85 85 0 0 0 115 200Z"/><path d="M175 190H235A75 75 0 0 0 235 40H115A75 75 0 0 0 115 190Z"/></g><path stroke="#f4f7fc" stroke-width="2.4" d="M175 190V220"/>'
         '<path class="mr-lap" pathLength="100" stroke="#7cf3e3" stroke-width="7" stroke-linecap="round" d="M175 205H235A90 90 0 0 0 235 25H128"/></g>'
         '<circle cx="128" cy="25" r="7" fill="#fff" stroke="#7cf3e3" stroke-width="4"/></svg>')
PAGE_TITLE = "RUN by MR: corrida, treinos e provas"
DESCRIPTION = "Grava sua corrida, avisa por voz e traz planos e provas de rua. Grátis, sem cadastro e sem anúncios. Em teste (beta)."
FEATURES = {"saude": ["Grava corrida, pedal e trilha por GPS, com ou sem internet", "Calendário de provas, com filtro pela distância de você",
                      "Metas, recordes, segmentos e mapa de calor, sem pagar"]}

INTRO = '''<section class="hub-intro" aria-labelledby="hub-title">
  <span class="hub-orbits" aria-hidden="true"></span>
  <h1 id="hub-title">Seus aplicativos</h1>
</section>
'''
INSTALL = '''<details class="mr-help">
  <summary>Como instalar</summary>
  <p>No Android, baixe o APK e abra o arquivo. Se solicitado, autorize a instalação para o navegador usado no download.</p>
  <p>No iPhone, abra o app no Safari. Use Compartilhar e depois Adicionar à Tela de Início.</p>
</details>
'''


def public_catalog(cfg, products, site_url, apk_base, hub_apk_url, web_prefix, root_prefix):
    hub = (ROOT / "web/index.html").read_text(encoding="utf-8")
    before, start, _ = hub.partition("<!-- mr-internal-catalog-start -->")
    _, end, after = hub.partition("<!-- mr-internal-catalog-end -->")
    assert start and end
    e = html.escape
    before = before.replace('src="mr-som.mp3"', f'src="{web_prefix}mr-som.mp3"')
    meta = (f'<title>{e(PAGE_TITLE)}</title><meta name="description" content="{e(DESCRIPTION)}"><meta name="theme-color" content="#1b0645">'
            f'<link rel="icon" type="image/svg+xml" href="{web_prefix}mr.svg">'
            f'<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR">'
            f'<meta property="og:title" content="{e(PAGE_TITLE)}"><meta property="og:description" content="{e(DESCRIPTION)}">')
    if site_url:
        meta += f'<meta property="og:url" content="{e(site_url)}"><meta property="og:image" content="{e(site_url)}web/pagina/convite.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
    assert before.count("<title>MR</title>") == 1
    before = before.replace("<title>MR</title>", meta)
    active, development = [], []
    for p in cfg["products"]:
        app_id, name, short = e(p["id"]), e(p["name"]), e(p["short"])
        if p["id"] == "saude" and p["id"] in products and apk_base:
            page = (ROOT / "shell/pagina-saude.html").read_text(encoding="utf-8")
            for k, v in {"{{TRACK}}": TRACK, "{{APK}}": e(f"{apk_base}{apk_name(p)}"), "{{ARQUIVO}}": e(apk_name(p)), "{{WEB}}": web_prefix,
                         "{{ROOT}}": root_prefix, "{{EMAIL}}": e(cfg["privacyEmail"])}.items():
                page = page.replace(k, v)
            assert "{{" not in page
            active.append(page)
        elif p["id"] in products:
            url = hub_apk_url if p["id"] == "hub" and hub_apk_url else f"{apk_base}{apk_name(p)}"
            download = f'<a class="btn" href="{e(url)}">Baixar para Android</a>' if apk_base else ""
            app_page = p["file"] if p["id"] != "hub" else "index.html"
            items = "".join(f"<li>{e(t)}</li>" for t in FEATURES.get(p["id"], []))
            features = f'<ul class="mr-features">{items}</ul>' if items else ""
            active.append(f'''<article class="card mr-featured" id="{app_id}">
  <div class="mr-stage">{TRACK}<h2>{name}</h2><p>{short}</p><small class="mr-available">Disponível em beta</small></div>
  {features}
  <div class="actions"><a class="btn primary" href="{web_prefix}{e(app_page)}">Usar no navegador</a>{download}</div>
</article>''')
        elif p["id"] != "hub":
            development.append(f'''<article class="card" id="{app_id}">
  <h3>{name}</h3><p>{short}</p>
</article>''')
    stages = (f'<section class="mr-development" aria-labelledby="mr-stages"><h2 id="mr-stages">Em desenvolvimento</h2>'
              f'<div class="grid">{"".join(development)}</div></section>') if development else ""
    if apk_base and "saude" in products:  # página de quem chega por um convite: o app vem primeiro
        more = f'<details class="pg-more"><summary>Outros aplicativos em desenvolvimento</summary>{stages}</details>' if stages else ""
        body = "\n".join(active) + more
    else:
        body = INTRO + "\n".join(active) + stages + INSTALL
    return before + f'''<main>
{body}
</main>
<footer><a href="{root_prefix}privacidade.html">Privacidade e termos</a></footer>
''' + after


def development_page(prod):
    name = html.escape(prod["name"])
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} · MR</title><meta name="theme-color" content="#1b0645"><link rel="icon" type="image/svg+xml" href="mr.svg">
<style>body{{font:1rem/1.5 system-ui,sans-serif;max-width:35rem;margin:12vh auto;padding:0 1.25rem;color:#f4f7fc;background:#1b0645}}a{{color:#d7ff3f;display:inline-block;padding:10px 0}}</style>
</head><body><main><h1>{name}</h1><p>Em desenvolvimento</p><a href="index.html">Voltar ao MR</a></main></body></html>
'''


def public_site(out, site, cfg, public_cfg, site_url, apk_base, hub_apk_url, public_ids):
    web = out / "web"
    web.mkdir(parents=True)
    for name in ("privacidade.html", "verificar.html", "agendar.html", "treino.html"):
        shutil.copy(site / name, out)
    for name in ("atlas-shell.js", "atlas-shell.css", "privacidade.html", "verificar.html",
                 "mr-som.mp3", "abertura.webm", "corridas.json", "municipios.json", "locais.json"):
        source = site / "web" / name
        if source.exists():
            shutil.copy(source, web)
    if (site / "web/academias").is_dir():
        shutil.copytree(site / "web/academias", web / "academias")
    for name in ("mr.svg", "mr-convite.png"):
        shutil.copy(ROOT / "web" / name, web)
    shutil.copytree(ROOT / "web/pagina", web / "pagina")
    shutil.copy(ROOT / "docs/icone-saude-512.png", web / "saude.png")
    (out / "index.html").write_text(public_catalog(cfg, public_ids, site_url, apk_base, hub_apk_url, "web/", ""), encoding="utf-8")
    (web / "index.html").write_text(public_catalog(cfg, public_ids, site_url, apk_base, hub_apk_url, "", "../"), encoding="utf-8")
    for p in cfg["products"]:
        if p["id"] == "hub":
            continue
        source = ROOT / "web" / p["file"]
        page = (transform(source.read_text(encoding="utf-8"), p, public_cfg, site_url)
                if p["id"] in public_ids else development_page(p))
        if p["id"] == "saude" and p["id"] in public_ids:
            page = page.replace("<head>", f'<head><meta name="description" content="{html.escape(DESCRIPTION)}"><link rel="icon" type="image/png" href="saude.png">', 1)
        (web / p["file"]).write_text(page, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="")
    ap.add_argument("--site-url", default="")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
    cfg["repo"] = a.repo or os.environ.get("GITHUB_REPOSITORY") or "mrgroup-ia/apps"  # de onde o app baixa calendário e versões novas
    public_ids = set(cfg["publicProductIds"])
    if not public_ids or public_ids - {p["id"] for p in cfg["products"]}:
        raise ValueError("publicProductIds precisa identificar aplicativos do catálogo")
    public_cfg = {**cfg, "products": [p for p in cfg["products"] if p["id"] in public_ids]}
    site_url = a.site_url or cfg.get("downloadSiteUrl") or ""
    apk_base = ""
    hub_apk_url = ""
    hub_version = next(p for p in cfg["products"] if p["id"] == "hub").get("versionName")
    hub_release_tag = ""
    if hub_version:
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-beta\.[0-9]+)?", hub_version):
            raise ValueError(f"Versão inválida do Hub: {hub_version}")
        hub_release_tag = f"hub-v{hub_version}"
    if a.repo:
        owner, name = a.repo.split("/", 1)
        site_url = site_url or f"https://{owner.lower()}.github.io/{name}/"
        releases = f"https://github.com/{a.repo}/releases"
        apk_base = f"{releases}/latest/download/"
        if hub_release_tag:
            hub_apk_url = f"{releases}/download/{hub_release_tag}/atlas-hub.apk"
    out, site = ROOT / "build-web", ROOT / "site"
    for d in (out, site):
        shutil.rmtree(d, ignore_errors=True)
    (site / "web").mkdir(parents=True)
    pol = policy(cfg)
    report = []
    for p in cfg["products"]:
        www = out / p["id"] / "www"
        www.mkdir(parents=True)
        source = (ROOT / "web" / p["file"]).read_text(encoding="utf-8")
        page = transform(source, p, cfg, site_url)
        native_page = transform(source, p, public_cfg, site_url) if p["id"] in public_ids or p["id"] == "hub" else page
        for d in (www, site / "web"):
            (d / p["file"]).write_text(native_page if d == www else page, encoding="utf-8")
            shutil.copy(ROOT / "shell/atlas-shell.js", d)
            shutil.copy(ROOT / "shell/atlas-shell.css", d)
            (d / "privacidade.html").write_text(pol, encoding="utf-8")
            shutil.copy(ROOT / "shell/verificar.html", d)
            if p["id"] == "hub":
                shutil.copy(ROOT / "web/mr-som.mp3", d)
            if p["id"] == "saude":
                shutil.copy(ROOT / "web/abertura.webm", d)  # vídeo da abertura (tools/abertura)
            if p["id"] == "saude" and (ROOT / "data/corridas.json").exists():
                shutil.copy(ROOT / "data/corridas.json", d / "corridas.json")  # cópia inicial para o primeiro uso sem internet
            if p["id"] == "saude" and (ROOT / "data/municipios.json").exists():
                shutil.copy(ROOT / "data/municipios.json", d / "municipios.json")  # distâncias “perto de mim”, sem internet
            if p["id"] == "saude" and (ROOT / "data/locais.json").exists():
                shutil.copy(ROOT / "data/locais.json", d / "locais.json")  # locais de treino, sem internet e sem enviar a localização
            if p["id"] == "saude" and (ROOT / "data/academias").is_dir():
                shutil.copytree(ROOT / "data/academias", d / "academias", dirs_exist_ok=True)
        left = len(re.findall("Use dados fictícios", page))
        report.append(f"{p['id']}: {p['file']} ({len(page)} bytes){' — aviso remanescente' if left else ''}")
    (site / "privacidade.html").write_text(pol, encoding="utf-8")
    shutil.copy(ROOT / "shell/verificar.html", site)
    shutil.copy(ROOT / "shell/agendar.html", site)
    (site / "treino.html").write_text((ROOT / "shell/treino.html").read_text(encoding="utf-8").replace("{{PACKAGE}}", package(cfg, next(p for p in cfg["products"] if p["id"] == "saude"))), encoding="utf-8")
    (site / "index.html").write_text(site_page(cfg, site_url, apk_base, hub_apk_url), encoding="utf-8")
    public_site(out / "public-site", site, cfg, public_cfg, site_url, apk_base, hub_apk_url, public_ids)
    info = {"repo": cfg["repo"], "siteUrl": site_url, "apkBase": apk_base, "version": cfg["versionName"],
            "hubApkUrl": hub_apk_url, "hubReleaseTag": hub_release_tag,
            "publicApks": [apk_name(p) for p in public_cfg["products"]]}
    (out / "build-info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    print("\n".join(report)); print("site:", site_url or "(sem URL: convites sem link)")

if __name__ == "__main__":
    main()
