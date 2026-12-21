#!/usr/bin/env python3
"""Gera os arquivos web empacotados em cada APK (build-web/<id>/www) e o site de download (site/).
Uso: python3 tools/build_web.py [--repo dono/repositorio] [--site-url https://...]
Não altera os HTML de origem em web/."""
import argparse, html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; connect-src 'self' blob: data:; frame-src 'self'; media-src 'self' blob:; "
       "font-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'none'")
# saúde.ia: única exceção de rede — baixar o calendário público de corridas (data/corridas.json do próprio repositório).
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
 ("Laboratório independente, sem migração automática de versões antigas.", "ATLAS · versão beta. Seus dados ficam só neste aparelho."),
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

def transform(src, prod, cfg, site_url):
    t = src
    for a, b in TEXT:
        t = t.replace(a, b)
    n = t.count("<script>")
    assert n >= 1, prod["id"]
    t = t.replace("<script>", '<script type="text/atlas-app">')
    conf = {"product": {k: prod.get(k) for k in ("id", "name", "short", "color", "vault", "sensitive", "thirdParty", "keys", "tips", "priority", "sign", "signTypes")},
            "products": [{k: p[k] for k in ("id", "name", "short", "file")} for p in cfg["products"]],
            "controller": cfg["controller"], "privacyEmail": cfg["privacyEmail"], "policyVersion": cfg["policyVersion"],
            "versionName": prod.get("versionName", cfg["versionName"]), "siteUrl": site_url}
    csp = CSP.replace("connect-src 'self' blob: data:", "connect-src 'self' blob: data: " + RACES_ORIGIN) if prod["id"] == "saude" else CSP
    head = (f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
            f'<meta name="theme-color" content="{prod["color"]}"><link rel="stylesheet" href="atlas-shell.css">')
    assert t.count("<head>") == 1
    t = t.replace("<head>", "<head>" + head, 1)
    tail = ('<script type="application/json" id="atlas-config">' + json.dumps(conf, ensure_ascii=False).replace("</", "<\\/") +
            '</script><script src="atlas-shell.js"></script>')
    i = t.rfind("</body>")
    assert i > 0
    return t[:i] + tail + t[i:]

def policy(cfg):
    t = (ROOT / "shell/privacidade.html").read_text(encoding="utf-8")
    for k, v in {"{{CONTROLLER}}": cfg["controller"], "{{EMAIL}}": cfg["privacyEmail"], "{{POLICY}}": cfg["policyVersion"], "{{VERSION}}": cfg["versionName"]}.items():
        t = t.replace(k, html.escape(v))
    assert "{{" not in t
    return t

def site_page(cfg, site_url, apk_base, hub_apk_url):
    e = html.escape
    cards = []
    for p in cfg["products"]:
        apk = f"{apk_base}atlas-{p['id']}.apk" if apk_base else "#"
        if p["id"] == "hub" and hub_apk_url:
            apk = hub_apk_url
        cards.append(f'''<article id="{p['id']}" style="--c:{p['color']}"><h2>{e(p['name'])}</h2><p>{e(p['short'])}</p>
<p class="row"><a class="btn primary" href="{e(apk)}" download>Baixar para Android</a><a class="btn" href="web/{e(p['file'])}">Usar no navegador</a></p></article>''')
    invite = ("Conheça os apps gratuitos do ATLAS: organização de finanças, saúde, estudos, rotina, casa e trabalho, "
              "com os dados guardados só no seu celular, de forma protegida. Baixe aqui: " + (site_url or ""))
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ATLAS — baixar aplicativos (beta)</title><meta name="description" content="Aplicativos ATLAS gratuitos, privados e sem anúncios.">
<style>body{{font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:#f6f7f8;color:#1d2329}}main{{max-width:880px;margin:0 auto;padding:20px}}
header{{background:#24323f;color:#fff;padding:28px 20px}}header div{{max-width:880px;margin:0 auto}}h1{{margin:0 0 6px;font-size:28px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}}article{{background:#fff;border-radius:14px;padding:16px;border-top:6px solid var(--c)}}
article h2{{margin:0 0 4px;font-size:20px;color:var(--c)}}.row{{display:flex;flex-wrap:wrap;gap:8px}}.btn{{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #b9c0c7;color:#1d2329;text-decoration:none;font-weight:600;background:#fff}}
.btn.primary{{background:#24323f;color:#fff;border-color:transparent}}article .btn.primary{{background:var(--c)}}.card{{background:#fff;border-radius:14px;padding:16px;margin:18px 0}}ol li{{margin:6px 0}}small{{color:#5b6670}}
.btn:focus-visible{{outline:3px solid #f0b400;outline-offset:2px}}</style></head><body>
<header><div><h1>ATLAS</h1><p>Aplicativos gratuitos para organizar a vida e o trabalho. Seus dados ficam só no seu celular, cifrados. Sem senha para lembrar, sem anúncios e sem cadastro.</p>
<p class="row"><a class="btn primary" style="background:#25d366;color:#08331a" href="https://wa.me/?text={e(__import__('urllib.parse').parse.quote(invite))}">Convidar pelo WhatsApp</a><a class="btn" href="privacidade.html">Privacidade e termos</a></p></div></header>
<main><p><strong>Versão de teste (beta) {e(cfg["versionName"])}.</strong> Instale apenas a partir desta página.</p><section class="grid">{"".join(cards)}</section>
<section class="card"><h2>Como instalar no Android</h2><ol><li>Toque em <strong>Baixar para Android</strong> no app desejado.</li><li>Abra o arquivo baixado. Se o Android pedir, permita que o navegador ou o WhatsApp <strong>instale apps desconhecidos</strong> (só para esta instalação).</li><li>Se aparecer um aviso do Play Protect, confira que o arquivo veio desta página e toque em <strong>Instalar mesmo assim</strong>.</li><li>Abra o app e aceite a política. Não é preciso criar conta nem senha. Se quiser, ligue no menu ☰ o desbloqueio pela digital ou PIN do celular.</li><li>Para atualizar, baixe a nova versão e instale por cima: os dados são mantidos.</li></ol>
<p><small>iPhone: use “Usar no navegador” e, no Safari, “Adicionar à Tela de Início”. No navegador os dados ficam naquele navegador; exporte backups com frequência.</small></p></section>
<section class="card"><h2>Privacidade</h2><p>Controlador: {e(cfg["controller"])} · Contato: <a href="mailto:{e(cfg["privacyEmail"])}">{e(cfg["privacyEmail"])}</a>. Os apps não têm servidor e não enviam seus dados pela internet. <a href="privacidade.html">Leia a política completa</a>.</p></section></main></body></html>'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="")
    ap.add_argument("--site-url", default="")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "atlas.config.json").read_text(encoding="utf-8"))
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
        page = transform((ROOT / "web" / p["file"]).read_text(encoding="utf-8"), p, cfg, site_url)
        for d in (www, site / "web"):
            (d / p["file"]).write_text(page, encoding="utf-8")
            shutil.copy(ROOT / "shell/atlas-shell.js", d)
            shutil.copy(ROOT / "shell/atlas-shell.css", d)
            (d / "privacidade.html").write_text(pol, encoding="utf-8")
            shutil.copy(ROOT / "shell/verificar.html", d)
            if p["id"] == "hub":
                shutil.copy(ROOT / "web/mainardi-hub.mp3", d)
            if p["id"] == "saude" and (ROOT / "data/corridas.json").exists():
                shutil.copy(ROOT / "data/corridas.json", d / "corridas.json")  # cópia inicial para o primeiro uso sem internet
            if p["id"] == "saude" and (ROOT / "data/municipios.json").exists():
                shutil.copy(ROOT / "data/municipios.json", d / "municipios.json")  # distâncias “perto de mim”, sem internet
        left = len(re.findall("Use dados fictícios", page))
        report.append(f"{p['id']}: {p['file']} ({len(page)} bytes){' — aviso remanescente' if left else ''}")
    (site / "privacidade.html").write_text(pol, encoding="utf-8")
    shutil.copy(ROOT / "shell/verificar.html", site)
    shutil.copy(ROOT / "shell/agendar.html", site)
    (site / "index.html").write_text(site_page(cfg, site_url, apk_base, hub_apk_url), encoding="utf-8")
    info = {"siteUrl": site_url, "apkBase": apk_base, "version": cfg["versionName"],
            "hubApkUrl": hub_apk_url, "hubReleaseTag": hub_release_tag}
    (out / "build-info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    print("\n".join(report)); print("site:", site_url or "(sem URL: convites sem link)")

if __name__ == "__main__":
    main()
