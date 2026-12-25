# Telas da Turma com o app montado e o servidor de teste (turma_servidor.py). Chamado por test_turma.py.
import functools, http.server, json, os, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
AUDIT = (ROOT / 'tests/a11y_audit.js').read_text(encoding='utf-8')
CORRIDA = """()=>{const M=1/111320,t=Date.now()-36e5,L=[];for(let i=0;i<=700;i++)L.push([-29.68+Math.sin(i/700*6.283)*700*M,-53.8+Math.cos(i/700*6.283)*700*M,t+i*2600,50]);
 const a=A64.buildAct(L,{sport:'run',name:'Volta do parque',src:'gps'});a.id='v1';a.hr={avg:151,max:178,z:[1,2,3,4,5],n:9,fcmax:190};a.notes='segredo';A64.saveAct(a);
 mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]};s.av360={...AV360.limpa({pele:'p7',cabelo:'black'}),cima:'foto',fmanga:'curta',foto:{cor:'#112233',img:'data:image/jpeg;base64,QUJD'}}})}"""


class Quieto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):  # ?ligada: o mesmo app, apontado para o servidor de teste
        if not self.path.endswith('?ligada'):
            return super().do_GET()
        b = self.server.ligada.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def telas(S, check):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quieto, directory=str(ROOT / 'site/web')))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    raiz = f'http://127.0.0.1:{srv.server_address[1]}/'
    html = (ROOT / 'site/web/saude.html').read_text(encoding='utf-8')
    desligado = '"turma": {' not in html
    if desligado:
        html = html.replace("connect-src 'self' blob: data:", f"connect-src 'self' blob: data: {S.url}", 1)
        html = html.replace('id="atlas-config">{', 'id="atlas-config">{"turma": ' + json.dumps({'url': S.url, 'key': 'publica-teste'}) + ', ', 1)
    else:  # nunca testa no servidor de verdade
        conf = json.loads((ROOT / 'atlas.config.json').read_text(encoding='utf-8'))['turma']
        html = html.replace(conf['url'], S.url).replace(conf['key'], 'publica-teste')
    srv.ligada, erros = html, []

    def ate(p, expr, seg=8):
        fim = time.time() + seg
        while time.time() < fim:
            if p.evaluate('()=>{try{return !!(' + expr + ')}catch{return false}}'):
                return
            p.wait_for_timeout(60)
        raise AssertionError('não aconteceu: ' + expr + ' | ' + p.evaluate("document.querySelector('#a64msg')?.textContent+' | '+document.querySelector('#tm470')?.innerText.slice(0,300)"))

    def abre(b, ligada=True, largura=360):
        c = b.new_context(viewport={'width': largura, 'height': 780}, service_workers='block', locale='pt-BR', timezone_id='America/Sao_Paulo')
        p = c.new_page()
        p.set_default_timeout(8000)
        p.aceita = True
        p.on('dialog', lambda d: d.accept('APAGAR') if p.aceita else d.dismiss())
        p.on('pageerror', lambda e: erros.append(str(e)))
        p.goto(raiz + 'saude.html' + ('?ligada' if ligada else ''))
        p.wait_for_selector('#atlas-overlay h1')
        assert ('só usa um servidor na Turma' if ligada else 'não tem servidor') in p.inner_text('#atlas-overlay')
        for x in p.locator('#atlas-overlay input[type=checkbox]').all():
            x.check()
        p.get_by_role('button', name='Concordo e quero continuar').click()
        ate(p, "typeof mutate==='function'&&window.NAV90&&window.AV360")
        p.evaluate(CORRIDA)
        p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('pt89')?.remove();NAV90.go('inicio')}")
        return p

    turma = lambda p: (p.click('[data-s101="inicio.turma"]'), ate(p, "document.querySelector('#tm470').innerText.length>20"))
    toca = lambda p, k, x='': p.locator(f'button[data-tm="{k}"]{x}').filter(visible=True).first.click()
    fechada = "!document.getElementById('a64dlg').open"

    def entra(p, nome):
        turma(p)
        toca(p, 'quero')
        p.fill('[name=apelido]', nome)
        p.check('[name=maior]')
        p.check('[name=aceito]')
        p.click('form[data-tf=criar] button.primary')
        ate(p, f"{fechada}&&document.querySelector('#tm470').innerText.includes('Olá, ')")

    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ATLAS_CHROMIUM') or None, args=['--no-sandbox'])
        if desligado:
            p = abre(b, ligada=False)
            check(p.locator('[data-s101="inicio.turma"]').count() == 0 and p.locator('#tm470').count() == 0 and 'supabase' not in (ROOT / 'site/privacidade.html').read_text(encoding='utf-8').lower(), 'desligada: sem servidor, nada aparece no app nem na política')
            p.context.close()
        n = len(S.chamadas)
        a = abre(b, largura=320)
        turma(a)
        check('Quero participar' in a.inner_text('#tm470') and len(S.chamadas) == n, 'opcional: abrir a Turma não envia nada')
        check(not a.evaluate(AUDIT) and a.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'convite a participar: acessível e cabe em 320 px')
        toca(a, 'quero')
        a.fill('[name=apelido]', 'Marina')
        a.click('form[data-tf=criar] button.primary')
        check(len(S.chamadas) == n and a.evaluate('document.getElementById("a64dlg").open'), 'entrar: sem marcar 18 anos e aceite, nada é enviado')
        check(not a.evaluate(AUDIT), 'entrar: formulário acessível')
        a.evaluate("document.getElementById('a64dlg').close()")
        entra(a, '<b>Marina</b>')
        cria = next(c for u, c in S.chamadas if u.endswith('tm_criar'))
        check(cria['avatar']['pele'] == 'p7' and 'foto' not in cria['avatar'] and cria['avatar']['cima'] == 'camiseta', 'entrar: o avatar vai sem a foto')
        check(a.locator('#tm470 h2 b').count() == 0, 'entrar: o apelido não vira código na tela')
        toca(a, 'cria')
        a.fill('[name=nome]', 'Amigos do Parque')
        a.click('form[data-tf=grupo] button.primary')
        ate(a, "document.querySelector('#a64title').textContent==='Amigos do Parque'")
        cod = a.inner_text('.cd470').strip()
        check(len(cod) == 9 and not a.evaluate(AUDIT), 'grupo: criado, com o código do convite à vista')
        a.evaluate("document.getElementById('a64dlg').close()")
        # publicar
        toca(a, 'publica')
        toca(a, 'treino')
        check(a.is_checked('[name=num]') and a.is_checked('[name=traco]') and not a.is_checked('[name=ritmo]') and 'Ritmo' not in a.inner_text('.pv470'), 'publicar: o ritmo vem desmarcado, e a prévia mostra só o marcado')
        check(not a.evaluate(AUDIT), 'publicar: acessível')
        a.fill('[name=texto]', 'Bom treino <img src=x>')
        a.click('form[data-tf=publicar] button.primary')
        ate(a, fechada + "&&document.querySelectorAll('.po470').length===1")
        corpo = next(c for u, c in S.chamadas if u.endswith('tm_publicar'))
        t = corpo['dados']['traco']
        check(set(corpo['dados']) == {'esporte', 'metros', 'segundos', 'traco'} and all(isinstance(v, int) and 0 <= v <= 1000 for v in t), 'publicar: saem só os campos marcados, e o desenho sem coordenadas')
        bruto = json.dumps([c for _, c in S.chamadas])
        check(not any(x in bruto for x in ('segredo', '-29.6', '-53.8', 'QUJD', '"hr"', 'Volta do parque')), 'privacidade: notas, batimentos, lugar, foto e nome do treino não saem do aparelho')
        check(a.locator('.po470 img').count() == 0 and a.locator('.po470 .tr470 polyline').count() >= 1 and a.locator('.po470 .cr470 path').count() > 3, 'feed: texto seguro, desenho e avatar')
        check(not a.evaluate(AUDIT) and a.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'feed: acessível e cabe em 320 px')
        # segunda pessoa
        c = abre(b)
        entra(c, 'Vitor')
        toca(c, 'entra')
        c.fill('[name=codigo]', 'ERRADO22')
        c.click('form[data-tf=convite] button.primary')
        ate(c, "document.getElementById('a64msg').textContent.includes('não funcionou')")
        c.fill('[name=codigo]', cod.lower())
        c.click('form[data-tf=convite] button.primary')
        ate(c, "document.querySelector('.jn470').innerText.includes('Amigos do Parque')")
        toca(c, 'entrar')
        ate(c, fechada + "&&document.querySelectorAll('.po470').length===1")
        check(True, 'convite: código errado avisa, e o certo mostra o grupo antes de entrar')
        toca(c, 'inc')
        toca(c, 'dar', '[data-v="1"]')
        ate(c, "document.querySelector('.in470').innerText.includes('1 incentivo')")
        check('Voou' in c.inner_text('.in470'), 'incentivo: aparece na hora')
        # semana
        toca(c, 'parte', '[data-v=sem]')
        ate(c, "document.querySelector('#tm470').innerText.includes('Ninguém entrou')")
        check(not any(u.endswith('tm_dias') for u, _ in S.chamadas), 'ranking: sem ligar, os dias não são enviados')
        c.check('[data-tm=rank]')
        ate(c, "document.querySelector('.eu470')?.innerText.includes('10 pontos')")
        check(not c.evaluate(AUDIT), 'ranking: 10 pontos pelo dia de hoje, tela acessível')
        # denúncia e conferência
        toca(c, 'parte', '[data-v=pub]')
        ate(c, "document.querySelector('.po470')")
        toca(c, 'mais')
        check(not c.evaluate(AUDIT), 'denunciar: acessível')
        toca(c, 'den', '[data-v=spam]')
        ate(c, "document.getElementById('a64title').textContent==='Denúncia enviada'&&!document.querySelector('.po470')")
        check(True, 'denunciar: some na hora')
        a.evaluate('TURMA470.puxa()')
        ate(a, "document.querySelector('[data-tm=ver]')")
        toca(a, 'ver')
        ate(a, "document.querySelector('.dn470')")
        check(a.locator('[data-tm=mantem]').count() == 0 and 'não decidir sobre ela' in a.inner_text('.dn470'), 'conferir: quem cuida não decide sobre a própria publicação')
        a.evaluate("document.getElementById('a64dlg').close()")
        # sem internet e sessão vencida
        S.fora = True
        toca(a, 'publica')
        toca(a, 'recado')
        a.fill('[name=texto]', 'Domingo tem longão')
        a.click('form[data-tf=publicar] button.primary')
        ate(a, "document.getElementById('a64msg').textContent.includes('Sem conexão')")
        check(a.input_value('[name=texto]') == 'Domingo tem longão', 'sem internet: avisa e mantém o texto')
        S.fora = False
        S.derruba()
        a.click('form[data-tf=publicar] button.primary')
        ate(a, fechada + "&&document.querySelector('.po470').innerText.includes('Domingo tem longão')")
        check(True, 'sessão vencida: o app reabre a conta sozinho com o código guardado')
        # celular novo
        a.evaluate("NAV90.go('inicio')")
        toca(a, 'conta')
        conta = a.inner_text('.cd470').strip()
        a.evaluate("document.getElementById('a64dlg').close()")
        d = abre(b)
        turma(d)
        toca(d, 'volta')
        d.fill('[name=codigo]', conta)
        d.click('form[data-tf=recupera] button.primary')
        ate(d, fechada + "&&document.querySelectorAll('.po470').length===2")
        a.evaluate('TURMA470.puxa()')
        ate(a, "document.querySelector('[data-tm=aqui]')")
        check('outro celular' in a.inner_text('#tm470'), 'celular novo: o código abre a conta, e o antigo avisa')
        toca(a, 'aqui')
        ate(a, "!document.querySelector('[data-tm=aqui]')&&document.querySelectorAll('.po470').length===2")
        check(True, 'celular novo: dá para voltar ao antigo')
        # cópia de segurança recusa conta malformada
        check(c.evaluate("(()=>{const s=JSON.parse(JSON.stringify(state));s.tu470={cod:'<img>'};try{validate(s);return false}catch{return true}})()"), 'cópia: conta malformada é recusada')
        # apagar
        toca(a, 'conta')
        a.aceita = False
        toca(a, 'apaga')
        check(a.evaluate('!!state.tu470'), 'apagar conta: pede confirmação')
        a.aceita = True
        toca(a, 'apaga')
        ate(a, "!state.tu470&&document.querySelector('[data-tm=quero]')")
        check(S.banco.sql("select count(*) from turma.pessoas where apelido like '%Marina%'") == '0' and a.evaluate("state.act64.acts.length===1"), 'apagar conta: some do servidor, e os treinos ficam no celular')
        c.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        c.evaluate("()=>[...document.querySelectorAll('button')].find(b=>/^Menu/.test(b.getAttribute('aria-label')||''))?.click()")
        c.locator('button', has_text='Meus dados').filter(visible=True).first.click()
        c.get_by_role('button', name='Apagar todos os dados').click()
        c.get_by_role('heading', name='Antes de começar').wait_for()  # o app recarrega: esperar pelo elemento, sem avaliar no meio da troca
        check(S.banco.sql("select count(*) from turma.pessoas where apelido = 'Vitor'") == '0', 'apagar todos os dados: a conta do servidor vai junto')
        check(not erros, 'sem erros de JavaScript' + (': ' + erros[0] if erros else ''))
        b.close()
    srv.shutdown()
