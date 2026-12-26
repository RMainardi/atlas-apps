# Regressões da rodada 1: cada bloco reproduz um defeito já corrigido, com dados fictícios.
# Executar após: python3 tools/build_web.py --repo dono/repositorio
# Um bloco que falha não impede os outros; o resumo lista todas as falhas.
import base64, datetime as dt, functools, http.server, json, os, re, subprocess, sys, tempfile, threading, time, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools/corridas'))
REPO = json.loads((ROOT / 'build-web/build-info.json').read_text(encoding='utf-8'))['repo']
CHROME = os.environ.get('ATLAS_CHROMIUM') or None
AUDIT = (ROOT / 'tests/a11y_audit.js').read_text(encoding='utf-8')
ok, falhas = 0, []
MEIO_DIA = dt.datetime.now(dt.timezone.utc).replace(hour=15, minute=0, second=0, microsecond=0)  # 12h em Brasília


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def print_tela(b):
    """Print de tela liberado, menos onde há dado de saúde, senha ou localização. O Android começa bloqueado."""
    c = b.new_context(viewport={'width': 390, 'height': 844}, geolocation={'latitude': -30.03, 'longitude': -51.2}, permissions=['geolocation'])
    c.add_init_script(GPS + ";window.__p=[];window.AtlasNative.secureScreen=v=>__p.push(v);")
    p = goto(c, SAUDE)
    p.wait_for_selector('#atlas-overlay h1')
    check(p.evaluate('!__p.includes(false)'), 'print: nada é liberado antes de o app abrir')
    begin(p)
    livre = lambda rotulo: (until(p, '__p.at(-1)===false&&!PRT116.sensivel()'), check(True, 'print: liberado em ' + rotulo))
    def preso(rotulo):
        p.evaluate('()=>new Promise(r=>setTimeout(r,0))')
        check(p.evaluate('__p.at(-1)===true'), 'print: bloqueado em ' + rotulo)
        p.wait_for_timeout(500)
        check(p.evaluate('__p.at(-1)===true'), f'print: {rotulo} continua bloqueado')
    fecha = "()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())"
    livre('Início, sem nenhum dado')
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-4e6,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*6*M,-53.8,t+i*2000,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Rua',src:'gps'});A64.saveAct(a);
      const q=JSON.parse(JSON.stringify(a));delete q.ll;Object.assign(q,{id:'hr1',name:'Relógio',src:'manual',start:'2026-01-05T07:00:00',hr:{avg:151,max:178,z:[1,2,3,4,5],n:9,fcmax:190}});
      mutate(s=>{s.act64.acts.push(q);s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});window.__rua=a.id;render()}""")
    for t in ('inicio', 'provas', 'treinos', 'voce'):
        p.evaluate('t=>NAV90.go(t)', t)
        for g in p.evaluate("[...document.querySelectorAll('#sg101 [data-s101]')].map(b=>b.dataset.s101)") or ['']:
            if g:
                p.click(f'[data-s101="{g}"]')
            livre(g or t)
    p.click('[data-s101="voce.reg"]')
    p.locator('.rt109 svg.a64-route').wait_for()
    # o trajeto do teste é uma reta: a miniatura inteira ocuparia a altura toda com 401 pontos
    check(p.evaluate("""()=>{const a=state.act64.acts.find(a=>a.id===__rua),M=1/111320,t=Date.now()-9e6,n=[...document.querySelectorAll('.rt109 polyline')].reduce((s,e)=>s+e.getAttribute('points').split(' ').length,0);
      const volta=A64.buildAct(Array.from({length:60},(_,i)=>[-29.7+i*3*M,-53.8,t+i*1000,50]),{sport:'run',name:'Curta',src:'gps'});
      return n===A64.semCasa(A64.unpackPts(a)).length&&n<320&&!document.querySelector('.rt109 circle')&&A64.miniSvg(volta)===''}"""), 'print: miniatura das listas sem o começo e o fim; trajeto curto vira o ícone do esporte')
    p.evaluate("()=>mutate(s=>{s.body71={list:[{id:'p1',at:localDay(new Date())+'T08:00',g:82300,src:'manual'}],prof:{h:178,sex:null,by:1985},goal:null,scale:null}})")
    p.click('[data-s101="voce.perfil"]')
    livre('Perfil, com peso guardado em outra parte')
    p.click('[data-s101="voce.evol"]')
    preso('Evolução, com o peso à mostra')
    p.click('[data-b71=hist]')
    preso('Peso e perfil')
    p.evaluate(fecha)
    p.evaluate("()=>NAV90.go('treinos')")
    livre('Treinos, ao sair do peso')
    p.evaluate("()=>document.querySelector('#a64more').click()")
    livre('Conectar relógio, importar ou registrar')
    p.evaluate(fecha)
    p.evaluate("()=>A64.detail('hr1')")
    preso('atividade com batimentos')
    p.evaluate(fecha)
    p.evaluate('()=>A64.detail(__rua)')
    preso('atividade com o trajeto completo')
    p.evaluate(fecha)
    livre('lista, ao fechar a atividade')
    for k, nome in (("document.querySelector('[data-c84=heat]').click()", 'mapa de calor'), ("document.getElementById('atlas4Export').click()", 'senha da cópia de segurança'), ("atlas4Show('import')", 'senha ao restaurar a cópia')):
        p.evaluate('()=>{' + k + '}')
        preso(nome)
        p.evaluate(fecha)
        livre(f'app, depois de {nome}')
    p.evaluate('()=>{LOC112.open()}')
    p.locator('#lo112 [data-l112=gps]').wait_for()
    livre('Onde treinar, antes de usar a localização')
    p.click('#lo112 [data-l112=gps]')
    until(p, "/em linha reta de você/.test(document.querySelector('.de112')?.textContent)")
    preso('Onde treinar, com distâncias a partir da pessoa')
    p.evaluate(fecha)
    p.evaluate("()=>{const e=document.createElement('button');e.dataset.a70='open';document.body.append(e);e.click();e.remove()}")
    preso('cinta cardíaca e zonas')
    p.evaluate(fecha)
    p.evaluate("()=>mutate(s=>{s.prof84.mods[0].obj='peso'})")
    p.evaluate("()=>NAV90.go('voce')")
    p.click('[data-s101="voce.perfil"]')
    until(p, "!document.querySelector('#prof84 [data-p84=cancel]')&&document.querySelector('#prof84 [data-p84=edit]')")  # ciclo 143: o formulário do primeiro uso fecha sozinho
    preso('perfil com objetivo de emagrecer')
    p.click('#prof84 [data-p84=edit]')
    p.select_option('#prof84 [data-p84=obj]', 'cond')
    livre('formulário do perfil com outro objetivo')
    p.select_option('#prof84 [data-p84=obj]', 'peso')
    preso('formulário do perfil com objetivo de emagrecer')
    p.click('#prof84 [data-p84=cancel]')
    p.evaluate("()=>{mutate(s=>{s.prof84.mods[0].obj='cond'});NAV90.go('treinos')}")
    livre('Treinos de novo')
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    livre('gravação sem cinta')
    p.evaluate('()=>HR69.onHr(148)')
    until(p, "document.querySelector('#a69hr .hr69')")
    preso('gravação com batimentos')
    p.evaluate("()=>{document.getElementById('a64dlg').close()}")
    livre('app, com a gravação ao fundo')
    p.evaluate('()=>{__p.length=0;atlasShell.onResume()}')
    until(p, '__p.at(-1)===false')
    check(True, 'print: ao voltar ao app, o Android recebe o estado de novo')
    p.evaluate('()=>{__p.length=0;atlas4Show("import");atlasShell.onResume()}')
    p.wait_for_timeout(500)
    check(p.evaluate('!__p.includes(false)'), 'print: voltar ao app em uma tela protegida não libera')
    check(p.evaluate("""()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());const o=document.querySelectorAll;document.querySelectorAll=()=>{throw Error('teste')};PRT116.ver();document.querySelectorAll=o;return PRT116.on()}"""), 'print: erro na verificação mantém o bloqueio')
    ms = p.evaluate('()=>{const t=performance.now();for(let i=0;i<200;i++)PRT116.sensivel();return (performance.now()-t)/200}')
    check(ms < 2, f'print: verificação leve ({ms:.2f} ms)')
    c.close()

    c = b.new_context(viewport={'width': 390, 'height': 844}, geolocation={'latitude': -30.03, 'longitude': -51.2}, permissions=['geolocation'])
    c.add_init_script("window.__p=[];")
    p = begin(goto(c, SAUDE))
    check(p.evaluate('!window.PRT116'), 'print: no navegador e em APK antigo, nada muda')
    c.close()
    java = (ROOT / 'app/src/main/java/br/com/atlasia/shell/MainActivity.java').read_text(encoding='utf-8')
    check(java.index('protect(true)') < java.index('new WebView(this)') and java.count('protect(false)') == 1 and '"saude".equals(BuildConfig.PRODUCT)) return;' in java[java.index('void secureScreen'):java.index('protect(false)')], 'print: Android começa bloqueado e só o RUN by MR libera')


def na_rua(b):
    """Letra grande, tela pequena, uma mão: na gravação os botões ficam à vista; nada sai da tela; o alvo de ritmo é legível."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    # como o Android com letra grande: aumenta o texto e deixa as outras medidas
    letra = """z=>{const T=[...document.querySelectorAll('body *')].filter(e=>!(e instanceof SVGElement)&&!e.dataset.z0),F=T.map(e=>parseFloat(getComputedStyle(e).fontSize));T.forEach((e,i)=>{e.dataset.z0=1;e.style.setProperty('font-size',F[i]*z+'px','important')})}"""
    p.evaluate("()=>mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'},{sp:'ride',obj:'cond',lvl:'ini'}]}})")
    ruim = {}
    for t, g in (('inicio', 'hoje'), ('inicio', 'ativ'), ('provas', ''), ('treinos', 'treinar'), ('treinos', 'desafios'), ('voce', 'reg')):
        p.evaluate('t=>NAV90.go(t)', t)
        if g:
            p.click(f'[data-s101="{t}.{g}"]')
        p.evaluate(letra, 1.3)
        w = p.evaluate("[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('main button')].filter(e=>e.checkVisibility()&&e.getBoundingClientRect().right>innerWidth+1&&!e.closest('.fo101')).map(e=>e.textContent.trim().slice(0,20)).slice(0,3)]")
        if w[0] > 0 or (t, g) == ('treinos', 'desafios') and w[1]:
            ruim[t + g] = w
    check(not ruim, f'rua: com letra 30% maior em 320px, nada alarga a tela {ruim}')
    p.evaluate("""()=>{const w=WO69.buildCustom({name:'Tiros',sport:'run',wu:15,rep:10,by:'time',v:60,rest:120,cd:10,pace:'4:30',zone:'3'});WO69.startWo({name:'Tiros',sport:'run',steps:w.steps},'',{});
      /* 3 s depois do aquecimento de 15 min: o primeiro tiro */const t0=Date.now()-903e3;A64.state().t0=t0;for(let i=0;i<301;i++)A64.feed([-29.7+i*8e-5,-53.8,t0+i*3000,50,5]);if(!document.getElementById('a64dlg').open)document.getElementById('a64rec').click()}""")
    until(p, "document.querySelector('#a64wo .pc70')")
    vista = "(()=>[...document.querySelectorAll('.a64-ctl button')].every(e=>{const r=e.getBoundingClientRect(),q=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return r.top>0&&r.bottom<=innerHeight&&r.height>=64&&e.contains(q)&&e.scrollWidth<=e.clientWidth+1}))()"
    check(p.evaluate(vista), 'rua: Pausar e Concluir à vista sem rolar, em tela de 320x640 com treino')
    acima = "['.wh69 b','.wh69 span','.pc70'].every(q=>document.querySelector('#a64wo '+q).getBoundingClientRect().bottom<=document.querySelector('.a64-ctl').getBoundingClientRect().top)"
    check(p.evaluate(acima), 'rua: etapa, tempo que falta e alvo aparecem acima dos botões')
    lum = "(()=>{const L=s=>{const v=s.match(/[\\d.]+/g).slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},e=document.querySelector('#a64wo .pc70');return (L(getComputedStyle(e).color)+.05)/(L(getComputedStyle(document.getElementById('a64dlg')).backgroundColor)+.05)})()"
    r = p.evaluate(lum)
    check(r >= 7, f'rua: alvo de ritmo com contraste alto na gravação ({r:.1f})')
    p.evaluate(letra, 1.6)
    check(p.evaluate(vista), 'rua: os botões continuam inteiros e à vista com letra 60% maior')
    p.evaluate("()=>{document.getElementById('a64dlg').scrollTop=99999}")
    check(p.evaluate("(()=>{const e=document.querySelector('#a64body .av69').getBoundingClientRect();return e.bottom<=innerHeight&&e.top>60})()"), 'rua: dá para rolar até o fim, sem os botões por cima do aviso')
    check(not p.evaluate(AUDIT), 'rua: gravação passa na auditoria')
    c.close()



def leitor_tela(b):
    """TalkBack: o foco não se perde quando a tela é redesenhada, os números são lidos com a medida e as mudanças são avisadas."""
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    fala = p.evaluate("['4:33 /km','1h20','30:01','1:05:30','6,60 km','28,5 km/h','1:00','4:50–5:10/km','—','2:05 /100 m'].map(A64.falar)")
    check(fala == ['4 minutos e 33 segundos por quilômetro', '1 hora e 20 minutos', '30 minutos e 1 segundo', '1 hora, 5 minutos e 30 segundos', '6,60 quilômetros', '28,5 quilômetros por hora', '1 minuto', '4 minutos e 50 segundos a 5 minutos e 10 segundos por quilômetro', 'sem dado', '2 minutos e 5 segundos a cada 100 metros'], f'leitor: ritmo e tempo não são lidos como hora do dia {fala}')
    p.evaluate("()=>{mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});const P=[],t0=Date.now()-864e5;for(let i=0;i<400;i++)P.push([-10+i*8e-5,-30,t0+i*3000,50,5]);A64.saveAct(A64.buildAct(P,{sport:'run',src:'gps'}));render()}")
    foco = "(()=>{const a=document.activeElement;return a===document.body?'':(a.getAttribute('aria-label')||a.textContent).trim()})()"
    toque = "q=>{const e=typeof q==='string'?[...document.querySelectorAll(q)].find(e=>e.checkVisibility()):q;e.focus();e.click()}"
    # Provas: salvar redesenha a lista inteira
    p.evaluate("NAV90.go('provas')")
    until(p, "[...document.querySelectorAll('[data-ra=fav]')].some(e=>e.checkVisibility())")
    nome = p.evaluate("[...document.querySelectorAll('.rcn81')].find(e=>e.checkVisibility()).textContent")
    p.evaluate(toque, '[data-ra=fav]')
    until(p, f"{foco}.startsWith('Salva: ')")
    check(p.evaluate(foco) == 'Salva: ' + nome and p.evaluate("document.activeElement.getAttribute('aria-pressed')") == 'true', 'leitor: depois de salvar, o foco continua no botão da mesma prova')
    check(p.evaluate("[...document.querySelectorAll('.rcn81')].every(e=>e.getAttribute('role')==='heading')&&!!document.querySelector('.rmh81 [role=heading]')"), 'leitor: dá para pular de prova em prova pelos títulos')
    p.evaluate(toque, '[data-mes]')
    p.wait_for_timeout(1200)
    check(p.evaluate("!!document.activeElement.dataset.mes"), 'leitor: escolher o mês logo depois de salvar não devolve o foco à prova')
    # dado novo chega bem depois do toque e a lista é recriada
    p.evaluate("()=>{const g=document.activeElement.parentElement;g.innerHTML=g.innerHTML}")
    until(p, "!!document.activeElement.dataset.mes")
    check(True, 'leitor: o foco volta também quando a tela muda sozinha')
    p.evaluate("NAV90.go('inicio');document.querySelector('[data-s101=\"inicio.ativ\"]').click()")
    rot = p.evaluate("document.querySelector('.a64-item').getAttribute('aria-label')")
    check('quilômetros' in rot and 'por quilômetro' in rot and 'Corrida' in rot, f'leitor: atividade da lista ({rot})')
    # Gravação
    p.evaluate("""()=>{const w=WO69.buildCustom({name:'Tiros',sport:'run',wu:5,rep:4,by:'time',v:600,rest:120,cd:10,pace:'5:00',zone:''});WO69.startWo({name:'Tiros',sport:'run',steps:w.steps},'',{});
      const t0=Date.now()-600e3;A64.state().t0=t0;for(let i=0;i<200;i++)A64.feed([-10+i*8e-5,-30,t0+i*3000,50,5]);if(!document.getElementById('a64dlg').open)document.getElementById('a64rec').click()}""")
    until(p, "document.querySelector('.a64-big[aria-label]')&&document.querySelector('[data-a69=skip]')")
    check(p.evaluate("/^Distância: [\\d,]+ quilômetros$/.test(document.querySelector('.a64-big').getAttribute('aria-label'))&&/por quilômetro$/.test(document.querySelector('.a64-grid4>div:nth-child(3)').getAttribute('aria-label'))"), 'leitor: distância e ritmo da gravação lidos inteiros')
    p.evaluate("()=>{window.__s=document.querySelector('[data-a69=skip]');__s.focus()}")
    p.wait_for_timeout(2600)
    check(p.evaluate("__s.isConnected&&document.activeElement===__s"), 'leitor: Pular etapa mantém o foco enquanto o tempo corre')
    check(p.evaluate("document.querySelector('.a64-finish').getAttribute('aria-label')") == 'Concluir gravação', 'leitor: concluir não pede para segurar')
    aviso = "(document.querySelector('#a64dlg>.lt119')||{}).textContent"
    p.evaluate(toque, '#a64pause')
    until(p, f"{aviso}==='Gravação pausada'")
    p.evaluate(toque, '#a64pause')
    until(p, f"{aviso}==='Gravação retomada'")
    check(True, 'leitor: pausar e continuar são avisados')
    p.evaluate(toque, '[data-a64=discard]')
    until(p, f"{aviso}==='Toque de novo para descartar'")
    check(p.evaluate("!!A64.state()"), 'leitor: o segundo toque para descartar é avisado antes')
    check(not p.evaluate(AUDIT), 'leitor: gravação passa na auditoria')
    # Concluir pelo TalkBack chega como clique sem toque na tela
    p.evaluate("document.querySelector('.a64-finish').click()")
    until(p, "!A64.state()&&document.querySelector('.a64-stats [role=img]')")
    check(p.evaluate("document.getElementById('a64dlg').getAttribute('aria-labelledby')==='a64title'&&/^Quilômetro 1: /.test(document.querySelector('.a64-split').getAttribute('aria-label'))"), 'leitor: conclui e lê as parciais por quilômetro')
    c.close()



def relatar(b):
    """Problema ou sugestão: a mensagem aparece inteira antes, só leva versão, Android, modelo e aba, e a pessoa escolhe por onde enviar."""
    c = b.new_context(viewport={'width': 360, 'height': 740})
    c.add_init_script(GPS + """;window.__env=[];Object.assign(window.AtlasNative,{shareText:(t,w)=>__env.push([t,w]),deviceInfo:()=>JSON.stringify({maker:'samsung',model:'SM-A075M\\nX',android:'14'})});""")
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{const P=[],t0=Date.now()-864e5;for(let i=0;i<400;i++)P.push([-10.1234+i*8e-5,-30.4321,t0+i*3000,50,5]);const a=A64.buildAct(P,{sport:'run',src:'gps'});a.name='Corrida secreta';A64.saveAct(a);render();NAV90.go('provas')}")
    p.click('.ft120')
    p.click('[data-r120=envia]')
    check(p.evaluate("__env.length===0&&document.activeElement.id==='tx120'&&document.getElementById('a64msg').textContent!==''"), 'relatar: mensagem vazia não é enviada')
    p.click('[data-r120=ideia]')
    p.fill('#tx120', 'Queria <b>mais</b> cor')
    v = p.evaluate("document.getElementById('pv120').textContent")
    ver = p.evaluate("JSON.parse(document.getElementById('atlas-config').textContent).versionName")
    check(v == f'RUN by MR: sugestão\n\nQueria <b>mais</b> cor\n\nApp: RUN by MR {ver}\nAndroid: 14\nAparelho: Samsung SM-A075M X\nAba aberta: Provas', f'relatar: a prévia mostra tudo, sem atividade nem lugar {v!r}')
    check(p.evaluate("getComputedStyle(document.querySelector('[data-r120=ideia]')).backgroundColor!==getComputedStyle(document.querySelector('[data-r120=duvida]')).backgroundColor"), 'relatar: o tipo escolhido fica marcado')
    check(not p.evaluate(AUDIT), 'relatar: passa na auditoria')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'relatar: cabe em 360px')
    p.click('[data-r120=envia]')
    check(p.evaluate("__env") == [[v, False]], 'relatar: envia só o que foi mostrado, e a pessoa escolhe o aplicativo')
    p.evaluate("()=>{window.open=(u,t)=>{__env.push([u,t])}}")
    p.click('[data-r120=mail]')
    import urllib.parse as up
    u = up.urlparse(p.evaluate("__env.pop()[0]"))
    q = up.parse_qs(u.query)
    conf = json.loads((ROOT / 'atlas.config.json').read_text(encoding='utf-8'))['privacyEmail']
    check((u.scheme, u.path) == ('mailto', conf) and q['subject'] == ['RUN by MR: sugestão'] and q['body'][0].replace('\r', '') == v, 'relatar: o e-mail sai para o contato do projeto, com o mesmo texto da prévia')
    check((ROOT / 'web/saude.html').read_text(encoding='utf-8').count(conf) == 0, 'relatar: o endereço fica em um só lugar, no atlas.config.json')
    p.uncheck('#ap120')
    p.click('[data-r120=envia]')
    check(p.evaluate("__env[1][0]") == 'RUN by MR: sugestão\n\nQueria <b>mais</b> cor', 'relatar: dá para enviar sem os dados do aparelho')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('#atlas-menu-btn')
    p.locator('.atlas-menu-item', has_text='Relatar problema ou sugestão').click()
    check(p.input_value('#tx120') == 'Queria <b>mais</b> cor', 'relatar: abre também pelo menu e mantém o que foi escrito')
    # aplicativo anterior, sem deviceInfo, e navegador que esconde o modelo
    r = p.evaluate("""()=>{delete AtlasNative.deviceInfo;const f=u=>{Object.defineProperty(navigator,'userAgent',{value:u,configurable:true});return RL120.aparelho()};return [f('Mozilla/5.0 (Linux; Android 14; SM-A075M Build/UP1A; wv) Chrome/140'),f('Mozilla/5.0 (Linux; Android 10; K) Chrome/140')]}""")
    check(r[0] == {'and': '14', 'mod': 'SM-A075M'} and r[1]['mod'] == '', f'relatar: modelo lido também no app anterior {r}')
    c.close()



def conjunto(b):
    """Revisão de conjunto: menos coisas ao mesmo tempo na tela, sem tirar nenhuma função."""
    c = b.new_context(viewport={'width': 360, 'height': 740})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('[data-s101=\"voce.reg\"]').click()}")
    check(p.evaluate("!document.getElementById('dash55').checkVisibility()&&document.getElementById('atlas-empty').checkVisibility()&&[...document.querySelectorAll('main button')].filter(e=>e.checkVisibility()&&/Registrar atividade/.test(e.textContent)).length===1"), 'conjunto: Registros vazio mostra um caminho só, sem zeros')
    p.evaluate("()=>{NAV90.go('inicio');document.querySelector('[data-s101=\"inicio.ativ\"]').click()}")
    check(p.evaluate("!document.getElementById('a64all').checkVisibility()"), 'conjunto: sem atividades, não oferece Ver tudo')
    p.evaluate("NAV90.go('provas')")
    until(p, "[...document.querySelectorAll('.rca81')].some(e=>e.checkVisibility())")
    r = p.evaluate("[...document.querySelectorAll('.rc81')].filter(e=>e.checkVisibility()).map(e=>[new Set([...e.querySelectorAll('.rca81 button')].map(x=>Math.round(x.getBoundingClientRect().top))).size,e.querySelectorAll('.rcf81').length,Math.max(...[...e.querySelectorAll('.rca81 button,.bt107')].map(x=>x.getBoundingClientRect().right))<=e.getBoundingClientRect().right])")
    check(r and all(x == [1, 1, True] for x in r), f'conjunto: botões da prova em uma linha só, dentro do cartão, e a fonte continua lá {[x for x in r if x != [1, 1, True]]}')
    p.click('#nav90 .rec90')
    check(p.evaluate("['a64voice','av91','vz117','ap93'].every(i=>document.getElementById(i)&&!document.getElementById(i).checkVisibility())&&document.getElementById('vq113').checkVisibility()"), 'conjunto: voz, pausa e água recolhidas; a hora de voltar continua à vista')
    check(p.inner_text('#oe121') == 'voz a cada km', 'conjunto: o grupo diz como está sem precisar abrir')
    p.click('#op121>summary')
    p.check('#ap93')
    p.select_option('#av91', '500')
    check(p.inner_text('#oe121') == 'voz a cada 500 m, pausa sozinho', 'conjunto: o resumo acompanha a escolha')
    p.uncheck('#a64voice')
    check(p.inner_text('#oe121') == 'sem voz, pausa sozinho', 'conjunto: o resumo avisa quando a voz está desligada')
    check(not p.evaluate(AUDIT), 'conjunto: Nova atividade passa na auditoria')
    ordem = "[...document.querySelectorAll('#a64body h3')].map(e=>e.textContent)"
    antes = p.evaluate("()=>{A64.resetNav();WO69.hub();return " + ordem + "}")
    depois = p.evaluate("()=>{mutate(s=>{s.wo69={custom:[{...WO69.buildCustom({name:'Tiros',sport:'run',wu:5,rep:4,by:'time',v:60,rest:60,cd:5,pace:'5:00',zone:''}),id:'x'}],plan:null}});A64.resetNav();WO69.hub();return " + ordem + "}")
    check(antes.index('Treinos prontos') < antes.index('Meus treinos') and depois.index('Meus treinos') < depois.index('Treinos prontos'), 'conjunto: quem montou treinos vê os seus primeiro')
    check(p.evaluate("['[data-a69=new]','[data-t114=cola]','[data-t114=semana]','[data-a73=pred]','[data-a69=voice]'].every(q=>document.querySelector('#a64body '+q))"), 'conjunto: nenhuma função saiu de Treinos e planos')
    # a volta na pista usa o processador: roda uma vez por abertura do app (e só aparece depois da primeira atividade)
    p.evaluate("()=>{const M=1/111320,t=Date.now()-864e5,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2500,50]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}))}")
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('inicio');document.querySelector('[data-s101=\"inicio.hoje\"]').click()}")
    until(p, "document.body.classList.contains('deu121')", 12)
    p.evaluate("()=>{NAV90.go('voce');NAV90.go('inicio')}")
    p.wait_for_timeout(200)
    check(p.evaluate("!document.getAnimations().some(a=>a.animationName==='lap89')"), 'conjunto: a animação da pista não recomeça a cada volta ao Início')
    c.close()



def widget(b):
    """Widget da tela inicial: só tempo, quantidade e próximo treino saem para o Android, e só quando há um widget."""
    c = b.new_context(viewport={'width': 360, 'height': 740})
    c.add_init_script("""window.__w={on:false,sent:[],pin:0,clear:0};window.AtlasWidget={supported:()=>true,active:()=>__w.on,canPin:()=>true,
      pin:()=>{__w.pin++;return true},update:j=>__w.sent.push(j),clear:()=>{__w.clear++}}""")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-4e6,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*6*M,-53.8,t+i*2000,50]);
      const o=A64.buildAct(L,{sport:'run',name:'Corrida secreta',src:'gps'});A64.saveAct(o);const q=JSON.parse(JSON.stringify(o));delete q.ll;
      const a=(id,n,min)=>({...q,id,src:'manual',start:shift(today(),-n)+'T07:00:00',moving:min*60,elapsed:min*60,hr:{avg:151,max:178,z:[1,2,3,4,5],n:9,fcmax:190}});
      mutate(s=>{const seg=(new Date().getDay()+6)%7;s.act64.acts=[a('w1',0,30),a('w2',seg,31),a('w3',seg+1,50)];
      s.wo69={custom:[],plan:{id:'5kr',start:today(),dow:[1,3,5],manual:{},skip:{}}}})}""")
    p.wait_for_timeout(1200)
    check(p.evaluate('__w.sent.length') == 0, 'widget: sem widget na tela inicial, nada é enviado ao Android')
    p.evaluate("()=>{__w.on=true;render()}")
    until(p, '__w.sent.length>0')
    r = json.loads(p.evaluate('__w.sent.at(-1)'))
    check(sorted(r) == ['dias', 'prox'] and all(sorted(d) == ['d', 'm', 'n', 's'] for d in r['dias']) and sorted(r['prox']) == ['d', 'n'], f'widget: só os campos combinados saem {r}')
    check(sum(d['s'] for d in r['dias']) == 61 * 60 and sum(d['n'] for d in r['dias']) == 2, 'widget: soma a semana desde a segunda-feira; o domingo anterior fica de fora')
    check(r['prox']['n'] == p.evaluate('WO69.planState(state).next.name') and not any(t in json.dumps(r) for t in ('secret', '151', '178', '2400', 'peso')), 'widget: próximo treino do plano, sem nome de atividade, batimentos nem distância')
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('[data-s101=\"voce.perfil\"]').click();document.getElementById('wg123').open=true}")
    check(p.evaluate("document.getElementById('wb123').hidden&&/já está/.test(document.getElementById('wt123').textContent)"), 'widget: com ele na tela inicial, o Perfil não oferece de novo')
    p.evaluate("()=>{__w.on=false;WG123.manda()}")
    until(p, "!document.getElementById('wb123').hidden")
    check('Quem pegar o seu celular pode ver' in p.inner_text('#wg123') and not p.evaluate(AUDIT), 'widget: o Perfil avisa o que fica à vista e passa na auditoria')
    p.evaluate("()=>{A64.show('Outra tela','<p>x</p>');location.hash='gravar'}")
    until(p, "document.getElementById('a64title')?.textContent==='Nova atividade'")
    check(p.evaluate("document.getElementById('a64dlg').open&&!A64.state()"), 'widget: Gravar abre a escolha mesmo com outra janela aberta, sem começar sozinho')
    p.evaluate("()=>{A64.show('Editar','<input id=\"zz\" value=\"a\">');document.getElementById('zz').value='texto novo';location.hash='gravar'}")
    p.wait_for_timeout(700)
    check(p.evaluate("document.getElementById('zz')?.value==='texto novo'"), 'widget: um texto ainda não salvo não se perde')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('[data-s101=\"voce.perfil\"]').click();document.getElementById('wg123').open=true}")
    p.click('#wb123')
    check(p.evaluate('__w.pin') == 1, 'widget: o botão pede ao Android para colocar')
    p.evaluate("()=>{__w.sent=[];__w.on=true}")  # a pergunta do Android não esconde a página: nenhum evento avisa que o widget entrou
    until(p, "__w.sent.length>0&&document.getElementById('wb123').hidden")
    check(p.evaluate('__w.sent.length') == 1, 'widget: assim que ele entra na tela inicial, recebe a semana sem reabrir o app')
    c.close()
    c = b.new_context(viewport={'width': 360, 'height': 740})
    p = begin(goto(c, SAUDE))
    p.wait_for_timeout(1000)
    check(p.locator('#wg123').count() == 0, 'widget: no navegador, o cartão não aparece')
    c.close()


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = f'http://127.0.0.1:{srv.server_address[1]}/'
SAUDE, FIN, PUB = 'site/web/saude.html', 'site/web/financas.html', 'build-web/public-site/'

# Serviço de GPS do Android simulado: os pontos sobrevivem ao fechamento da página.
GPS = """(()=>{const L=window.localStorage,K='__gps',S=()=>JSON.parse(L.getItem(K)||'{"run":false,"pts":[]}'),W=s=>L.setItem(K,JSON.stringify(s));window.__calls=[];
window.__push=a=>{const s=S();s.pts.push(...a);W(s)};window.__kill=()=>W({...S(),run:false});window.__gps=S;
window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},
gpsPermission:()=>'granted',gpsRequest:()=>{},gpsStart:()=>{W({...S(),run:true});window.__calls.push('start');return true},gpsStop:()=>W({...S(),run:false}),
gpsRunning:()=>S().run||S().pts.length>0,gpsAlive:()=>S().run,gpsPoints:f=>JSON.stringify(S().pts.slice(f)),gpsClear:()=>{W({run:false,pts:[]});window.__calls.push('clear')}}})();"""


def check(cond, label):
    global ok
    assert cond, label
    ok += 1
    print('OK', label)


def until(p, expr, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if p.evaluate('()=>{try{return !!(' + expr + ')}catch{return false}}'):
                return
        except Exception:
            pass
        time.sleep(.1)
    raise AssertionError('tempo esgotado: ' + expr)


def goto(c, path):
    p = c.new_page()
    p.set_default_timeout(8000)
    p.on('dialog', lambda d: d.accept())
    p.goto(B + path)
    return p


def begin(p):
    p.wait_for_selector('#atlas-overlay h1')
    for cb in p.locator('#atlas-overlay input[type=checkbox]').all():
        cb.check()
    p.get_by_role('button', name='Concordo e quero continuar').click()
    until(p, "typeof mutate==='function'")
    if p.locator('#atlas-overlay button', has_text='Começar').is_visible():  # o RUN by MR não mostra a tela de dicas
        p.locator('#atlas-overlay button', has_text='Começar').click()
    return p


def title(p):
    return p.locator('#atlas-overlay h1').inner_text()


def abas(b):
    c = b.new_context()
    row = "id=>mutate(s=>s.rows.push({id,title:id,type:'Despesa',category:'Outros',date:'2026-01-02',amount:1000,status:'pending'}))"
    a = begin(goto(c, FIN))
    a.evaluate(row, 'aba-A')
    a.evaluate('atlasShell.flush()')
    z = goto(c, FIN)
    until(z, "document.querySelector('#atlas-overlay h1')?.textContent.includes('outra aba')")
    check(z.evaluate("typeof mutate==='undefined'"), 'duas abas: a segunda não abre os dados sem confirmação')
    z.get_by_role('button', name='Usar nesta aba').click()
    until(z, "typeof mutate==='function'")
    until(a, "document.querySelector('#atlas-overlay h1').textContent==='Aberto em outra aba'")
    z.evaluate(row, 'aba-B')
    z.evaluate('atlasShell.flush()')
    a.evaluate(row, 'fora-de-hora')
    a.evaluate('atlasShell.flush()')
    z.reload()
    until(z, "typeof mutate==='function'")
    check(z.evaluate('state.rows.map(r=>r.title)') == ['aba-A', 'aba-B'], 'duas abas: nenhum registro é perdido')
    c.close()


def foco(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    p = goto(c, 'site/web/foco.html')
    p.wait_for_selector('#atlas-overlay h1')
    p.keyboard.press('Escape')
    check(title(p) == 'Antes de começar' and p.locator('#atlas-overlay').is_visible(), 'Esc não dispensa o consentimento')
    begin(p)
    p.focus('#atlas-menu-btn')
    p.keyboard.press('Enter')
    p.keyboard.press('Escape')
    check(p.locator('#atlas-overlay').is_hidden() and p.evaluate("document.activeElement.id") == 'atlas-menu-btn', 'menu: Esc fecha e devolve o foco ao ☰')
    p.locator('#atlas-tools .atlas-tbtn').first.click()
    p.wait_for_timeout(100)
    for tecla in ['Tab'] * 25 + ['Shift+Tab'] * 25:
        p.keyboard.press(tecla)
        assert p.evaluate("!!document.activeElement.closest('#atlas-sheet')"), 'folha: foco escapou com ' + tecla
    check(True, 'folha de ferramentas: Tab não sai do painel aberto')
    p.keyboard.press('Escape')
    p.evaluate("mutate(s=>s.rows.push({id:'t1',title:'Teste',date:today(),priority:'Normal',status:'pending'}))")
    p.locator('#rows .atlas-dots').first.click()
    p.keyboard.press('Escape')
    check(p.locator('#atlas-acts').is_hidden() and p.evaluate("document.activeElement.classList.contains('atlas-dots')"), 'ações "⋯": Esc devolve o foco')
    c.close()


def impressao(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    p = begin(goto(c, 'site/web/gestao.html'))
    p.evaluate("window.print=()=>{window.__pr=1}")
    p.click('#atlas-menu-btn')
    p.locator('#atlas-overlay button', has_text='Assinar documento').click()
    p.fill('#atlas-s-tit', 'Termo de teste')
    p.fill('#atlas-s-txt', 'Texto fictício.')
    p.fill('#atlas-s-nome', 'Pessoa Fictícia')
    q = p.locator('.atlas-pad').bounding_box()
    p.locator('.atlas-pad').scroll_into_view_if_needed()
    q = p.locator('.atlas-pad').bounding_box()
    p.mouse.move(q['x'] + 20, q['y'] + 20)
    p.mouse.down()
    p.mouse.move(q['x'] + 90, q['y'] + 40, steps=4)
    p.mouse.up()
    p.check('#atlas-s-ac')
    p.click('#atlas-s-go')
    p.wait_for_selector('#atlas-overlay .atlas-code')
    p.evaluate("()=>{const f=t=>[...document.querySelectorAll('#atlas-overlay button')].find(x=>x.textContent.startsWith(t)).click();f('Salvar PDF');setTimeout(()=>f('Fechar'),100)}")
    p.wait_for_timeout(1000)
    check(p.evaluate("window.__pr===1&&!document.body.classList.contains('atlas-locked')"), 'fechar logo depois de gerar o PDF não trava o app')
    c.close()


def escuro(b):
    for tema in ('dark', 'light'):
        c = b.new_context(viewport={'width': 320, 'height': 700}, color_scheme=tema)
        p = goto(c, SAUDE)
        p.wait_for_selector('#atlas-overlay h1')
        p.get_by_role('button', name='Concordo e quero continuar').click()
        r = p.evaluate(AUDIT)
        begin(p)
        p.click('#atlas-menu-btn')
        p.get_by_role('button', name='Meus dados').click()
        r += p.evaluate(AUDIT)
        r = [x for x in r if 'atlas-brand' not in x[1]]  # o filtro de brilho do tema escuro não entra no cálculo da auditoria
        check(not r, f'{tema}: consentimento com erro e Meus dados legíveis {json.dumps(r[:4], ensure_ascii=False)}')
        c.close()


def pontos(t0, n, de=0):
    return [[-29.68 + (de + i) * 6 / 111320, -53.8, t0 + i * 2000, 80, 4] for i in range(n)]


def gravar(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    return c, p


def gps_pausa(b):
    c, p = gravar(b)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    agora = int(time.time() * 1000)
    p.evaluate('a=>__push(a)', pontos(agora - 500000, 200))
    until(p, 'A64.state().pts.length===200')
    p.evaluate('A64.pauseRec()')
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(300)
    p.close()  # o Android fechou a tela durante a pausa; o serviço continua e registra a caminhada até o carro
    p = goto(c, SAUDE)
    until(p, "typeof A64!=='undefined'&&A64.state()")
    na_pausa = int(time.time() * 1000) + 50
    p.evaluate('a=>__push(a)', [[-29.6, -53.8, na_pausa + i * 100, 80, 4] for i in range(3)])
    p.wait_for_timeout(1700)
    check(p.evaluate('A64.state().paused&&A64.state().pts.length') == 200, 'gravação pausada: reabrir o app mantém o trajeto')
    check(p.evaluate('Date.now()-A64.state().pauseAt') > 500, 'gravação pausada: o tempo de pausa continua contando ao reabrir')
    p.evaluate('A64.pauseRec()')
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(300)
    p.reload()
    until(p, "typeof A64!=='undefined'&&A64.state()")
    p.wait_for_timeout(300)
    n = p.evaluate('A64.state().pts.length')
    check(n == 200, f'pontos captados durante a pausa não entram no trajeto ({n})')
    p.evaluate("A64.finishRec()")
    a = p.evaluate('state.act64.acts.at(-1)')
    check(a and abs(a['dist'] - 199 * 6) < 40, 'distância completa depois de pausar, fechar, reabrir e concluir')
    c.close()


def gps_recupera(b):
    c, p = gravar(b)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 300000, 100))
    until(p, 'A64.state().pts.length===100')
    p.evaluate('__kill()')
    p.reload()
    until(p, "typeof A64!=='undefined'&&A64.state()")
    check(p.evaluate("__calls.includes('start')&&!__calls.includes('clear')&&__gps().run"), 'gravação recuperada volta a registrar o GPS, sem apagar o trajeto')
    # falha ao salvar: a única cópia do trajeto não pode sumir
    r = p.evaluate("(()=>{const s=save;save=()=>{throw Error('sem espaço')};const r=A64.finishRec();save=s;return r})()")
    check('sem espaço' in r.get('error', '') and p.evaluate('__gps().pts.length===100&&A64.state()?.pts.length===100'), 'falha ao salvar mantém a gravação em pausa')
    check(p.evaluate("(()=>{const r=A64.finishRec();return !!r.a&&state.act64.acts.length===1&&__gps().pts.length===0})()"), 'na segunda tentativa a atividade é salva e o arquivo temporário é apagado')
    c.close()


def gps_pausa_automatica(b):
    c, p = gravar(b)
    p.evaluate("mutate(s=>{s.rua93={ap:true}})")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    t0 = int(time.time() * 1000) - 900000
    ida = pontos(t0, 60)
    parado = [[ida[-1][0], -53.8, ida[-1][2] + 2000 * (i + 1), 80, 4] for i in range(10)]
    p.evaluate('a=>__push(a)', ida + parado)
    until(p, 'A64.state().paused&&A64.state().auto93')
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(300)
    p.close()  # o Android fechou a tela no semáforo; a pessoa seguiu correndo com o serviço ligado
    p = goto(c, SAUDE)
    until(p, "document.querySelector('#atlas-menu-btn')||document.querySelector('#atlas-overlay')")
    p.close()
    c.add_init_script("if(!localStorage.getItem('__volta')){localStorage.setItem('__volta','1');__push(" + json.dumps(pontos(parado[-1][2] + 2000, 200, 60)) + ")}")
    p = goto(c, SAUDE)
    until(p, "typeof A64!=='undefined'&&A64.state()")
    p.wait_for_timeout(500)
    d = p.evaluate('A64.state().sum.dist')
    check(d > 1450, f'pausa automática: o trecho corrido com a tela fechada entra no trajeto ({round(d)} m)')
    ms = p.evaluate('A64.state().pausedMs')
    check(0 <= ms < 60000, f'pausa automática: só o tempo parado é descontado ({ms} ms)')
    c.close()


def gps_avisos(b):
    c, p = gravar(b)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 60000, 5))
    until(p, 'A64.state().pts.length===5')
    fim = "document.querySelector('#a64dlg [data-a64=finish]')"
    p.evaluate(fim + '.click()')
    check(p.evaluate("!!A64.state()&&/descartar/i.test(" + fim + ".textContent)"), 'trajeto curto: avisa antes de descartar')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 50000, 24, 5))
    until(p, 'A64.state().pts.length>25')
    p.evaluate("()=>{window.__s=save;save=()=>{throw Error('sem espaço')};" + fim + ".click()}")
    p.wait_for_timeout(500)
    check(p.locator('#a64msg').is_visible() and 'sem espaço' in p.inner_text('#a64msg'), 'falha ao salvar pelo botão Concluir: o aviso fica na tela')
    p.evaluate("()=>{save=window.__s;" + fim + ".click()}")
    until(p, 'state.act64.acts.length===1&&!A64.state()')
    check(True, 'depois do aviso, Concluir salva a atividade')
    c.close()


def abas_gravando(b):
    c = b.new_context()
    a = begin(goto(c, SAUDE))
    a.evaluate("A64.startRec('run')")
    a.evaluate('L=>L.forEach(A64.feed)', pontos(int(time.time() * 1000) - 60000, 5))
    z = goto(c, SAUDE)
    until(z, "document.querySelector('#atlas-overlay h1')?.textContent.includes('outra aba')")
    z.get_by_role('button', name='Usar nesta aba').click()
    until(z, "typeof A64!=='undefined'&&A64.state()")
    check(z.evaluate('A64.state().pts.length') == 5, 'troca de aba durante a gravação: nenhum ponto é perdido')
    until(a, "document.querySelector('#atlas-overlay h1').textContent==='Aberto em outra aba'")
    check(a.evaluate('!A64.state()'), 'troca de aba: a aba antiga para de gravar')
    a.get_by_role('button', name='Usar nesta aba').click(timeout=3000)
    until(a, "document.querySelector('#atlas-overlay h1')?.textContent==='Já aberto em outra aba'")
    check(True, 'troca de aba com gravação aberta: o botão da aba antiga responde')
    c.close()


def calendario(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    dia = (dt.date.today() + dt.timedelta(days=9)).isoformat()
    mau = '<img src=x onerror="window.__xss=1">'
    base = {'data': dia, 'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5], 'fonte': 'Teste'}
    corridas = {'versao': 1, 'atualizado': dia, 'corridas': [
        {**base, 'id': 'p1', 'nome': 'Prova Preço', 'preco': {'de': mau, 'moeda': 'BRL'}, 'verificado': mau},
        {**base, 'id': 'p2', 'nome': 'Prova Normal', 'preco': {'de': 90, 'ate': 120, 'moeda': 'BRL'}, 'verificado': dia},
        {**base, 'id': 'p3', 'nome': 'Prova Data Impossível', 'data': f'{dt.date.today().year + 1}-13-01'}]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json=corridas, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{const d=[...document.querySelectorAll('details')].find(d=>/Calendário/.test(d.querySelector('summary')?.textContent||''));d.open=true;d.dispatchEvent(new Event('toggle'))}")
    until(p, "document.querySelectorAll('.rc81').length>=2")
    p.wait_for_timeout(300)
    check(p.evaluate("!window.__xss&&!document.querySelector('.rc81 img')"), 'calendário: preço com HTML não executa código')
    txt = p.evaluate("[...document.querySelectorAll('.rc81')].map(x=>x.textContent).join(' ')")
    check('90,00' in txt and 'Prova Preço' in txt, 'calendário: prova com campo inválido continua listada e preço válido aparece')
    # filtro que não acha nada: oferece todas, e "Todas" continua valendo ao reabrir o app
    lista = "document.querySelectorAll('.rc81').length"
    def reabre():
        p.reload()
        until(p, "document.querySelector('#nav90 [data-t90=provas]')")
        p.locator('#nav90 [data-t90=provas]').click()
        until(p, "document.querySelector('#rl81 .rc81,#rl81 [data-todas81]')")  # o calendário já carregou
    p.locator('#nav90 [data-t90=provas]').click()
    for sair in ('[data-f90=todas]', '[data-todas81]', '#lf90 button'):
        p.locator('[data-f90=mais][aria-expanded=false]').click()
        p.select_option('#rfd81', '42')
        reabre()
        check(p.evaluate(lista) == 0 and 'Mostrar todas as provas' in p.locator('#rl81').inner_text() and not p.locator('#rmore81').is_visible(), 'calendário: filtro guardado sem resultado diz isso e oferece todas as provas')
        p.locator(sair).click()
        until(p, lista + '>=2')
        reabre()
        check(p.evaluate(lista) >= 2 and p.locator('[data-f90=todas]').get_attribute('aria-pressed') == 'true', f'calendário: depois de {sair}, as provas continuam lá ao reabrir o app')
    check(p.locator('#lf90').count() == 0, 'calendário: sem filtro, o botão Limpar filtros não aparece')
    p.set_viewport_size({'width': 320, 'height': 700})
    p.evaluate("()=>{const F=RUN81.F,r=RUN81.races()[0];Object.assign(F,{uf:r.uf,cid:r.cidade,dist:'42',q:'zzz',fav:true,med:true,mes:r.data.slice(0,7)});document.getElementById('rfq81').value='zzz';RUN81.keepF();RUN81.draw()}")
    until(p, "document.getElementById('lf90')")
    check('Nenhuma prova com filtro' in p.inner_text('#lf90') and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'calendário: com filtro, mostra quantas provas sobraram e o botão de limpar, sem abrir o painel')
    p.click('#lf90 button')
    until(p, lista + '>=2')
    r = p.evaluate("()=>({f:RUN81.F,g:JSON.parse(localStorage.getItem('atlas.corridas81.f')),q:document.getElementById('rfq81').value,a:document.activeElement.dataset.f90})")
    check(r['f'] == {'pais': 'BR', 'uf': '', 'cid': '', 'dist': '', 'q': '', 'fav': False, 'mes': '', 'raio': '', 'med': False, 'ab': False} and not r['g']['uf'] and r['q'] == '' and r['a'] == 'todas' and p.locator('#lf90').count() == 0, f'calendário: um toque limpa todos os filtros {r}')
    c.close()
    import coletar
    ruim = dict(corridas['corridas'][0])
    ruim.pop('verificado')
    try:
        coletar.validar(ruim)
        aceitou = True
    except AssertionError:
        aceitou = False
    coletar.validar(corridas['corridas'][1])
    check(not aceitou, 'coletor: recusa preço que não é número')


def situacao_inscricao(b):
    c = b.new_context(viewport={'width': 320, 'height': 800})
    dia = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
    base = {'data': dia(60), 'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5], 'fonte': 'Teste', 'site': 'https://example.com/prova'}
    f = {'origem': {'nome': 'Regulamento <b>x</b>', 'url': 'https://example.com/r.pdf'}, 'visto': dia(-1)}
    I = {'aberta': {'status': 'abertas', 'prazo': dia(9), **f}, 'hoje': {'prazo': dia(0)}, 'vencida': {'status': 'abertas', 'prazo': dia(-1)}, 'abre': {'abre': dia(5), 'prazo': dia(9)},
         'esgotada': {'status': 'esgotadas', 'prazo': dia(9)}, 'nada': None, 'ruim': {'prazo': '<img src=x onerror="window.__xss=1">'}}
    corridas = {'versao': 1, 'atualizado': dia(0), 'corridas': [{**base, 'id': k, 'nome': f'Prova {k}', **({'inscricao': v} if v else {})} for k, v in I.items()]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json=corridas, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('#nav90 [data-t90=provas]')")
    p.locator('#nav90 [data-t90=provas]').click()
    until(p, "document.querySelector('.rc81')")
    p.evaluate("()=>{while(!document.getElementById('rmore81').hidden)document.getElementById('rmore81').click()}")
    t = p.evaluate("Object.fromEntries([...document.querySelectorAll('.rc81')].map(x=>[x.dataset.r,x.querySelector('.rcs81').textContent+'|'+x.querySelector('[data-ra=go]').textContent]))")
    ddmm = lambda n: f'{dia(n)[8:]}/{dia(n)[5:7]}'
    check(t == {'aberta': f'Inscrições abertas até {ddmm(9)}|Inscrever-se', 'hoje': f'Inscrições até {ddmm(0)}|Inscrever-se', 'vencida': 'Inscrições encerradas|Ver site da prova', 'abre': f'Inscrições abrem em {ddmm(5)}|Inscrever-se',
                'esgotada': 'Inscrições esgotadas|Ver site da prova', 'nada': 'Situação da inscrição não informada|Inscrever-se', 'ruim': 'Situação da inscrição não informada|Inscrever-se'}, f'inscrição: mostra a situação certa em cada caso {t}')
    check(p.evaluate("([d])=>RUN81.sit(RUN81.races().find(r=>r.id==='aberta'),d).k==='no'", [dia(10)]), 'inscrição: encerra sozinha no dia seguinte ao prazo')
    d = p.locator('[data-r=aberta] details')
    d.locator('summary').click()
    check('Regulamento <b>x</b>' in d.inner_text() and 'enquanto houver vagas' in d.inner_text() and p.evaluate('!window.__xss'), 'inscrição: mostra a fonte e o dia em que foi vista, sem executar código')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'inscrição: cabe em 320px')
    p.locator('[data-f90=mais]').click()
    p.check('#rfa81')
    ids = p.evaluate("[...document.querySelectorAll('.rc81')].map(x=>x.dataset.r).sort()")
    check(ids == ['aberta', 'hoje'] and '2 provas com filtro' in p.inner_text('#lf90'), f'inscrição: o filtro deixa só as abertas {ids}')
    p.click('#lf90 button')
    check(not p.is_checked('#rfa81') and p.evaluate("!RUN81.F.ab&&!JSON.parse(localStorage.getItem('atlas.corridas81.f')).ab"), 'inscrição: Limpar filtros tira também o de abertas')
    c.close()


def valores_inscricao(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    hoje = dt.date.today()
    d = lambda n: (hoje + dt.timedelta(days=n)).isoformat()
    dm = lambda n: (hoje + dt.timedelta(days=n)).strftime('%d/%m')
    base = {'data': d(60), 'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5], 'fonte': 'Teste'}
    org = {'origem': {'nome': 'Regulamento', 'url': 'https://exemplo.com/r.pdf'}, 'visto': d(-1), 'moeda': 'BRL'}
    lote = lambda a, z: [{'fim': d(a), 'de': 200}, {'fim': d(z), 'de': 220, 'ate': 300}]
    provas = {'versao': 1, 'atualizado': d(0), 'corridas': [
        {**base, 'id': 'v1', 'nome': 'V1', 'preco': {**org, 'de': 200, 'taxa': True, 'lotes': lote(5, 30)}},
        {**base, 'id': 'v2', 'nome': 'V2', 'preco': {**org, 'de': 200, 'lotes': lote(-5, 30)}},
        {**base, 'id': 'v3', 'nome': 'V3', 'preco': {**org, 'de': 200, 'lotes': lote(-30, -5)}},
        {**base, 'id': 'v4', 'nome': 'V4', 'preco': {**org, 'gratis': True}},
        {**base, 'id': 'v5', 'nome': 'V5'},
        {**base, 'id': 'v6', 'nome': 'V6', 'preco': {'de': 80, 'moeda': 'BRL', 'lotes': [{'fim': 'x', 'de': 1}], 'origem': {'nome': 'x', 'url': 'javascript:1'}}}]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json=provas, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{const d=[...document.querySelectorAll('details')].find(d=>/Calendário/.test(d.querySelector('summary')?.textContent||''));d.open=true;d.dispatchEvent(new Event('toggle'))}")
    until(p, "document.querySelectorAll('.rc81').length>=5")
    p.evaluate("document.querySelector('#rmore81').click()")
    until(p, "document.querySelectorAll('.rc81').length>=6")
    t = {k: v.replace('\u00a0', ' ') for k, v in p.evaluate("Object.fromEntries([...document.querySelectorAll('.rc81')].map(x=>[x.dataset.r,x.querySelector('.rcp81').textContent]))").items()}
    check('Inscrição: R$ 200,00 + taxa do site' in t['v1'] and f'Lote até {dm(5)}. Depois: de R$ 220,00 a R$ 300,00' in t['v1'], 'valores: mostra o lote de hoje, a taxa e o próximo lote')
    check('de R$ 220,00 a R$ 300,00' in t['v2'] and '200,00' not in t['v2'], 'valores: o lote vira na data, sem baixar arquivo novo')
    check(t['v3'].startswith('Último valor divulgado') and 'terminou' in t['v3'], 'valores: prazo vencido não aparece como preço atual')
    check('gratuita' in t['v4'] and 'não encontrado' in t['v5'] and 'R$' not in t['v5'], 'valores: gratuita e sem valor encontrado, sem inventar preço')
    check('a partir de R$ 80,00' in t['v6'] and p.evaluate("!document.querySelector('.rc81[data-r=v6] .rci81 a')&&document.querySelector('.rc81[data-r=v1] .rci81 a').href==='https://exemplo.com/r.pdf'"), 'valores: fonte com link; lote e link inválidos são descartados')
    c.close()


def distancia(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    dia = (dt.date.today() + dt.timedelta(days=9)).isoformat()
    provas = [{'id': f'd{km}', 'nome': f'Prova a {km}', 'data': dia, 'pais': 'BR', 'uf': 'PR', 'cidade': 'Teste', 'paisNome': 'Brasil', 'dist': [5],
               'fonte': 'Teste', 'lat': round(-29.69 + km / 111.2, 4), 'lon': -53.8} for km in (200, 480, 680, 730)]
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json={'versao': 1, 'atualizado': dia, 'corridas': provas}, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    abre = "()=>{const d=[...document.querySelectorAll('details')].find(d=>/Calendário/.test(d.querySelector('summary')?.textContent||''));d.open=true;d.dispatchEvent(new Event('toggle'))}"
    p.evaluate(abre)
    until(p, "document.querySelectorAll('.rc81').length===4")
    p.evaluate("document.getElementById('rfoc81').click()")
    until(p, "[...document.querySelectorAll('#rou81 option')].some(o=>o.value==='RS')")
    p.evaluate("()=>{const q=i=>document.getElementById(i);q('rou81').value='RS';q('rou81').onchange();q('roc81').value='Santa Maria';q('ros81').click()}")
    for raio, n in (('300', 1), ('500', 2), ('700', 3)):
        p.evaluate("v=>{const e=document.getElementById('rfr81');e.value=v;e.dispatchEvent(new Event('change'))}", raio)
        achou = p.evaluate("[document.getElementById('rfr81').value,document.querySelectorAll('.rc81').length]")
        check(achou == [raio, n], f'distância de você: até {raio} km mostra {n} prova(s) {achou}')
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(200)
    p.reload()
    until(p, "document.getElementById('rfr81')")
    p.evaluate(abre)
    until(p, "document.querySelectorAll('.rc81').length===3")
    check(p.evaluate("document.getElementById('rfr81').value") == '700', 'distância de você: a escolha de 700 km é lembrada')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'distância de você: cabe em 320px')
    c.close()


# Android simulado sem a permissão do app: a localização só responde depois do pedido aceito.
GEO = """(()=>{let dada=false;const G=navigator.geolocation;window.__pedidos=0;
Object.defineProperty(navigator,'geolocation',{value:{watchPosition:()=>0,clearWatch(){},getCurrentPosition:(ok,no,o)=>dada?ok({coords:window.__onde}):setTimeout(()=>no({code:1}),0)}});
window.__onde={latitude:-29.7012,longitude:-53.8069};
window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},
gpsStart:()=>false,gpsStop:()=>{},gpsRunning:()=>false,gpsPoints:()=>'[]',gpsClear:()=>{},gpsPermission:()=>dada?'granted':'ask',
gpsRequest:()=>{window.__pedidos++;setTimeout(()=>{dada=!window.__nega;atlasShell.onGpsPermission(dada)},50)}}})();"""


def localizacao(b):
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script(GEO)
    p = begin(goto(c, SAUDE))
    toca = "()=>{const q=i=>document.getElementById(i);if(q('rfop81').hidden)q('rfoc81').click();q('rgeo81').click()}"
    p.evaluate("()=>{const d=[...document.querySelectorAll('details')].find(d=>/Calendário/.test(d.querySelector('summary')?.textContent||''));d.open=true;d.dispatchEvent(new Event('toggle'));window.__nega=true}")
    p.evaluate(toca)
    until(p, "/RUN by MR está sem permissão/.test(document.getElementById('rom81').textContent)")
    check(p.evaluate("__pedidos===1&&!document.getElementById('rgeo81').disabled"), 'usar minha localização: pede a permissão do app e explica se for negada')
    p.evaluate("()=>{window.__nega=false}")
    p.evaluate(toca)
    until(p, "document.getElementById('rfon81').textContent==='Partindo de Santa Maria (RS)'")
    check(p.evaluate("document.getElementById('rfop81').hidden&&!document.getElementById('rfr81').disabled"), 'usar minha localização: a cidade aparece sozinha, sem escolher o município')
    p.evaluate("()=>{window.__onde={latitude:48.85,longitude:2.35}}")
    p.evaluate(toca)
    until(p, "document.getElementById('rfon81').textContent==='Partindo de sua localização atual'")
    check(True, 'usar minha localização: fora do Brasil, não inventa uma cidade')
    c.close()


def abertura(b):
    c = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='no-preference')
    c.add_init_script("new MutationObserver(()=>{if(document.querySelector('#ab95.vai95.pod95'))window.__pod=1}).observe(document,{subtree:true,childList:true,attributes:true})")
    p = c.new_page()
    p.goto(B + SAUDE, wait_until='commit')
    until(p, "document.querySelector('#ab95 video')")
    check(p.evaluate("document.getElementById('ab95').getAttribute('aria-hidden')==='true'"), 'abertura: a corrida aparece e o leitor de tela não a anuncia')
    until(p, "document.querySelector('#atlas-overlay h1')&&!document.getElementById('ab95')", 14)
    check(p.evaluate('window.__pod') == 1, 'abertura: o vídeo toca até o pódio, e o logo aparece')
    check(True, 'abertura: some sozinha e dá lugar ao app')
    p.reload(wait_until='domcontentloaded')
    check(not p.evaluate("!!document.getElementById('ab95')"), 'abertura: não repete ao recarregar')
    c.close()
    c = b.new_context(reduced_motion='no-preference')
    p = c.new_page()
    p.goto(B + SAUDE, wait_until='domcontentloaded')
    until(p, "document.getElementById('ab95')")
    p.evaluate("()=>document.getElementById('ab95').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}))")
    p.wait_for_timeout(700)
    check(not p.evaluate("!!document.getElementById('ab95')"), 'abertura: um toque pula a corrida')
    c.close()
    c = b.new_context(reduced_motion='no-preference')
    c.route('**/abertura.webm', lambda r: r.abort())
    p = c.new_page()
    p.goto(B + SAUDE, wait_until='commit')
    until(p, "document.querySelector('#atlas-overlay h1')&&!document.getElementById('ab95')", 5)
    check(True, 'abertura: sem o vídeo, o app abre direto')
    c.close()
    for nome, op, ini in (('movimento reduzido no aparelho', {'reduced_motion': 'reduce'}, ''),
                          ('movimento desligado no app', {'reduced_motion': 'no-preference'}, "localStorage.setItem('atlas.abertura.off','1')"),
                          ('corrida em gravação', {'reduced_motion': 'no-preference'}, 'window.AtlasNative={gpsRunning:()=>true}')):
        c = b.new_context(**op)
        if ini:
            c.add_init_script(ini)
        p = c.new_page()
        p.goto(B + SAUDE, wait_until='domcontentloaded')
        check(not p.evaluate("!!document.getElementById('ab95')"), f'abertura: não aparece com {nome}')
        c.close()
    c = b.new_context(reduced_motion='no-preference')
    p = begin(goto(c, SAUDE))
    for mov, some in (('off', True), ('on', False)):
        p.evaluate("m=>{localStorage.setItem('atlas.mr.aparencia',JSON.stringify({bg:'nevoa',mode:'auto',mov:m}));return atlasShell.flush()}", mov)
        p.evaluate("sessionStorage.clear()")
        p.reload(wait_until='domcontentloaded')
        check(p.evaluate("!document.getElementById('ab95')") == some, f'abertura: respeita a escolha feita em Aparência ({mov})')
        until(p, "typeof mutate==='function'")
    c.close()


def som_abertura(b):
    """Som da corrida da abertura: acompanha a animação, para ao pular e respeita o silencioso e a escolha em Aparência."""
    espia = """window.__s=[];{const o=AudioScheduledSourceNode.prototype,f=o.start;for(const k of [OscillatorNode,AudioBufferSourceNode]){const g=k.prototype.start;k.prototype.start=function(...a){__s.push(performance.now());return g.apply(this,a)}}
      Object.defineProperty(AudioContext.prototype,'state',{get:()=>'running'});const c=AudioContext.prototype.close;AudioContext.prototype.close=function(){window.__fim=1;return c.call(this)}};"""
    nativo = "window.AtlasNative={gpsRunning:()=>false,soundOk:()=>%s};"
    for nome, ini, toca in (('no navegador que permite', '', True), ('com o celular liberado', nativo % 'true', True), ('no silencioso, com música ou em ligação', nativo % 'false', False),
                            ('no APK antigo, que não sabe do silencioso', 'window.AtlasNative={gpsRunning:()=>false};', False), ('desligado em Aparência', "localStorage.setItem('atlas.abertura.mudo','1');", False)):
        c = b.new_context(reduced_motion='no-preference')
        c.add_init_script(espia + ini)
        p = c.new_page()
        p.goto(B + SAUDE, wait_until='commit')
        until(p, "document.getElementById('ab95')")
        until(p, "!document.getElementById('ab95')", 14)
        if toca:
            until(p, 'window.__fim')
        n = p.evaluate('__s.length')
        check(n > 15 if toca else n == 0, f'som da abertura: {"toca" if toca else "mudo"} {nome} ({n})')
        c.close()
    c = b.new_context(reduced_motion='no-preference')
    c.add_init_script(espia + "sessionStorage.setItem('tour170','1');")
    p = c.new_page()
    p.goto(B + SAUDE, wait_until='commit')
    until(p, '__s.length>3')
    p.evaluate("()=>{document.getElementById('ab95').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));window.__n=__s.length}")
    until(p, 'window.__fim')
    p.wait_for_timeout(2200)
    check(p.evaluate('__s.length===__n'), 'som da abertura: pular a corrida também para o som')
    begin(p)
    p.click('#apb89')
    p.click('#ap89 [data-ap=som][data-v=off]')
    check(p.evaluate("localStorage.getItem('atlas.abertura.mudo')") is None and p.get_attribute('#ap89 [data-ap=som][data-v=off]', 'aria-pressed') == 'true', 'som da abertura: a escolha aparece em Aparência')
    p.evaluate("()=>{sessionStorage.setItem('ab95','1');return atlasShell.flush()}")
    p.reload(wait_until='domcontentloaded')
    until(p, "typeof mutate==='function'")
    p.click('#apb89')
    check(p.get_attribute('#ap89 [data-ap=som][data-v=off]', 'aria-pressed') == 'true', 'som da abertura: a escolha continua depois de reabrir')
    p.evaluate("sessionStorage.clear()")
    p.reload(wait_until='commit')
    until(p, "document.getElementById('ab95')")
    until(p, "!document.getElementById('ab95')", 14)
    check(p.evaluate('__s.length') == 0, 'som da abertura: desligado, a próxima abertura fica muda')
    c.close()
    java = (ROOT / 'app/src/main/java/br/com/atlasia/shell/MainActivity.java').read_text(encoding='utf-8')
    check('setMediaPlaybackRequiresUserGesture(!"saude".equals(BuildConfig.PRODUCT))' in java and 'RINGER_MODE_NORMAL' in java and 'isMusicActive()' in java, 'som da abertura: o Android libera só no RUN by MR e confere o silencioso e a música')


def tour(b):
    """Tour da primeira vez: abre sozinho uma vez, começa pelo calendário de provas com dados de verdade e não atropela link nem gravação."""
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script("sessionStorage.removeItem('tour170')")
    fora = []
    c.on('request', lambda r: fora.append(r.url) if not r.url.startswith((B, 'data:', 'blob:')) else None)
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('#tour170[open]')")
    check(not fora, f'tour: não baixa nada da internet {fora[:2]}')
    check(p.evaluate("document.activeElement.id") == 'tt170' and p.locator('#tour170 .an170>div').count() == 12 and p.locator('#tour170 .an170 .v2').count() > 0 and re.search(r'\d+ provas nos próximos 12 meses, \d+ delas a até 150 km de Santa Maria', p.inner_text('#tour170')), 'tour: começa pelo ano inteiro do calendário e, sem cidade conhecida, usa Santa Maria')
    titulos = []
    for k in range(7):
        titulos.append(p.inner_text('#tt170'))
        until(p, "!document.getAnimations().some(a=>a.animationName==='en170')")
        ruim = p.evaluate(AUDIT)
        check(not ruim and p.evaluate("(()=>{const m=document.querySelector('.m170');return m.scrollWidth<=m.clientWidth})()"), f'tour: tela {k + 1} acessível e sem rolar para o lado {ruim or ""}')
        if k == 1:
            f = p.inner_text('#tour170 .fi170')
            check('Santa Maria' in f and all(x in f for x in ('Data', 'Onde', 'Distâncias', 'Inscrição', 'Percurso', 'Tempo', 'Resultado')) and 'perto de você' not in f, 'tour: prova de Santa Maria com tudo o que o app informa')
        if k == 2:
            check(p.locator('#tour170 .mp106').count() == 1 and p.locator('#tour170 .ev106').count() == 1, 'tour: mostra o percurso e as subidas de uma prova')
        if k < 6:
            p.click('[data-t170=vai]')
    check(len(set(titulos)) == 7, 'tour: sete telas diferentes')
    p.click('[data-t170=volta]')
    check(p.inner_text('#tt170') == titulos[5], 'tour: dá para voltar')
    p.keyboard.press('ArrowRight')
    p.click('[data-t170=provas]')
    until(p, "document.body.dataset.t==='provas'&&!document.querySelector('dialog[open]')")
    check(True, 'tour: o último botão leva ao calendário de provas')
    p.evaluate("()=>{sessionStorage.clear();sessionStorage.setItem('ab95','1');return atlasShell.flush()}")
    p.reload()
    until(p, "window.TOUR170&&document.getElementById('nav90')")
    p.wait_for_timeout(1200)
    check(p.locator('#tour170[open]').count() == 0, 'tour: não abre de novo')
    p.click('#atlas-menu-btn')
    p.get_by_role('button', name='Conhecer o app').click()
    until(p, "document.querySelector('#tour170[open]')")
    p.click('[data-t170=pula]')
    check(p.locator('#tour170[open]').count() == 0, 'tour: volta pelo menu e pode ser pulado')
    # cidade escolhida no app: o exemplo é da região dela; sem prova por perto, vale a mais completa do Brasil
    for o, dentro, fora_ in (({'lat': -30.0318, 'lon': -51.2065, 'nome': 'Porto Alegre (RS)', 'uf': 'RS', 'cid': 'Porto Alegre'}, 'de você', 'Santa Maria'), ({'lat': 2.8235, 'lon': -60.6758, 'nome': 'Boa Vista (RR)', 'uf': 'RR', 'cid': 'Boa Vista'}, 'Inscrição', 'delas a até')):
        p.evaluate('async o=>{RUN81.setOrig(o);await TOUR170.abre()}', o)
        t = p.inner_text('#tour170 .m170')
        p.click('[data-t170=vai]')
        t += p.inner_text('#tour170 .m170')
        check(dentro in t and fora_ not in t and p.locator('#tour170 .fi170').count() == 1, f"tour: usa a cidade da pessoa ({o['nome']})")
        p.click('[data-t170=pula]')
    c.close()
    # sem o arquivo do calendário, o tour continua inteiro, só sem os desenhos
    c = b.new_context(viewport={'width': 320, 'height': 568})
    c.add_init_script("sessionStorage.removeItem('tour170')")
    c.route('**/corridas.json', lambda r: r.abort())
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('#tour170[open]')")
    check(p.locator('#tour170 .ar170').count() == 0 and 'Um calendário de provas' in p.inner_text('#tour170') and p.evaluate("()=>{document.querySelector('[data-t170=vai]').click();return document.querySelectorAll('#tour170 li').length>2}"), 'tour: funciona sem a cópia do calendário')
    c.close()
    c = b.new_context(viewport={'width': 320, 'height': 568}, reduced_motion='reduce')
    c.add_init_script("sessionStorage.removeItem('tour170')")
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('#tour170[open]')")
    p.evaluate("document.documentElement.classList.add('atlas-fs2')")
    until(p, "document.documentElement.classList.contains('est127')")
    for k in range(6):
        p.click('[data-t170=vai]')
        check(p.evaluate("(()=>{const m=document.querySelector('.m170');return m.scrollWidth<=m.clientWidth&&document.querySelector('.b170').getBoundingClientRect().bottom<=innerHeight+1})()"), f'tour: tela {k + 2} cabe em 320 px com texto Maior e movimento reduzido')
    check(p.locator('[data-t170=volta]').is_hidden(), 'tour: no celular pequeno, os botões da última tela não tapam o texto')
    c.close()
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script("sessionStorage.removeItem('tour170')")
    p = begin(goto(c, SAUDE + '#provas'))
    p.wait_for_timeout(1500)
    check(p.locator('#tour170[open]').count() == 0, 'tour: não atropela quem abriu por um atalho ou link')
    c.close()


HC = """(()=>{let dada=false;window.__lidos=[];const h=3600e3,t0=Date.now()-30*h;const r=(id,pkg,ini,min,x)=>({id,pkg,app:'App',type:33,title:'',start:t0+ini*h,end:t0+ini*h+min*60e3,off:-10800,...x});
window.__treinos=[r('g1','com.garmin.android.apps.connectmobile',0,30,{dist:5000,avg:150,max:171,moving:1750e3}),r('s1','com.strava',0.01,30,{dist:5010}),r('x1','com.sec.android.app.shealth',5,40,{type:45,title:'<img src=x onerror="window.__xss=1">'}),r('ruim','com.x',9,0.2,{})];
window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},
gpsStart:()=>false,gpsStop:()=>{},gpsRunning:()=>false,gpsPoints:()=>'[]',gpsClear:()=>{},gpsPermission:()=>'ask',gpsRequest:()=>{},
healthPermission:()=>window.__velho?'unavailable':dada?'granted':'ask',healthRequest:()=>setTimeout(()=>{dada=!window.__nega;atlasShell.onHealthPermission(dada)},30),
healthRead:f=>{window.__lidos.push(f);setTimeout(()=>atlasShell.onHealth(JSON.stringify({ok:true,list:window.__treinos})),30);return true}}})();"""


def relogio(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC)
    p = begin(goto(c, SAUDE))
    n = "(state.act64?.acts||[]).length"
    p.wait_for_timeout(1700)
    check(p.evaluate("__lidos.length===0&&" + n + "===0"), 'relógio: nada é lido antes de a pessoa conectar')
    abre = "()=>document.getElementById('a64more').click()"
    p.evaluate(abre)
    until(p, "document.querySelector('[data-h96=on]')")
    p.evaluate("()=>{window.__nega=true;document.querySelector('[data-h96=on]').click()}")
    until(p, "/Sem permissão/.test(document.getElementById('hcb96').textContent)")
    check(p.evaluate("__lidos.length===0"), 'relógio: permissão negada não lê nada e explica o que fazer')
    p.evaluate("()=>{window.__nega=false;document.querySelector('[data-h96=on]').click()}")
    until(p, n + "===2")
    a = p.evaluate("state.act64.acts.find(x=>x.hc==='Garmin')")
    check(a and a['dist'] == 5000 and a['moving'] == 1750 and a['hr']['avg'] == 150, f'relógio: corrida do Garmin entra com distância, tempo e batimentos {a and a["name"]}')
    check(p.evaluate("!state.act64.acts.some(x=>x.hc==='Strava')"), 'relógio: o mesmo treino vindo do Strava não entra duas vezes')
    check(p.evaluate("Date.now()-__lidos[0]<=30*864e5"), 'relógio: a primeira busca pega no máximo 30 dias')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth&&(document.getElementById("a64dlg").scrollWidth<=innerWidth)'), 'relógio: a tela cabe em 320px')
    for x in p.evaluate("state.act64.acts.map(a=>a.id)"):
        p.evaluate("id=>A64.detail(id)", x)
        p.wait_for_timeout(50)
    check(p.evaluate("!window.__xss&&!/NaN|undefined|Infinity/.test(document.getElementById('a64dlg').textContent)"), 'relógio: detalhe do treino abre sem erro e sem executar código do título')
    p.evaluate("()=>{const i=state.act64.acts.find(a=>a.hc==='Garmin').id;mutate(s=>{s.act64.acts=s.act64.acts.filter(a=>a.id!==i)})}")
    p.evaluate(abre)
    p.evaluate("()=>document.querySelector('[data-h96=now]').click()")
    until(p, "__lidos.length===2")
    p.wait_for_timeout(200)
    check(p.evaluate(n) == 1, 'relógio: treino apagado pela pessoa não volta')
    check(p.evaluate("(()=>{try{validate(JSON.parse(JSON.stringify(state)));return !JSON.stringify(state).includes('seen')}catch(e){return false}})()"), 'relógio: backup válido e sem o estado da ligação')
    p.evaluate("()=>{window.__treinos.push({...window.__treinos[0],id:'g2',start:Date.now()-5*3600e3,end:Date.now()-4.5*3600e3})}")
    p.evaluate("()=>{const r=Date.now;Date.now=()=>r()+6*60e3;atlasShell.onResume()}")
    until(p, n + "===2")
    check(True, 'relógio: treino novo entra sozinho ao voltar para o app')
    p.evaluate(abre)
    p.evaluate("()=>document.querySelector('[data-h96=off]').click()")
    k = p.evaluate("__lidos.length")
    p.evaluate("()=>{const r=Date.now;Date.now=()=>r()+60*60e3;atlasShell.onResume()}")
    p.wait_for_timeout(200)
    check(p.evaluate("__lidos.length") == k, 'relógio: desconectado, não lê mais')
    p.evaluate("()=>{window.__velho=true;HC96.card()}")
    check('Android 14' in p.evaluate("HC96.card()"), 'relógio: aparelho sem Health Connect recebe a explicação')
    c.close()


def forca(b):
    c = b.new_context(viewport={'width': 320, 'height': 640})
    c.add_init_script("window.__fala=[];window.AtlasNative=Object.assign(window.AtlasNative||{},{speak:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:v=>{window.__tela=v}});")
    p = begin(goto(c, SAUDE))
    n = "(state.act64?.acts||[]).length"
    until(p, "document.getElementById('fc97')")
    check(p.evaluate("Object.values(F97.EX).every(x=>x.how.length===3&&x.no&&x.ez&&x.up&&x.cue&&x.f.length===2&&x.f[0].n.length===x.f[1].n.length&&x.f.every(f=>f.n.concat(f.b||[]).every(l=>l.split(' ').every(q=>q.split(',').every(v=>+v>=0&&+v<=100)))))&&F97.CI.every(c=>c.ex.every(e=>F97.EX[e[0]]&&!!F97.EX[e[0]].side===!!e[2]))"), 'força: todo exercício tem passo a passo, figura completa e lados certos')
    check(p.evaluate("Object.values(F97.EX).every(x=>x.f[0].n.every((l,i)=>l.split(' ').length===x.f[1].n[i].split(' ').length)&&(x.f[0].b||[]).every((l,i)=>l.split(' ').length===x.f[1].b[i].split(' ').length))"), 'força: as duas posições de cada figura combinam')
    for k in p.evaluate("Object.keys(F97.EX)"):
        p.evaluate("k=>{const b=document.createElement('button');b.dataset.f97='ex';b.dataset.id=k;document.body.append(b);b.click();b.remove()}", k)
        assert p.evaluate("k=>document.getElementById('a64title').textContent===F97.EX[k].n&&document.getElementById('a64dlg').scrollWidth<=innerWidth", k), k
    check(True, 'força: a explicação de cada exercício abre e cabe em 320px')
    rel = "window.__d=0;if(!window.__n){window.__n=Date.now;Date.now=()=>__n()+(window.__d||0)}"
    p.evaluate("()=>{" + rel + "}")
    p.evaluate("()=>{F97.start(F97.CI[0])}")
    check(p.evaluate("document.getElementById('pl97').open&&__tela===true&&/Prepare-se/.test(__fala[__fala.length-1])&&/cadeira/.test(__fala[__fala.length-1])"), 'força: começa com preparo, voz e tela acesa')
    check(p.evaluate("(()=>{const d=document.getElementById('pl97');return d.scrollWidth<=innerWidth&&d.scrollHeight<=innerHeight+1&&[...d.querySelectorAll('button')].every(b=>b.offsetHeight>=44&&b.offsetWidth>=44)})()"), 'força: o treino cabe em 320x640, com botões grandes')
    p.evaluate("()=>{__d+=10500;F97.tick()}")
    check(p.evaluate("F97.state().L[F97.state().i].k") == 'work', 'força: passa sozinho do preparo para o exercício')
    p.evaluate("()=>document.querySelector('#pl97 [data-f97=pause]').click()")
    i = p.evaluate("F97.state().i")
    p.evaluate("()=>{__d+=600000;F97.tick()}")
    p.evaluate("()=>document.querySelector('#pl97 [data-f97=resume]').click()")
    p.evaluate("F97.tick()")
    check(p.evaluate("F97.state().i") == i and p.evaluate("F97.state().off>=600000"), 'força: pausado, o tempo não anda')
    p.evaluate("()=>document.querySelector('#pl97 [data-f97=halt]').click()")
    check('sem salvar' in p.inner_text('#pl97'), 'força: menos de um minuto avisa que não salva')
    p.evaluate("()=>document.querySelector('#pl97 [data-f97=end]').click()")
    check(p.evaluate("!document.getElementById('pl97').open&&__tela===false&&F97.state()===null") and p.evaluate(n) == 0, 'força: encerrar cedo não cria registro e libera a tela')
    p.evaluate("()=>{F97.start(F97.CI[0]);const b=k=>document.querySelector('#pl97 [data-f97='+k+']').click();b('halt');b('end');F97.start(F97.CI[0])}")
    p.wait_for_timeout(300)
    check(p.evaluate("F97.state()!==null&&document.getElementById('pl97').open"), 'força: começar outro treino logo após encerrar funciona')
    for _ in range(80):
        if not p.evaluate("()=>{if(!F97.state())return false;__d+=10000;F97.tick();return !!F97.state()}"):
            break
    a = p.evaluate("state.act64.acts[0]")
    prev = p.evaluate("F97.steps(F97.CI[0]).reduce((a,x)=>a+x.s,0)")
    check(p.evaluate(n) == 1 and a['sport'] == 'workout' and a['name'] == 'Força: Primeira força' and abs(a['moving'] - prev) <= 11, f"força: treino completo entra nas atividades uma vez ({a['moving']} s)")
    check(p.evaluate("(()=>{try{validate(JSON.parse(JSON.stringify(state)));return true}catch(e){return e.message}})()") is True and 'Falta 1' in p.evaluate("document.getElementById('fc97').textContent"), 'força: backup válido e contagem da semana atualizada')
    check(p.evaluate("(()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.state=()=>({});F97.start(F97.CI[0]);return F97.state()===null})()"), 'força: não começa por cima de uma gravação por GPS')
    c.close()


def volei(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC)
    p = begin(goto(c, SAUDE))
    until(p, "window.MOD84&&window.HC96")
    check(p.evaluate("['volley','bvolley'].every(k=>A64.SPORTS[k]&&A64.SPORTS[k].gps===false&&MOD84.objs(k).tec)"), 'vôlei: quadra e praia existem, com objetivos próprios')
    clica = "s=>{const b=[...document.querySelectorAll(s)].pop();if(!b)throw Error('sem '+s);b.click()}"
    todas = p.evaluate("Object.keys(A64.SPORTS)")
    for k in todas:
        p.evaluate(clica, f'[data-p84=tog][data-sp={k}]')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'vôlei: a escolha de modalidades cabe em 320px')
    check(p.evaluate("(()=>{const s=JSON.parse(JSON.stringify(state));s.prof84={at:'2026-12-22',mods:Object.keys(A64.SPORTS).map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))};try{validate(s);return true}catch(e){return e.message}})()") is True, f'vôlei: perfil com todas as {len(todas)} modalidades é aceito')
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-22',mods:[{sp:'volley',obj:'tec',lvl:'ini'}]}})")
    p.evaluate("()=>{const b=document.createElement('button');b.dataset.c84='tmr';document.body.append(b);b.click();b.remove()}")
    p.evaluate(clica, '[data-c84=go][data-sport=volley]')
    p.evaluate("()=>{const r=Date.now;Date.now=()=>r()+45*60e3}")
    p.evaluate(clica, '[data-c84=end]')
    p.evaluate(clica, '[data-c84=save]')
    a = p.evaluate("state.act64.acts[0]")
    check(a['sport'] == 'volley' and a['name'].startswith('Vôlei') and 2695 <= a['moving'] <= 2760, f"vôlei: o cronômetro registra o jogo ({a['name']}, {a['moving']} s)")
    check(p.evaluate("(()=>{try{validate(JSON.parse(JSON.stringify(state)));return !/NaN|undefined/.test(document.getElementById('a64dlg').textContent)}catch(e){return false}})()"), 'vôlei: detalhe abre certo e o backup é válido')
    p.evaluate("()=>{const t=Date.now()-20*3600e3;window.__treinos=[{...window.__treinos[0],id:'v1',type:52,title:'',dist:0,start:t,end:t+3600e3,moving:3600e3}];const n=window.AtlasNative.healthRead;document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('a64more').click()}")
    until(p, "document.querySelector('[data-h96=on]')")
    p.evaluate(clica, '[data-h96=on]')
    until(p, "state.act64.acts.some(x=>x.hc&&x.sport==='volley')")
    check(True, 'vôlei: jogo vindo do relógio entra como vôlei')
    c.close()




def esportes(b):
    """Basquete, tênis, beach tennis, futevôlei, handebol e lutas, com a lista curta e “Mais modalidades”."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC)
    p = begin(goto(c, SAUDE))
    until(p, "window.MOD84&&window.HC96")
    novos = ['basket', 'tennis', 'btennis', 'futevolei', 'handball', 'fight']
    check(p.evaluate("ks=>ks.every(k=>A64.SPORTS[k]&&A64.SPORTS[k].gps===false&&MOD84.objs(k).tec)&&MOD84.objs('workout').hiper&&!MOD84.objs('run').tec", novos), 'esportes: os seis novos existem, com objetivos próprios')
    vis = "k=>{const e=document.querySelector('[data-p84=tog][data-sp='+k+']');return !!e&&e.offsetParent!==null}"
    check(p.evaluate("document.querySelectorAll('#prof84 .pf84g:not([hidden]) [data-p84=tog]').length") == 9 and not p.evaluate(vis, 'basket'), 'esportes: a lista começa curta, com nove')
    p.click('[data-p84=mais]')
    check(all(p.evaluate(vis, k) for k in novos) and p.get_attribute('[data-p84=mais]', 'aria-expanded') == 'true', 'esportes: “Mais modalidades” mostra os outros')
    # os ícones entram no quadro seguinte ao toque: em computador lento é preciso esperar por eles
    sem = "[...document.querySelectorAll('#prof84 [data-p84=tog]')].filter(b=>!b.querySelector('svg.i88')).map(b=>b.dataset.sp)"
    until(p, sem + '.length===0')
    sem = p.evaluate(sem)
    check(sem == [], f'esportes: todos têm ícone {sem}')
    largos = p.evaluate("[...[...document.querySelectorAll('#prof84 [data-p84=tog]')].filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>[b.dataset.sp,b.scrollWidth,b.clientWidth]),...(document.documentElement.scrollWidth>innerWidth?[['página',document.documentElement.scrollWidth,innerWidth]]:[])]")
    check(largos == [], f'esportes: todos cabem em 320px {largos}')
    p.click('[data-p84=tog][data-sp=basket]')
    p.click('[data-p84=mais]')
    check(p.evaluate(vis, 'basket') and not p.evaluate(vis, 'tennis'), 'esportes: o escolhido continua à vista com a lista recolhida')
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-23',mods:[{sp:'basket',obj:'tec',lvl:'ini'}]}})")
    check(p.evaluate("!MOD84.show('run')&&MOD84.show('basket')"), 'esportes: com só basquete, o resto não aparece')
    p.click('#nav90 [data-t90=treinos]')
    until(p, "document.getElementById('esp101')")
    check('Basquete' in p.inner_text('#esp101') and 'arremesso' in p.inner_text('#esp101'), 'esportes: o cartão do basquete traz as dicas dele')
    p.evaluate("()=>{const t=Date.now()-20*3600e3,w=(id,type)=>({...window.__treinos[0],id,type,title:'',dist:0,start:t+type*1e6,end:t+type*1e6+1800e3,moving:1800e3});window.__treinos=[w('b',3),w('t',51),w('h',19),w('k',24),w('x',7)];document.getElementById('a64more')?.click()}")
    until(p, "document.querySelector('[data-h96=on]')")
    p.evaluate("()=>[...document.querySelectorAll('[data-h96=on]')].pop().click()")
    until(p, "state.act64.acts.filter(x=>x.hc).length===5")
    check(p.evaluate("state.act64.acts.filter(x=>x.hc).map(x=>x.sport).sort().join()") == 'basket,fight,fight,handball,tennis', 'esportes: treinos do relógio entram no esporte certo')
    c.close()



def maratona(b):
    """Plano de 42 km e corridas guiadas: estrutura, progressão, trava para iniciante e falas dentro do tempo."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "window.G91&&window.WO69&&window.MOD84")
    d = p.evaluate("()=>{const w=WO69.PLANS['42k'].weeks;return {n:w.length,tres:w.every(x=>x.length===3),l:w.map(x=>Math.round(x[2].steps[0].v/100)/10)}}")
    l = d['l']
    check(d['n'] == 18 and d['tres'] and l[-1] == 42.2, 'maratona: 18 semanas, 3 treinos, prova no fim')
    pico = [max(l[:i]) for i in range(1, 17)]
    check(max(l[:-1]) == 32 and l.index(32) == 14 and all(l[i] - pico[i - 1] <= 2 for i in range(1, 17)) and l[14] > l[15] > l[16], f'maratona: o longo sobe no máximo 2 km sobre o maior já feito e cai antes da prova ({l[:-1]})')
    dia = "(n=>{const x=new Date(Date.now()+n*864e5);return x.toISOString().slice(0,10)})"
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-23',mods:[{sp:'run',obj:'prova',lvl:'ini'}]}})")
    abre = "([n])=>{const r={id:'mfict',nome:'Maratona Fictícia',data:" + dia + "(n),dist:[42.2],cid:'X',uf:'SC'};RUN81.races=()=>[r];const b=document.createElement('button');b.dataset.r90='mfict';document.body.append(b);b.click();b.remove()}"
    p.evaluate(abre, [200])
    tela = "document.querySelector('dialog[open]').textContent"
    check('Primeiro, a meia maratona' in p.evaluate(tela) and p.locator('[data-p90=ok]').count() == 0, 'maratona: iniciante é orientado a fazer a meia antes')
    lista = "()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());const b=document.createElement('button');b.dataset.a69='pick';b.dataset.id='42k';(document.getElementById('a64body')||document.body).append(b);b.click();b.remove()}"
    p.evaluate(lista)
    check(p.locator('[data-a69=startplan]').count() == 0 and p.locator('[data-a69=pick][data-id="21k"]').count() == 1, 'maratona: na lista de planos, o iniciante também vai para a meia')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());mutate(s=>{s.prof84.mods[0].lvl='ama'})}")
    p.evaluate(lista)
    check(p.locator('[data-a69=startplan][data-id="42k"]').count() == 1, 'maratona: quem já treina consegue começar pela lista')
    p.evaluate("()=>document.querySelector('[data-a69=startplan]').click()")
    check(p.evaluate("!state.wo69?.plan&&/14 km/.test(document.getElementById('a64msg').textContent)&&!document.getElementById('b69').checked"), 'maratona: pela lista, sem o longo recente o plano não começa e a tela diz por quê')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate(abre, [200])
    check(p.evaluate("()=>{const t=document.createElement('div');const a=WO69.PLANS['42k'].who;return a.includes('14 km no último mês')}"), 'maratona: pede um longo recente antes de começar')
    check('Responda para criar o plano' in p.evaluate(tela) and p.locator('[data-p90=ok]').count() == 0, 'maratona: antes de criar, pergunta pelo longo do último mês')
    p.click('[data-p90=b][data-v="0"]')
    check('Primeiro, um longo de 14 km' in p.evaluate(tela) and p.locator('[data-p90=ok]').count() == 0, 'maratona: sem o longo, orienta e não cria o plano')
    p.click('[data-p90=b][data-v="1"]')
    check('avaliação médica' in p.evaluate(tela) and p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'maratona: avisa que pede base e avaliação médica')
    check(p.evaluate("(()=>{const a=[...document.querySelectorAll('dialog[open] .av69')].find(x=>x.textContent===WO69.AVISO),b=document.querySelector('[data-p90=ok]');return !!a&&!!(a.compareDocumentPosition(b)&4)})()"), 'segurança: ao criar o plano para uma prova, o aviso de parada vem antes do botão')
    p.evaluate("()=>document.querySelector('[data-p90=ok]').click()")
    until(p, "state.wo69?.plan?.id==='42k'")
    check(p.evaluate("(()=>{const s=JSON.parse(JSON.stringify(state));try{validate(s);return WO69.planState(s).tot}catch(e){return e.message}})()") in (52, 53, 54), 'maratona: plano criado, com até 54 treinos e backup válido')
    fim = p.evaluate("()=>{const o={};for(const id of Object.keys(WO69.PLANS).filter(x=>x!=='42k')){const s=JSON.parse(JSON.stringify(state));s.wo69.plan={...s.wo69.plan,id};const a=WO69.planState(s).all;delete s.wo69.plan.race;const b=WO69.planState(s).all;const m=x=>x.steps.reduce((t,q)=>t+(q.by==='dist'?q.v:q.v/60*150),0);o[id]=[a.length===b.length,a.every((x,i)=>x.key===b[i].key&&x.date===b[i].date),a.filter(x=>/^Prova/.test(x.name)).length,/^Prova/.test(b[b.length-1].name),m(a[a.length-1])<=m(b[b.length-1])*.75]}return o}")
    check(len(fim) == 6 and all(v == [True, True, 0, True, True] for v in fim.values()), f'planos: com prova marcada, ninguém corre a distância inteira na semana anterior; datas e chaves iguais {fim}')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # prova em cada dia da semana e várias combinações de dias de treino, criadas pela própria tela
    r = p.evaluate("""()=>{const D=864e5,iso=t=>new Date(t).toISOString().slice(0,10),km=x=>x.steps.reduce((t,q)=>t+(q.by==='dist'?q.v:0),0),o=[];
      for(let i=0;i<7;i++)for(const dow of [[2,4,6],[2,4,0],[5,6,0],[1,2,3]]){const data=iso(Date.now()+(200+i)*D),r={id:'d'+i,nome:'Prova',data,dist:[42.2]};RUN81.races=()=>[r];
        const f=R90.fit(r,42.2),s=JSON.parse(JSON.stringify(state));s.wo69={custom:[],plan:{id:'42k',start:f.start,dow,manual:{},skip:{},race:{id:r.id,nome:'Prova',data,km:42.2}}};validate(s);const ps=WO69.planState(s),L=ps.all.filter(x=>!x.skip),t=Date.parse(data),falta=x=>(t-Date.parse(x.date))/D,pico=ps.all.find(x=>/32 km/.test(x.name));
        o.push({wd:new Date(t).getUTCDay(),dow:dow.join(),np:f.np,pico:falta(pico),depois:L.filter(x=>falta(x)<0).length,prova:L.filter(x=>x.race).length,noDia:L.filter(x=>falta(x)===0&&!x.race).length,vespera:L.filter(x=>!x.race&&falta(x)>0&&falta(x)<=2&&x.name!=='Correr 12 min leve').length,ult:falta(L.at(-1)),max7:Math.max(0,...L.filter(x=>!x.race&&falta(x)<7).map(km))})}return o}""")
    check(len(r) == 28 and all(x['np'] == (x['wd'] in (4, 5, 6, 0)) for x in r), 'maratona: com prova de quinta a domingo, a última semana do plano é a da prova')
    ruins = [x for x in r if x['np'] and not (18 <= x['pico'] <= 25 and x['prova'] == 1 and x['ult'] == 0) or not x['np'] and x['prova'] != 0]
    check(ruins == [], f'maratona: o maior longo fica cerca de três semanas antes e o plano vai até a prova {ruins[:3]}')
    ruins = [x for x in r if x['depois'] or x['noDia'] or x['vespera'] or x['max7'] > 13000]
    check(ruins == [], f'maratona: nada depois da prova e só 12 minutos leves nos 2 dias antes dela {ruins[:3]}')
    dom = [x for x in r if x['wd'] == 0 and x['dow'] == '2,4,0'][0]
    check(dom['pico'] == 21, f'maratona: prova e longos no domingo dão exatamente 21 dias {dom}')
    # plano criado na versão anterior: mesmas datas, sem ganhar a prova no meio
    v = p.evaluate("""()=>{const s=JSON.parse(JSON.stringify(state)),d='2027-07-11';s.wo69={custom:[],plan:{id:'42k',start:'2027-03-01',dow:[2,4,0],manual:{},skip:{},race:{id:'v',nome:'V',data:d,km:42.2}}};const a=WO69.planState(s).all;return [a.at(-1).name,a.at(-1).date,a.some(x=>x.race)]}""")
    check(v == ['Longo 10 km, bem leve', '2027-07-04', False], f'maratona: plano já criado continua igual {v}')
    # na semana da prova: pausa e atraso não pulam a prova, e a corrida do dia conclui o plano
    v = p.evaluate("""()=>{const iso=n=>{const d=new Date();d.setDate(d.getDate()+n);const p2=x=>String(x).padStart(2,'0');return d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate())},s=JSON.parse(JSON.stringify(state)),q=n=>{const t=new Date(n+'T12:00:00');t.setDate(t.getDate()-(t.getDay()+6)%7-119);return t.toISOString().slice(0,10)};
      let d=iso(0),k=0;while(![4,5,6,0].includes(new Date(d+'T12:00:00').getDay()))d=iso(-(++k));s.wo69={custom:[],plan:{id:'42k',start:q(d),dow:[2,4,6],manual:{},skip:{},race:{id:'h',nome:'H',data:d,km:42.2}}};const f=()=>WO69.planState(s).all.at(-1);const o=[f().race,f().done];s.act64=s.act64||{acts:[]};s.act64.acts=[...(s.act64.acts||[]),{sport:'run',dist:42300,start:d+'T07:00:00'}];o.push(f().done);return o}""")
    check(v == [True, False, True], f'maratona: a corrida do dia da prova conclui o último item do plano {v}')
    p.evaluate("()=>{const b=document.createElement('button');b.dataset.a69='hub';document.body.append(b);b.click();b.remove()}")
    np = p.evaluate("(()=>{const x=WO69.planState(state).all.at(-1);return !!x.race})()")
    lido = p.evaluate(tela).replace('\u00a0', ' ')
    check(('Prova: maratona' in lido) == np and ('Longo 10 km, bem leve' in lido or 'Correr 12 min leve' in lido or np), 'planos: a lista das semanas mostra o fim certo do plano')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate("([n])=>{const r={id:'mf2',nome:'Prova Mista',data:" + dia + "(n),dist:[10,21.1,42.2],cid:'X',uf:'SC'};RUN81.races=()=>[r];const b=document.createElement('button');b.dataset.r90='mf2';document.body.append(b);b.click();b.remove()}", [200])
    check(p.locator('[data-p90=km][aria-pressed=true]').get_attribute('data-v') == '21.1', 'maratona: em prova com várias distâncias, ela não vem marcada')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    b = p.evaluate("()=>{const d=n=>{const t=new Date();t.setDate(t.getDate()-n);return t.toISOString().slice(0,10)+'T12:00:00'},f=(km,n,sp='run')=>!!WO69.BASE42({act64:{acts:[{sport:sp,dist:km*1000,start:d(n)}]}});return [f(14,5),f(13.6,20),f(12,5),f(16,40),f(30,5,'ride')]}")
    check(b == [True, True, False, False, False], f'maratona: reconhece o longo recente nas atividades {b}')
    p.evaluate(abre, [96])
    check('O tempo é curto' in p.evaluate(tela), 'maratona: faltando 13 semanas não dá para entrar no meio do plano')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate(abre, [40])
    check('O tempo é curto' in p.evaluate(tela), 'maratona: prova perto demais não gera plano')
    ruim = p.evaluate("()=>{const o=[];for(const g of G91.G){const fim={};for(const [e,t,f] of g.c){const x=g.st[e];if(!x||t>=x.v||t<=(fim[e]??0))o.push([g.id,e,t]);fim[e]=t;if(!f||f.length>170)o.push([g.id,'fala',f])}}return o}")
    check(ruim == [] and p.evaluate("G91.G.length===12&&new Set(G91.G.map(g=>g.id)).size===12"), f'guiadas: 12 corridas, com todas as falas dentro da etapa {ruim[:3]}')
    av = p.evaluate('WO69.AVISO')
    check('dor no peito' in av and 'procure atendimento' in av and p.evaluate("G91.G.every(g=>g.c.some(([e,t,f])=>e===0&&t<=60&&f===WO69.AVISO))"), 'segurança: toda corrida guiada fala o aviso de parada no primeiro minuto')
    fala = p.evaluate("G91.G.flatMap(g=>g.c.map(x=>x[2])).join(' ')")
    check('fique só na caminhada' not in fala and 'pare e caminhe' not in fala, 'segurança: nenhuma fala manda continuar com dor')
    ant = p.evaluate("""()=>{const o={};for(const [n,dias] of [['longe',6],['vespera',1]]){const s=JSON.parse(JSON.stringify(state)),pl={id:'42k',start:'2027-01-04',dow:[2,4,0],manual:{}};s.wo69={custom:[],plan:pl};const f=WO69.planState(s).all.at(-1).date;pl.race={id:'x',nome:'X',km:42.2,data:new Date(Date.parse(f)+dias*864e5).toISOString().slice(0,10)};o[n]=WO69.planState(s).all.at(-1).name}return o}""")
    check(ant == {'longe': 'Longo 10 km, bem leve', 'vespera': 'Correr 12 min leve'}, f'segurança: na véspera da prova o plano dá só 12 minutos leves ({ant})')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate("G91.adj&&document.querySelector('[data-g91=see]')?.click()")
    check(av in p.evaluate(tela), 'segurança: a tela da corrida guiada mostra o aviso de parada')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.click('#nav90 [data-t90=treinos]')
    until(p, "document.querySelectorAll('#gd91 [data-g91=see]').length===12")
    check(p.evaluate("[...document.querySelectorAll('#gd91 [data-g91=see]')].every(b=>b.querySelector('svg path'))&&/5 km/.test(document.getElementById('gd91').textContent)&&document.documentElement.scrollWidth<=innerWidth"), 'guiadas: as 12 aparecem com ícone e duração, em 320px')
    # aviso de parada nos treinos sem corrida guiada: na tela antes de começar e na voz, uma vez só
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.__f=[];window.AtlasNative=Object.assign(window.AtlasNative||{},{speak:t=>__f.push(t),vibrate:()=>{}})}")
    ve = "id=>{const b=document.createElement('button');b.dataset.a69='view';b.dataset.src='tpl';b.dataset.id=id;(document.getElementById('a64body')||document.body).append(b);b.click();b.remove();const a=[...document.querySelectorAll('dialog[open] .av69')].find(x=>x.textContent===WO69.AVISO),g=document.querySelector('dialog[open] [data-a69=gow]');return !!a&&!!g&&!!(a.compareDocumentPosition(g)&4)&&document.documentElement.scrollWidth<=innerWidth}"
    check(all(p.evaluate(ve, i) for i in p.evaluate("WO69.TPL.map(x=>x.id)")), 'segurança: todo treino avulso mostra o aviso de parada antes de começar')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # vai(s): coloca o treino em s segundos (etapa atual com t segundos) e conta os avisos falados
    vai = "([s,t])=>{const g=A64.state(),w=g.wo;g.t0=Date.now()-s*1000;g.pausedMs=0;w.st=s-t;WO69.advance(g);WO69.advance(g);return __f.filter(x=>x===WO69.AVISO).length}"
    x = p.evaluate("()=>{const x=WO69.planState(state).next;WO69.startWo(x,x.key,{indoor:true});const g=A64.state();WO69.advance(g);return !!g.wo.plan}")
    n = [p.evaluate(vai, [s, s]) for s in (0, 30, 41, 60, 300)]
    check(x and n == [0, 0, 1, 1, 1], f'segurança: treino do plano fala o aviso de parada uma vez, aos 40 segundos {n}')
    check(p.evaluate("JSON.parse(localStorage.getItem('atlas.rec64')).wo.av") == 1, 'segurança: gravação retomada não repete o aviso')
    solto = "()=>{const g=A64.state();g.wo={name:'Curto',steps:[1,2,3,4,5,6].map(()=>({k:'work',by:'time',v:%s,n:0,of:0})),indoor:true,i:0,laps:[],started:false,done:false};__f.length=0;g.t0=Date.now();WO69.advance(g)}"
    p.evaluate(solto % 60)
    n = [p.evaluate(vai, a) for a in ([45, 45], [62, 2])]
    check(n == [0, 1], f'segurança: o aviso espera a troca de etapa quando ela está perto {n}')
    p.evaluate(solto % 15)
    n = [p.evaluate(vai, a) for a in ([45, 5], [88, 5], [91, 5])]
    check(n == [0, 0, 1], f'segurança: com etapas muito curtas, o aviso sai até os 90 segundos {n}')
    p.evaluate("()=>{const g=A64.state();g.wo={...g.wo,gd:'x',av:undefined};__f.length=0}")
    check(p.evaluate(vai, [200, 5]) == 0, 'segurança: na corrida guiada o aviso não é falado em dobro')
    c.close()



def subidas(b):
    """Ritmo da prova com as subidas: fecha no tempo pedido, segura na subida, pode ser desligado e avisa a maior subida uma vez."""
    cal = json.loads((ROOT / 'data/corridas.json').read_text(encoding='utf-8'))
    c = b.new_context(viewport={'width': 320, 'height': 700}, permissions=['geolocation'], geolocation={'latitude': -23.5, 'longitude': -46.6})
    p = begin(goto(c, SAUDE))
    until(p, "window.DIA94&&window.PC106&&window.AG108")
    p.evaluate("d=>{const q=d.corridas.filter(r=>r.percurso);window.__p=q;RUN81.races=()=>q}", cal)
    f = p.evaluate("()=>{const L=[];for(let g=-15;g<=15;g++)L.push(DIA94.fator(g));return L}")
    check(f[15] == 1 and min(f) == f[6] and abs(f[6] - .88) < 1e-9 and all(f[i] < f[i + 1] for i in range(6, 30)) and f[0] < 1, 'subidas: subir custa mais, descer ajuda até um limite')
    r = p.evaluate("()=>window.__p.flatMap(r=>PC106.of(r).filter(q=>q.alt).map(q=>{const h=DIA94.relevo(q),t=Math.round(q.km*330),z=['','igual'].map(st=>{const T=DIA94.table({km:q.km,t,st,hl:h.hl});return [Math.abs(T[T.length-1].c-t)<.01,T.every((x,i)=>x.p>0&&(!i||x.c>T[i-1].c))]});return [r.nome,h.hl.length,h.f>1&&h.f<1.1,z.flat().every(Boolean)]}))")
    check(len(r) >= 5 and all(x[2] and x[3] for x in r), f'subidas: em todas as provas com altitude o tempo fecha exato {[x[0][:20] for x in r]}')
    x = p.evaluate("()=>{const q=PC106.of(window.__p.find(r=>r.nome.includes('Silvestre')))[0],h=DIA94.relevo(q),T=DIA94.table({km:15,t:4950,st:'igual',hl:h.hl});return T.map(x=>Math.round(x.p))}")
    check(len(x) == 15 and max(x) == x[13] and x[13] > 360 and min(x) == x[1] and x[1] < 310, f'subidas: São Silvestre segura na Brigadeiro (km 14) e solta na descida do começo {x}')
    abre = "(n=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());DIA94.openPlan(window.__p.find(r=>r.nome.includes(n)).id)})"
    p.evaluate(abre, 'Silvestre')
    p.fill('#t94', '1:22:30')
    tela = "document.querySelector('dialog[open]').textContent"
    t = p.evaluate(tela)
    check('Ritmo ajustado pelas subidas' in t and 'Estimativa' in t and 'sobe 35 m' in t and 'Esforço constante' in t, 'subidas: a tela explica o ajuste, mostra quanto sobe e diz que é estimativa')
    check(p.locator('#aga108').is_visible() is False and p.locator('.ag108 summary').is_visible(), 'subidas: prova de mais de 1 hora oferece água e gel')
    p.fill('#t94', '55:00')
    check(p.locator('.ag108 summary').is_hidden(), 'subidas: prova curta não oferece água e gel')
    p.fill('#t94', '1:22:30')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), 'subidas: a tela cabe em 320px')
    p.uncheck('#pl94')
    t = p.evaluate(tela)
    check('Ritmo ajustado' not in t and 'sobe 35 m' not in t and 'Ritmo constante' in t and p.input_value('#t94') == '1:22:30', 'subidas: dá para desligar e o tempo digitado continua')
    p.locator('[data-d94=save]').click()
    i = p.evaluate("window.__p.find(r=>r.nome.includes('Silvestre')).id")
    check(p.evaluate("i=>{const s=JSON.parse(JSON.stringify(state));validate(s);return s.dia94[i].pl===1}", i), 'subidas: a escolha fica guardada e o backup é válido')
    p.evaluate(abre, 'Silvestre')
    check(p.locator('#pl94').is_checked() is False, 'subidas: ao reabrir, continua desligado')
    p.fill('#t94', '1:22:30')
    p.check('#pl94')
    p.locator('[data-d94=save]').click()
    check(p.evaluate("i=>state.dia94?.[i]?.pl===undefined", i), 'subidas: ao ligar de novo, volta ao normal')
    p.evaluate(abre, 'Tokyo')
    p.fill('#t94', '3:50:00')
    t = p.evaluate(tela)
    check('Ainda não temos as subidas desta prova' in t and 'Ritmo ajustado' not in t and p.locator('#pl94').count() == 0, 'subidas: sem altitude confiável, a tabela é a de prova plana e a tela diz isso')
    p.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    r = p.evaluate("()=>[1,'x',null].map(v=>{const s=JSON.parse(JSON.stringify(state));s.dia94={a:{pl:v}};try{validate(s);return true}catch{return false}})")
    check(r == [True, False, False], 'subidas: backup com escolha inválida é recusado')
    # durante a prova: aviso da maior subida, uma vez só, e meta de cada km já ajustada
    falas = "window.__f=[];window.SpeechSynthesisUtterance=function(t){this.t=t};Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>window.__f.push(u.t),cancel(){},getVoices:()=>[]}})"
    p.evaluate(falas)
    p.evaluate("i=>{const r=window.__p.find(x=>x.id===i);RUN81.setMy(i,()=>({id:i,nome:r.nome,data:r.data,cidade:r.cidade,uf:r.uf||'',dist:r.dist,meta:{km:15,t:4950}}));DIA94.start(i)}", i)
    r = p.evaluate("()=>{const g=A64.state(),d=(k,s)=>{g.t0=Date.now()-s*1000;g.sum={dist:k*1000,moving:s,gain:0,splits:[]};A64.hooks.feed.forEach(f=>f(g,g.sum))},n=()=>window.__f.filter(x=>/maior subida/.test(x)).length,o=[!!g.dia94.hl,g.dia94.up];d(12,3960);o.push(n());d(12.6,4158);o.push(n());d(13,4290);d(13.4,4430);o.push(n());o.push(window.__f.find(x=>/maior subida/.test(x)));o.push(JSON.parse(localStorage.getItem('atlas.rec64')).dia94.us);return o}")
    check(r[0] and r[2:5] == [0, 1, 1] and 'cerca de 66 metros em 2,1 quil' in r[5] and 'caminhe' in r[5] and r[6] == 1, f'subidas: a voz avisa a maior subida uma vez, pouco antes {r[1:]}')
    c.close()


def agua(b):
    """Água e gel por voz: automático só em treino longo, conforme a sede, sem repetir, e gel só para quem liga."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    until(p, "window.AG108&&window.G91")
    x = p.evaluate("()=>[[0,39.9,40,59.9,60,80,120].map(m=>AG108.nA(m)),[14,15,45].map(m=>AG108.nA(m,'15')),AG108.nA(300,'n'),[39,40,80].map(m=>AG108.nG(m,'40')),AG108.nG(300)]")
    check(x == [[0, 0, 1, 1, 2, 3, 5], [0, 1, 3], 0, [0, 1, 2], 0], f'água: conta certa dos lembretes {x}')
    p.evaluate("window.__f=[];window.SpeechSynthesisUtterance=function(t){this.t=t};Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>window.__f.push(u.t),cancel(){},getVoices:()=>[]}})")
    p.evaluate("()=>A64.startRec('run','')")
    vai = "m=>{const g=A64.state();g.t0=Date.now()-m*60000;AG108.lembra(g);AG108.lembra(g);return window.__f.filter(x=>/sede|gel/.test(x)).length}"
    r = [p.evaluate(vai, m) for m in (10, 39, 41, 59, 61)]
    check('dor no peito' in p.evaluate("document.querySelector('dialog[open]').textContent"), 'gravação: o aviso de quando parar fica na tela')
    check(r == [0, 0, 1, 1, 2] and 'Está com sede?' in p.evaluate("window.__f.find(x=>/sede/.test(x))"), f'água: no automático, avisa aos 40 minutos e depois a cada 20, sem repetir {r}')
    check(p.evaluate("JSON.parse(localStorage.getItem('atlas.rec64')).ag108.a") == 2, 'água: os avisos já dados ficam guardados com a gravação')
    p.reload()
    until(p, "window.A64?.state()&&window.AG108")
    check(p.evaluate("A64.state().ag108?.a") == 2, 'água: gravação retomada não repete avisos já dados')
    p.evaluate("window.__f=[];window.SpeechSynthesisUtterance=function(t){this.t=t};Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>window.__f.push(u.t),cancel(){},getVoices:()=>[]}})")
    p.evaluate("()=>mutate(s=>{s.ag108={g:'40'}})")
    r = p.evaluate("()=>{const g=A64.state();window.__f=[];g.ag108={a:2,g:0};g.t0=Date.now()-81*60000;AG108.lembra(g);return window.__f}")
    check(len(r) == 1 and 'gel' in r[0] and 'água' in r[0], f'água: gel e água no mesmo minuto viram uma fala só {r}')
    r = p.evaluate("()=>{const g=A64.state();window.__f=[];g.paused=true;g.pauseAt=Date.now();g.t0=Date.now()-200*60000;AG108.lembra(g);return window.__f.length}")
    check(r == 0, 'água: em pausa, não fala')
    p.evaluate("()=>{A64.state().paused=false;document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    r = p.evaluate("()=>[{a:'15'},{g:'45',a:'n'},{},{a:'x'},{a:''},[],'x',{g:30}].map(v=>{const s=JSON.parse(JSON.stringify(state));s.ag108=v;try{validate(s);return true}catch{return false}})")
    check(r == [True, True, True, False, False, False, False, False], f'água: ajuste inválido no backup é recusado {r}')
    check(p.evaluate("()=>!/mesmo sem sede/.test(JSON.stringify(G91.G))"), 'água: nenhuma corrida guiada manda beber sem sede')
    c.close()
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE + '#gravar'))
    until(p, "document.querySelector('dialog[open] #a64title')?.textContent==='Nova atividade'")
    check(p.evaluate("location.hash===''&&!A64.state()"), 'atalho: abre a escolha da atividade depois dos termos e não começa a gravar sozinho')
    p.click('#op121>summary')
    p.locator('.ag108 summary').click()
    p.select_option('#aga108', '30')
    p.select_option('#agg108', '45')
    check(p.evaluate("state.ag108.a==='30'&&state.ag108.g==='45'") and 'água a cada 30 min, gel a cada 45 min' in p.locator('#agr108').inner_text(), 'água: a escolha fica guardada e aparece no resumo')
    check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), 'água: a tela cabe em 320px')
    p.select_option('#aga108', '')
    p.select_option('#agg108', '')
    check(p.evaluate("state.ag108===undefined"), 'água: voltar ao padrão não deixa resto')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());location.hash='#provas'}")
    until(p, "document.body.dataset.t==='provas'&&location.hash===''")
    p.evaluate("()=>{location.hash='#qualquer'}")
    p.wait_for_timeout(300)
    check(p.evaluate("!document.querySelector('dialog[open]')"), 'atalho: abre a aba Provas e ignora endereço desconhecido')
    c.close()


def recupera_prova(b):
    """Depois da prova: descanso e fase leve conforme a distância, só para quem correu, e a pessoa pode ocultar."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "window.AG108&&window.MOD84")
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-23',mods:[{sp:'run',obj:'prova',lvl:'ama'}]}})")
    check(p.evaluate("()=>[5,10,15,21.1,42.2,100].map(k=>AG108.FASE(k))") == [[1, 3], [2, 6], [3, 10], [3, 10], [7, 21], [7, 21]], 'recuperação: quanto maior a prova, mais dias')
    poe = """([n,km,correu])=>{const z=x=>String(x).padStart(2,'0'),d=new Date();d.setDate(d.getDate()-n);const i=`${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}`;
     mutate(s=>{delete s.dia94;delete s.my82;if(s.act64)s.act64.acts=[]});RUN81.setMy('fic',()=>({id:'fic',nome:'Prova <b>Fictícia</b>',data:i,cidade:'Cidade',uf:'RS',dist:[km]}));
     if(correu)A64.saveAct({id:'a'+n+'k'+km,sport:'run',name:'Prova',start:i+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:Math.round(km*1000),moving:Math.round(km*330),elapsed:Math.round(km*330),gain:0,splits:[],best:{}});document.querySelectorAll('dialog[open]').forEach(d=>d.close());AG108.paint();return document.getElementById('rec108')?.textContent||''}"""
    a = p.evaluate(poe, [1, 10, True])
    p.evaluate('render()')
    check('Dias de descanso depois da prova' in p.evaluate("document.getElementById('rit89').textContent"), 'recuperação: a missão do dia não manda treinar nos dias de descanso')
    l = p.evaluate(poe, [4, 10, True])
    check('Dia 1 de 6: descanso' in a and 'nada de corrida' in a and 'dor no peito' in a, 'recuperação: nos primeiros dias, descanso e aviso de saúde')
    check('Dia 4 de 6: só leve' in l and 'daqui a 3 dias' in l and 'são o mínimo' in l and 'procure atendimento' in l and p.locator('#rec108 [data-id=solta]').is_visible(), 'recuperação: depois, só leve, com corrida guiada para soltar')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'recuperação: cabe em 320px')
    v = [p.evaluate(poe, q) for q in ([7, 10, True], [0, 10, True], [3, 10, False], [21, 42.2, True], [22, 42.2, True])]
    check([bool(x) for x in v] == [False, False, False, True, False] and 'a partir de amanhã' in v[3], 'recuperação: some no fim do prazo e não aparece no dia da prova nem para quem não correu')
    p.evaluate(poe, [2, 21.1, True])
    p.locator('#rec108 [data-r108=x]').click()
    check(p.locator('#rec108').count() == 0 and p.evaluate("(()=>{validate(JSON.parse(JSON.stringify(state)));return state.dia94.fic.rv===1})()"), 'recuperação: a pessoa pode ocultar e o backup continua válido')
    p.evaluate("()=>{const z=x=>String(x).padStart(2,'0'),d=new Date();const i=n=>{const e=new Date(d);e.setDate(e.getDate()+n);return `${e.getFullYear()}-${z(e.getMonth()+1)}-${z(e.getDate())}`};mutate(s=>{delete s.dia94});/* pelo mesmo caminho da tela: dia da semana que já passou não vira atraso */WO69.comeca('10k',i(0),[1,3,5].map(k=>(d.getDay()+k)%7));AG108.paint()}")
    t = p.evaluate("document.getElementById('rec108')?.textContent||''")
    check('Seu plano marca' in t and p.locator('#rec108 [data-g91=adj]').count() == 1, f'recuperação: se o plano marca treino nesses dias, avisa e oferece ajustar {t[:200]}')
    c.close()


def percurso(b):
    """Percurso da prova: tudo pronto, com aviso de não oficial, sem consultar mapa nenhum e tolerante a dado estragado."""
    cal = json.loads((ROOT / 'data/corridas.json').read_text(encoding='utf-8'))
    ps = [(r, q) for r in cal['corridas'] for q in r.get('percurso', [])]
    check(len(ps) >= 4 and all(q['fonte'] and abs(q['medido'] / q['km'] - 1) <= .04 for _, q in ps), f'percurso: {len(ps)} no calendário, todos com fonte e com a distância conferida')
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "window.PC106&&window.RUN81")
    fora = []
    p.on('request', lambda q: fora.append(q.url) if not re.match(r'(http://(127\.0\.0\.1|localhost)|data:|blob:|https://raw\.githubusercontent\.com/' + REPO + r'/)', q.url) else None)
    p.evaluate("d=>{const q=JSON.parse(JSON.stringify(d.corridas.filter(r=>r.percurso)));window.__p=q;RUN81.races=()=>q}", cal)
    # a tela busca a prova pelo id na lista do app; aqui a lista é a do arquivo publicado
    n = p.evaluate("()=>window.__p.map(r=>[r.nome,PC106.of(r).length,PC106.of(r).every(q=>{const L=PC106.pts(q.ll);let s=0;for(let i=1;i<L.length;i++){const k=Math.PI/180,x=(L[i][1]-L[i-1][1])*k*Math.cos(L[i][0]*k),y=(L[i][0]-L[i-1][0])*k;s+=6371*Math.hypot(x,y)}return Math.abs(s/q.km-1)<.05})])")
    check(all(x[1] and x[2] for x in n), f'percurso: o app lê o traçado e mede a mesma distância {n}')
    for nome, tem in (('Silvestre', ('O caminho', 'Avenida Pacaembu', 'Maior subida', 'edição de 2025', 'pode mudar')), ('NB42K', ('Por onde passa', 'mapa divulgado', '21 km'))):
        i = p.evaluate("n=>window.__p.find(r=>r.nome.includes(n)).id", nome)
        p.evaluate("id=>PC106.open(id)", i)
        t = p.evaluate("document.querySelector('dialog[open]').textContent")
        check('não oficial' in t and all(x in t for x in tem) and 'OpenStreetMap' in t, f'percurso: {nome} mostra aviso, caminho e fontes')
        check(p.locator('.mp106 .l').count() == 1 and p.locator('.ev106 .l').count() == 1 and p.evaluate("document.documentElement.scrollWidth<=innerWidth&&(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), f'percurso: {nome} com mapa e subidas, cabendo em 320px')
    p.evaluate("n=>PC106.open(window.__p.find(r=>r.nome.includes(n)).id)", 'Internacional de Porto Alegre')
    t = p.evaluate("()=>{const d=document.querySelector('dialog[open]'),r=window.__p.find(r=>r.nome.includes('Internacional de Porto Alegre'));return [d.textContent,d.querySelectorAll('.ev106').length,PC106.gpx(r,PC106.of(r)[0]).includes('<ele>')]}")
    check('Ainda não temos uma medida confiável' in t[0] and 'Rua Siqueira Campos' in t[0] and t[1:] == [0, False], 'percurso: sem altitude confiável, mostra o caminho e diz que não tem as subidas')
    p.evaluate("n=>PC106.open(window.__p.find(r=>r.nome.includes(n)).id)", 'NB42K')
    p.locator('[data-p106=km][data-i="1"]').click()
    check('21' in p.locator('[data-p106=km][aria-pressed=true]').inner_text(), 'percurso: troca a distância')
    u = p.evaluate("()=>PC106.maps(PC106.of(window.__p.find(r=>r.nome.includes('Silvestre')))[0])")
    check(u.startswith('https://www.google.com/maps/dir/?api=1&travelmode=walking&origin=-23.5') and u.count('%7C') == 8, 'percurso: link do Google Maps só com os pontos da prova')
    g = p.evaluate("()=>{const r=window.__p.find(r=>r.nome.includes('Silvestre')),t=PC106.gpx({...r,nome:'A & <b>'},PC106.of(r)[0]),x=new DOMParser().parseFromString(t,'application/xml');return [!x.querySelector('parsererror'),x.querySelectorAll('trkpt').length,x.querySelector('trk>name').textContent]}")
    check(g[0] and g[1] > 50 and g[2] == 'A & <b> 15 km', f'percurso: arquivo GPX válido {g}')
    r = p.evaluate("()=>{const o=window.__p[0].percurso[0],f=x=>PC106.of({percurso:[{...o,...x}]}).length;return [f({}),f({ll:'<img src=x>'}),f({alt:['x',1]}),f({fonte:[{nome:'x',url:'javascript:alert(1)'}]}),f({km:-1}),PC106.of({percurso:'x'}).length,PC106.of({}).length]}")
    check(r == [1, 0, 0, 0, 0, 0, 0], f'percurso: dado estragado é descartado {r}')
    check(fora == [], f'percurso: nenhuma consulta a serviço de mapa {fora[:2]}')
    c.close()


def tempo(b):
    """Tempo no dia da prova: vem pronto no calendário, aparece na largada certa e o app nunca consulta serviço de previsão."""
    import datetime as D
    cal = json.loads((ROOT / 'data/corridas.json').read_text(encoding='utf-8'))
    m = next(r for r in cal['corridas'] if r['pais'] == 'BR' and r.get('uf') == 'RS')
    dia = lambda n: (D.date.today() + D.timedelta(days=n)).isoformat()
    em = D.datetime.now(D.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    base = {k: v for k, v in m.items() if k not in ('tempo', 'percurso', 'fim', 'hora')}
    hh = [[h, 14 + h, 15 + h * 1.3, 10 + h, .8 if 7 <= h < 10 else 0, 1, 'rainshowers_day' if 7 <= h < 10 else 'clearsky_day', 4.0] for h in range(24)]
    seis = [[3, 20, 20, 5, 0, 6, 'clearsky_night', None], [9, 26, 26, 8, 0, 6, 'fair_day', None], [15, 30, 30, 9, 2.5, 6, 'rain', None]]
    R = [{**base, 'id': 'perto', 'nome': 'Prova Perto', 'data': dia(3), 'hora': '07:30', 'tempo': {'em': em, 'h': hh}},
         {**base, 'id': 'semhora', 'nome': 'Prova Sem Hora', 'data': dia(8), 'tempo': {'em': em, 'h': seis}},
         {**base, 'id': 'longe', 'nome': 'Prova Longe', 'data': dia(30), 'hora': '08:00'},
         {**base, 'id': 'ruim', 'nome': 'Prova Ruim', 'data': dia(4), 'tempo': {'em': em, 'h': [[7, 20, 20, 5, 0, 1, '<img src=x onerror=alert(1)>', None]]}}]
    c = b.new_context(viewport={'width': 320, 'height': 700})
    pedidos, fora = [], []
    c.route('https://raw.githubusercontent.com/**', lambda q: (pedidos.append(q.request.url), q.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({**cal, 'corridas': R}))))
    c.on('request', lambda q: fora.append(q.url) if not re.match(r'(http://(127\.0\.0\.1|localhost)|data:|blob:|https://raw\.githubusercontent\.com/' + REPO + r'/)', q.url) else None)
    p = begin(goto(c, SAUDE))
    until(p, "window.TP107&&window.RUN81")
    p.wait_for_timeout(3200)
    check(pedidos == [], 'tempo: sem prova salva por perto, nada é baixado ao abrir o app')
    p.evaluate("d=>RUN81.setMy('perto',()=>({id:'perto',nome:'Prova Perto',data:d,cidade:'X',uf:'RS',dist:[5]}))", dia(3))
    p.evaluate("TP107.auto()")
    until(p, "RUN81.races().length===4")
    check(len(pedidos) == 1 and p.evaluate("document.getElementById('atlas-overlay').hidden"), 'tempo: com prova salva por perto, a previsão chega sozinha, também para quem passou pela tela de termos ou de senha')
    p.evaluate("RUN81.setMy('perto',()=>null)")
    pedidos.clear()
    p.evaluate("RUN81.load(true)")
    until(p, "RUN81.races().length===4")
    x = p.evaluate("()=>{const o=TP107.calc(RUN81.races().find(r=>r.id==='perto'));return [o.t0,o.t1,Math.round(o.mm*10)/10,o.de,o.ate,o.hora]}")
    check(x == [21.5, 23.5, 2.4, 7, 11, '07:30'], f'tempo: calcula a hora da largada entre duas horas da previsão {x}')
    p.evaluate("['perto','longe'].forEach(i=>RUN81.toggleFav(i))")
    t = p.evaluate("()=>{const f=i=>TP107.lista(RUN81.races().find(r=>r.id===i),true).replace(/<[^>]+>/g,'').trim();return ['perto','semhora','longe','ruim'].map(f)}")
    check('Na largada 22°, chuva' in t[0] and 'Às 7h 24°, sem chuva prevista' in t[1] and t[2] == 'Previsão do tempo: aparece 9 dias antes.' and t[3] == '', f'tempo: cartão da prova {t}')
    for i, tem in (('perto', ('Largada, 7h30', 'Às 9h30', '22°', '2,4 mm entre 7h e 11h', 'Pode chover', 'MET Norway', 'ainda pode mudar', 'ligue 192', 'dor no peito')), ('semhora', ('Às 7h', 'ainda não foi informado', 'Faltam 8 dias', 'protetor solar'))):
        p.evaluate("i=>TP107.open(i)", i)
        s = p.evaluate("document.querySelector('dialog[open]').textContent")
        check(all(k in s for k in tem) and p.evaluate("document.documentElement.scrollWidth<=innerWidth&&(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), f'tempo: folha da prova {i} completa e cabendo em 320px')
        p.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    d = p.evaluate("()=>{const f=x=>TP107.dicas({s0:20,s1:21,mm:0,w:5,uv:1,c:'cloudy',sol:false,a:7,b:9,...x}).join(' ');return [f({}),f({s1:33}),f({s1:28}),f({s0:8}),f({w:35}),f({c:'rainandthunder',mm:5}),f({uv:8}),f({s1:39}),f({s1:31.6}),f({s1:33,sol:true})]}")
    check(all(k in v for k, v in zip(('Tempo bom', 'considere não largar', 'conforme a sede', 'Frio', 'Vento forte', 'Espere 30 minutos', 'protetor', 'não correr', 'Calor forte', 'No sol direto'), d)) and 'Calor forte' not in d[7] and all('Tempo bom' not in x for x in d[1:]), 'tempo: conselho certo para calor, frio, vento, chuva e sol')
    d = p.evaluate("()=>{const o=RUN81.races().find(r=>r.id==='perto'),f=x=>!!TP107.of({...o,...x}),h=o.tempo.h;return [f({}),f({tempo:null}),f({tempo:{em:'ontem',h}}),f({tempo:{...o.tempo,h:[]}}),f({tempo:{...o.tempo,h:[[7,999,1,1,0,1,'rain',null]]}}),f({tempo:{...o.tempo,h:[h[3],h[2]]}}),f({data:'2020-01-01'}),!!TP107.calc({...o,tempo:{...o.tempo,h:h.slice(12)}})]}")
    check(d == [True] + [False] * 7, f'tempo: dado estragado, prova passada e largada fora das horas previstas não aparecem {d}')
    # semana da prova, no Início, e atualização sozinha ao abrir o app
    p.evaluate("()=>{const k='atlas.corridas81',c=JSON.parse(localStorage.getItem(k));c.at-=5*3600e3;localStorage.setItem(k,JSON.stringify(c))}")
    pedidos.clear()
    p.reload()
    until(p, "window.TP107&&RUN81.races().length===4", 12)
    check(len(pedidos) == 1, 'tempo: com prova salva por perto, o app atualiza a previsão sozinho ao abrir')
    p.evaluate("TP107.auto()")
    p.wait_for_timeout(400)
    check(len(pedidos) == 1 and fora == [], f'tempo: não repete o download nem consulta serviço de previsão {fora[:2]}')
    s = p.evaluate("TP107.semana('perto')")
    check('Na largada 22°' in s and '<img' not in s, 'tempo: resumo para a semana da prova')
    c.close()


def instalar(b):
    """Atualização dentro do app, com o instalador do Android simulado. O arquivo real só é conferido e instalado no aparelho."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC + """;window.__inst=[];window.__abriu=0;window.AtlasNative.updateCheck=()=>setTimeout(()=>atlasShell.onUpdate('1.0.0-beta.9999'),30);
      window.AtlasNative.updateInstall=v=>{window.__inst.push(v);if(!window.__livre)setTimeout(()=>atlasShell.onUpdateState('permissao',0),20)};window.AtlasNative.updateAllow=()=>{window.__abriu++};window.__apl=0;window.AtlasNative.updateApply=()=>{window.__apl++};""")
    p = begin(goto(c, SAUDE))
    txt = "document.querySelector('#a64body .bx98')?.textContent||''"
    until(p, "document.getElementById('upd98')")
    p.click('#upd98 [data-u98=open]')
    until(p, "document.querySelector('[data-u98=allow]')")
    check(p.evaluate("__inst.length===1&&__inst[0]==='1.0.0-beta.9999'&&__abriu===0"), 'atualizar: um toque começa, e explica a permissão antes de abrir o Android')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64body').getBoundingClientRect(),b=document.querySelector('.go98').getBoundingClientRect();return document.documentElement.scrollWidth<=innerWidth&&b.right<=innerWidth&&b.left>=0&&b.height>=44&&d.right<=innerWidth})()"), 'atualizar: a explicação cabe em 320px')
    p.evaluate("()=>atlasShell.onResume()")
    check(p.evaluate("__inst.length") == 1, 'atualizar: não insiste se a pessoa não tocou em Liberar')
    p.click('[data-u98=allow]')
    check(p.evaluate("__abriu") == 1, 'atualizar: Liberar abre a tela do Android')
    p.evaluate("()=>atlasShell.onResume()")
    until(p, "__inst.length===2&&document.querySelector('[data-u98=allow]')")
    p.evaluate("()=>atlasShell.onResume()")
    check(p.evaluate("__inst.length") == 2, 'atualizar: voltar sem liberar não entra em repetição')
    p.click('[data-u98=allow]')
    p.evaluate("()=>{window.__livre=true;atlasShell.onResume();atlasShell.onUpdateState('baixando',40)}")
    check(p.evaluate("__inst.length===3&&document.querySelector('.bx98 progress').value===40&&!document.querySelector('[data-u98=inst]')"), 'atualizar: depois de liberar continua sozinho e mostra o andamento')
    p.evaluate("()=>{window.__pr=document.querySelector('.bx98 progress');atlasShell.onUpdateState('baixando',80)}")
    check(p.evaluate("__pr.isConnected&&__pr.value===80"), 'atualizar: o andamento avança sem redesenhar a tela')
    p.evaluate("()=>atlasShell.onUpdateState('instalando',100)")
    check('vai fechar sozinho' in p.evaluate(txt), 'atualizar: avisa que o app vai fechar')
    p.evaluate("()=>atlasShell.onUpdateState('confirmar',100)")
    check('na tela do Android' in p.evaluate(txt) and 'fora dela' in p.evaluate(txt), 'atualizar: se o Android abrir a janela, explica onde tocar')
    ok = True
    for s, parte_ in (('cancelado', 'toque só em Atualizar'), ('interrompido', 'sem dizer o motivo'), ('bloqueado', 'Play Protect'), ('rede', 'internet'), ('espaco', 'espaço'), ('arquivo', 'descartado'), ('bloqueado', 'navegador'), ('erro', 'navegador')):
        p.evaluate("s=>atlasShell.onUpdateState(s,0)", s)
        ok = ok and parte_ in p.evaluate(txt) and p.evaluate("!!document.querySelector('[data-u98=inst]')&&document.querySelector('.nv98').href.endsWith('/atlas-saude.apk')")
    check(p.evaluate("!document.querySelector('.gx98')"), 'atualizar: a dica do Bloqueador automático só aparece em Galaxy')
    check(ok, 'atualizar: cada falha é explicada, com nova tentativa e o download pelo navegador')
    check(p.evaluate("(()=>{const L=e=>{const c=getComputedStyle(e),f=s=>{const v=s.match(/[\\d.]+/g).map(Number);if(v.length>3&&v[3]<1)return null;const k=v.slice(0,3).map(x=>(x/=255)<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*k[0]+.7152*k[1]+.0722*k[2]};const a=f(c.color),b=f(c.backgroundColor);return a===null||b===null?0:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};return L(document.querySelector('[data-u98=inst]'))>=4.5})()"), 'atualizar: o botão tem boa leitura no tema claro')
    p.evaluate("()=>atlasShell.onUpdateState('<img src=x>',5)")
    check(p.evaluate("!document.querySelector('.bx98 img')"), 'atualizar: estado desconhecido é ignorado')
    p.evaluate("()=>{window.__st=A64.state;A64.state=()=>({});document.querySelector('[data-u98=inst]').click()}")
    check('Termine e salve' in p.evaluate(txt) and p.evaluate("__inst.length") == 3, 'atualizar: não começa com atividade em andamento')
    p.evaluate("()=>{A64.state=__st;atlasShell.onUpdateState('permissao',0);document.querySelector('[data-u98=allow]').click()}")
    p.wait_for_timeout(900)
    p.reload()
    until(p, "window.__inst&&__inst.length===1&&document.querySelector('#a64body .bx98')")
    check(True, 'atualizar: se o Android fechar o app ao liberar, a atualização continua ao voltar')
    c.close()


def um_toque(b):
    """Um toque no ícone baixa e instala sem abrir outra tela do app; a tela só aparece quando a pessoa precisa fazer algo."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC + """;window.__inst=[];window.__apl=0;window.AtlasNative.updateCheck=()=>setTimeout(()=>atlasShell.onUpdate('1.0.0-beta.9999'),30);
      window.AtlasNative.updateInstall=v=>{window.__inst.push(v)};window.AtlasNative.updateApply=()=>{window.__apl++};""")
    p = begin(goto(c, SAUDE))
    until(p, "document.getElementById('up98')")
    est = "([s,n])=>atlasShell.onUpdateState(s,n)"
    aberto = "!!document.querySelector('dialog[open]')"
    p.click('#up98')
    check(p.evaluate("__inst.join()==='1.0.0-beta.9999'&&!!document.getElementById('ub98')") and not p.evaluate(aberto), 'um toque: o ícone já começa a baixar, sem abrir outra tela')
    p.evaluate(est, ['baixando', 40])
    r = p.evaluate("(()=>{const e=document.getElementById('ub98'),b=e.getBoundingClientRect(),n=document.getElementById('nav90').getBoundingClientRect();return {t:e.textContent,v:e.querySelector('progress').value,cabe:b.right<=innerWidth&&b.left>=0&&b.bottom<=n.top+1&&b.bottom>n.top-12}})()")
    check('40%' in r['t'] and r['v'] == 40 and r['cabe'], f'um toque: a faixa mostra o andamento acima da barra de baixo {r}')
    p.click('#up98')
    check(p.evaluate("__inst.length") == 1, 'um toque: tocar de novo não começa outro download')
    ruins = p.evaluate(AUDIT)
    check(not ruins, f'um toque: auditoria de acessibilidade {ruins}')
    p.evaluate(est, ['conferindo', 100])
    check(p.evaluate("__apl") == 0, 'um toque: não instala antes de conferir o arquivo')
    p.evaluate(est, ['pronto', 100])
    check(p.evaluate("__apl") == 1 and not p.evaluate(aberto), 'um toque: conferido, instala sozinho')
    p.evaluate(est, ['instalando', 100])
    check('fechar sozinho' in p.inner_text('#ub98') and not p.evaluate(aberto), 'um toque: avisa que o app vai fechar')
    p.evaluate(est, ['bloqueado', 0])
    check(p.evaluate(aberto) and p.locator('#ub98').count() == 0 and 'bloqueou' in p.inner_text('.bx98'), 'um toque: se o Android barrar, abre a explicação')
    # começou um treino durante o download: não instala
    p.evaluate("()=>{document.querySelector('dialog[open]').close()}")
    p.click('#up98')
    p.evaluate("()=>{window.__st=A64.state;A64.state=()=>({})}")
    p.evaluate(est, ['pronto', 100])
    p.evaluate("()=>{A64.state=window.__st}")
    check(p.evaluate("__inst.length===2&&__apl===1") and 'Termine e salve' in p.inner_text('.bx98'), 'um toque: treino iniciado durante o download não é interrompido')
    c.close()


def galaxy(b):
    """Em celular Samsung, uma instalação barrada explica o Bloqueador automático; falta de internet não."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 16; SM-A075M; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/140.0.0.0 Mobile Safari/537.36')
    c.add_init_script(HC + ";window.AtlasNative.updateCheck=()=>setTimeout(()=>atlasShell.onUpdate('1.0.0-beta.9999'),30);window.AtlasNative.updateInstall=()=>{};")
    p = begin(goto(c, SAUDE))
    until(p, "document.getElementById('upd98')")
    p.click('#upd98 [data-u98=open]')
    visto = [p.evaluate("s=>{atlasShell.onUpdateState(s,0);return !!document.querySelector('.bx98 .gx98')}", s) for s in ('cancelado', 'interrompido', 'bloqueado', 'erro', 'rede', 'espaco')]
    check(visto == [True] * 4 + [False] * 2, f'galaxy: o Bloqueador automático é explicado só quando a instalação é barrada {visto}')
    p.evaluate("()=>atlasShell.onUpdateState('interrompido',0)")
    check('ligue de novo' in p.inner_text('.gx98') and p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'galaxy: pede para religar a proteção e cabe em 320px')
    c.close()


def atualizacao(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(HC + ";window.__consultas=0;window.__pub='1.0.0-beta.9999';window.AtlasNative.updateCheck=()=>{window.__consultas++;setTimeout(()=>atlasShell.onUpdate(window.__pub),30)};")
    p = begin(goto(c, SAUDE))
    until(p, "window.U98")
    check(p.evaluate("U98.newer('1.0.0-beta.50','1.0.0-beta.9')&&U98.newer('1.0.0','1.0.0-beta.99')&&U98.newer('1.1.0-beta.1','1.0.0')&&!U98.newer('1.0.0-beta.50','1.0.0-beta.50')&&!U98.newer('1.0.0-beta.49','1.0.0-beta.50')&&!U98.newer('<img>','1.0.0')"), 'atualização: compara versões do jeito certo')
    until(p, "document.getElementById('upd98')&&document.getElementById('up98')")
    check('beta.9999' in p.inner_text('#upd98'), 'atualização: aviso e ícone aparecem quando há versão nova')
    check(p.evaluate("(()=>{const b=document.getElementById('up98').getBoundingClientRect(),m=document.getElementById('atlas-menu-btn').getBoundingClientRect();return document.documentElement.scrollWidth<=innerWidth&&b.width>=44&&b.height>=44&&b.left>=0&&m.right<=innerWidth})()"), 'atualização: o ícone cabe no topo em 320px')
    bate = "[['::before','bat98'],['::after','onda98'],['svg','bat98']].every(([k,n])=>{const e=document.getElementById('up98'),c=k==='svg'?getComputedStyle(e.querySelector('svg')):getComputedStyle(e,k);return c.animationName===(%s?n:'none')&&(!%s||c.animationIterationCount==='infinite')})"
    check(p.evaluate(bate % ('true', 'true')) and p.evaluate("getComputedStyle(document.getElementById('up98')).animationName") == 'none', 'atualização: o ícone bate como um coração e a área de toque fica parada')
    p.emulate_media(reduced_motion='reduce')
    check(p.evaluate(bate % ('false', 'false')), 'atualização: com movimento reduzido no aparelho, o ícone fica parado')
    p.emulate_media(reduced_motion='no-preference')
    p.evaluate("()=>{R89.setLook('mov','off');document.getElementById('ap89')?.close()}")
    check(p.evaluate(bate % ('false', 'false')), 'atualização: com o movimento desligado em Aparência, o ícone fica parado')
    p.evaluate("()=>{R89.setLook('mov','on');document.getElementById('ap89')?.close()}")
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-22',mods:[{sp:'run',obj:'saude',lvl:'ini'}]}})")
    vis = "id=>{const e=document.getElementById(id);return !!e&&e.offsetParent!==null}"
    check(p.evaluate(vis, 'upd98') and not p.evaluate(vis, 'fc97'), 'abas: no Início aparece o aviso, e não a força')
    p.click('#nav90 [data-t90=treinos]')
    check(p.evaluate(vis, 'gd91') and not p.evaluate(vis, 'upd98'), 'abas: em Treinos aparecem os treinos de corrida')
    p.click('.se101 [data-s101="treinos.forca"]')
    check(p.evaluate(vis, 'fc97') and not p.evaluate(vis, 'gd91'), 'abas: a força para quem corre tem a sua parte em Treinos')
    p.click('#nav90 [data-t90=inicio]')
    p.click('#up98')
    check(p.get_attribute('.go98', 'href') == f'https://github.com/{REPO}/releases/latest/download/atlas-saude.apk', 'atualização: o botão leva ao download oficial')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelector('[data-u98=later]').click()}")
    check(p.evaluate("!document.getElementById('upd98')&&!!document.getElementById('up98')"), 'atualização: “Depois” esconde o aviso e mantém o ícone')
    n = p.evaluate("__consultas")
    p.evaluate("()=>atlasShell.onResume()")
    check(p.evaluate("__consultas") == n == 1, 'atualização: ao voltar logo depois, não consulta de novo')
    p.evaluate("()=>{const r=Date.now;window.__r=r;Date.now=()=>r()+11*6e4;atlasShell.onResume()}")
    check(p.evaluate("__consultas") == 2, 'atualização: ao voltar depois de 10 minutos, procura sozinho')
    until(p, "JSON.parse(localStorage.getItem('atlas.upd98')).t>__r()+6e5")  # a resposta dessa consulta grava o estado; antes dela, o ajuste abaixo se perderia
    # saiu uma versão logo depois da última consulta: fechar e abrir o app já mostra o ícone, sem procurar
    p.evaluate("()=>{Date.now=window.__r;const k='atlas.upd98',c=JSON.parse(localStorage.getItem(k));localStorage.setItem(k,JSON.stringify({...c,v:'',hide:'',t:Date.now()}))}")
    p.reload()
    until(p, "document.getElementById('up98')&&document.getElementById('upd98')")
    check(p.evaluate("__consultas") == 1, 'atualização: ao abrir o app, o ícone aparece sozinho')
    p.click('#atlas-menu-btn')
    p.locator('#atlas-overlay button', has_text='Atualizar o app').click()
    p.evaluate("()=>{window.__pub=JSON.parse(document.getElementById('atlas-config').textContent).versionName;document.querySelector('[data-u98=check]').click()}")
    until(p, "/mais recente/.test(document.getElementById('a64body').textContent)&&!document.getElementById('up98')")
    check(True, 'atualização: na versão mais recente, o ícone some e a tela confirma')
    p.evaluate("()=>{window.__pub=null;document.querySelector('[data-u98=check]').click()}")
    until(p, "/Não foi possível/.test(document.getElementById('a64body').textContent)")
    check(p.evaluate("!document.getElementById('up98')"), 'atualização: sem internet, explica e não mostra aviso falso')
    p.evaluate("()=>{document.querySelector('[data-u98=auto]').click();const r=Date.now;Date.now=()=>r()+24*3600e3;window.__k=__consultas;atlasShell.onResume()}")
    check(p.evaluate("__consultas===__k"), 'atualização: aviso desligado não consulta sozinho')
    c.close()
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    p.wait_for_timeout(500)
    check(p.evaluate("!window.U98&&!document.getElementById('up98')"), 'atualização: no navegador nada aparece')
    c.close()


def arquivar(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('[data-p84=arqver]')")
    clica = "s=>{const b=document.querySelector(s);if(!b)throw Error('sem '+s);b.click()}"
    p.evaluate("()=>{const t=new Date(Date.now()-864e5).toISOString().slice(0,19);A64.saveAct({id:'v',sport:'volley',name:'Jogo',start:t,src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}})}")
    p.evaluate(clica, '[data-p84=arqver]')
    for k in ('volley', 'soccer', 'swim'):
        p.evaluate(clica, f'[data-p84=arq][data-sp={k}]')
    check(p.evaluate("state.arq84.join()") == 'volley,soccer,swim' and p.evaluate("state.act64.acts.length") == 1, 'arquivar: sai das listas sem apagar o histórico')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#prof84 button')].every(b=>b.offsetHeight>=44)"), 'arquivar: a tela cabe em 320px, com botões grandes')
    p.evaluate(clica, '[data-p84=arqok]')
    check(p.evaluate("!document.querySelector('[data-p84=tog][data-sp=soccer]')&&!!document.querySelector('[data-p84=tog][data-sp=run]')&&/3 arquivadas/.test(document.querySelector('[data-p84=arqver]').textContent)"), 'arquivar: some da escolha do perfil')
    p.evaluate("()=>{const b=document.createElement('button');b.dataset.c84='tmr';document.body.append(b);b.click();b.remove()}")
    check(p.evaluate("!document.querySelector('[data-c84=go][data-sport=volley]')&&!!document.querySelector('[data-c84=go][data-sport=yoga]')"), 'arquivar: some do cronômetro')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('a64more').click()}")
    check(p.evaluate("!document.querySelector('#a64msport option[value=swim]')&&!!document.querySelector('#a64msport option[value=run]')"), 'arquivar: some do registro à mão')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.evaluate(clica, '[data-p84=tog][data-sp=run]')
    p.evaluate(clica, '[data-p84=tog][data-sp=ride]')
    p.evaluate(clica, '[data-p84=save]')
    p.evaluate(clica, '[data-p84=edit]')
    p.evaluate(clica, '[data-p84=arqver]')
    p.evaluate(clica, '[data-p84=arq][data-sp=ride]')
    check(p.evaluate("state.prof84.mods.map(m=>m.sp).join()") == 'run', 'arquivar: modalidade do perfil sai do perfil')
    p.evaluate(clica, '[data-p84=arq][data-sp=run]')
    check(p.evaluate("!state.arq84.includes('run')&&/única/.test(document.getElementById('pf84e').textContent)"), 'arquivar: não deixa o perfil vazio e explica')
    check(p.evaluate("""(()=>{const s=JSON.parse(JSON.stringify(state));validate(s);const v=JSON.parse(JSON.stringify(s));delete v.arq84;delete v.prof84;const r=mergeBackup(v,s);validate(r);const ruim=x=>{try{validate({...s,arq84:x});return false}catch(e){return true}};return r.arq84.join()===s.arq84.join()&&ruim(['toString'])&&ruim(['run'])&&ruim('x')&&ruim(['swim','swim'])})()"""), 'arquivar: vai no backup, volta na restauração e recusa dados inválidos')
    p.evaluate(clica, '[data-p84=desarq][data-sp=volley]')
    check(p.evaluate("!state.arq84.includes('volley')&&!!document.querySelector('[data-p84=arq][data-sp=volley]')&&state.act64.acts.some(a=>a.sport==='volley')"), 'arquivar: trazer de volta devolve a modalidade e os registros')
    c.close()


def aparencia(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "window.SG101&&document.body.dataset.cen")
    r = p.evaluate("""()=>{const {pal,ctr,mix,BG,COR,CEN}=R89,ruim=[];let n=0;for(const bg in BG)for(const cor of ['auto',...Object.keys(COR)])for(const cen of ['limpo','aurora'])for(const dk of [false,true]){n++;
      const v=pal({bg,cor,cen},dk),c1=COR[cor==='auto'?BG[bg][3]:cor][1],quente=cen==='limpo'?v['--mr-bg']:mix(v['--mr-bg'],c1,dk?.24:.13),t=dk?'#e8eefa':'#14213a',T=(q,a,b,m)=>{const x=ctr(a,b);if(x<m)ruim.push([bg,cor,cen,dk,q,x.toFixed(2)].join())};
      for(const f of [v['--mr-bg'],quente,v['--mr-paper'],v['--mr-tint']]){T('texto',t,f,4.5);T('apoio',v['--mr-soft'],f,4.5);T('icone',v['--mr-link'],f,4.5)}T('botao',v['--mr-on']||'#ffffff',v['--accent'],4.5);T('sinal',v['--mr-sinal'],v['--mr-hero'],4.5);T('topo','#b7c6e2',v['--mr-ink'],4.5);T('selo','#0c172c',v['--mr-sinal'],4.5)}return [n,ruim]}""")
    check(r[0] == 676 and not r[1], f'aparência: {r[0]} combinações com contraste bom {r[1][:4]}')
    cor = "s=>getComputedStyle(document.querySelector(s)).color"
    azul = p.evaluate(cor, '.pf84g [data-sp=run] .i88')
    p.click('#apb89')
    p.locator('#ap89 [data-ap=bg][data-v=menta]').click()
    novas = p.evaluate("()=>['run','ride','walk','hike'].map(k=>getComputedStyle(document.querySelector(`.pf84g [data-sp=${k}] .i88`)).color)")
    check(len(set(novas)) == 1 and novas[0] != azul, f'aparência: trocar o fundo muda os ícones ({azul} → {novas[0]})')
    check(p.evaluate("getComputedStyle(document.querySelector('#nav90 [aria-current]')).color") == novas[0], 'aparência: a barra de baixo acompanha a cor')
    p.locator('#ap89 [data-ap=cor][data-v=pink]').click()
    check(p.evaluate("R89.look().bg==='menta'&&R89.look().cor==='pink'") and p.evaluate(cor, '.pf84g [data-sp=run] .i88') != novas[0], 'aparência: a cor dos ícones pode ser outra')
    for k in ('grade', 'orbita', 'estrelas', 'limpo', 'aurora'):
        p.locator(f'#ap89 [data-ap=cen][data-v={k}]').click()
        check(p.evaluate("document.body.dataset.cen") == k and p.evaluate("document.documentElement.scrollWidth<=innerWidth"), f'aparência: cenário {k} sem vazar da tela')
    p.locator('#ap89 [data-ap=mov][data-v=off]').click()
    check(p.evaluate("()=>{const a=document.querySelector('#cen100 i'),h=document.getElementById('summary');return getComputedStyle(a).animationName==='none'&&getComputedStyle(h,'::before').animationName==='none'}"), 'aparência: movimento reduzido para os cenários')
    p.locator('#ap89 [data-ap=luck]').click()
    check(p.evaluate("(()=>{const l=R89.look();return l.bg in R89.BG&&(l.cor==='auto'||l.cor in R89.COR)&&l.cen in R89.CEN&&l.bg!=='menta'})()"), 'aparência: “Surpreenda-me” sorteia uma combinação válida')
    p.evaluate("()=>atlasShell.flush()")
    antes = p.evaluate("JSON.stringify(R89.look())")
    p.reload()
    until(p, "window.R89")
    check(p.evaluate("JSON.stringify(R89.look())") == antes, 'aparência: a escolha continua ao reabrir')
    p.evaluate("()=>R89.openLook()")
    p.locator('#ap89 [data-ap=base]').click()
    check(p.evaluate("(()=>{const l=R89.look();return l.bg==='impacto'&&l.cor==='auto'&&l.mov==='on'})()"), 'aparência: “Voltar ao padrão” funciona')
    c.close()


def partes(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, "window.SG101")
    vis = "id=>{const e=document.getElementById(id);return !!e&&e.offsetHeight>0}"
    check(p.locator('#nav90 button:visible').count() == 5 and p.evaluate(vis, 'prof84'), 'partes: a barra de baixo aparece já na primeira abertura')

    def perfil(*ks):
        p.evaluate("""ks=>{const f=k=>document.querySelector(k);if(!f('[data-p84=save]'))f('[data-p84=edit]').click();for(const s of [...document.querySelectorAll('[data-p84=tog][aria-pressed=true]')].map(x=>x.dataset.sp))f(`[data-p84=tog][data-sp=${s}]`).click();for(const k of ks)f(`[data-p84=tog][data-sp=${k}]`).click();f('[data-p84=save]').click()}""", list(ks))

    def ir(aba, sub):
        p.click(f'#nav90 [data-t90={aba}]')
        p.click(f'.se101 [data-s101="{aba}.{sub}"]')

    nomes = "()=>[...document.querySelectorAll('.atlas-tbtn')].filter(e=>e.offsetParent).map(e=>e.textContent.trim()).join('|')"
    perfil('volley')
    check(p.locator('#nav90 [data-t90=provas]').count() == 0, 'modalidades: só vôlei não mostra Provas de corrida')
    ir('treinos', 'treinar')
    check(p.locator('.es101').count() == 1 and 'Vôlei' in p.inner_text('#esp101') and not any(p.evaluate(vis, k) for k in ('gd91', 'a69strip', 'pr85h', 'fc97')), 'modalidades: vôlei mostra o cartão de vôlei e nada de corrida')
    check(p.locator('.se101 [data-s101="treinos.forca"]').count() == 0, 'modalidades: força para quem corre some do vôlei')
    ir('treinos', 'desafios')
    d = p.inner_text('#chal78')
    check('dias ativos' in d and not any(x in d for x in ('Correr', 'Pedalar', 'Caminhar')), 'modalidades: desafios só do que serve para o vôlei')
    check(p.locator('.se101 [data-s101="treinos.ferr"]').count() == 0, 'modalidades: sem ferramenta que sirva, a parte Ferramentas não aparece no vôlei')
    def provas_a_vista():
        p.click('#nav90 [data-t90=provas]')
        return p.evaluate("document.body.dataset.t==='provas'") and p.evaluate(vis, 'run81')
    perfil('walk')
    check(provas_a_vista(), 'modalidades: quem só caminha tem Provas na barra e abre o calendário')
    perfil('run', 'walk')
    p.click('#nav90 [data-t90=inicio]')
    p.click('.fo101 [data-sp=walk]')
    p.reload()
    until(p, "window.SG101&&document.querySelector('#nav90 [data-t90=inicio]')")
    check(p.evaluate("localStorage.getItem('atlas.prof84.foco')") == 'walk' and provas_a_vista(), 'modalidades: com Caminhada escolhida no topo, Provas continua na barra ao reabrir')
    perfil('run', 'volley')
    ir('treinos', 'treinar')
    check(p.evaluate(vis, 'gd91') and p.evaluate(vis, 'esp101') and p.locator('.fo101 button').count() == 3, 'modalidades: corrida com vôlei mostra as duas')
    p.click('.fo101 [data-sp=run]')
    check(p.evaluate(vis, 'gd91') and not p.evaluate(vis, 'esp101'), 'modalidades: tocar em Corrida deixa só corrida')
    p.click('.fo101 [data-sp=volley]')
    check(not p.evaluate(vis, 'gd91') and p.evaluate(vis, 'esp101') and p.locator('#nav90 [data-t90=provas]').count() == 1, 'modalidades: tocar em Vôlei deixa só vôlei, e Provas continua na barra para quem corre')
    p.click('.fo101 [data-sp=""]')
    ir('treinos', 'desafios')
    d = p.inner_text('#chal78')
    check('Correr' in d and 'Pedalar' not in d, 'modalidades: desafios seguem a combinação escolhida')
    ruins = []
    for aba, subs in (('inicio', ('hoje', 'ativ')), ('treinos', ('treinar', 'forca', 'desafios')), ('voce', ('perfil', 'evol', 'reg'))):
        for s in subs:
            ir(aba, s)
            r = p.evaluate("({l:document.documentElement.scrollWidth<=innerWidth,b:[...document.querySelectorAll('#sg101 button,#nav90 button')].every(e=>e.offsetHeight>=44),t:document.querySelector('main').innerText.trim().length>20,h:document.documentElement.scrollHeight/innerHeight})")
            if not (r['l'] and r['b'] and r['t'] and r['h'] < 2.6):
                ruins.append((aba, s, r))
    check(not ruins, f'partes: as 9 partes cabem em 320px, têm conteúdo e pouca rolagem {ruins}')
    p.evaluate("()=>document.getElementById('body71').scrollIntoView()")
    check(p.evaluate("NAV90.tab()==='voce'&&SG101.at().voce==='evol'"), 'partes: um atalho abre a aba e a parte certas')
    c.close()


def backup(b):
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    r = p.evaluate("""()=>{const base=JSON.parse(JSON.stringify(state)),inc={...JSON.parse(JSON.stringify(state)),workout8:[{name:'Agachamento',sets:3,reps:10}],prefs:{goal:222},ev73:{auto:false,hrEasy:true},wx87:{on:true,d:{}},
     act64:{acts:[],gear:[],segs:[],goal:{run:30,ride:0,walk:0,hike:0},prefs:{voice:false}}};
     const novo=mergeBackup(base,inc),meu=mergeBackup({...base,prefs:{goal:99},workout8:[{name:'Remada',sets:1,reps:5}],ev73:{auto:true,hrEasy:false}},inc);validate(novo);return {novo,meu}}""")
    n, m = r['novo'], r['meu']
    check(n.get('workout8') and n.get('prefs', {}).get('goal') == 222 and n.get('ev73', {}).get('auto') is False and n['act64']['goal']['run'] == 30 and n['act64']['prefs']['voice'] is False, 'trocar de celular: ficha, metas e preferências vêm no backup')
    check(m['prefs']['goal'] == 99 and m['workout8'][0]['name'] == 'Remada' and m['ev73']['auto'] is True, 'importar backup não substitui o que já existe no aparelho')
    check(n['wx87']['on'] is False, 'importar backup não liga o envio de localização do clima')
    c.close()


def casa(b):
    """Compartilhar não mostra onde a pessoa mora: imagem, foto, mapa de calor e GPX saem sem o começo e o fim."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, accept_downloads=True)
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.FOTO92')
    # ida e volta de 4 km passando de novo pela porta de casa no meio, e uma volta curta
    r = p.evaluate("""()=>{const M=1/111320,t=Date.now()-4e6,casa=[-29.68,-53.8],pt=(m,i)=>[casa[0]+m*M,casa[1],t+i*3000,50];
     const L=[];let i=0;for(const [a,z] of [[0,1000],[1000,0],[0,-1000],[-1000,0]])for(let k=0;k<100;k++)L.push(pt(a+(z-a)*k/100,i++));L.push(pt(0,i));
     const s=A64.semCasa(L),d=s.map(p=>A64.hav(p,casa)),curta=L.filter(p=>A64.hav(p,casa)<150).slice(0,30);
     return {n:s.length,min:Math.min(...d),max:Math.max(...d),br:s.filter(p=>p[4]).length,igual:JSON.stringify(s)===JSON.stringify(A64.semCasa(L)),curta:A64.semCasa(curta).length,vazio:A64.semCasa([]).length}}""")
    check(r['n'] > 200 and r['min'] >= 195 and r['max'] > 950, f'casa: nada a menos de 200 m da porta, nem quando a corrida passa por ela no meio {r}')
    check(r['br'] == 2 and r['igual'] and r['curta'] == 0 and r['vazio'] == 0, 'casa: trechos separados sem risco entre eles, corte sempre igual, e volta curta some inteira')
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-4e6,L=[];for(let i=0;i<=500;i++)L.push([-29.68+i*6*M,-53.8+Math.sin(i/40)*300*M,t+i*2000,50]);A64.saveAct(A64.buildAct(L,{sport:'run',name:'Longa',src:'gps'}));
     const C=[];for(let i=0;i<=60;i++)C.push([-29.7+i*3*M,-53.8,t-9e6+i*1000,50]);A64.saveAct(A64.buildAct(C,{sport:'run',name:'Curta',src:'gps'}))}""")
    p.evaluate("A64.detail(state.act64.acts.find(a=>a.name==='Longa').id)")
    p.click('#a64dlg [data-a64=gpx]')
    check(p.evaluate("[...document.querySelectorAll('#a64dlg .a64-acts button')].every(e=>e.getBoundingClientRect().height>=44)&&document.querySelector('#a64dlg').scrollWidth<=320"), 'casa: escolha do GPX cabe em 320 px, com alvos de 44 px')
    res = {}
    for k in ('gpxtudo', 'gpxcasa'):
        with p.expect_download() as dl:
            p.click(f'#a64dlg [data-a64={k}]')
        res[k] = Path(dl.value.path()).read_text(encoding='utf-8')
    d = p.evaluate("""o=>{const a=state.act64.acts.find(a=>a.name==='Longa'),P=A64.unpackPts(a),dist=x=>{const g=A64.gpxParse(x).pts;return [A64.hav(g[0],P[0]),A64.hav(g[g.length-1],P[P.length-1]),g.length]};return [dist(o.gpxtudo),dist(o.gpxcasa)]}""", res)
    check(d[0][0] < 2 and d[0][1] < 2 and d[1][0] >= 195 and d[1][1] >= 195 and d[1][2] > 100, f'casa: GPX completo continua inteiro e o outro sai sem as pontas {d}')
    # editor de foto: escondido por padrão em cada imagem, com um toque para mostrar inteiro
    p.evaluate("document.querySelector('#a64dlg').close();FOTO92.open(state.act64.acts.find(a=>a.name==='Longa'))")
    chip = p.locator('#fo92 [data-f92=casa]')
    check(chip.get_attribute('aria-pressed') == 'true' and p.evaluate("(()=>{const x=FOTO92.state().pe[0];return x.path.p.length<x.todo.p.length&&x.todo.p.length>1})()"), 'casa: na foto, o percurso já abre sem o começo e o fim')
    chip.click()
    check(chip.get_attribute('aria-pressed') == 'false' and 'pode mostrar onde você mora' in p.inner_text('#fb92'), 'casa: dá para mostrar inteiro, com aviso')
    p.click('#fo92 [data-f92=x]')
    p.evaluate("FOTO92.open(state.act64.acts.find(a=>a.name==='Longa'))")
    check(p.get_attribute('#fo92 [data-f92=casa]', 'aria-pressed') == 'true', 'casa: a próxima foto volta a esconder')
    p.click('#fo92 [data-f92=x]')
    p.evaluate("FOTO92.open(state.act64.acts.find(a=>a.name==='Curta'))")
    check('Percurso curto' in p.inner_text('#fb92'), 'casa: percurso curto fica escondido e a tela explica')
    p.click('#fo92 [data-f92=casa]')
    p.wait_for_timeout(100)
    p.click('#fo92 [data-f92=x]')
    # imagem rápida
    p.evaluate("window.open=()=>null;A64.detail(state.act64.acts.find(a=>a.name==='Longa').id)")
    p.click('#a64dlg [data-a64=share]')
    with p.expect_download():
        p.click('#a64dlg [data-a64=shimg][data-v="0"]')
    check('sem o começo e o fim' in p.inner_text('#a64body'), 'casa: a imagem rápida também sai sem as pontas')
    c.close()


def copia(b):
    """Lembrete de cópia: conta as atividades, abre direto a senha e só marca a data quando o arquivo foi mesmo salvo."""
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script(GPS + "window.AtlasNative.saveFile=(n,m,d)=>window.__calls.push(n);")
    p = begin(goto(c, SAUDE))
    corre = "([n,de])=>{for(let i=0;i<n;i++)A64.saveAct({id:'c'+de+'_'+i,sport:'run',name:'Corrida',start:new Date(Date.now()-(de+i)*864e5).toISOString().slice(0,19),src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}})}"
    p.evaluate(corre, [9, 1])
    check(p.locator('#atlas-bk').count() == 0, 'cópia: com 9 atividades, nenhum lembrete')
    p.evaluate(corre, [1, 20])
    until(p, "document.getElementById('atlas-bk')")
    check(p.evaluate('state.rows.length') == 0, 'cópia: quem só grava atividades também é lembrado')
    p.evaluate("document.querySelector('#atlas-bk .atlas-bk-go').click()")
    check(p.locator('#atlas4Dialog').is_visible(), 'cópia: “Fazer agora” abre direto a tela da senha')
    def gera():
        p.fill('#atlas4Pass', 'senha ficticia 1')
        p.fill('#atlas4Confirm', 'senha ficticia 1')
        n = p.evaluate('__calls.length')
        p.click('#atlas4Go')
        until(p, f'__calls.length>{n}', 20)
    gera()
    p.evaluate('atlasShell.onSaved(false)')
    check('não foi salva' in p.inner_text('#atlas4Message') and p.locator('#atlas-bk').count() == 1 and 'Nenhuma cópia' in p.evaluate("document.getElementById('atlas-bk-last').textContent"), 'cópia: se a pessoa desiste de salvar, o lembrete continua e a data não é marcada')
    until(p, "!document.getElementById('atlas4Go').disabled")
    gera()
    p.evaluate('atlasShell.onSaved(true)')
    check(p.locator('#atlas4Dialog').is_hidden() and p.locator('#atlas-bk').count() == 0 and 'Última cópia salva em' in p.evaluate("document.getElementById('atlas-bk-last').textContent"), 'cópia: salva de verdade, fecha a tela e mostra a data')
    p.evaluate('atlasShell.flush()')
    p.reload()
    until(p, "document.getElementById('atlas-bk-last')")
    check('Última cópia salva em' in p.evaluate("document.getElementById('atlas-bk-last').textContent"), 'cópia: a data continua depois de reabrir')
    c.close()


def corrida_longa(b):
    """Aviso de corrida bem mais longa que as dos últimos 30 dias: uma vez, sem contrariar plano, treino ou prova."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    until(p, 'window.LG110')
    p.evaluate("window.__f=[];window.SpeechSynthesisUtterance=function(t){this.t=t};Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak:u=>window.__f.push(u.t),cancel(){},getVoices:()=>[]}})")
    corre = "([n,m,de])=>{for(let i=0;i<n;i++)A64.saveAct({id:'l'+de+'_'+i,sport:'run',name:'Corrida',start:new Date(Date.now()-(de+i)*864e5).toISOString().slice(0,19),src:'manual',gear:'',rpe:0,notes:'',dist:m,moving:Math.round(m*.36),elapsed:Math.round(m*.36),gain:0,splits:[],best:{}})}"
    p.evaluate(corre, [3, 8000, 2])
    check(p.evaluate('LG110.teto()') is None, 'corrida longa: com menos de 4 corridas no mês, não há com o que comparar')
    p.evaluate(corre, [1, 6000, 9])
    p.evaluate(corre, [1, 21000, 40])
    t = p.evaluate('LG110.teto()')
    check(t['max'] == 8000 and round(t['lim']) == 8800, f'corrida longa: compara só com os últimos 30 dias {t}')
    p.evaluate("()=>A64.startRec('run','')")
    vai = "m=>{const r=A64.state();r.sum={dist:m,moving:m*.36,gain:0,splits:[]};A64.hooks.feed.forEach(f=>f(r,r.sum));A64.draw();return [window.__f.filter(x=>/mais longa/.test(x)).length,!!document.getElementById('lg110')]}"
    r = [p.evaluate(vai, m) for m in (8000, 8700, 8810, 9500)]
    check(r == [[0, False], [0, False], [1, True], [1, True]], f'corrida longa: avisa uma vez só e deixa na tela {r}')
    fala = p.evaluate("window.__f.find(x=>/mais longa/.test(x))")
    check('de 8 quilômetros' in fala and not re.search('lesão|médic|pare', fala), f'corrida longa: texto neutro: {fala}')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320"), 'corrida longa: aviso cabe em 320 px')
    # retomada acima do limite: mostra, sem repetir a voz
    r = p.evaluate("""()=>{const r=A64.state();delete r.lg110;A64.hooks.start.forEach(f=>f(r));window.__f=[];A64.hooks.feed.forEach(f=>f(r,r.sum));A64.draw();return [window.__f.filter(x=>/mais longa/.test(x)).length,!!document.getElementById('lg110')]}""")
    check(r == [0, True], 'corrida longa: gravação retomada não repete a voz')
    r = p.evaluate("""()=>{const r=A64.state(),o=[];for(const x of [{wo:{plan:'x',steps:[],laps:[]}},{dia94:{id:'x'}},{sport:'ride'},{indoor:true}]){const f={...r,...x};delete f.lg110;for(const h of A64.hooks.start)if(/lg110/.test(String(h)))h(f);o.push(f.lg110===undefined)}return o}""")
    check(all(r), f'corrida longa: calada em treino do app, prova, outra modalidade e esteira {r}')
    # plano com longão maior que o limite: não contraria
    lim = p.evaluate("""()=>{const o=WO69.planState;WO69.planState=()=>({next:{steps:[{k:'work',by:'dist',v:10000}]}});try{return LG110.teto().lim}finally{WO69.planState=o}}""")
    check(lim == 10200, f'corrida longa: respeita a distância do próximo treino do plano {lim}')
    c.close()


def hora_volta(b):
    """Hora de voltar: chama na hora, repete duas vezes, deixa a mensagem pronta e nada sai sem a pessoa enviar."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "Object.assign(window.AtlasNative,{speak:t=>window.__calls.push('fala:'+t),vibrate:()=>{},keepScreenOn:()=>{},returnAlarm:at=>window.__calls.push('alarme:'+at),shareText:t=>window.__calls.push('msg:'+t)});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.VT113')
    conta = "k=>window.__calls.filter(x=>x.startsWith(k)).length"
    p.click('#nav90 .rec90')
    p.select_option('#vq113', '60')
    check('190 ou 192' in p.inner_text('#va113') and 'só sai quando você envia' in p.inner_text('#va113'), 'volta: ao marcar, a tela diz que o app não avisa ninguém sozinho')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    until(p, 'VT113.v()')
    falta = p.evaluate('VT113.v().at-Date.now()') / 60000
    check(59 < falta <= 60 and p.evaluate(conta, 'alarme:') == 1 and p.locator('#vp113').count() == 0, f'volta: alarme marcado para daqui a 1 hora {falta:.1f}')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 60000, 20))
    until(p, 'A64.state().pts.length===20')
    r = p.evaluate("()=>{const o=[],n=()=>window.__calls.filter(x=>x.startsWith('fala:Passou')).length;for(const m of [-1,0,1,5,6,10,15,60]){VT113.v().at=Date.now()-m*60000-(m<0?0:50);VT113.confere();VT113.confere();o.push(n())}return o}")
    check(r == [0, 1, 1, 2, 2, 3, 3, 3], f'volta: chama na hora e só mais duas vezes {r}')
    check(p.locator('#vp113').is_visible() and p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320&&[...document.querySelectorAll('#vp113 button')].every(e=>e.getBoundingClientRect().height>=44)"), 'volta: aviso na tela cabe em 320 px, com alvos de 44 px')
    check(p.evaluate(conta, 'msg:') == 0, 'volta: nenhuma mensagem sai sozinha')
    p.evaluate("document.querySelector('[data-v113=msg]').click()")
    m = p.evaluate("window.__calls.find(x=>x.startsWith('msg:'))")
    check('maps.google.com/?q=-29.67' in m and 'ainda estou na rua' in m and not re.search('socorro|resgate|polícia', m), f'volta: mensagem com a última localização, sem prometer socorro: {m}')
    p.evaluate('VT113.v().n=1;localStorage.setItem("atlas.mr.volta113",JSON.stringify(VT113.v()));A64.store();atlasShell.flush()')
    p.wait_for_timeout(300)
    p.reload()
    until(p, 'window.VT113&&window.A64.state()')
    check(p.evaluate('!!VT113.v()&&VT113.v().t0===A64.state().t0'), 'volta: alarme continua se o app for fechado no meio da corrida')
    until(p, "document.getElementById('vp113')")
    p.evaluate("document.querySelector('[data-v113=mais]').click()")
    check(14 < p.evaluate('VT113.v().at-Date.now()') / 60000 <= 15 and p.locator('#vp113').count() == 0, 'volta: “Mais 15 minutos” adia e tira o aviso')
    p.evaluate('window.__calls.length=0;A64.finishRec()')
    until(p, '!VT113.v()&&window.__calls.includes("alarme:0")')
    check(True, 'volta: concluir a atividade desliga o alarme')
    c.close()


def passos(b):
    """Passos por minuto: o cálculo acerta sinais simulados, a tela mostra, a atividade guarda a média e nada aparece sem leitura."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', d, str(ROOT / 'app/src/main/java/br/com/atlasia/shell/CadenceMeter.java'), str(ROOT / 'tests/CadenceMeterTest.java')], check=True, capture_output=True)
        saida = subprocess.run(['java', '-cp', d, 'br.com.atlasia.shell.CadenceMeterTest'], check=True, capture_output=True, text=True).stdout
    linhas = [x.split() for x in saida.splitlines()]
    ruins = [x for x in linhas if abs(int(x[1]) - int(x[2])) > 2]
    check(len(linhas) == 31 and not ruins, f'passos: {len(linhas)} sinais simulados com erro de até 2 passos por minuto {ruins}')
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "window.__cad=0;Object.assign(window.AtlasNative,{speak:()=>{},vibrate:()=>{},keepScreenOn:()=>{},cadence:()=>window.__cad});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.CAD115')
    p.evaluate("()=>A64.startRec('run','')")
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 420000, 200))
    until(p, 'A64.state().pts.length===200')
    le = "([v,n])=>{window.__cad=v;for(let i=0;i<n;i++){CAD115.zera();CAD115.le()}A64.draw();return document.getElementById('cad115')?.textContent||''}"
    check(p.evaluate(le, [0, 3]) == '' and p.evaluate(le, [-1, 3]) == '' and p.evaluate('CAD115.v()') is None, 'passos: parado ou sem sensor, nada aparece')
    check(p.evaluate(le, [170, 10]) == '170 passos por minuto' and p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320"), 'passos: número aparece na gravação e cabe em 320 px')
    r = p.evaluate("()=>{const g=A64.curPace,r=A64.state(),t=Date.now();return [CAD115.certo(85,{pts:[],sport:'run'}),CAD115.certo(85,{sport:'run',pts:Array.from({length:40},(_,i)=>[-29.68+i*3/111320,-53.8,t-(40-i)*1000,80,4])}),CAD115.certo(105,{sport:'walk',pts:Array.from({length:40},(_,i)=>[-29.68+i*1.4/111320,-53.8,t-(40-i)*1000,80,4])})]}")
    check(r == [85, 170, 105], f'passos: um pé só vira dois quando a pessoa está correndo, e a caminhada fica como está {r}')
    p.evaluate("()=>{A64.pauseRec();window.__n=CAD115.v().n}")
    p.evaluate(le, [100, 5])
    check(p.evaluate('CAD115.v().n===window.__n'), 'passos: a pausa não entra na média')
    p.evaluate('A64.pauseRec()')
    p.evaluate(le, [180, 10])
    a = p.evaluate("()=>{const v=CAD115.v(),m=Math.round(v.s/v.n),a=A64.finishRec().a;A64.detail(a.id);return [a.cad,m]}")
    check(a[0] == a[1] and 170 < a[0] < 180 and str(a[0]) in p.inner_text('#cd115'), f'passos: a atividade guarda e mostra a média {a}')
    check(p.evaluate("(()=>{try{validate({...state,act64:{...state.act64,acts:[{...state.act64.acts[0],cad:'x'}]}});return false}catch{return true}})()"), 'passos: valor inválido é recusado ao importar')
    until(p, 'CAD115.v()===null')
    c.close()


def esteira(b):
    """Esteira sem plano e distância corrigida: recalcula ritmo, parciais e recordes, e desfaz sem perder nada."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    until(p, 'window.DIST116')
    p.click('#nav90 .rec90')
    p.click('#a64dlg [data-c116=est]')
    until(p, "document.querySelector('.est116')")
    check(p.evaluate("A64.state().indoor===true&&getComputedStyle(document.querySelector('.est116>.a64-big')).display==='none'&&document.querySelector('#a64dlg').scrollWidth<=320"), 'esteira: grava sem GPS e a tela mostra só o tempo')
    p.evaluate("()=>{A64.state().t0=Date.now()-1800000;A64.detail(A64.finishRec().a.id)}")
    p.fill('#de116', 'abc')
    p.click('#a64dlg [data-c116=salva]')
    check('como 5,05' in p.inner_text('#a64msg'), 'esteira: distância inválida é explicada')
    p.fill('#de116', '5,2')
    p.press('#de116', 'Enter')
    a = p.evaluate("state.act64.acts.at(-1)")
    check(a['dist'] == 5200 and a['est'] is True and a['src'] == 'manual' and 'dfix' not in a and p.locator('#de116').count() == 0, f"esteira: distância informada ao concluir entra na atividade {a['dist']}")
    # GPS mediu 4,93 km numa prova de 5 km
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-9e6,L=[];for(let i=0;i<=600;i++)L.push([-29.68+i*4930/600*M,-53.8,t+i*2500,50]);A64.saveAct(A64.buildAct(L,{sport:'run',name:'Prova',src:'gps'}))}""")
    ache = "state.act64.acts.find(a=>a.name==='Prova')"
    antes = p.evaluate(ache)
    check(4900 <= antes['dist'] < 5000 and '5k' not in antes['best'] and len(antes['splits']) == 4, f"distância: antes, sem 5 km e sem recorde ({antes['dist']} m)")
    p.evaluate(f"A64.detail({ache}.id)")
    p.click('#a64dlg [data-c116=abre]')
    p.fill('#di116', '9')
    p.click('#a64dlg [data-c116=salva]')
    check('25%' in p.inner_text('#a64msg') and p.evaluate(ache) == antes, 'distância: correção grande demais é recusada e nada muda')
    p.fill('#di116', '5')
    check('5:00 /km' in p.inner_text('#dp116'), 'distância: o ritmo novo aparece antes de salvar')
    p.click('#a64dlg [data-c116=salva]')
    d = p.evaluate(ache)
    check(d['dist'] == 5000 and len(d['splits']) == 5 and abs(sum(d['splits']) - d['moving']) <= 5 and abs(d['best']['5k'] - 1500) <= 5 and d['moving'] == antes['moving'], f"distância: 5 parciais e recorde de 5 km, com o mesmo tempo {d['splits']} {d['best']}")
    check(all(abs(d['best'][k] - v * antes['dist'] / 5000) <= 3 for k, v in antes['best'].items()), 'distância: os outros recordes mudam na mesma proporção')
    check(p.evaluate("()=>{const v=JSON.parse(JSON.stringify(state));validate(v);v.act64.acts.at(-1).dfix={dist:'x'};try{validate(v);return false}catch{return true}}"), 'distância: backup aceita a correção e recusa valor inválido')
    # cortar depois de corrigir, desfazer o corte e desfazer a correção
    p.evaluate(f"CUT110.abre({ache}.id)")
    p.evaluate("()=>{const e=document.getElementById('ct110j');e.value=Math.round(e.max*.8);e.dispatchEvent(new Event('input',{bubbles:true}))}")
    p.click('[data-c110=save]')
    k = p.evaluate(ache)
    check(3900 < k['dist'] < 4100 and 'dfix' not in k and k['cut']['dfix']['dist'] == antes['dist'], f"distância: o corte parte da distância corrigida ({k['dist']} m)")
    p.click('[data-c110=undo]')
    check(p.evaluate(ache) == d, 'distância: desfazer o corte devolve a correção')
    p.click('[data-c116=undo]')
    check(p.evaluate(ache) == antes, 'distância: desfazer a correção devolve o registro original inteiro')
    c.close()


def voz_escolha(b):
    """O que a voz fala: sem escolha nada muda; com escolha, só os números pedidos, no quilômetro e entre quilômetros."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.clock.install(time=MEIO_DIA)  # no fim da tarde, o aviso do pôr do sol entraria na contagem das falas
    c.add_init_script(GPS + "window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.VOZ117')
    corre = """atras=>{A64.startRec('run','');const r=A64.state(),t=Date.now()-400000-atras;r.t0=t;r.pausedMs=atras;window.__fala=[];
      for(let i=0;i<=375;i++)A64.feed([-29.68+i*3/111320,-53.8,t+i*1000,20,5]);const f=[...__fala];return f}"""
    antes = p.evaluate(corre, 7200000)
    check(len(antes) == 1 and re.fullmatch(r'1 quilômetro\. Ritmo \d+ minutos e \d+ segundos\.', antes[0]), f'voz: sem escolha, a frase de sempre {antes}')
    p.evaluate("()=>{if(A64.state())A64.finishRec();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.click('#nav90 .rec90')
    p.click('#op121>summary')
    p.click('#vz117 summary')
    check(p.evaluate("[...document.querySelectorAll('[data-vz117]:checked')].map(x=>x.dataset.vz117).join()") == 'dist,km', 'voz: a tela começa com o que já era falado')
    for k in ('tempo', 'medio', 'fc'):
        p.check(f'[data-vz117={k}]')
    p.uncheck('[data-vz117=km]')
    check(p.evaluate('state.voz117.join()') == 'dist,tempo,medio,fc', 'voz: a escolha fica guardada')
    ex = p.inner_text('#vx117')
    check('5 quilômetros. Tempo, 29 minutos e 25 segundos. Ritmo médio, 5 minutos e 50 segundos. Batimentos, 152.' in ex, f'voz: o exemplo mostra a frase inteira {ex}')
    p.evaluate('window.__fala=[]')
    p.click('#vo117')
    check(p.evaluate('__fala.length') == 1, 'voz: Ouvir exemplo fala a frase')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('#vz117 label,#vz117 summary,#vz117 button')].every(x=>x.getBoundingClientRect().height>=44)})()"), 'voz: cabe em 320 px, com alvos de toque de 44 px')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    depois = p.evaluate(corre, 0)
    check(len(depois) == 1 and re.fullmatch(r'1 quilômetro\. Tempo, \d+ minutos( e \d+ segundos?)?\. Ritmo médio, \d+ minutos( e \d+ segundos?)?\.', depois[0]), f'voz: no quilômetro, só o que foi pedido, sem batimentos quando não há cinta {depois}')
    r = p.evaluate("""()=>{const m=VOZ117.monta;return [m(['km'],{dist:500,mov:150},true,150,0),m(['fc'],{km:2,ult:300,dist:2000,mov:600},true,600,0),m(['km','medio'],{km:20,ult:144,dist:20000,mov:3000},false,3000,0),m(['tempo'],{km:12,ult:300,dist:12000,mov:3661},true,3661,0),m(['dist'],{dist:1960,mov:600,seg:600},true,600,0)]}""")
    check(r == ['Ritmo médio, 5 minutos.', '2 quilômetros.', 'Velocidade do último quilômetro, 25,0 quilômetros por hora. Velocidade média, 24,0 quilômetros por hora.', 'Tempo, 1 hora, 1 minuto e 1 segundo.', '2 quilômetros.'], f'voz: entre quilômetros, sem cinta, no pedal e acima de 1 hora {r}')
    p.evaluate("()=>{A64.finishRec();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.click('#nav90 .rec90')
    p.click('#vz117 summary')
    for k in ('tempo', 'medio', 'fc'):
        p.uncheck(f'[data-vz117={k}]')
    p.locator('[data-vz117=dist]').click()
    check(p.is_checked('[data-vz117=dist]') and p.evaluate('state.voz117.join()') == 'dist', 'voz: não dá para ficar sem nenhum item')
    p.check('[data-vz117=km]')
    check(p.evaluate('state.voz117===undefined'), 'voz: voltar à seleção inicial volta à frase de sempre')
    check(p.evaluate("[[],['x'],['dist','dist'],'dist'].every(v=>{try{validate({...state,voz117:v});return false}catch{return true}})"), 'voz: valor inválido é recusado ao importar')
    check(p.evaluate("mergeBackup(state,{...state,voz117:['tempo']}).voz117.join()") == 'tempo', 'voz: a escolha volta com o backup')
    c.close()


def largada(b):
    """Largada: espera o GPS, conta 3, 2, 1 e só então o tempo e a distância começam."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.LARG118')
    inicio = lambda: (p.click('#nav90 .rec90'), p.locator('#a64dlg [data-sport="run"]').click())
    ponto = lambda erro, atras=0, x=0: p.evaluate('([a,d,x])=>__push([[-29.68+x/111320,-53.8,Date.now()-d,20,a]])', [erro, atras, x])
    descarta = lambda: p.evaluate("()=>{A64.openRec?.();const b=document.querySelector('#a64dlg [data-a64=discard]');b.click();b.click()}")
    inicio()
    p.wait_for_timeout(1300)
    check('Procurando sinal' in p.inner_text('#lt118') and p.evaluate("document.querySelector('#a64t').textContent") == '0:00' and not p.locator('.a64-ctl').is_visible(), 'largada: sem sinal, o cronômetro fica em zero')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg'),b=document.querySelector('#lj118').getBoundingClientRect();return d.scrollWidth<=320&&b.height>=44&&b.bottom<=innerHeight})()"), 'largada: cabe em 320 px, com Começar já à vista')
    p.evaluate("()=>{window.__diz=[];new MutationObserver(()=>{const t=document.querySelector('#a64dlg>.lt119')?.textContent;if(t)__diz.push(t)}).observe(document.querySelector('#a64dlg'),{childList:true,subtree:true,characterData:true})}")
    ponto(5, 60000)
    ponto(80)
    until(p, "document.querySelector('#ls118').textContent.includes('80 m')")
    check(p.evaluate('!A64.state().esp.ok&&!__fala.length'), 'largada: leitura antiga ou fraca não dispara a contagem')
    p.focus('#lj118')
    ponto(8)
    until(p, 'A64.state().esp?.ok')
    check(p.evaluate('__fala.join()') == 'GPS pronto. Três, dois, um.' and p.evaluate('A64.state().pts.length') == 0, 'largada: com bom sinal, a voz avisa e a contagem começa')
    until(p, '!A64.state().esp')
    check(p.evaluate("__fala.at(-1)==='Valendo!'") and p.locator('#lg118').count() == 0 and p.locator('.a64-ctl').is_visible(), 'largada: no fim da contagem, a gravação abre sozinha')
    check(p.evaluate("document.querySelector('#a64t').textContent") in ('0:00', '0:01'), 'largada: o tempo de espera não entra')
    ponto(8, 0, 10)
    until(p, 'A64.state().pts.length===1')
    p.wait_for_timeout(1300)
    check(p.evaluate("!__diz.some(t=>/GPS encontrado/.test(t))&&document.querySelector('#a64dlg').contains(document.activeElement)&&document.activeElement.tagName!=='DIALOG'"), 'largada: o leitor de tela não ouve o aviso de GPS duas vezes, e o foco fica na gravação')
    check(p.evaluate('A64.state().pts.every(q=>q[2]>=A64.state().skipTo)'), 'largada: só leituras depois da largada entram no trajeto')
    descarta()
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());__fala=[]}")
    inicio()
    p.evaluate("()=>{A64.state().esp.t-=31000}")
    until(p, '__fala.length')
    p.wait_for_timeout(700)
    check(p.evaluate('__fala.length===1&&/Ainda procurando/.test(__fala[0])'), 'largada: depois de 30 s sem sinal, avisa uma vez')
    ponto(40)
    until(p, 'A64.state().esp?.ok')
    check(True, 'largada: depois de esperar, aceita um sinal razoável')
    p.evaluate("()=>document.querySelector('#a64dlg').close()")
    until(p, '!A64.state().esp')
    check(True, 'largada: com a tela de gravação fechada, a contagem termina do mesmo jeito')
    descarta()
    inicio()
    for q in (600000, 599000, 598000):
        ponto(5, q)
    until(p, 'A64.state().esp?.ok')
    check(True, 'largada: relógio do celular adiantado não prende a pessoa na espera')
    descarta()
    inicio()
    p.click('#lj118')
    check(p.evaluate('!A64.state().esp') and p.locator('.a64-ctl').is_visible(), 'largada: Começar já não espera')
    descarta()
    p.evaluate("()=>{A64.startRec('run','',{indoor:true,esp:true})}")
    check(p.evaluate('!A64.state().esp') and p.locator('#lg118').count() == 0, 'largada: na esteira não há espera por GPS')
    c.close()


def fim_atividade(b):
    """Fim da atividade: resumo em palavras só ao concluir, com fatos do histórico e sem cobrança."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "Object.assign(window.AtlasNative,{speak:()=>{},vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.FIM122')
    corre = """atras=>{A64.startRec('run','');const r=A64.state(),t=Date.now()-1300000-atras;r.t0=t;r.pausedMs=atras;
      for(let i=0;i<=1200;i++)A64.feed([-29.68+i*3/111320,-53.8,t+i*1000,20,5]);document.querySelector('#a64dlg [data-a64=finish]').click()}"""
    p.evaluate(corre, 7200000)
    until(p, "!A64.state()&&document.querySelector('#fm122')")
    tx = p.inner_text('#fm122')
    check('Primeira corrida registrada' in tx and 'ponto de partida' in tx and p.locator('.a64-pr').count() == 0, f'fim: a primeira corrida tem resumo próprio, sem faixa de recorde {tx!r}')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('#fm122 button')].every(x=>x.getBoundingClientRect().height>=44)})()"), 'fim: cabe em 320 px, com alvos de 44 px')
    p.click('#fp122')
    check(p.locator('#fm122').count() == 0 and p.locator('#a64dlg').is_visible(), 'fim: Ver planos abre os treinos')
    p.evaluate("()=>{document.querySelector('#a64dlg').close()}")
    p.wait_for_timeout(300)
    p.evaluate('A64.detail(state.act64.acts[0].id)')
    check(p.locator('#fm122').count() == 0, 'fim: ao rever a atividade depois, o resumo não aparece')
    r = p.evaluate("""()=>{const m=(id,d,dist,pace,x={})=>({id,sport:'run',start:d+'T07:00:00',dist,moving:Math.round(dist/1000*pace),splits:[],...x}),R=FIM122.resumo,
      H=[m('a','2026-05-04',5000,360),m('b','2026-05-06',5100,360),m('c','2026-05-08',4900,360)],n=(...a)=>R(m('n',...a),H);
      return [n('2026-05-20',5000,340).f,n('2026-05-20',5000,400).f,n('2026-05-20',5000,361).f,n('2026-05-09',7300,400).f,n('2026-05-20',3000,400,{splits:[400,400,380]}).f,R({...m('n','2026-05-20',9000,200),sport:'ride'},H).t,n('2026-05-01',5000,340).t,R({...m('n','2026-05-09',0,0),moving:900},H).f]}""")
    check(r[0] == ['Ficou 20 segundos por km mais rápida que a média das suas últimas 3 de distância parecida.'] and r[1] == [] and r[2] == ['Você manteve o ritmo de costume.'], f'fim: compara com distâncias parecidas, e a mais lenta não recebe comentário {r[:3]}')
    check(r[3] == ['Foi a mais longa até agora, com 2,20 km a mais.', 'É a 4ª atividade desta semana.'] and r[4] == ['Você terminou mais rápido do que começou.'], f'fim: mais longa, semana e final forte {r[3:5]}')
    check(r[5] == 'Primeira pedalada registrada' and r[6] == 'Primeira corrida registrada' and r[7] == ['É a 4ª atividade desta semana.'], f'fim: outra modalidade, histórico posterior e atividade sem distância {r[5:]}')
    c.close()


def compartilhar(b):
    """Compartilhar: a pessoa vê a imagem antes, e ela vai mesmo para a lista de apps; nada sai antes do toque."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "window.__env=[];Object.assign(window.AtlasNative,{speak:()=>{},vibrate:()=>{},keepScreenOn:()=>{},saveImage:(n,m,d,s)=>__env.push(['img',n,m,d.length>5000,s]),saveFile:n=>__env.push(['arq',n]),shareText:(t,w)=>__env.push(['txt',t,w])});")
    p = begin(goto(c, SAUDE))
    at = "([id,sport,dist,gain])=>A64.saveAct({id,sport,name:'Teste '+id,start:'2026-12-20T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:2700,elapsed:2700,gain,splits:[],best:{}})"
    p.evaluate(at, ['c1', 'run', 7500, 0])
    p.evaluate(at, ['y1', 'yoga', 0, 0])
    p.evaluate("A64.detail('c1')")
    p.click('#a64dlg [data-a64=share]')
    until(p, "document.querySelector('#a64shi')?.naturalWidth===1080")
    check(p.evaluate('__env.length') == 0, 'compartilhar: abre a prévia, e nada sai sozinho')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.shv button')].filter(x=>x.offsetParent).every(x=>x.getBoundingClientRect().height>=44)})()"), 'compartilhar: cabe em 320 px, com alvos de 44 px')
    p.click('[data-a64=shimg][data-v="1"]')
    p.click('[data-a64=shimg][data-v="0"]')
    p.click('[data-a64=shtxt]')
    r = p.evaluate('__env')
    check(r[0] == ['img', 'atividade-2026-12-20.png', 'image/png', True, True] and r[1][4] is False and len(r) == 3 and r[2][2] is True and '7,50 km em 45:00 (6:00 /km)' in r[2][1], f'compartilhar: imagem para os apps, só salvar e texto {r}')
    p.click('[data-a64=shfoto]')
    check(p.locator('#fo92').is_visible(), 'compartilhar: Usar uma foto minha abre o editor')
    p.click('#fo92 [data-f92=x]')
    p.click('#a64dlg .a64-back')
    check(p.inner_text('#a64title') == 'Teste c1' and p.locator('.gl91').count() == 1, 'compartilhar: voltar refaz a atividade inteira, com todas as partes')
    p.evaluate("()=>{A64.resetNav();__env.length=0;A64.detail('y1')}")
    p.click('#a64dlg [data-a64=share]')
    p.click('[data-a64=shtxt]')
    x = p.evaluate('__env[0][1]')
    check('45:00' in x and 'km' not in x and '—' not in x and p.locator('[data-a64=shfoto]').count() == 0, f'compartilhar: atividade sem distância não mostra número vazio {x!r}')
    c.close()


def telas(b):
    for w in (320, 390):
        c = b.new_context(viewport={'width': w, 'height': 700})
        p = begin(goto(c, SAUDE))
        p.evaluate("A64.show('Tela 1','<button>x</button>')")
        p.evaluate("document.querySelector('#a64dlg .a64-x').focus()")
        p.evaluate("A64.show('Tela 2','<button>y</button>')")
        check(p.evaluate("document.activeElement.id") == 'a64title', f'{w}px: trocar de tela em Atividades leva o foco ao título')
        r = p.evaluate("""()=>{A64.show('Abas','<div class="a64-tabs"><button>Atividades</button><button>Progresso</button><button>Segmentos</button><button>Equipamentos</button></div>');
         return [...document.querySelectorAll('#a64dlg .a64-tabs button,#a64dlg .a64-x,#a64dlg .a64-back')].filter(e=>e.offsetParent).map(e=>[e.textContent,Math.round(e.getBoundingClientRect().height),e.scrollWidth<=e.clientWidth])}""")
        check(all(h >= 44 and cabe for _, h, cabe in r), f'{w}px: abas inteiras e alvos de 44px {r}')
        c.close()


def publico(b):
    c = b.new_context(viewport={'width': 320, 'height': 700})
    for pagina in ('index.html', 'web/index.html', 'web/saude.html', 'web/vida.html'):
        p = goto(c, PUB + pagina)
        icone = p.evaluate("document.querySelector('link[rel=icon]')?.href||''")
        check(icone and p.request.get(icone).ok, f'{pagina}: ícone da aba existe')
        if 'vida' not in pagina:
            check(p.locator('meta[name=description]').count() == 1 and p.locator('meta[name=theme-color]').count() == 1, f'{pagina}: descrição e cor do tema')
        if 'index' in pagina:
            img = p.get_attribute('meta[property="og:image"]', 'content')
            check(img.startswith('https://') and (ROOT / PUB / 'web' / img.split('/web/', 1)[1]).is_file(), f'{pagina}: imagem do convite publicada')
            check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('summary,footer a')].every(e=>e.getBoundingClientRect().height>=44)"), f'{pagina}: 320px sem rolagem lateral e alvos de 44px')
            check(not p.evaluate(AUDIT), f'{pagina}: auditoria de acessibilidade')
    # quem chega por um convite no celular: entende, vê e instala
    p = goto(c, PUB + 'index.html')
    check(p.evaluate("(()=>{const r=document.getElementById('baixar').getBoundingClientRect();return r.bottom<innerHeight})()"), 'página: o botão de baixar aparece sem rolar, em 320 × 700')
    p.evaluate("()=>document.querySelectorAll('.pg-shots img').forEach(e=>e.loading='eager')")
    until(p, "[...document.querySelectorAll('.pg-shots img')].every(e=>e.complete&&e.naturalWidth===540&&e.alt)")
    check(p.locator('.pg-shots img').count() == 6, 'página: as seis telas carregam e têm descrição')
    check(p.evaluate("(()=>{const a=document.querySelector('.pg-shots');return a.scrollWidth>a.clientWidth&&a.tabIndex===0})()"), 'página: as telas rolam para o lado, também pelo teclado')
    p.evaluate("()=>document.getElementById('baixar').addEventListener('click',e=>e.preventDefault())")
    p.click('#baixar')
    until(p, "document.activeElement.id==='instalar'")
    check(p.evaluate("(()=>{const r=document.getElementById('instalar').getBoundingClientRect();return r.top>=-5&&r.top<200})()"), 'página: depois de baixar, mostra como instalar')
    p.evaluate("()=>document.querySelectorAll('details').forEach(e=>e.open=true)")
    ajuda = p.inner_text('.pg-help')
    check(all(t in ajuda for t in ('Bloqueador automático', 'Play Protect', 'App não instalado', 'iPhone')) and 'Não desligue o Play Protect' in ajuda, 'página: explica o que fazer se o Android barrar')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'página: ajuda aberta passa na auditoria e cabe em 320px')
    escuro = b.new_context(viewport={'width': 360, 'height': 740}, color_scheme='dark', user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)')
    q = goto(escuro, PUB + 'index.html')
    check(not q.evaluate(AUDIT), 'página: tema escuro passa na auditoria')
    check(q.evaluate("[...document.querySelectorAll('.pg-hero .actions a')].sort((a,b)=>a.getBoundingClientRect().top-b.getBoundingClientRect().top)[0].textContent") == 'Usar no navegador', 'página: no iPhone, o navegador vem primeiro')
    escuro.close()
    p = goto(c, PUB + 'index.html')
    icone = "getComputedStyle(document.querySelector('#hubSound .hub-stop')).display!=='none'"
    check(not p.evaluate(icone), 'som parado: ícone de tocar')
    p.click('#hubSound')
    until(p, icone)
    check(True, 'som tocando: ícone muda mesmo sem o texto')
    c.route('**/*.mp3', lambda r: r.abort())
    p = goto(c, PUB + 'index.html')
    p.click('#hubSound')
    until(p, "document.getElementById('hubSoundStatus').getBoundingClientRect().width>50")
    check('Não foi possível' in p.inner_text('#hubSoundStatus') and p.inner_text('#hubSound .hub-sound-text') == 'Ouvir MR', 'falha no som aparece na tela e o botão volta ao início')
    conf = p.evaluate("t=>JSON.parse(new DOMParser().parseFromString(t,'text/html').getElementById('atlas-config').textContent)", (ROOT / 'build-web/hub/www/index.html').read_text(encoding='utf-8'))
    check([x['id'] for x in conf['products']] == json.loads((ROOT / 'atlas.config.json').read_text(encoding='utf-8'))['publicProductIds'], 'APK do MR: convite só oferece apps públicos')
    c.close()


def visual(b):
    c, p = gravar(b)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 200000, 60))
    until(p, 'A64.state().pts.length===60')
    fim = p.locator('#a64dlg .a64-finish')
    check('Segure para concluir' in fim.inner_text(), 'gravação: o botão pede para segurar')
    fim.click()
    check(p.evaluate('!!A64.state()') and 'toque de novo' in fim.inner_text(), 'gravação: um toque sem querer não encerra')
    p.wait_for_timeout(4200)
    fim.dblclick()
    check(p.evaluate('!!A64.state()'), 'gravação: toque duplo rápido não encerra')
    p.wait_for_timeout(4200)
    fim.click(delay=300)
    check(p.evaluate('!!A64.state()'), 'gravação: soltar antes da hora não encerra')
    fundo = "getComputedStyle(document.getElementById('a64dlg')).backgroundColor"
    check(p.evaluate(fundo) == 'rgb(18, 3, 47)', 'gravação: fundo escuro no tema automático')
    p.evaluate("R89.setLook('mode','light');document.getElementById('ap89').close()")
    check(p.evaluate(fundo) == 'rgb(255, 255, 255)', 'gravação: quem escolheu o tema claro continua no claro')
    p.wait_for_timeout(4200)
    fim.click(delay=1000)
    until(p, 'state.act64.acts.length===1&&!A64.state()')
    check(True, 'gravação: segurar conclui e salva')
    p.wait_for_timeout(2600)
    check(p.evaluate("!document.querySelector('#a64body line[style*=hidden],.abre109')&&document.querySelectorAll('#a64body .a64-route line').length>5"), 'treino aberto: o percurso termina inteiro na tela')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.evaluate("mutate(s=>{const a=s.act64.acts[0];for(let i=1;i<12;i++){const d=shift(today(),-7*i);s.act64.acts.push({...a,id:'v'+i,start:d+'T07:00:00',name:'Treino '+i})}})")
    p.click('#nav90 [data-t90=voce]')
    p.click('.se101 [data-s101="voce.reg"]')
    check(p.locator('#reg109 .rg109').count() == 8 and p.locator('#atlas-empty').is_hidden(), 'registros: mostra as atividades gravadas, sem o convite de lista vazia')
    p.click('#reg109 .mais109')
    check(p.locator('#reg109 .rg109').count() == 12, 'registros: ver mais')
    p.locator('#reg109 .rg109').nth(1).click()
    check(p.inner_text('#a64title') == 'Treino 1', 'registros: tocar abre o treino')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('.se101 [data-s101="voce.evol"]')
    check(p.locator('#ev109').is_visible() and p.locator('#ev109 path:not(.b109)').count() == 8, 'evolução: oito semanas em barras')
    check(not p.evaluate(AUDIT), 'evolução: auditoria de acessibilidade')
    p.click('.se101 [data-s101="voce.reg"]')
    check(not p.evaluate(AUDIT), 'registros: auditoria de acessibilidade')
    p.click('#nav90 [data-t90=inicio]')
    check(p.evaluate("document.getAnimations().filter(a=>['lap89','flame89'].includes(a.animationName)).every(a=>a.effect.getTiming().iterations<9)"), 'início: a luz da pista e a chama param sozinhas')
    c.close()


def corte(b):
    c, p = gravar(b)
    aid = p.evaluate("""()=>{const P=[],T=Date.now()-6e6;let x=0,t=0;for(;t<1800;t+=3){x+=9;P.push([-29.68+x/111320,-51.13,T+t*1000,20])}
      const u=P.at(-1);for(let y=0;t<2400;t+=3){y+=33;P.push([u[0],u[1]+y/97000,T+t*1000,20])}
      const a=A64.buildAct(P,{sport:'run',src:'gps'});A64.saveAct(a);render();return a.id}""")
    orig = p.evaluate("id=>state.act64.acts.find(a=>a.id===id)", aid)
    p.evaluate("id=>A64.detail(id)", aid)
    check('de carro' in p.inner_text('.cx110'), 'corte: percebe o trecho de carro no fim')
    p.click('.cx110 button')
    check(p.locator('#cl110').count() == 1 and 'era ' in p.inner_text('#cs110'), 'corte: mostra antes e depois na hora')
    check(not p.evaluate(AUDIT), 'corte: auditoria de acessibilidade')
    p.click('[data-c110=save]')
    a = p.evaluate("id=>state.act64.acts.find(a=>a.id===id)", aid)
    check(abs(a['dist'] - 5400) < 250 and abs(a['moving'] - 1800) < 45, f"corte: distância e tempo recalculados ({a['dist']} m, {a['moving']} s)")
    check(len(a['splits']) == a['dist'] // 1000 and a['best']['1k'] > orig['best']['1k'] + 60 and '10k' not in a['best'], 'corte: parciais e recordes sem o trecho de carro')
    p.evaluate("validate(JSON.parse(JSON.stringify(state)))")
    check(p.evaluate("o=>!!A64.isDup(state.act64.acts,o)", orig), 'corte: importar de novo o mesmo treino continua sendo repetido')
    check(p.evaluate("()=>{const s=JSON.parse(JSON.stringify(state));s.act64.acts[0].cut.dist=-1;try{validate(s);return false}catch{return true}}"), 'corte: cópia original inválida é recusada no backup')
    p.click('[data-c110=undo]')
    check(p.evaluate("id=>state.act64.acts.find(a=>a.id===id)", aid) == orig, 'corte: desfazer devolve o registro original inteiro')
    r = p.evaluate("id=>{const a=state.act64.acts.find(x=>x.id===id),o=CUT110.calc(a,CUT110.base(a),100,300);return [o.start>a.start,o.splits.length===Math.floor(o.dist/1000)]}", aid)
    check(r == [True, True], 'corte: cortar o começo muda a hora de início e refaz as parciais')
    n = p.evaluate("()=>{const P=[],T=Date.now()-9e6;for(let i=0;i<600;i++)P.push([-29.7+i*9/111320,-51.2,T+i*3000,20]);return CUT110.sugere(A64.buildAct(P,{sport:'run',src:'gps'}))}")
    check(n is None, 'corte: corrida normal não recebe aviso')
    c.close()


def volta(b):
    c, p = gravar(b)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    p.evaluate("""()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);let t=Date.now()-14e5;const o=[-29.68,-51.13],ll=(x,y)=>[o[0]+y/111195,o[1]+x/(111195*Math.cos(o[0]*Math.PI/180))];A64.state().t0=t;
      window.__go=W=>{for(let i=1;i<W.length;i++){const [a,b]=[W[i-1],W[i]],n=Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/6);for(let k=1;k<=n;k++){t+=2000;A64.feed([...ll(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n),t,20,5])}}}}""")
    check(not p.locator('#vb111').is_visible(), 'volta ao início: só aparece depois de 100 m')
    p.evaluate('__go([[0,0],[0,600],[600,600]])')
    p.locator('#vb111').click()
    check(p.locator('#vt111').is_visible() and '1,2 quilômetro' in ' '.join(p.evaluate('__said')) and 'Dê meia-volta.' in p.evaluate('__said'), 'volta ao início: diz a distância e manda dar meia-volta')
    check(not p.evaluate(AUDIT), 'volta ao início: auditoria de acessibilidade')
    p.evaluate("()=>{__said.length=0;__go([[600,600],[300,600]])}")
    check(not any('saiu do caminho' in x or 'vire' in x for x in p.evaluate('__said')), 'volta ao início: em linha reta, sem aviso à toa')
    p.evaluate("__go([[300,600],[300,480]])")
    check(any('saiu do caminho' in x and 'atrás de você' in x for x in p.evaluate('__said')), 'volta ao início: avisa quem saiu do caminho e para que lado ele está')
    check(p.evaluate("JSON.parse(localStorage.getItem('atlas.rec64')||'{}').vt111?.t>0"), 'volta ao início: continua valendo se o app for fechado')
    p.evaluate("()=>{__said.length=0;__go([[300,480],[300,600],[0,600],[0,300]])}")
    d = p.evaluate('__said')
    check(any('De volta ao caminho' in x for x in d) and any('vire à esquerda' in x for x in d), 'volta ao início: volta ao caminho e avisa a curva')
    p.evaluate("()=>{__said.length=0;__go([[0,300],[0,0]])}")
    check('Você chegou ao ponto de partida.' in p.evaluate('__said') and p.evaluate("!A64.state().vt111") and p.locator('#vt111').count() == 0, 'volta ao início: avisa a chegada e para de guiar')
    n = p.evaluate("""()=>{const P=[];let t=0;for(let y=0;y<=2000;y+=6)P.push([-29.68+y/111195,-51.13,t+=2000,0,5]);for(let y=2000;y>=1200;y-=6)P.push([-29.68+y/111195,-51.13+6/96600,t+=2000,0,5]);return VT111.trilha(P,'run').tot}""")
    check(abs(n - 1200) < 40, f'volta ao início: não refaz o trecho de ida e volta ({n:.0f} m)')
    c.close()


def treino_link(b):
    """Treino enviado por link: quem recebe confere antes de salvar, e o que vem adulterado não entra."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 700})
    p.evaluate("""()=>{window.__zap=[];AtlasNative.shareText=(t,w)=>__zap.push([t,w]);A64.resetNav();document.querySelector('[data-a69=hub]').click()}""")
    p.locator('#a64dlg [data-a69=new]').click()
    p.fill('#n69', 'Tiros <b>de</b> terça')
    p.fill('#tp70', '5:00')
    p.locator('[data-a69=savew]').click()
    p.locator('[data-t114=envia]').click()
    check(not p.evaluate(AUDIT) and p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))"), 'treino por link: tela de envio acessível e sem rolagem lateral em 320px')
    p.fill('#nm114', '  ')
    p.locator('[data-t114=whats]').click()
    check(p.evaluate('__zap.length') == 0 and 'nome' in p.inner_text('#a64msg'), 'treino por link: sem nome, não envia')
    p.fill('#nm114', 'Tiros <b>de</b> terça')
    p.locator('[data-t114=whats]').click()
    msg, zap = p.evaluate('__zap[0]')
    check(zap and '5 × Tiro 400 m' in msg and 'alvo 4:50' in msg and '/treino.html#t=' in msg, f'treino por link: mensagem com as etapas e o link {msg!r}')
    cod = msg.rsplit('#t=', 1)[1]
    dados = json.loads(base64.urlsafe_b64decode(cod + '=' * (-len(cod) % 4)))
    check(dados == [1, 'Tiros <b>de</b> terça', 0, [[0, 0, 600], [5, [[1, 1, 400, [290, 310], 0], [2, 0, 90]]], [3, 0, 300]]], f'treino por link: só nome, esporte e etapas {dados}')
    p.evaluate("()=>{document.getElementById('a64dlg').close();location.hash='#treino=" + cod + "'}")
    until(p, "document.getElementById('a64title')?.textContent==='Treino recebido'")
    check(p.locator('[data-t114=abre]').count() == 1 and p.locator('[data-t114=salva]').count() == 0, 'treino por link: não duplica um treino que já existe')
    c.close()

    faz = lambda d: base64.urlsafe_b64encode((d if isinstance(d, str) else json.dumps(d)).encode()).decode().rstrip('=')
    ok_ = [[4, 0, 600]]
    ruins = {'versão nova': [2, 'x', 0, ok_], 'sem nome': [1, ' \u202e ', 0, ok_], 'nome que não é texto': [1, {}, 0, ok_], 'esporte': [1, 'x', 3, ok_], 'esporte em texto': [1, 'x', 'length', ok_],
             'etapa desconhecida': [1, 'x', 0, [[9, 0, 600]]], 'tipo do protótipo': [1, 'x', 0, [['constructor', 0, 600]]], 'valor em texto': [1, 'x', 0, [[4, 0, '<img src=x>']]], 'tempo absurdo': [1, 'x', 0, [[4, 0, 10**9]]],
             'repetição dentro de repetição': [1, 'x', 0, [[2, [[2, ok_]]]]], 'repetições demais': [1, 'x', 0, [[50, ok_ * 5]]], 'etapas demais': [1, 'x', 0, ok_ * 41], 'ritmo inválido': [1, 'x', 0, [[4, 0, 600, ['<b>', 1], 0]]],
             'sem etapas': [1, 'x', 0, []], 'campo a mais': [1, 'x', 0, ok_, 1], 'objeto': {'v': 1}, 'não é JSON': 'isto não é um treino'}
    c, p = gravar(b)
    nulos = {k: p.evaluate('c=>TR114.read(c)', faz(v)) for k, v in ruins.items()}
    check(all(v is None for v in nulos.values()), f'treino por link: recusa {[k for k, v in nulos.items() if v] or len(nulos)} links adulterados')
    check(p.evaluate('c=>TR114.read(c.slice(0,-9))', cod) is None and p.evaluate("()=>TR114.read('A'.repeat(4001))") is None, 'treino por link: recusa link cortado ou grande demais')
    check(p.evaluate('c=>TR114.read(c)', faz([1, 'Leve\u202e\n' + 'a' * 90, 0, ok_]))['name'] == 'Leve ' + 'a' * 55, 'treino por link: nome limpo e com até 60 letras')
    check(p.evaluate("""()=>[...WO69.TPL,...Object.values(WO69.PLANS).flatMap(x=>x.weeks.flat()).map(x=>({...x,sport:'run'}))].every(w=>{const r=TR114.read(TR114.code(w));return r&&JSON.stringify(r.steps)===JSON.stringify(w.steps)})"""), 'treino por link: todos os treinos do app vão e voltam iguais')
    p.evaluate("()=>{location.hash='#treino=" + faz(ruins['tempo absurdo']) + "'}")
    until(p, "document.getElementById('a64title')?.textContent==='Treino recebido'")
    check('Nada foi salvo' in p.inner_text('#a64body') and p.evaluate("!state.wo69?.custom?.length"), 'treino por link: link ruim explica e não salva')
    p.locator('[data-t114=cola]').click()
    p.fill('#cl114', 'oi, tudo bem?')
    p.locator('[data-t114=ver]').click()
    check('Não encontrei' in p.inner_text('#a64msg'), 'treino por link: texto sem treino é avisado')
    check(not p.evaluate(AUDIT), 'treino por link: tela de colar acessível')
    p.fill('#cl114', msg)
    p.locator('[data-t114=ver]').click()
    check(p.inner_text('#a64body h3') == 'Tiros <b>de</b> terça' and p.locator('#a64body h3 b').count() == 0 and p.locator('.av69').count() == 1 and not p.evaluate("!!state.wo69?.custom?.length"), 'treino por link: mostra antes de salvar, sem interpretar o nome como código')
    check(not p.evaluate(AUDIT), 'treino por link: conferência acessível')
    p.locator('[data-t114=salva]').click()
    check(p.evaluate("state.wo69.custom.length===1&&!A64.state()&&WO69.stepsOK(state.wo69.custom[0].steps)") and 'salvo' in p.inner_text('#a64msg'), 'treino por link: salva só com o toque e não começa sozinho')
    p.evaluate("()=>{document.getElementById('a64dlg').close();mutate(s=>{while(s.wo69.custom.length<50)s.wo69.custom.push({...s.wo69.custom[0],id:'x'+s.wo69.custom.length})});location.hash='#treino=" + faz([1, 'Outro', 0, ok_]) + "'}")
    p.locator('[data-t114=salva]').click()
    check('50 treinos' in p.inner_text('#a64msg') and p.evaluate('state.wo69.custom.length===50'), 'treino por link: avisa quando a lista está cheia')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.evaluate("()=>{location.hash='#treino=" + faz([1, 'Outro', 0, ok_]) + "'}")
    until(p, "document.getElementById('a64msg').textContent.includes('terminar esta gravação')")
    check(p.evaluate("!!A64.state()") and p.inner_text('#a64title') != 'Treino recebido', 'treino por link: não interrompe uma gravação')
    c.close()

    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE + '#treino=' + cod))
    until(p, "document.querySelector('dialog[open] #a64title')?.textContent==='Treino recebido'")
    check(p.evaluate("location.hash===''"), 'treino por link: no primeiro uso, aparece depois dos termos')
    c.close()

    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile')
    pedidos = []
    c.on('request', lambda q: pedidos.append(q.url))
    p = goto(c, PUB + 'treino.html#t=' + cod)
    check(p.inner_text('h1') == 'Tiros <b>de</b> terça' and p.locator('h1 b').count() == 0 and '5 × Tiro 400 m · alvo 4:50–5:10/km + Recuperação 1 min 30 s' in p.inner_text('ol'), 'página do treino: mostra o nome e as etapas')
    a = p.get_attribute('#a', 'href')
    check(a.startswith('intent://treino/' + cod + '#Intent;scheme=saudeia;package=br.com.atlasia.saude;') and p.locator('#a').is_visible() and not p.locator('#f').is_visible(), 'página do treino: abre o RUN by MR no Android')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'página do treino: acessível e sem rolagem lateral em 320px')
    check(len(pedidos) == 1, f'página do treino: nenhum outro acesso à rede {pedidos}')
    p.evaluate("()=>{location.hash+='&sem=1'}")
    until(p, "!document.getElementById('f').hidden")
    check(True, 'página do treino: sem o app, explica como instalar')
    p.evaluate("()=>{location.hash='#t=" + faz(ruins['valor em texto']) + "'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(not p.locator('#a').is_visible() and not p.locator('#w').is_visible() and p.locator('img').count() == 0, 'página do treino: link adulterado não abre o app')
    c.close()
    c = b.new_context(viewport={'width': 390, 'height': 844})
    p = goto(c, PUB + 'treino.html#t=' + cod)
    check(not p.locator('#a').is_visible(), 'página do treino: fora do Android, só no navegador')
    p.click('#w')
    p = begin(p)
    until(p, "document.querySelector('dialog[open] #a64title')?.textContent==='Treino recebido'")
    check(True, 'página do treino: abre o treino no app do navegador')
    c.close()


def semana_link(b):
    """Semana de treinos em um só link: cabe no WhatsApp, a pessoa vê tudo e escolhe o que salvar."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 700})
    p.evaluate("""()=>{window.__zap=[];AtlasNative.shareText=(t,w)=>__zap.push([t,w]);mutate(s=>{s.wo69={custom:[{...WO69.buildCustom({name:'Subida <i>forte</i>',sport:'run',wu:15,rep:10,by:'time',v:60,rest:120,cd:10,pace:'4:30',zone:'3'}),id:'sub'}],plan:null}});A64.resetNav();document.querySelector('[data-a69=hub]').click()}""")
    p.locator('[data-t114=semana]').click()
    p.locator('[data-t114=confere]').click()
    check('pelo menos um' in p.inner_text('#a64msg'), 'semana por link: vazia não segue')
    check(not p.evaluate(AUDIT) and p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))"), 'semana por link: montagem acessível e sem rolagem lateral em 320px')
    p.fill('#ns114', 'Semana 3')
    p.select_option('#d1141', 'my:sub')
    p.select_option('#d1143', 'tpl:t800')
    p.select_option('#d1146', 'tpl:tempo20')
    p.locator('[data-t114=confere]').click()
    check(p.locator('.cd114').count() == 3 and 'Terça: Subida <i>forte</i>' in p.inner_text('#a64body') and p.locator('.cd114 i:not(svg *,.pf332 *)').count() == 0, 'semana por link: mostra os treinos antes de enviar')
    p.locator('#a64dlg .a64-back').click()
    check(p.input_value('#d1141') == 'my:sub' and p.input_value('#ns114') == 'Semana 3', 'semana por link: voltar mantém as escolhas')
    p.locator('[data-t114=confere]').click()
    p.locator('[data-t114=whatsem]').click()
    msg, zap = p.evaluate('__zap[0]')
    cod = msg.rsplit('#t=', 1)[1]
    dados = json.loads(base64.urlsafe_b64decode(cod + '=' * (-len(cod) % 4)))
    check(zap and '• Terça: Subida' in msg and dados[0] == 2 and dados[1] == 'Semana 3' and [(x[0], x[1], len(x)) for x in dados[2]] == [(1, 'Subida <i>forte</i>', 4), (3, 'Tiros 5 × 800 m', 4), (6, 'Ritmo forte 20 min', 4)], f'semana por link: só nomes, dias, esporte e etapas {dados}')
    tam = p.evaluate("""()=>{const w=WO69.buildCustom({name:'Tiros longos em subida com recuperação ativa e coordenação já',sport:'run',wu:15,rep:12,by:'dist',v:1000,rest:120,cd:10,pace:'4:30',zone:'3'});return 'https://mrgroup-ia.github.io/apps/treino.html#t='.length+TR114.codeSem({name:'Semana de preparação para a maratona',dias:[0,1,2,3,4,5,6].map(dia=>({dia,...w}))}).length}""")
    check(tam <= 2000, f'semana por link: sete treinos com nome longo, ritmo e zona cabem no link ({tam} caracteres)')
    check(p.evaluate("""()=>{const steps=Array.from({length:40},()=>({k:'run',by:'time',v:600,p:[290,310]}));try{TR114.codeSem({name:'x',dias:[0,1,2,3,4,5,6].map(dia=>({dia,name:'x',sport:'run',steps}))});return false}catch(e){return /grande demais/.test(e.message)}}"""), 'semana por link: grande demais é avisada antes de enviar')

    faz = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
    e, dia = [[4, 0, 600]], lambda n, *r: [n, 'x', 0, [[4, 0, 600]], *r]
    ruins = [[2, 'x', []], [2, 'x', [dia(1), dia(1)]], [2, 'x', [dia(3), dia(1)]], [2, 'x', [dia(7)]], [2, 'x', [dia(-1)]], [2, 'x', [dia('1')]], [2, 'x', [dia(0, 1)]], [2, 'x', [dia(0), [1, 'x', 0, [[4, 0, 10**9]]]]],
             [2, '  ', [dia(0)]], [2, 'x', [dia(0)], 1], [2, 'x', {'0': dia(0)}], [2, 'x', [None]], [2, 'x', [[0, 'x', 5, e]]], [2, 'x', [dia(i) for i in range(7)] + [dia(8)]]]
    r = [p.evaluate('c=>TR114.readSem(c)||TR114.read(c)', faz(x)) for x in ruins]
    check(not any(r), f'semana por link: recusa {len(ruins)} links adulterados')
    p.evaluate("()=>{document.getElementById('a64dlg').close();location.hash='#treino=" + faz([6, 'x', []]) + "'}")
    until(p, "document.getElementById('a64body').textContent.includes('versão mais nova')")
    check(True, 'semana por link: link de versão futura pede para atualizar')
    p.evaluate("()=>document.getElementById('a64dlg').close()")

    p.evaluate("()=>{location.hash='#treino=" + cod + "'}")
    until(p, "document.getElementById('a64title')?.textContent==='Semana recebida'")
    check(p.locator('.cd114 .st69').count() == 3 and p.locator('.av69').count() == 1 and p.evaluate('state.wo69.custom.length===1'), 'semana por link: mostra todas as etapas e não salva nada sozinha')
    check(not p.evaluate(AUDIT) and p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))"), 'semana por link: conferência acessível e sem rolagem lateral em 320px')
    for x in p.locator('.cd114 input').all():
        x.uncheck()
    check(p.locator('[data-t114=salvasem]').is_disabled(), 'semana por link: sem nada marcado, não salva')
    p.locator('.cd114 input').nth(0).check()
    p.locator('.cd114 input').nth(2).check()
    check(p.inner_text('[data-t114=salvasem]') == 'Salvar 2 treinos', 'semana por link: o botão diz quantos serão salvos')
    p.locator('[data-t114=salvasem]').click()
    check(p.evaluate("state.wo69.custom.map(x=>x.name)") == ['Subida <i>forte</i>', 'Ter: Subida <i>forte</i>', 'Dom: Ritmo forte 20 min'] and '2 treinos salvos' in p.inner_text('#a64msg'), 'semana por link: salva só os escolhidos, com o dia no nome')
    p.evaluate("()=>{document.getElementById('a64dlg').close();location.hash='#treino=" + cod + "'}")
    until(p, "document.getElementById('a64title')?.textContent==='Semana recebida'")
    check(p.locator('.cd114 input').count() == 1, 'semana por link: abrir de novo não oferece o que já foi salvo')
    p.evaluate("()=>{document.getElementById('a64dlg').close();mutate(s=>{while(s.wo69.custom.length<49)s.wo69.custom.push({...s.wo69.custom[0],id:'x'+s.wo69.custom.length})});location.hash='#treino=" + faz([2, 'x', [dia(0), dia(1)]]) + "'}")
    p.locator('[data-t114=salvasem]').click()
    check('Só cabe mais 1' in p.inner_text('#a64msg') and p.evaluate('state.wo69.custom.length===49'), 'semana por link: se não couberem todos, avisa e não salva pela metade')
    c.close()

    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile')
    p = goto(c, PUB + 'treino.html#t=' + cod)
    check(p.inner_text('h1') == 'Semana 3' and p.locator('ol li').count() == 3 and 'Terça: Subida <i>forte</i> (Corrida)' in p.inner_text('ol') and p.locator('#v').is_visible() and cod in p.get_attribute('#a', 'href'), 'página do treino: mostra a semana e abre o app')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'página do treino: semana acessível e sem rolagem lateral em 320px')
    p.evaluate("()=>{location.hash='#t=" + faz(ruins[7]) + "'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(not p.locator('#a').is_visible() and not p.locator('#v').is_visible(), 'página do treino: semana adulterada não abre o app')
    c.close()


def primeiros_minutos(b):
    """Primeira vez no app: poucas telas até gravar, permissão só ao gravar e um cartão que mostra por onde começar."""
    pede = GPS.replace("gpsPermission:()=>'granted',gpsRequest:()=>{}", "gpsPermission:()=>window.__ok?'granted':'ask',gpsRequest:()=>{window.__calls.push('pede')},requestNotificationPermission:()=>window.__calls.push('notifica'),hrPermission:()=>'ask',hrRequest:()=>window.__calls.push('cinta')")
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(pede)
    p = goto(c, SAUDE)
    p.wait_for_selector('#atlas-overlay h1')
    check('abre logo depois' not in p.inner_text('#atlas-overlay'), 'primeira vez: sem link, os termos não falam de treino recebido')
    for cb in p.locator('#atlas-overlay input[type=checkbox]').all():
        cb.check()
    p.get_by_role('button', name='Concordo e quero continuar').click()
    until(p, "document.querySelector('#prof84 [data-p84=save]')?.offsetHeight>0")
    check(p.evaluate("(document.getElementById('atlas-overlay')?.hidden??true)&&!document.querySelector('dialog[open]')"), 'primeira vez: dos termos vai direto para a escolha da modalidade')
    check(p.locator('#prof84 select:visible').count() == 0 and not p.evaluate(AUDIT), 'primeira vez: nível, objetivo e meta ficam recolhidos')
    p.click('#prof84 [data-p84=tog][data-sp=run]')
    p.click('.pf84o summary')
    p.select_option('#prof84 [data-p84=obj]', 'prova')
    check(p.locator('#prof84 [data-p84=lvl]').is_visible() and p.input_value('#prof84 [data-p84=lvl]') == 'ini', 'primeira vez: as opções continuam abertas depois de mudar uma, e o nível começa em iniciante')
    p.click('#prof84 [data-p84=save]')
    check(p.evaluate("state.prof84.mods[0].obj==='prova'&&state.prof84.mods[0].lvl==='ini'") and p.locator('#ini115').is_visible(), 'primeira vez: o Início mostra por onde começar')
    check(not p.evaluate(AUDIT) and p.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#ini115 button')].every(b=>b.offsetHeight>=44)"), 'por onde começar: acessível e cabe em 320px')
    check(p.locator('#summary').is_hidden() and p.evaluate("()=>{document.querySelector('a.skip').click();return document.activeElement.id}") == 'ini115', 'por onde começar: ocupa o lugar da pista zerada, e o atalho de teclado leva a ele')
    check(p.evaluate('__calls.length') == 0, 'primeira vez: nenhuma permissão pedida antes da hora')
    for k, titulo in (('hub', 'Treinos e planos'), ('onde', 'Onde treinar'), ('cola', 'Recebi um treino'), ('hist', 'Importar ou registrar')):
        if k in ('onde', 'cola', 'hist'):
            p.evaluate("document.querySelector('.mf115').open=true")
        p.click(f'[data-n115={k}]')
        until(p, f"document.querySelector('dialog[open] #a64title')?.textContent==='{titulo}'")
        p.evaluate("()=>document.getElementById('a64dlg').close()")
    check(True, 'por onde começar: cada atalho abre a sua tela')
    check('sem prazo de teste' in p.inner_text('#ini115') and p.locator('#ini115 .primary').count() == 1 and 'primeiro treino' in p.inner_text('#ini115 .primary'), 'por onde começar: diz que é grátis e destaca o primeiro treino')
    p.click('#ini115 .primary')
    until(p, "document.querySelector('dialog[open] [data-g91=go]')")
    check(p.evaluate('__calls.length') == 0 and not p.evaluate(AUDIT), 'primeiro treino: mostra o que vai acontecer antes de começar, sem pedir permissão')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.click('[data-n115=prova]')
    until(p, "document.body.dataset.t==='provas'")
    p.evaluate("NAV90.go('inicio')")
    p.click('[data-n115=grava]')
    check(p.is_visible('#pm115') and 'Durante o uso do app' in p.inner_text('#pm115') and p.evaluate('__calls.length') == 0, 'permissão: a explicação vem antes da pergunta do Android')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    check(p.evaluate('__calls.join()') == 'pede' and p.locator('#a64perm').is_hidden(), 'permissão: a localização só é pedida ao gravar')
    p.evaluate("()=>{A64.state().t0-=60000;atlasShell.onGpsPermission(false)}")
    check(p.locator('#a64perm').is_visible() and 'Sem permissão' in p.inner_text('#a64gps') and not p.evaluate(AUDIT), 'permissão: se negar, explica e deixa pedir de novo')
    p.click('#a64perm')
    p.evaluate("()=>{window.__ok=true;atlasShell.onGpsPermission(true)}")
    check(p.evaluate("__calls.join()==='pede,pede,clear,start'&&Date.now()-A64.state().t0<5000&&!A64.state().err") and p.locator('#a64perm').is_hidden(), 'permissão: ao permitir, começa a gravar e o tempo da espera não conta')
    p.evaluate("()=>{A64.state();document.querySelector('#a64dlg').close()}")
    check(p.locator('#ini115').count() == 0 or p.evaluate("(INI115.paint(),!document.getElementById('ini115'))"), 'por onde começar: some durante a gravação')
    c.close()

    c, p = gravar(b)
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-23',mods:[{sp:'run',obj:'saude',lvl:'ini'}]}})")
    p.click('[data-n115=fim]')
    p.reload()
    until(p, "window.INI115")
    check(p.locator('#ini115').count() == 0, 'por onde começar: Ocultar vale para sempre')
    p.evaluate("()=>{localStorage.removeItem('atlas.ini115');render()}")
    check(p.locator('#ini115').count() == 1, 'por onde começar: sem atividades, aparece')
    p.evaluate("()=>A64.saveAct({...A64.buildAct(Array.from({length:60},(_,i)=>[-29.68+i*1e-4,-51.13,Date.now()-36e5+i*5000,0,5]),{sport:'run',src:'gps'})})")
    until(p, "!document.getElementById('ini115')&&document.getElementById('rit89').offsetHeight>0")
    check(True, 'por onde começar: some depois da primeira atividade')
    c.close()

    c = b.new_context(viewport={'width': 390, 'height': 844})
    p = goto(c, SAUDE + '#treino=WzEsIlRyZWlubyBkZSB0ZXN0ZSIsMCxbWzQsMCw2MDBdXV0')
    p.wait_for_selector('#atlas-overlay h1')
    check('abre logo depois' in p.inner_text('#atlas-overlay'), 'aluno novo: os termos avisam que o treino vem em seguida')
    begin(p)
    p.click('[data-t114=salva]')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    check(p.get_attribute('#prof84 [data-sp=run]', 'aria-pressed') == 'true', 'aluno novo: a modalidade do treino já vem marcada')
    p.click('#prof84 [data-sp=run]')
    check(p.get_attribute('#prof84 [data-sp=run]', 'aria-pressed') == 'false', 'aluno novo: dá para desmarcar')
    p.click('#prof84 [data-sp=run]')
    p.click('#prof84 [data-p84=save]')
    p.click('[data-n115=meu]')
    check(p.inner_text('#a64title') == 'Treino de teste', 'aluno novo: o treino recebido é o primeiro atalho')
    c.close()


def locais(b):
    """Onde treinar: a lista vem no app, a localização só é pedida no toque e não sai do aparelho nem fica guardada."""
    sys.path.insert(0, str(ROOT / 'tools/locais'))
    import locais as C
    q = lambda la, lo, d: C.struct.pack('<BII', 1, 3, 1) + C.struct.pack('<I10d', 5, lo, la, lo + d, la, lo + d, la + d, lo, la + d, lo, la)
    it = lambda **k: C.area_item({'class': 'park', 'names': {'primary': 'Parque Teste'}, 'source_tags': [('leisure', 'park')], 'geometry': q(-29.7, -53.8, .002), **k})
    r = it()
    check(r['t'] == 'p' and 4 < r['a'] < 5 and abs(r['p'][0][0] + 29.699) < 1e-4 and abs(r['p'][0][1] + 53.799) < 1e-4, f'locais: área e centro do parque {r}')
    pista = lambda *t: it(**{'class': 'track', 'names': None, 'source_tags': [('leisure', 'track'), *t]})
    check(not any((it(source_tags=[('access', 'private')]), it(names=None), it(names={'primary': 'Condomínio Teste'}), it(geometry=q(-29.7, -53.8, .0002)),
                   pista(('sport', 'horse_racing')), pista(('sport', 'athletics'), ('athletics', 'long_jump')))) and pista(('sport', 'running'))['t'] == 'c',
          'locais: privados, sem nome, pequenos e pistas de outro esporte ficam de fora')
    d = json.loads((ROOT / 'data/locais.json').read_text(encoding='utf-8'))
    check(len(d['l']) > 5000 and 'ODbL' in d['fonte'], f"locais: {len(d['l'])} no arquivo, com a licença")
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GEO + "window.__abre=[];window.open=u=>{window.__abre.push(u)};window.__nega=true;")
    fora = []
    c.on('request', lambda q: fora.append(q.url) if not re.match(r'(http://127\.0\.0\.1|data:|blob:|https://raw\.githubusercontent\.com/' + REPO + r'/main/data/corridas\.json$)', q.url) else None)
    p = begin(goto(c, SAUDE))
    until(p, "window.LOC112&&document.getElementById('loc112')")
    p.click('#nav90 [data-t90=treinos]')
    p.click('#loc112 button')
    p.wait_for_selector('#lo112 [data-l112=gps]')
    check(p.evaluate('__pedidos') == 0 and p.locator('#lo112 li').count() == 0, 'locais: abrir a tela não pede a localização')
    p.click('#lo112 [data-l112=gps]')
    until(p, "/sem permissão/.test(document.getElementById('a64msg').textContent)")
    check(p.locator('#ci112').is_visible(), 'locais: sem permissão, explica e deixa escolher a cidade')
    p.evaluate("()=>{window.__nega=false;window.__onde={latitude:-30.0370,longitude:-51.2150,accuracy:20}}")
    p.click('#lo112 [data-l112=gps]')
    until(p, "document.querySelectorAll('#lo112 li').length>3")
    t = p.inner_text('#lo112 ul')
    check('Parque Farroupilha' in t and 'de você' in p.inner_text('.de112') and 'OpenStreetMap' in p.inner_text('#lo112'), 'locais: em Porto Alegre, mostra o Parque Farroupilha, a distância e a fonte')
    ds = p.evaluate("()=>LOC112.perto(LOC112.at(),10,'').map(a=>a.d)")
    check(ds == sorted(ds) and ds[-1] <= 10, 'locais: do mais perto ao mais longe, dentro do alcance')
    check(p.evaluate("[...Array(localStorage.length).keys()].every(i=>!/30\\.03|51\\.21/.test(localStorage.getItem(localStorage.key(i))||''))&&!localStorage.getItem('atlas.loc112')"), 'locais: a localização não fica guardada')
    p.click('#lo112 li:first-child button')
    u = p.evaluate('__abre')
    check(len(u) == 1 and u[0].startswith('https://www.google.com/maps/dir/?api=1&destination=-30.') and 'origin' not in u[0], f'locais: como chegar leva só o destino {u}')
    p.click('#lo112 [data-k=c]')
    check(p.locator('#lo112 [data-k=c]').get_attribute('aria-pressed') == 'true' and all('Pista' in x for x in p.locator('#lo112 li').all_inner_texts()), 'locais: filtro por tipo')
    check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))&&[...document.querySelectorAll('#lo112 button,#lo112 select')].every(e=>e.offsetHeight>=44)"), 'locais: cabe em 320px, com botões de 44px')
    ruins = p.evaluate(AUDIT)
    check(not ruins, f'locais: auditoria de acessibilidade {ruins}')
    p.evaluate('()=>{window.__abre=[]}')
    p.click('#lo112 [data-m=f]')
    until(p, "/academias encontradas/.test(document.getElementById('lo112').textContent)")
    t = p.inner_text('#lo112')
    check('costumam ser pagas' in t and 'Overture Maps' in t and p.locator('#lo112 li').count() == 12 and 'Parque Farroupilha' not in t and p.locator('.ch112').count() == 0, 'academias: lista separada, com aviso de que podem ser pagas e a fonte')
    check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))&&[...document.querySelectorAll('#lo112 button,#lo112 select')].every(e=>e.offsetHeight>=44)") and not p.evaluate(AUDIT), 'academias: cabe em 320px e passa na auditoria de acessibilidade')
    p.click('#lo112 li:first-child button')
    p.click('#lo112 [data-l112=busca]')
    u = p.evaluate('__abre')
    check(len(u) == 2 and '/dir/?api=1&destination=' in u[0] and u[1].endswith('query=academia') and not any('30.037' in x for x in u), f'academias: rota e busca sem a localização da pessoa {u}')
    ds = p.evaluate("async()=>{const a=await LOC112.academias({lat:-29.999,lon:-51.99});return LOC112.perto({lat:-29.999,lon:-51.99},50,'',a).length}")
    A = [x for f in (ROOT / 'data/academias').glob('q*.json') for x in json.loads(f.read_text(encoding='utf-8'))]
    check(ds == sum(C.km(-29.999, -51.99, *x['p']) <= 50 for x in A) > 20, f'academias: perto da divisa entre arquivos, nenhuma fica de fora ({ds})')
    c.route('**/academias/q*', lambda r: r.abort())
    p.evaluate("()=>{window.__onde={latitude:-23.55,longitude:-46.63,accuracy:20}}")
    p.click('#lo112 [data-l112=muda]')
    p.click('#lo112 [data-l112=gps]')
    until(p, "/Não foi possível abrir a lista de academias/.test(document.getElementById('a64msg').textContent)")
    check(p.locator('#lo112 [data-l112=busca]').is_visible(), 'academias: se a lista falhar, avisa e deixa a busca no mapa')
    c.unroute('**/academias/q*')
    p.click('#lo112 [data-m=""]')
    until(p, "document.querySelector('.ch112')")
    import academias as G
    g = lambda n, conf=.9, lic='CDLA-Permissive-2.0': G.item({'names': {'primary': n}, 'taxonomy': {'primary': 'gym'}, 'confidence': conf, 'operating_status': None, 'sources': [{'license': lic}], 'addresses': [{'freeform': 'Rua Um, 10, fundos', 'locality': 'Agudo', 'country': 'BR'}], 'bbox': {'xmin': -53, 'xmax': -53, 'ymin': -29, 'ymax': -29}})
    check(g('Academia Um') == {'n': 'Academia Um', 'p': [-29, -53], 'e': 'Rua Um, 10', 'c': 'Agudo'} and not any((g('Fulana Silva'), g('Personal Trainer Ana'), g('Academia Um', .5), g('Academia Um', .9, 'outra'))), 'academias: pessoas, registros duvidosos e outras licenças ficam de fora')
    p.click('#lo112 [data-l112=muda]')
    p.select_option('#uf112', 'RS')
    p.select_option('#ci112', 'Santa Maria')
    p.click('#lo112 [data-l112=cid]')
    until(p, "/do centro de Santa Maria/.test(document.querySelector('.de112')?.textContent)")
    check('Parque Itaimbé' in p.inner_text('#lo112'), 'locais: por cidade, sem GPS')
    p.evaluate("()=>document.querySelector('dialog[open]').close()")
    p.click('#loc112 button')
    until(p, "/do centro de Santa Maria/.test(document.querySelector('.de112')?.textContent)")
    check(p.evaluate('__pedidos') == 2, 'locais: a cidade é lembrada e a localização não é pedida de novo')
    check(fora == [], f'locais: nenhum serviço de mapa é consultado {fora[:2]}')
    c.close()


def revisao(b):
    """Revisão geral da beta.59 na largura do Galaxy A07 (360 px)."""
    c = b.new_context(viewport={'width': 360, 'height': 740})
    c.add_init_script(GPS + "window.__f=[];Object.assign(window.AtlasNative,{speak:t=>__f.push(['fila',t]),speakFirst:(t,k)=>__f.push([k?'ja':'so',t]),hush:()=>__f.push(['cala']),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const X=A64,out=[];for(let i=0;i<120;i++){const d=new Date();d.setHours(6,0,0,0);d.setDate(d.getDate()-1-i*2);const t=d.getTime(),pts=[];for(let j=0;j<60;j++)pts.push([-29.7+j*3e-4,-53.8,t+j*11000,50]);
      const iso=new Date(t-d.getTimezoneOffset()*6e4).toISOString().slice(0,19);out.push(i%4===3?{id:'r'+i,sport:'workout',name:'Força '+i,start:iso,src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}:{id:'r'+i,sport:i%4===2?'ride':'run',name:'Treino '+i,start:iso,src:'gps',gear:'',rpe:0,notes:'',...X.summarize(pts,'run'),...X.packPts(pts)})}
      mutate(s=>{s.prof84={at:'2026-12-22',mods:['run','ride','workout'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))};s.act64=X.base64(s);s.act64.acts.push(...out)})}""")
    until(p, "document.querySelector('.atlas-bk')")
    vis = {}
    for aba, partes_ in (('inicio', ('hoje', 'ativ')), ('provas', ('',)), ('treinos', ('treinar', 'ferr')), ('voce', ('perfil', 'evol', 'reg'))):
        p.click(f'#nav90 [data-t90={aba}]')
        for s in partes_:
            if s:
                p.click(f'.se101 [data-s101="{aba}.{s}"]')
            vis[aba + s] = p.locator('main>.atlas-bk').is_visible()
    check([k for k, v in vis.items() if v] == ['iniciohoje', 'voceperfil'], 'revisão: o pedido de cópia de segurança só aparece em Hoje e em Perfil')
    p.click('#nav90 [data-t90=inicio]')
    p.click('.se101 [data-s101="inicio.ativ"]')
    check('Treino 0' in p.locator('#a64recent .a64-item').first.inner_text(), 'revisão: a primeira da lista é a atividade mais recente, mesmo com antigas incluídas depois')
    p.click('#a64all')
    n = lambda: p.locator('#a64dlg .a64-item').count()
    check(n() == 40 and p.locator('.a64-mais[data-a64=mais]').inner_text() == 'Ver mais (80)', 'revisão: a lista abre com 40 atividades')
    p.click('.a64-mais[data-a64=mais]')
    check(n() == 80 and p.evaluate("document.activeElement===document.querySelectorAll('#a64dlg .a64-item')[40]"), 'revisão: ver mais soma 40 e o foco vai para a primeira nova')
    check(p.evaluate("[...document.querySelectorAll('#a64dlg .a64-thumb')].every(e=>e.scrollHeight<=e.clientHeight+1)"), 'revisão: miniatura sem trajeto não corta texto')
    cor = p.evaluate("[...document.querySelectorAll('#a64dlg .a64-tabs button')].map(e=>getComputedStyle(e).backgroundColor)")
    check(cor[0] not in cor[1:], 'revisão: a parte aberta aparece marcada')
    check(not p.evaluate(AUDIT), 'revisão: lista de atividades passa na auditoria')
    p.click('#a64dlg [data-a64=busca]')
    check(p.evaluate("document.activeElement.id==='fq125'&&!document.querySelector('#a64dlg').open"), 'revisão: da lista, um toque leva à busca')
    p.fill('#fq125', 'treino 7')
    until(p, "/atividade/.test(document.getElementById('fr125').textContent)")
    p.click('#fx125')
    p.evaluate("()=>{NAV90.go('inicio');document.getElementById('a64all').click()}")
    p.click('#a64dlg [data-a64=prog]')
    check('0,00 km' not in p.inner_text('#a64body') and p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()"), 'revisão: progresso sem recorde de 0 km e sem rolar de lado')
    p.evaluate("()=>A64.detail('r2')")
    check(re.search(r'\d,\d km/h', p.locator('.a64-splits').inner_text()), 'revisão: velocidade das parciais com vírgula')
    # gravação: voz, distância e retomada
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();__f.length=0;A64.startRec('run','',{wo:{name:'T',steps:[{k:'warm',by:'time',v:600},{k:'work',by:'time',v:60},{k:'cool',by:'time',v:60}],i:0}})}")
    until(p, "__f.some(x=>/Vamos começar/.test(x[1]))")
    p.locator('#a64wo [data-a69=skip]').click()
    check(p.evaluate("__f.at(-1)[0]") == 'ja' and p.evaluate("__f.find(x=>/Vamos/.test(x[1]))[0]") == 'fila', 'revisão: a troca de etapa fala na hora, sem esperar outro aviso')
    p.evaluate("()=>{const s=document.createElement('style');s.id='g';s.textContent='html body.mr88 .a64-big b:not(#_):not(#_):not(#_):not(#_){font-size:60vw}';document.head.append(s);const e=document.getElementById('a64d');delete e.dataset.n;A64.draw()}")
    check(p.evaluate("parseFloat(document.getElementById('a64d').style.fontSize)>0"), 'revisão: a distância diminui quando a letra do celular não cabe')
    p.evaluate("()=>{document.getElementById('g').remove();__f.length=0;A64.state().wo=null}")
    p.locator('#a64dlg [data-a64=discard]').click()
    p.locator('#a64dlg [data-a64=discard]').click()
    check(p.evaluate("__f.some(x=>x[0]==='cala')&&!A64.state()"), 'revisão: ao descartar a gravação, a voz para')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.startRec('run','')}")
    until(p, "__gps().run")
    p.evaluate("()=>{const t0=Date.now()-36e5,P=[];A64.state().t0=t0;for(let i=0;i<3600;i++)P.push([-29.7+i*2.5e-5,-53.8,t0+i*1000,50,5]);window.__m=0;const h=()=>{window.__m++};A64.hooks.feed.push(h);__f.length=0;__push(P)}")
    until(p, "A64.state().pts.length===3600", 20)
    m, d, falas = p.evaluate("[__m,A64.state().sum.dist,__f.filter(x=>/quilômetro/.test(x[1])).length]")
    check(m <= 362 and abs(d - 10000) < 120, f'revisão: uma hora de pontos de uma vez é tratada em {m} contas, sem perder distância')
    p.locator('#a64dlg [data-a64=close]').click()
    until(p, "/voltar/.test(document.getElementById('a64rec').textContent)")  # o painel se atualiza no evento close, logo depois do toque
    check(p.evaluate("document.querySelector('.a64-head h2').getBoundingClientRect().height") < 55, 'revisão: título Atividades inteiro durante a gravação')
    c.close()


def promessas(b):
    """O que o botão promete é o que a parte Android faz: voz, localização, provas, cópia, arquivos e alarme."""
    # toda chamada da tela para o Android existe na ponte, e o app enxerga a voz do celular
    java = (ROOT / 'app/src/main/java/br/com/atlasia/shell/MainActivity.java').read_text(encoding='utf-8')
    ponte = set(re.findall(r'@JavascriptInterface\s+public \S+ (\w+)\(', java))
    novas = {'gpsOn', 'openSettings', 'speechOk', 'returnAlarm', 'saveImage', 'saveFile', 'shareText', 'speak', 'speakFirst', 'hush', 'gpsRequest', 'gpsPermission', 'setReminders'}
    check(novas <= ponte, f'promessas: a tela só chama o que existe no Android {novas - ponte}')
    man = (ROOT / 'app/src/saude/AndroidManifest.xml').read_text(encoding='utf-8')
    check(re.search(r'<queries>.*android\.intent\.action\.TTS_SERVICE.*</queries>', man, re.S), 'promessas: o app declara que usa a voz do celular (Android 11 ou mais novo)')
    sim = GPS + """;window.__e=[];window.__on=true;window.__perm='granted';window.__voz=true;Object.assign(window.AtlasNative,{speak:()=>{},speakFirst:()=>{},hush:()=>{},vibrate:()=>{},keepScreenOn:()=>{},
      gpsOn:()=>__on,gpsPermission:()=>__perm,gpsRequest:()=>__e.push(['pede']),openSettings:w=>__e.push(['config',w]),speechOk:()=>__voz,setReminders:j=>{window.__rem=JSON.parse(j)},
      returnAlarm:at=>__e.push(['alarme',at]),requestNotificationPermission:()=>__e.push(['notif']),saveFile:n=>__e.push(['arq',n]),saveImage:(n,m,d,s)=>__e.push(['img',n,s]),shareText:()=>{}});"""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(sim)
    base = json.loads((ROOT / 'data/corridas.json').read_text(encoding='utf-8'))
    longe = (dt.date.today() + dt.timedelta(days=30)).isoformat()
    prova = {**base['corridas'][0], 'id': 'pr-longe', 'nome': 'Prova Longe', 'data': longe}
    cal = {**base, 'corridas': [prova]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(cal)))
    p = begin(goto(c, SAUDE))

    # localização do celular desligada
    p.evaluate("()=>{__on=false;A64.startRec('run','')}")
    until(p, "!document.getElementById('a64perm').hidden")
    check('desligada' in p.inner_text('#a64dlg') and p.inner_text('#a64perm') == 'Ligar a localização', 'promessas: localização desligada aparece na gravação')
    p.click('#a64perm')
    check(p.evaluate("__e.at(-1)") == ['config', 'local'], 'promessas: o botão abre a localização do celular')
    p.evaluate("()=>{__on=true;atlasShell.onResume()}")
    check(p.locator('#a64perm').is_hidden() and 'desligada' not in p.inner_text('#a64dlg'), 'promessas: ao ligar e voltar, o aviso some')
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    until(p, '!A64.state()')

    # permissão negada: uma vez pergunta de novo; de vez, abre as configurações do app; ao voltar, grava
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());__perm='ask';__calls.length=0;__e.length=0;A64.startRec('run','')}")
    p.evaluate("()=>atlasShell.onGpsPermission(false,false)")
    p.click('#a64perm')
    p.evaluate("()=>atlasShell.onGpsPermission(false,true)")
    p.click('#a64perm')
    check(p.evaluate("__e") == [['pede'], ['pede'], ['config', 'app']] and not p.evaluate("__calls.includes('start')"), f"promessas: permissão negada de vez abre as configurações do app {p.evaluate('__e')}")
    p.evaluate("()=>{__perm='granted';atlasShell.onResume()}")
    until(p, "__calls.includes('start')")
    check(p.locator('#a64perm').is_hidden() and p.evaluate("!A64.state().err"), 'promessas: ao permitir e voltar, a gravação começa sozinha')

    # hora de voltar sem notificação
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    until(p, '!A64.state()')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());__e.length=0}")
    p.click('#nav90 .rec90')
    p.select_option('#vq113', '60')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    until(p, "__e.some(x=>x[0]==='notif')")
    p.evaluate("()=>atlasShell.onNotifyPermission(false)")
    check('não permite notificações' in p.evaluate("document.body.textContent"), 'promessas: sem notificação, a hora de voltar diz que só toca durante a gravação')
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    p.evaluate("()=>document.querySelector('#a64dlg [data-a64=discard]').click()")
    until(p, '!A64.state()')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")

    # prova salva: só promete aviso com os lembretes ligados, e agenda mesmo a 30 dias
    p.evaluate("()=>NAV90.go('provas')")
    p.locator('#rl81 [data-ra=fav]').first.scroll_into_view_if_needed()
    p.locator('#rl81 [data-ra=fav]').first.click()
    m = p.inner_text('#rm81')
    check('ative os lembretes' in m and 'Você recebe' not in m and p.locator('#rml81').is_visible(), f'promessas: prova salva com lembretes desligados oferece ligar {m!r}')
    check(p.evaluate("document.getElementById('rml81').getBoundingClientRect().height>=44&&document.documentElement.scrollWidth<=320"), 'promessas: o botão dos lembretes tem 44 px e cabe em 320 px')
    p.click('#rml81')
    check(title(p) == 'Lembretes', 'promessas: o botão abre a tela de lembretes')
    p.check('#atlas-rem-on')
    for d in (3, 5):
        p.uncheck(f'.atlas-day input[value="{d}"]')
    p.click('#atlas-overlay .atlas-primary')
    until(p, "window.__rem&&__rem.some(x=>/Prova Longe/.test(x.body))", 15)
    r = p.evaluate("__rem.filter(x=>/Prova Longe/.test(x.body)).map(x=>[Math.round((new Date(new Date(x.at).toDateString())-new Date(new Date().toDateString()))/864e5),x.body])")
    check([x[0] for x in r] == [23, 29] and 'Falta 1 semana' in r[0][1] and 'Amanhã' in r[1][1], f'promessas: avisos de uma semana antes e da véspera já ficam agendados {r}')
    fav = "()=>document.querySelector('#rl81 [data-ra=fav]').click()"
    p.evaluate(fav)
    until(p, "!__rem.some(x=>/Prova Longe/.test(x.body))")
    p.evaluate(fav)
    check('Você recebe um aviso uma semana antes e na véspera' in p.locator('#rm81').text_content() and p.locator('#rml81').count() == 0, 'promessas: com lembretes ligados, a tela promete o aviso')
    until(p, "__rem.some(x=>/Prova Longe/.test(x.body))")
    check(True, 'promessas: salvar ou tirar a prova refaz os avisos na hora')

    # copiar quando o WebView nega a área de transferência: na página, por cima de uma tela do app e dentro de uma janela
    for onde, abre in (('no menu', '()=>{}'), ('na página', "()=>{document.getElementById('atlas-overlay').hidden=true;document.body.classList.remove('atlas-locked')}"), ('em Atividades', "()=>A64.show('T','<button>x</button>')")):
        p.evaluate(abre)
        r = p.evaluate("""async()=>{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(Error('NotAllowed'))}});let t='';document.addEventListener('copy',()=>{const a=document.activeElement;t=a.value?.slice(a.selectionStart,a.selectionEnd)},{once:true});
          await atlasShell.copia('texto de teste');return t}""")
        check(r == 'texto de teste', f'promessas: copiar {onde} funciona mesmo quando o Android nega a área de transferência {r!r}')
    check(p.evaluate("async()=>{const e=document.execCommand;document.execCommand=()=>false;try{await atlasShell.copia('x');return false}catch{return true}finally{document.execCommand=e}}"), 'promessas: se não copiar, a tela não diz que copiou')
    web = (ROOT / 'web/saude.html').read_text(encoding='utf-8')
    check('clipboard.writeText' not in web, 'promessas: todo copiar do RUN by MR usa o mesmo caminho')

    # imagens vão para a galeria, e a mensagem de arquivo não diz "gerado" antes de a pessoa salvar
    p.evaluate("()=>{__e.length=0;A64.resetNav();const M=1/111320,t=Date.now()-9e6,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*6*M,-53.8,t+i*2000,50]);A64.saveAct(A64.buildAct(L,{sport:'run',name:'Rua',src:'gps'}))}")
    toca = "k=>{const b=document.createElement('button');b.dataset.c84=k;b.dataset.y=new Date().getFullYear();document.body.append(b);b.click();b.remove()}"
    p.evaluate(toca, 'year')
    p.evaluate(toca, 'yshare')
    r = p.evaluate('__e')
    check(len(r) == 1 and r[0][0] == 'img' and r[0][2] is True, f'promessas: a imagem do ano abre a lista de apps {r}')
    p.evaluate(toca, 'heat')
    until(p, "document.querySelector('#a64dlg canvas')?.width>0")
    p.evaluate('()=>{__e.length=0}')
    p.evaluate(toca, 'hsave')
    r = p.evaluate('__e')
    check(r == [['img', 'mapa-de-calor.jpg', False]], f'promessas: o mapa vai para a galeria {r}')
    p.evaluate("()=>{__e.length=0;A64.resetNav();A64.detail(state.act64.acts[0].id);const b=document.createElement('button');b.dataset.a64='gpxcasa';b.dataset.id=state.act64.acts[0].id;document.querySelector('#a64dlg').append(b);b.click();b.remove()}")
    until(p, "__e.some(x=>x[0]==='arq')")
    check('Escolha onde salvar o GPX' in p.locator('#a64dlg').text_content() and 'GPX exportado' not in p.locator('#a64dlg').text_content(), 'promessas: o GPX pede para escolher onde salvar')

    # celular sem voz em português: "Ouvir exemplo" explica o silêncio
    p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());__voz=false}")
    p.click('#nav90 .rec90')
    p.evaluate("()=>{const c=document.getElementById('a64voice');if(c)c.checked=true;document.getElementById('vo117').click()}")
    until(p, "/sem voz em português/.test(document.querySelector('#a64dlg').textContent)")
    check(True, 'promessas: sem voz em português, o app diz como instalar')

    # apagar os dados também desliga o alarme da hora de voltar
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.prompt=()=>'APAGAR';AtlasNative.returnAlarm=at=>{window.name='alarme:'+at}}")
    p.click('#atlas-menu-btn')
    p.get_by_role('button', name='Meus dados (exportar ou apagar)').click()
    p.get_by_role('button', name='Apagar todos os dados').click()
    until(p, "window.name==='alarme:0'")
    check(True, 'promessas: apagar os dados desliga o alarme da hora de voltar')
    c.close()


def copia_grande(b):
    """A cópia de quem tem histórico grande volta inteira, e importar GPX não inventa atividade."""
    c = b.new_context(viewport={'width': 390, 'height': 800}, accept_downloads=True)
    p = begin(goto(c, SAUDE))
    # histórico de três mil atividades: com recuos e quebras de linha, o arquivo passava do limite da própria restauração
    antes = p.evaluate("""()=>{const M=1/111320,t=Date.now()-9e9,L=[];for(let i=0;i<=1600;i++)L.push([-29.68+i*3*M,-53.8,t+i*1000,50]);const {ll,t:_,z,t0,...r}=A64.buildAct(L,{sport:'run',name:'Rua',src:'gpx'});
      const s=JSON.parse(JSON.stringify(state));s.act64=A64.base64(s);for(let i=0;i<9000&&JSON.stringify(s,null,2).length<5.2e6;i++){for(let k=0;k<100;k++)s.act64.acts.push({...r,id:'g'+i+'x'+k,src:'manual'});if(s.act64.acts.length>=4900)break}
      window.__g=s;return [s.act64.acts.length,JSON.stringify(s,null,2).length,JSON.stringify(s).length]}""")
    with tempfile.TemporaryDirectory() as d:
        antigo = Path(d) / 'antigo.json'  # arquivo no formato que o app gerava antes, acima de 5 MB
        antigo.write_text(p.evaluate("()=>{const s=JSON.parse(JSON.stringify(__g));while(JSON.stringify(s,null,2).length<5.1e6)s.act64.acts.forEach(a=>{a.notes+='observação '.repeat(5)});return JSON.stringify(s,null,2)}"), encoding='utf-8')
        check(antigo.stat().st_size > 5_000_000, f'cópia: arquivo de teste acima de 5 MB {antes}')
        p.set_input_files('#file', str(antigo))
        until(p, f"state.act64?.acts?.length==={antes[0]}", 15)
        check(True, 'cópia: um arquivo grande, gerado pelo próprio app, é restaurado')
        with p.expect_download() as dl:
            p.evaluate("()=>document.getElementById('backup').click()")
        t = Path(dl.value.path()).read_text(encoding='utf-8')
        check('\n' not in t and len(json.loads(t)['act64']['acts']) == antes[0], 'cópia: o arquivo novo sai compacto e completo')
    # GPX sem horário é só o desenho de um percurso, como o que o app gera para as provas
    pt = lambda i, h: f'<trkpt lat="{-29.6 + i * 1e-4:.5f}" lon="-53.8">' + (f'<time>2026-12-01T10:{i // 60:02d}:{i % 60:02d}Z</time>' if h else '') + '</trkpt>'
    gpx = lambda h: {'name': 'rota.gpx', 'mimeType': 'application/gpx+xml', 'buffer': ('<gpx><trk><name>Rota</name><trkseg>' + ''.join(pt(i * 4, h) for i in range(200)) + '</trkseg></trk></gpx>').encode()}
    p.evaluate("()=>mutate(s=>{s.act64.acts=[]})")
    p.locator('#a64more').evaluate('e=>e.click()')
    p.set_input_files('#a64file', gpx(False))
    until(p, "/sem os horários/.test(document.querySelector('#a64dlg').textContent)")
    check(p.evaluate('state.act64.acts.length') == 0, 'GPX: percurso sem horário não vira atividade com tempo inventado')
    until(p, "document.getElementById('a64file').value===''")
    p.set_input_files('#a64file', gpx(True))
    until(p, 'state.act64.acts.length===1')
    a = p.evaluate('state.act64.acts[0]')
    check(a['name'] == 'Rota' and 700 < a['moving'] <= 800 and 8000 < a['dist'] < 9500, f"GPX: atividade gravada continua entrando {a['dist']} m em {a['moving']} s")
    c.close()


def so_esta_vez(b):
    """Permissão "Apenas esta vez": se o Android fecha o app no meio da corrida, dá para permitir de novo e continuar a mesma gravação."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + ";const LP=window.localStorage;window.__p=LP.getItem('__perm')||'granted';Object.assign(AtlasNative,{speak:()=>{},vibrate:()=>{},keepScreenOn:()=>{},gpsOn:()=>true,gpsPermission:()=>__p,gpsRequest:()=>__calls.push('pede'),openSettings:w=>__calls.push('config:'+w)});window.__revoga=()=>LP.setItem('__perm','ask');")
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>A64.startRec('run','')")
    until(p, '__gps().run')
    t = int(time.time() * 1000)
    p.evaluate('a=>__push(a)', pontos(t - 60000, 20))
    until(p, 'A64.state().pts.length===20')
    p.evaluate("()=>{A64.store();__revoga();__kill();atlasShell.flush()}")
    p.wait_for_timeout(400)
    p.reload()
    until(p, 'window.A64&&A64.state()')
    p.evaluate("()=>{__calls.length=0;A64.panel()}")
    p.locator('#a64rec').evaluate('e=>e.click()')
    until(p, "document.getElementById('a64perm')&&!document.getElementById('a64perm').hidden")
    check('já foi gravado está guardado' in p.inner_text('#a64dlg') and p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320"), 'só esta vez: a tela explica por que parou')
    p.click('#a64perm')
    check(p.evaluate("__calls.includes('pede')&&!__calls.includes('start')"), 'só esta vez: o botão pede a permissão de novo')
    p.evaluate("()=>{__p='granted';atlasShell.onGpsPermission(true,false)}")
    until(p, "__calls.includes('start')")
    p.evaluate('a=>__push(a)', pontos(t + 5000, 20))
    until(p, 'A64.state().pts.length===40')
    check(p.locator('#a64perm').is_hidden() and not p.evaluate('A64.state().err'), 'só esta vez: a mesma corrida continua, com os pontos de antes e de depois')
    c.close()


def comparar(b):
    """Evolução: semana pela metade não é comparada com a anterior inteira, e o ritmo mostra quatro semanas ao lado das quatro anteriores."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 16, 15, 0))  # quarta-feira
    poe = """L=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=L.map(([d,dist,mov],i)=>({id:'q'+i,sport:'run',name:'C'+i,start:d+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:mov,elapsed:mov,gain:0,splits:[],best:{}}))});NAV90.go('voce');document.querySelector('[data-s101="voce.evol"]').click()}"""
    faixa = "document.getElementById('w73').innerText"
    p.evaluate(poe, [['2026-12-07', 4000, 1440], ['2026-12-09', 3000, 1080], ['2026-12-12', 10000, 3600], ['2026-12-14', 5000, 1800]])
    t = p.evaluate(faixa)
    check('Semana passada, até terça: 4,00 km' in t and '%' not in t, f'evolução: na quarta sem treino, compara até terça {t!r}')
    p.evaluate(poe, [['2026-12-07', 4000, 1440], ['2026-12-09', 3000, 1080], ['2026-12-12', 10000, 3600], ['2026-12-16', 5000, 1800]])
    check('Semana passada, até quarta: 7,00 km' in p.evaluate(faixa), 'evolução: com treino hoje, hoje entra na comparação')
    p.evaluate(poe, [['2026-12-12', 10000, 3600], ['2026-12-14', 5000, 1800]])
    check('Semana passada inteira: 10,00 km' in p.evaluate(faixa), 'evolução: sem nada até o mesmo dia, diz que é a semana inteira')
    check(p.locator('.rc124').count() == 0, 'ritmo: com poucas corridas, não compara')
    base = [[f'2026-{d}', 6000, 2160] for d in ('12-14', '12-08', '12-01')] + [[f'2026-{d}', 4000, 1520] for d in ('11-17', '11-10', '11-03')]
    p.evaluate(poe, base)
    t = p.inner_text('#ev109')
    check('6:00 /km' in t and '6:20 /km' in t and '20 s por km mais rápido' in t and '3 corridas de 6,00 km' in t, f'ritmo: quatro semanas ao lado das quatro anteriores {t!r}')
    check(p.evaluate("document.documentElement.scrollWidth<=320"), 'ritmo: cabe em 320 px')
    p.evaluate(poe, [[d, m, s + 300] if d >= '2026-12' else [d, m, s] for d, m, s in base])
    t = p.inner_text('#ev109')
    check('6:50 /km' in t and 'mais rápido' not in t and 'lento' not in t, 'ritmo: mais lento aparece só em números, sem comentário')
    p.evaluate("NAV90.go('inicio')")
    check(not p.locator('#w73').is_visible() and not p.locator('#ev109').is_visible(), 'evolução: a tela Início não mudou')
    c.close()


def inicio_enxuto(b):
    """Início: o que fazer hoje vem primeiro, a pista fica no cartão da semana e tudo cabe sem rolar."""
    c = b.new_context(viewport={'width': 384, 'height': 800})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    ordem = "[...document.querySelectorAll('main>*')].filter(e=>e.offsetHeight>1).map(e=>e.id).join()"
    p.evaluate("""()=>{window.__d=n=>{const d=new Date();d.setDate(d.getDate()+n);return localDay(d)};
      window.__a=(id,n,km)=>({id,sport:'run',name:'Corrida',start:__d(n)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:km*1000,moving:km*360,elapsed:km*360,gain:0,splits:[],best:{}});
      window.__plano=prox=>({custom:[],plan:{id:'5k',start:__d(prox?7-(new Date().getDay()+6)%7:0),dow:[1,3,5],manual:{},skip:{}}});
      mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}})}""")
    check(p.evaluate(ordem) == 'ini115,mais122', 'início: antes da primeira atividade, sem semana zerada nem missão repetida')
    p.evaluate("()=>{A64.saveAct(__a('h',0,5));A64.saveAct(__a('v',-20,8));mutate(s=>{s.act64.goal={...s.act64.goal,run:20}})}")
    check(p.evaluate(ordem) == 'mis122,rit89,mais122,ig410' and p.locator('#mis122 [data-a69=hub]').is_visible(), 'início: sem plano, a missão abre a tela e oferece escolher um plano')
    p.click('#ig410 [data-c410=nao]')  # Ciclo 410: o convite do Instagram vem por último e sai no primeiro toque
    t = p.inner_text('#rit89').replace('\u00a0', ' ')
    check('Meta da semana' in t and '5 de 20 km' in t and '25%' in t and '1 atividade, 30 min' in t, f'início: tempo e meta falam da mesma semana {t[:90]!r}')
    check(p.evaluate("(()=>{const g=document.querySelector('#rit89 .mi122 .go').getAttribute('stroke-dasharray').split(' ').map(Number);return Math.abs(g[0]/g[1]-.25)<.01})()"), 'início: a pista pequena mostra a mesma fração da meta')
    p.evaluate("()=>mutate(s=>{s.act64.goal={...s.act64.goal,run:0}})")
    check('dia ativo' in p.inner_text('#rit89') and '1/7' in p.inner_text('#rit89'), 'início: sem meta, mostra os dias ativos da semana')
    p.evaluate("()=>mutate(s=>{s.act64.goal={...s.act64.goal,run:4}})")
    check('Meta da semana batida' in p.inner_text('#rit89') and '125%' in p.inner_text('#rit89'), 'início: meta batida aparece com a porcentagem real')
    p.evaluate("()=>mutate(s=>{s.wo69=__plano(0)})")
    check(p.evaluate(ordem) == 'hoje90,rit89,mais122' and 'Treino de hoje' in p.inner_text('#hoje90') and 'Missão' not in p.inner_text('main'), 'início: com treino do plano hoje, ele abre a tela e a missão não compete')
    # os treinos de antes de hoje saem do plano: sem o aviso de atraso, é o dia comum que precisa caber
    p.evaluate("()=>mutate(s=>{const w=new Date().getDay(),q={custom:[],plan:{id:'5k',start:__d(0),dow:[w,(w+1)%7,(w+2)%7],manual:{},skip:{}}};s.wo69=q;for(const x of WO69.planState(s).all)if(x.date<__d(0))q.plan.skip[x.key]=true})")
    check(p.locator('#hoje90 .bk91').count() == 0 and 'Treino de hoje' in p.inner_text('#hoje90'), 'início: treino marcado para hoje, sem atraso')
    alt = p.evaluate("[document.getElementById('mais122').getBoundingClientRect().bottom,document.getElementById('nav90').getBoundingClientRect().top,...[...document.querySelectorAll('main>section')].filter(e=>e.offsetHeight).map(e=>e.offsetHeight)]")
    check(alt[0] <= alt[1], f'início: em 384 x 800, tudo aparece sem rolar {alt}')
    check(p.evaluate("()=>{document.querySelector('a.skip').click();return document.activeElement.id}") == 'hoje90', 'início: o atalho de teclado leva ao primeiro cartão')
    p.click('#hoje90 [data-a69=hub]')
    check(p.locator('#a64dlg [data-g91=adj]').is_visible(), 'início: Ajustar plano continua a um toque, em Ver plano')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.evaluate("()=>mutate(s=>{s.wo69=__plano(1)})")
    check(p.evaluate(ordem) == 'hoje90,rit89,mais122' and 'Próximo treino' in p.inner_text('#hoje90') and 'Missão de hoje' in p.inner_text('#rit89'), 'início: com o próximo treino em outro dia, a missão vira uma linha na semana')
    p.click('#mais122 [data-r89=med]')
    check('neste mês' in p.inner_text('#md89') and p.locator('#md89 .r89b').is_visible(), 'início: pontos e progresso do nível ficam nas medalhas')
    p.evaluate("()=>document.getElementById('md89').close()")
    p.evaluate("()=>{const i=__d(3);RUN81.setMy('fic',()=>({id:'fic',nome:'Prova Fictícia',data:i,cidade:'Cidade',uf:'RS',dist:[5]}));mutate(s=>{s.wo69=__plano(0)})}")
    check(p.evaluate(ordem) == 'dia94,hoje90,rit89,mais122', 'início: na semana da prova, ela vem antes do treino e da semana')
    p.reload()
    until(p, "document.getElementById('hoje90')")
    check(p.evaluate(ordem) == 'dia94,hoje90,rit89,mais122', 'início: a ordem é a mesma ao reabrir')
    for w in (320, 384):
        p.set_viewport_size({'width': w, 'height': 700})
        check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('main>section button')].filter(b=>b.offsetHeight).every(b=>b.offsetHeight>=44)") and not p.evaluate(AUDIT), f'início: acessível e sem rolagem lateral em {w}px')
    c.close()


def achar(b):
    """Registros: com lista longa, dá para achar uma atividade antiga por nome, mês ou esporte."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    poe = """n=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=Array.from({length:n},(_,i)=>{const d=new Date(Date.UTC(2026,11,20,12)-i*3*864e5).toISOString().slice(0,10);return {id:'f'+i,sport:i%5?'run':'ride',name:i===300?'Meia de São João':'Treino '+i,start:d+'T07:00:00',src:'manual',gear:'',rpe:0,notes:i===200?'com a Ana <b>':'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}}).reverse()});NAV90.go('voce');document.querySelector('[data-s101="voce.reg"]').click()}"""
    p.evaluate(poe, 12)
    check(not p.locator('#fl125').is_visible() and p.locator('#reg109 .rg109').count() == 8, 'achar: com poucas atividades, a tela continua simples')
    p.evaluate(poe, 400)
    check(p.locator('#fq125').is_visible() and p.locator('#reg109 .rg109').count() == 8, 'achar: a busca aparece quando a lista é longa')
    p.locator('#fq125').press_sequentially('sao joao')
    check(p.locator('#reg109 .rg109').count() == 1 and 'Meia de São João' in p.inner_text('#ls125') and p.evaluate("document.activeElement.id==='fq125'"), 'achar: por nome, sem precisar de acento e sem perder o teclado')
    check(p.inner_text('#fr125').startswith('1 atividade · 5,00 km'), f"achar: resumo do resultado {p.inner_text('#fr125')!r}")
    p.locator('#reg109 .rg109').first.click()
    check(p.inner_text('#a64title') == 'Meia de São João', 'achar: tocar abre a atividade')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('#fx125')
    p.fill('#fq125', 'ana')
    check(p.locator('#reg109 .rg109').count() == 1, 'achar: também procura nas anotações')
    p.click('#fx125')
    p.select_option('#fm125', '2026-10')
    n = p.locator('#reg109 .rg109').count()
    p.select_option('#fs125', 'ride')
    m = p.locator('#reg109 .rg109').count()
    check(n in (10, 11) and 0 < m < n and p.locator('#fm125 option').count() > 30, f'achar: por mês e esporte juntos {n} {m}')
    p.fill('#fq125', 'zzz')
    check('Nenhuma atividade encontrada' in p.inner_text('#fr125') and p.locator('#fx125').is_visible(), 'achar: sem resultado, oferece limpar')
    check(p.evaluate("document.documentElement.scrollWidth<=320&&[...document.querySelectorAll('#fl125 input,#fl125 select,#fx125')].every(e=>e.getBoundingClientRect().height>=44)"), 'achar: cabe em 320 px, com alvos de 44 px')
    check(not p.evaluate(AUDIT), 'achar: auditoria de acessibilidade')
    p.click('#fx125')
    check(p.locator('#reg109 .rg109').count() == 8 and p.input_value('#fm125') == '', 'achar: limpar volta à lista inteira')
    c.close()


def enxuto(b):
    """Treinos e Você enxutos: nada repetido nem zerado, e tudo o que saiu da vista continua a um toque quando serve."""
    c = b.new_context(viewport={'width': 384, 'height': 800})
    p = begin(goto(c, SAUDE))
    perfil = """m=>mutate(s=>{s.prof84={mods:m.map(sp=>({sp,lvl:'ama',obj:Object.keys(MOD84.objs(sp))[0]})),at:today()}})"""
    nomes = "()=>[...document.querySelectorAll('.atlas-tbtn')].filter(e=>e.offsetParent).map(e=>e.textContent.trim())"
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-4e6,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2000,50]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}))}""")
    p.evaluate(perfil, ['run'])
    p.evaluate("NAV90.go('treinos')")
    until(p, "document.getElementById('calc125')?.offsetHeight>0")
    check(p.evaluate("[...document.querySelectorAll('#sg101 .se101 button')].map(b=>b.textContent.trim()).join()") == 'Treinar,Força,Desafios', 'enxuto: quem só grava pelo app não vê ferramentas que mostrariam zero')
    check(p.evaluate("['pr85h','loc112','calc125'].every((k,i,a)=>{const r=document.getElementById(k).getBoundingClientRect();return r.height>=44&&r.height<76&&(!i||r.top>=document.getElementById(a[i-1]).getBoundingClientRect().bottom-1)})"), 'enxuto: previsão, onde treinar e calculadora são linhas curtas, uma embaixo da outra')
    until(p, "document.querySelector('main').getAnimations().every(a=>a.playState==='finished')")  # mede o layout, sem a animação de entrada
    check(p.evaluate("document.getElementById('act64').getBoundingClientRect().bottom<=800"), 'enxuto: Treinar cabe em uma tela de 800 de altura')
    p.click('#calc125 button')
    until(p, "document.getElementById('atlas-sheet')?.hidden===false")
    check('Calculadora de ritmo' in p.inner_text('#atlas-sheet-h'), 'enxuto: a linha abre a calculadora')
    p.keyboard.press('Escape')
    check(p.evaluate("document.activeElement===document.querySelector('#calc125 button')"), 'enxuto: ao fechar, o foco volta para a linha')
    check(not p.evaluate(AUDIT), 'enxuto: Treinar passa na auditoria')
    # com um registro feito à mão, as ferramentas que leem esses registros voltam
    p.evaluate("()=>mutate(s=>{s.rows.push({id:crypto.randomUUID(),title:'Caminhada',type:'Caminhada',date:today(),minutes:30,status:'pending'})})")
    until(p, """document.querySelector('.se101 [data-s101="treinos.ferr"]')""")
    p.click('.se101 [data-s101="treinos.ferr"]')
    antes = p.evaluate(nomes)
    p.click('#atlas-tools .atlas-tall')
    todas = p.evaluate(nomes)
    check(antes == ['Metas da semana'] and 'Recordes pessoais' in todas and 'Evolução esportiva' in todas and not any('Calculadora' in t for t in todas), f'enxuto: com registro à mão, as ferramentas voltam, as antigas em Ver todas {antes} {len(todas)}')
    p.evaluate(perfil, ['run', 'workout'])
    until(p, "[...document.querySelectorAll('.atlas-tbtn')].some(e=>e.offsetParent&&/Fichas/.test(e.textContent))")
    p.evaluate("()=>atlasShell.flush()")
    p.reload()
    until(p, "document.querySelector('.pf84b b')")
    check(p.evaluate("()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.perfil\"]').click();return document.documentElement.scrollWidth<=innerWidth&&document.querySelector('.pf84b b').textContent==='Corrida e Musculação'&&document.querySelector('[data-p84=edit]').getBoundingClientRect().right<=384}"), 'enxuto: o Perfil cabe na largura com duas modalidades')
    c.close()


def provas_enxuta(b):
    """Aba Provas: a primeira prova vem logo depois dos atalhos, e nada do que desceu se perde."""
    c = b.new_context(viewport={'width': 384, 'height': 800})
    hoje = dt.date.today()
    d = lambda n: (hoje + dt.timedelta(days=n)).isoformat()
    base = {'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5], 'fonte': 'Teste', 'local': 'Praça central'}
    provas = {'versao': 1, 'atualizado': d(0), 'corridas': [{**base, 'id': f'x{i}', 'nome': f'Prova {i}', 'data': d(3 + 40 * i)} for i in range(8)],
              'resultados': [{'id': 'r1', 'nome': 'Prova passada', 'data': d(-6), 'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'fonte': {'nome': 'Teste', 'url': 'https://exemplo.com/r'}}]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json=provas, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    p.locator('#nav90 [data-t90=provas]').click()
    until(p, "document.querySelectorAll('.rc81').length>=5")
    # medida do layout (offsetTop): a animação de entrada desloca a lista em até 14 px e não deve contar
    p.evaluate("()=>{window.topo=e=>{let y=0;for(;e;e=e.offsetParent)y+=e.offsetTop;return y}}")
    check(p.evaluate("topo(document.querySelector('.rc81'))-topo(document.getElementById('run81'))<=170"), 'provas: só os atalhos e os meses vêm antes da primeira prova')
    larga = "f=>{const e=document.getElementById('fl90');for(const b of e.children)b.style.setProperty('font-family',f,'important');return e.offsetHeight}"
    check(p.evaluate(larga, 'DejaVu Sans') < 60, 'provas: os atalhos ficam em uma linha mesmo com uma fonte do sistema mais larga')
    ordem = "['fl90','ry81','rl81','rmore81','rres81','rs81'].map(k=>topo(document.getElementById(k)))"
    check(p.evaluate(ordem) == sorted(p.evaluate(ordem)) and p.locator('#rup81').is_visible(), 'provas: resultados e Atualizar ficam depois da lista')
    check(p.evaluate("[...document.querySelectorAll('.rym81')].every(e=>e.offsetHeight>=44&&e.offsetWidth>=44)&&document.documentElement.scrollWidth<=innerWidth"), 'provas: meses com alvo de 44 px, sem alargar a página')
    p.locator('.rym81:not(:disabled)').last.click()
    p.wait_for_timeout(200)
    check(p.evaluate("(()=>{const e=document.querySelector('.rym81[aria-pressed=true]'),r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&document.activeElement===e&&document.querySelectorAll('.rc81').length>0})()"), 'provas: o mês escolhido continua à vista e com o foco')
    p.locator('.rym81[aria-pressed=true]').click()
    check(p.locator('.rym81[aria-pressed=true]').count() == 0, 'provas: tocar de novo no mês mostra todas')
    s = p.locator('.rc81 .rci81>summary').first
    check('Valor não encontrado' in s.inner_text() and s.evaluate('e=>e.offsetHeight') >= 44, 'provas: o valor abre como se inscrever, com alvo de 44 px')
    s.click()
    check('Praça central' in p.locator('.rc81 .rci81').first.inner_text(), 'provas: tocar no valor mostra local e inscrição')
    # quem correu há poucos dias vê o próprio resultado antes da lista
    minha = "d=>{mutate(s=>{s.my82=[{id:'m1',nome:'Minha prova',data:d,dist:[5]}]});RUN81.draw()}"
    antes = "topo(document.getElementById('rres81'))<topo(document.getElementById('rl81'))"
    p.evaluate(minha, d(-3))
    check(p.evaluate(antes), 'provas: quem correu há poucos dias vê o próprio resultado antes da lista')
    p.evaluate(minha, d(-40))
    check(not p.evaluate(antes), 'provas: resultado antigo volta para depois da lista')
    c.close()


def letra_grande(b):
    """Texto Grande e Maior e fonte do sistema mais larga: nada passa da tela, nem as janelas que ocupam a tela toda."""
    c = b.new_context(viewport={'width': 360, 'height': 760}, has_touch=True)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const M=1/111320;for(const dia of [1,2,9]){const t=Date.now()-dia*864e5,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2500,50]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}))}
      const d=new Date().getDay();mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ama',obj:Object.keys(MOD84.objs('run'))[0]}],at:today()};s.wo69={custom:[],plan:{id:'10k',start:today(),dow:[d,(d+2)%7,(d+4)%7].sort(),manual:{},skip:{}}}})}""")
    fora = """()=>{const R=document.querySelector('dialog[open]')||document.querySelector('main');return [...R.querySelectorAll('button,select,h2,h3,b,small,li')].filter(e=>e.checkVisibility()&&e.offsetWidth&&!e.closest('.sr117'))
      .filter(e=>{for(let a=e.parentElement;a&&a!==R;a=a.parentElement)if(/auto|scroll|hidden/.test(getComputedStyle(a).overflowX))return false;const r=e.getBoundingClientRect();return r.right>innerWidth+1||r.left<-1}).map(e=>e.textContent.trim().slice(0,30))}"""
    janelas = {'detalhe': "()=>A64.detail(state.act64.acts.at(-1).id)", 'planos': "()=>{A64.resetNav();WO69.hub()}", 'gravação': "()=>A64.state()?document.querySelector('#nav90 .rec90').click():A64.startRec('run','')"}
    regras = """()=>{const g=L=>[...L].flatMap(r=>r.cssRules?.length?g(r.cssRules):r.selectorText&&/\\d[dsl]?v[wh]/.test(r.style.cssText)?[r.cssText]:[]);return [...document.styleSheets].flatMap(f=>g(f.cssRules)).join()}"""
    antes = p.evaluate(regras)
    fonte = p.add_style_tag(content='html body.mr88 :is(button,small,p,b,li,span):not(#_){font-family:"DejaVu Sans",Verdana,sans-serif}')
    for tam in (0, 1, 2):
        p.evaluate("n=>{const h=document.documentElement;h.classList.remove('atlas-fs1','atlas-fs2');if(n)h.classList.add('atlas-fs'+n)}", tam)
        ruim = {}
        for aba in ('inicio', 'provas', 'treinos', 'voce'):
            p.evaluate("t=>NAV90.go(t)", aba)
            p.wait_for_timeout(400)
            if p.evaluate("document.documentElement.scrollWidth>innerWidth+1") or p.evaluate(fora):
                ruim[aba] = p.evaluate(fora)
        for nome, abre in janelas.items():
            p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
            p.evaluate(abre)
            p.wait_for_timeout(400)
            if not p.evaluate("(()=>{const r=document.querySelector('dialog[open]')?.getBoundingClientRect();return r&&r.left>=-1&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1})()") or p.evaluate(fora):
                ruim[nome] = p.evaluate(fora)
        check(not ruim, f'letra: no tamanho {tam}, com fonte larga, abas e janelas cabem na tela {ruim or ""}')
        p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    check(p.evaluate("document.fonts.check('700 20px \"Saira MR\"')&&getComputedStyle(document.querySelector('.brand')).fontFamily.includes('Saira')"), 'letra: a fonte dos títulos continua carregada')
    p.evaluate("document.documentElement.classList.remove('atlas-fs2')")
    until(p, "getComputedStyle(document.body).zoom==='1'")
    p.wait_for_timeout(100)
    check(p.evaluate(regras) == antes, 'letra: voltar ao tamanho normal desfaz os ajustes')
    # pelo menu e depois de reabrir o app
    p.click('#atlas-menu-btn')
    p.locator('#atlas-overlay button', has_text='Tamanho do texto').click()
    p.locator('#atlas-overlay button', has_text='Maior').click()
    p.reload()
    until(p, "document.documentElement.classList.contains('atlas-fs2')&&typeof A64!=='undefined'&&state?.act64?.acts?.length")
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.detail(state.act64.acts.at(-1).id)}")
    p.wait_for_timeout(400)
    check(p.evaluate("(()=>{const r=document.querySelector('dialog[open]').getBoundingClientRect();return r.right<=innerWidth+1&&r.width>innerWidth*.95})()") and not p.evaluate(fora), 'letra: escolhido no menu, continua cabendo depois de reabrir o app')
    c.close()


def tela_atividade(b):
    """Tela de uma atividade: compartilhar à mão, só números que existem e convite do clima só quando ele ainda serve."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.add_init_script(GPS + "window.__w=[];Object.assign(window.AtlasNative,{weather:(id,a,o)=>__w.push(id),speak:()=>{},vibrate:()=>{}});")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const M=1/111320,L=t=>Array.from({length:401},(_,i)=>[-29.68+i*8*M,-53.8,t+i*2000,50]);
      A64.saveAct({...A64.buildAct(L(Date.now()-9e8),{sport:'run',name:'Antiga',src:'gps'}),id:'velha'});A64.saveAct({...A64.buildAct(L(Date.now()-9e5),{sport:'run',name:'Agora',src:'gps'}),id:'nova'});
      A64.saveAct({id:'yoga',sport:'yoga',name:'Yoga',start:'2026-12-01T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:1800,elapsed:1800,gain:0,splits:[],best:{}})}""")
    cel = "[...document.querySelectorAll('#a64body .a64-stats small')].map(e=>e.textContent)"
    p.evaluate("A64.detail('velha')")
    check('Distância' in p.evaluate(cel) and 'Esforço' not in p.evaluate(cel) and p.locator('#wx87').count() == 0, 'atividade: a antiga não convida para o clima nem mostra esforço vazio')
    check(p.evaluate("""(()=>{const s=document.querySelectorAll('#a64body [data-a64=share]'),y=s[0].getBoundingClientRect();return s.length===1&&y.height>=44&&!!(s[0].compareDocumentPosition(document.querySelector('.a64-splits'))&4)&&document.querySelector('#a64dlg').scrollWidth<=320})()"""), 'atividade: Compartilhar logo depois dos números, uma vez só')
    p.evaluate("()=>{A64.resetNav();A64.detail('yoga')}")
    check(p.evaluate(cel) == ['Tempo'], f'atividade: sem distância nem pausa, um tempo só {p.evaluate(cel)}')
    p.evaluate("()=>{A64.resetNav();A64.detail('nova')}")
    p.locator('[data-fe93]').first.click()
    check(p.evaluate(cel).count('Esforço') == 1, 'atividade: responder "Como foi?" mostra o esforço')
    check('MET Norway' in p.inner_text('#wx87') and p.evaluate("[...document.querySelectorAll('#wx87 button')].every(e=>e.getBoundingClientRect().height>=44)") and p.evaluate('__w.length') == 0, 'clima: o convite aparece na que acabou de terminar e nada é enviado antes')
    p.click('[data-w87=nao]')
    p.evaluate("()=>{A64.resetNav();A64.detail('nova')}")
    check(p.locator('#wx87').count() == 0 and not p.evaluate('state.wx87?.on'), 'clima: "Agora não" vale para as próximas')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    t = p.locator('#wxp87').text_content()
    check('MET Norway' in t and 'localização aproximada' in t and p.locator('#wxp87 [data-w87=on]').count() == 1, 'clima: dá para ativar em Dados e backup, com a mesma explicação')
    p.locator('#wxp87 [data-w87=on]').evaluate('e=>e.click()')
    check(p.evaluate('state.wx87.on') and p.locator('#wxp87 [data-w87=off]').count() == 1, 'clima: ativar por ali funciona e mostra Desativar')
    c.close()


def editar_progresso(b):
    """Editar corrige data, hora e tempo do que foi digitado, mostra o esforço; Progresso e Segmentos sem campos vazios."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const y=(id,start,x={})=>A64.saveAct({id,sport:'yoga',name:id,start,src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:10830,elapsed:10900,gain:0,splits:[],best:{},...x});
      y('a','2026-01-10T07:00:20');y('b','2026-01-12T07:00:00');y('rel','2026-01-14T07:00:00',{hc:'Garmin'});A64.detail('a')}""")
    ed = lambda i: (p.evaluate(f"()=>{{A64.resetNav();A64.detail('{i}')}}"), p.click('#a64dlg [data-a64=edit]'))
    ato = lambda i: p.evaluate(f"(({{start,moving,elapsed,rpe}})=>[start,moving,elapsed,rpe])(state.act64.acts.find(a=>a.id==='{i}'))")
    ed('a')
    check(p.inner_text('#a64erpet') == 'não informado' and [p.input_value('#a64emin'), p.input_value('#a64eseg')] == ['180', '30'], 'editar: esforço sem valor diz "não informado"')
    p.click('[data-a64=saveedit]')
    check(ato('a') == ['2026-01-10T07:00:20', 10830, 10900, 0], f'editar: salvar sem mexer não muda nada {ato("a")}')
    ed('a')
    p.locator('#a64erpe').evaluate("e=>{e.value=6;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    check(p.inner_text('#a64erpet') == '6 de 10 (moderado)' and p.get_attribute('#a64erpe', 'aria-valuetext') == '6 de 10 (moderado)', 'editar: o esforço escolhido aparece escrito')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth&&['a64edt','a64ehr','a64emin'].every(i=>document.getElementById(i).getBoundingClientRect().height>=44)})()"), 'editar: os campos cabem em 320 px')
    p.fill('#a64edt', '2026-01-12'); p.fill('#a64ehr', '07:01'); p.click('[data-a64=saveedit]')
    check(ato('a')[0] == '2026-01-10T07:00:20' and p.locator('#a64edt').count() == 1, 'editar: não deixa repetir outra atividade')
    p.fill('#a64edt', '2099-01-01'); p.click('[data-a64=saveedit]')
    check(ato('a')[0] == '2026-01-10T07:00:20', 'editar: não aceita data no futuro')
    p.fill('#a64edt', '2026-01-11'); p.fill('#a64ehr', '18:30'); p.fill('#a64emin', '60'); p.fill('#a64eseg', '20'); p.click('[data-a64=saveedit]')
    check(ato('a') == ['2026-01-11T18:30:00', 3620, 3620, 6] and '11/01/2026' in p.inner_text('#a64body'), f'editar: corrige data, hora e tempo {ato("a")}')
    ed('rel')
    check(p.locator('#a64edt').count() == 0, 'editar: o que veio do relógio mantém data e tempo')
    p.evaluate("()=>{A64.resetNav();A64.feed?.();document.getElementById('a64all').click()}")
    p.click('#a64dlg [data-a64=prog]')
    t = p.inner_text('#a64body')
    check('5 atividades' in t and '—' not in t and p.locator('.a64-fit').count() == 0 and 'Recordes' not in t and 'Mais longas' not in t, 'progresso: sem dados, sem gráfico vazio nem traços')
    p.click('#a64dlg [data-a64=segs]')
    check(p.locator('#a64body [data-a64=mkseg]').count() == 0, 'segmentos: sem mapa não oferece criar')
    p.evaluate("""()=>{const M=1/111320;for(const d of [60,20,12,1]){A64.saveAct({...A64.buildAct(Array.from({length:401},(_,i)=>[-29.68+i*8*M,-53.8,Date.now()-d*864e5+i*2000,50]),{sport:'run',name:'R'+d,src:'gps'}),id:'r'+d})}}""")
    p.click('#a64dlg [data-a64=prog]')
    check(p.locator('.a64-fit').count() == 1 and p.locator('.a64-recs div').count() == 3 and '—' not in p.inner_text('#a64body'), f'progresso: com dados, gráfico e só os recordes que existem')
    p.click('#a64dlg [data-a64=segs]'); p.click('#a64body [data-a64=mkseg]'); p.fill('#a64sname', 'Subida'); p.click('[data-a64=saveseg]')
    check(p.evaluate('state.act64.segs.length') == 1, 'segmentos: cria direto da atividade mais recente')
    ed('r1')
    check(p.locator('#a64edt').count() == 0, 'editar: a gravada com GPS mantém data e tempo')
    c.close()


def tela_estreita(b):
    """Celular de 320 px com texto Maior: títulos inteiros, botões com espaço e começar com outra gravação aberta leva até ela."""
    c = b.new_context(viewport={'width': 320, 'height': 640}, has_touch=True)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-864e5,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2500,50]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}));
      mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ama',obj:Object.keys(MOD84.objs('run'))[0]}],at:today()}});document.documentElement.classList.add('atlas-fs2')}""")
    until(p, "document.documentElement.classList.contains('est127')")
    check(p.evaluate("()=>{const g=document.createRange();g.selectNodeContents(document.querySelector('body>header .brand'));return g.getBoundingClientRect().right}") <= min(p.evaluate("[...document.querySelectorAll('body>header button:not(.mrk88)')].filter(e=>e.offsetWidth).map(e=>e.getBoundingClientRect().left)")) + 1, 'estreita: o nome do app não fica embaixo dos botões do topo')
    telas = {'criar treino': ("()=>WO69.hub()", 'Criar treino'), 'recebi': ("()=>WO69.hub()", 'Recebi um treino'), 'treino pronto': ("()=>WO69.hub()", 'Ritmo forte 20 min'),
             'previsões': ("()=>WO69.hub()", 'Previsões de prova'), 'corrigir': ("()=>A64.detail(state.act64.acts.at(-1).id)", 'Corrigir distância'), 'gpx': ("()=>A64.detail(state.act64.acts.at(-1).id)", 'Exportar GPX'), 'relatar': ("()=>RL120.abre()", None)}
    ruim = []
    for nome, (abre, toque) in telas.items():
        p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.resetNav()}")
        p.evaluate(abre)
        if toque:
            p.evaluate("t=>[...document.querySelectorAll('#a64dlg button')].find(b=>b.textContent.trim().startsWith(t)).click()", toque)
        p.wait_for_timeout(300)
        ruim += p.evaluate("""n=>{const d=document.getElementById('a64dlg'),h=document.getElementById('a64title'),o=[],B=[...document.querySelectorAll('#a64body>button')].filter(e=>e.offsetWidth).map(e=>e.getBoundingClientRect());
          if(d.scrollWidth>d.clientWidth+1)o.push(n+': rola para o lado');if(h.scrollHeight>h.clientHeight+parseFloat(getComputedStyle(h).fontSize)*.6||h.scrollWidth>h.clientWidth+1)o.push(n+': título cortado');
          if(B.some((r,i)=>i&&r.top<B[i-1].bottom+6&&r.left<B[i-1].right+6))o.push(n+': botões colados');return o}""", nome)
    check(not ruim, f'estreita: títulos inteiros, sem rolagem lateral e botões separados {ruim or ""}')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.startRec('run','');document.getElementById('a64dlg').close();WO69.startWo(WO69.TPL[0],null,{})}")
    p.wait_for_timeout(300)
    check(p.locator('#a64dlg [data-a64=finish]').is_visible() and 'Já existe uma gravação' in p.inner_text('#a64msg') and not p.evaluate("A64.state().wo"), 'estreita: começar com outra gravação aberta mostra a gravação, sem trocar o treino dela')
    c.close()


def registrar_mao(b):
    """Registrar à mão: vem primeiro, pede só o que o esporte usa e aceita a hora de início."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo')
    p = begin(goto(c, SAUDE))
    abre = "()=>{A64.resetNav();document.getElementById('a64more').click()}"
    ult = "(a=>[a.sport,a.dist,a.moving,a.start])(state.act64.acts.at(-1))"
    p.evaluate(abre)
    check(p.evaluate("""(()=>{const y=q=>document.querySelector(q).getBoundingClientRect().top,d=document.getElementById('a64dlg');return y('[data-a64=manual]')<y('#hc96')&&y('#hc96')<y('#st113')&&y('#st113')<y('#a64file')&&y('[data-a64=manual]')<700&&d.scrollWidth<=d.clientWidth})()"""), 'à mão: vem antes das importações e cabe na primeira tela em 320 px')
    n = lambda: p.evaluate('state.act64?.acts?.length||0')
    p.click('[data-a64=manual]')
    check(n() == 0 and p.evaluate("document.activeElement.id") == 'a64mdist', 'à mão: sem distância, avisa e leva ao campo')
    p.fill('#a64mdist', '5,25'); p.fill('#a64mmin', '30'); p.fill('#a64mdate', '2026-01-10'); p.fill('#a64mhr', '06:15'); p.click('[data-a64=manual]')
    check(p.evaluate(ult) == ['run', 5250, 1800, '2026-01-10T06:15:00'], f'à mão: distância com vírgula e hora de início {p.evaluate(ult)}')
    p.evaluate(abre)
    p.select_option('#a64msport', 'yoga')
    check(not p.is_visible('#a64mdist'), 'à mão: yoga não pede distância')
    p.fill('#a64mmin', '40'); p.fill('#a64mdate', '2099-01-01'); p.click('[data-a64=manual]')
    check(n() == 1, 'à mão: não aceita data no futuro')
    p.fill('#a64mdate', '2026-01-11'); p.click('[data-a64=manual]')
    check(p.evaluate(ult) == ['yoga', 0, 2400, '2026-01-11T08:00:00'], 'à mão: sem a hora, continua salvando')
    p.evaluate(abre)
    check(p.input_value('#a64msport') == 'yoga', 'à mão: começa no esporte da última atividade')
    p.select_option('#a64msport', 'swim')
    check('metros' in p.inner_text('#a64mdl'), 'à mão: natação pede metros')
    p.fill('#a64mdist', '1000'); p.fill('#a64mmin', '25'); p.fill('#a64mdate', '2026-01-12'); p.click('[data-a64=manual]')
    check(p.evaluate(ult)[:3] == ['swim', 1000, 1500], f'à mão: 1000 metros de natação viram 1 km {p.evaluate(ult)}')
    c.close()


def cronometro_visivel(b):
    """Cronômetro: começar abre a tela dele, dá para sair e voltar, e o tempo para em Concluir."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{window.__d=0;const r=Date.now.bind(Date);Date.now=()=>r()+__d;mutate(s=>{s.prof84={at:'2026-12-22',mods:[{sp:'yoga',obj:Object.keys(MOD84.objs('yoga'))[0],lvl:'ini'}]}})}")
    rec = '#nav90 .rec90'
    p.click(rec); p.click('#a64dlg [data-c84=go][data-sport=yoga]')
    check(p.is_visible('#tm131t') and p.inner_text('#tm131s') == 'Contando', 'cronômetro: começar mostra o tempo na tela')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth&&[...document.querySelectorAll('.tm131 button')].every(e=>e.getBoundingClientRect().bottom<=innerHeight)})()"), 'cronômetro: tempo e botões cabem em 320 px')
    p.evaluate("()=>{__d+=605e3}")
    until(p, "document.getElementById('tm131t').textContent.startsWith('10:')")
    p.click('.tm131 [data-c84=pause]')
    check(p.inner_text('#tm131s') == 'Pausado' and p.evaluate("document.activeElement.textContent") == 'Continuar', 'cronômetro: pausar avisa e mantém o foco')
    p.evaluate("()=>{__d+=300e3}")
    p.click('.tm131 [data-c84=pause]')
    check(p.inner_text('#tm131t').startswith('10:'), 'cronômetro: o tempo pausado não conta')
    p.click('#a64dlg [data-a64=close]')
    check(p.inner_text(rec) == 'Gravando' and 'cronômetro' in p.get_attribute(rec, 'aria-label'), 'cronômetro: fora da tela, o botão do rodapé diz Gravando')
    p.click(rec)
    check(p.is_visible('#tm131t'), 'cronômetro: Gravando volta para o tempo')
    t0 = p.evaluate('C84.T().t0')
    p.evaluate("()=>C84.tmrStart('swim')")
    check(p.evaluate('[C84.T().sport,C84.T().t0]') == ['yoga', t0], 'cronômetro: começar outro não apaga o que está contando')
    p.click('.tm131 [data-c84=end]')
    p.evaluate("()=>{__d+=1200e3}")
    p.click('[data-c84=save]')
    a = p.evaluate('state.act64.acts[0]')
    check(600 <= a['moving'] <= 620 and 900 <= a['elapsed'] <= 930, f"cronômetro: o tempo para em Concluir ({a['moving']} s de {a['elapsed']} s)")
    check(p.locator('[data-fe93]').count() == 5, 'cronômetro: o esforço é perguntado depois de salvar')
    p.click('#a64dlg [data-a64=close]')
    check(p.inner_text(rec) == 'Gravar', 'cronômetro: depois de salvar, o rodapé volta a Gravar')
    p.click(rec); p.click('#a64dlg [data-c84=go][data-sport=yoga]')
    p.evaluate("()=>{__d+=4*3600e3}")
    p.click('.tm131 [data-c84=end]'); p.fill('#tm131m', '0'); p.click('[data-c84=save]')
    check(p.evaluate('state.act64.acts.length') == 1, 'cronômetro: tempo inválido não é salvo')
    p.fill('#tm131m', '50'); p.click('[data-c84=save]')
    check(p.evaluate('(a=>[a.moving,a.elapsed])(state.act64.acts[1])') == [3000, 3000], 'cronômetro: quem esqueceu de parar corrige o tempo')
    p.click('#a64dlg [data-a64=close]'); p.click(rec); p.click('#a64dlg [data-c84=go][data-sport=yoga]'); p.click('.tm131 [data-c84=end]')
    p.click('[data-c84=discard]'); p.click('[data-c84=discard]')
    check(p.evaluate('C84.T()') is None and p.inner_text(rec) == 'Gravar', 'cronômetro: descartar limpa o rodapé')
    c.close()


def conta_ao_vivo(b):
    """A conta que acompanha a gravação só refaz o fim do trajeto: tem de dar o mesmo que a conta inteira, e não pesar mais em corrida longa."""
    c = b.new_context(viewport={'width': 390, 'height': 800})
    p = begin(goto(c, SAUDE))
    # trajetos sorteados (sempre os mesmos): paradas, saltos do GPS, falhas de sinal, leituras ruins, início em lugar errado, pontos espaçados e em lote
    r = p.evaluate("""()=>{let sem=7;const R=()=>(sem=sem*16807%2147483647)/2147483647;const T={ok:0,n:0,ruim:[]};
      for(let c=0;c<21;c++){const sp=['run','walk','hike','ride'][c%4],raw=[];let la=-29.68,lo=-51,t=1.8e12,z=50,rumo=0,par=0;const N=150+Math.floor(R()*900),v={run:3,walk:1.4,hike:1,ride:7}[sp],esp=c%7===6?4000:c%5===4?2000:1000;const ref=[];
       if(c%3===0)for(let i=0;i<3+c%9;i++){t+=1000;raw.push([la+.02+R()*1e-5,lo,t,z,10])}
       for(let i=0;i<N;i++){t+=R()<.02?20000+R()*4e4:esp*(R()<.1?2:1)+Math.floor(R()*50);if(par>0)par--;else if(R()<.01)par=Math.floor(R()*40);rumo+=(R()-.5)*.3;const d=par?0:v*esp/1000;la+=d*Math.cos(rumo)/111320;lo+=d*Math.sin(rumo)/96000;z+=(R()-.5)*2;const salto=R()<.01?.01:0;raw.push([la+(R()-.5)*4e-5+salto,lo+(R()-.5)*4e-5,t,z,R()<.03?60:5+R()*10])}
       const viva=[],lote=R()<.3;for(let i=0;i<raw.length;i++){viva.push(raw[i]);if(lote&&i%10&&i<raw.length-1)continue;const a=A64.aoVivo(viva,sp);if(i%3&&i<raw.length-1)continue;const b=A64.summarize(A64.clean(viva,sp),sp);delete a.best;delete b.best;T.n++;if(JSON.stringify(a)===JSON.stringify(b))T.ok++;else if(T.ruim.length<4)T.ruim.push([c,sp,i,JSON.stringify(a),JSON.stringify(b)])}}
      return T}""")
    check(r['n'] > 1500 and r['ok'] == r['n'], f"conta ao vivo: igual à conta inteira em {r['n']} momentos {r['ruim'] or ''}")
    r = p.evaluate("""()=>{const L=[];for(let i=0;i<9000;i++)L.push([-29.68+i*3/111320,-51,1.8e12+i*1000,50,8]);const viva=L.slice(0,-200),t0=performance.now();A64.aoVivo(viva,'run');const t1=performance.now();
      let s;for(const q of L.slice(-200)){viva.push(q);s=A64.aoVivo(viva,'run')}const cada=(performance.now()-t1)/200,t2=performance.now();const w=A64.summarize(A64.clean(viva,'run'),'run');return {cada,inteira:performance.now()-t2,igual:s.dist===w.dist&&s.splits.length===w.splits.length,km:s.splits.length}}""")
    check(r['igual'] and r['km'] == 26 and r['cada'] < r['inteira'] / 4, f"conta ao vivo: em corrida de 2h30 cada ponto custa bem menos que refazer tudo {r}")
    c.close()


def peso_treino(b):
    """Peso: aceita outro dia e não pede dado que o app não usa. Treino criado pela pessoa pode ser corrigido."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    toca = "a=>{const e=document.createElement('button');Object.assign(e.dataset,a);document.body.append(e);e.click();e.remove()}"
    p.evaluate("()=>mutate(s=>{s.body71={prof:{h:170,sex:'f',by:1980},list:[],scale:null}})")
    p.evaluate(toca, {'b71': 'manual'})
    p.fill('#mk71', '72,4'); p.click('[data-b71=savem]')
    p.evaluate(toca, {'b71': 'manual'})
    check('Último: 72,4' in p.inner_text('#a64body'), 'peso: mostra o último registro')
    p.fill('#mk71', '7x'); p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.length') == 1 and p.evaluate('document.activeElement.id') == 'mk71', 'peso: valor inválido não entra')
    p.fill('#mk71', '74'); p.fill('#md132', '2099-01-01'); p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.length') == 1, 'peso: não aceita data no futuro')
    p.fill('#md132', '2026-01-05'); p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.map(m=>[m.at.slice(0,10)==="2026-01-05",m.g])') == [[True, 74000], [False, 72400]], 'peso: aceita outro dia e mantém a ordem')
    p.evaluate(toca, {'b71': 'hist'})
    check(p.locator('#sx71,#by71').count() == 0 and p.locator('[data-b71=limpa]').count() == 1, 'perfil: não pede sexo nem ano de nascimento')
    p.fill('#h71', '171'); p.locator('[data-b71=prof]').click()
    check(p.evaluate('state.body71.prof') == {'h': 171, 'sex': 'f', 'by': 1980}, 'perfil: salvar não apaga o que já existia')
    p.locator('[data-b71=limpa]').click()
    check(p.evaluate('state.body71.prof') == {'h': 171, 'sex': None, 'by': None} and p.locator('#vp132').count() == 0, 'perfil: a pessoa apaga o que não é usado')
    cu = 'state.wo69.custom'
    p.evaluate(toca, {'a69': 'new'})
    p.fill('#n69', 'Tiros'); p.select_option('#wb69', 'time')
    check('segundos' in p.inner_text('#wl132'), 'treino: o campo diz a unidade')
    p.fill('#wv69', '90'); p.fill('#tp70', '5:05'); p.select_option('#hz70', '2'); p.locator('[data-a69=savew]').click()
    a = p.evaluate(cu)
    p.locator('[data-a69=editw]').click(); p.locator('[data-a69=savew]').click()
    check(p.evaluate(cu) == a, 'treino: editar e salvar sem mexer não muda nada')
    p.locator('[data-a69=editw]').click(); p.fill('#rp69', '8'); p.fill('#rs69', '0'); p.fill('#cd69', '0'); p.locator('[data-a69=savew]').click()
    n = p.evaluate(cu)
    check(len(n) == 1 and n[0]['id'] == a[0]['id'] and [x.get('rep') for x in n[0]['steps']] == [None, 8] and len(n[0]['steps'][1]['steps']) == 1, 'treino: a correção troca o mesmo treino')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()"), 'treino: cabe em 320 px')
    p.evaluate("()=>{mutate(s=>s.wo69.custom.push({id:'cx',name:'Recebido',sport:'run',steps:[{k:'warm',by:'dist',v:1000},{k:'work',by:'time',v:600}]}));WO69.viewWo('my','cx')}")
    check(p.locator('[data-a69=editw]').count() == 0 and p.locator('[data-a69=delw]').count() == 1, 'treino: o que não cabe no formulário não abre para edição')
    c.close()


def dados_backup(b):
    """Dados e backup: guardar e trazer à vista, e as perguntas contam o que a pessoa tem de verdade."""
    c = b.new_context(viewport={'width': 320, 'height': 760}, accept_downloads=True)
    p = c.new_page()
    p.set_default_timeout(8000)
    ditos = []
    aceita = [True]
    p.on('dialog', lambda d: (ditos.append(d.message), d.accept() if aceita[0] else d.dismiss()))
    p.goto(B + SAUDE)
    begin(p)
    ato = "(i=>({id:i,sport:'run',name:i,start:'2026-12-0'+i.slice(1)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))"
    p.evaluate("()=>{const f=" + ato + ";A64.saveAct(f('a1'));A64.saveAct(f('a2'));mutate(s=>{s.body71={prof:{h:null,sex:null,by:null},list:[{id:'p',at:'2026-12-01T08:00',g:72000,src:'manual'}],scale:null}});NAV90.go('voce');document.getElementById('atlas4Export').closest('details').open=true}")
    check(p.is_visible('#atlas4Export') and p.is_visible('#atlas4Import') and not p.is_visible('#restore'), 'dados: guardar e trazer à vista, o resto recolhido')
    p.click('.mais133 summary')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth&&['atlas4Export','atlas4Import','backup','merge3','restore'].every(i=>document.getElementById(i).getBoundingClientRect().height>=44)"), 'dados: botões cabem em 320 px')
    arq = lambda t: {'name': 'c.json', 'mimeType': 'application/json', 'buffer': t.encode()}
    copia = p.evaluate("()=>{const s=JSON.parse(JSON.stringify(state));s.act64.acts.push(" + ato + "('a3'));return JSON.stringify(s)}")
    p.set_input_files('#file', arq('isto não é uma cópia'))
    until(p, "document.getElementById('s133').textContent")
    check(p.is_visible('#s133') and 'não é uma cópia' in p.inner_text('#s133') and p.evaluate('state.act64.acts.length') == 2, 'dados: arquivo errado avisa ali mesmo')
    aceita[0] = False
    p.set_input_files('#file', arq(copia))
    until(p, "document.getElementById('s133').textContent==='Nada foi trocado.'")
    check('2 atividades e 1 peso' in ditos[-1] and '3 atividades e 1 peso' in ditos[-1] and p.evaluate('state.act64.acts.length') == 2, f'dados: trocar tudo diz o que sai e o que entra {ditos[-1]!r}')
    aceita[0] = True
    p.set_input_files('#mergeFile3', arq(copia))
    until(p, 'state.act64.acts.length===3')
    check('Juntar 1 atividade aos' in ditos[-1], f'dados: juntar conta só o que é novo {ditos[-1]!r}')
    # cópia com senha: guarda, apaga uma atividade e traz de volta
    p.click('#atlas4Export'); p.fill('#atlas4Pass', 'senha ficticia 1'); p.fill('#atlas4Confirm', 'senha ficticia 1')
    with p.expect_download() as dl:
        p.click('#atlas4Go')
    t = Path(dl.value.path()).read_text(encoding='utf-8')
    p.evaluate("()=>{document.getElementById('atlas4Dialog').close();mutate(s=>{s.act64.acts=s.act64.acts.slice(1)})}")
    p.click('#atlas4Import'); p.set_input_files('#atlas4File', arq(t)); p.fill('#atlas4Pass', 'senha ficticia 1'); p.click('#atlas4Go')
    until(p, 'state.act64.acts.length===3', 20)
    check('1 atividade' in ditos[-1] and '1 atividade' in p.inner_text('#atlas4Message'), 'dados: a cópia com senha diz quantas atividades voltaram')
    until(p, "!document.getElementById('atlas4Go').disabled")
    n = len(ditos)
    p.set_input_files('#atlas4File', arq(t)); p.fill('#atlas4Pass', 'senha ficticia 1'); p.click('#atlas4Go')
    until(p, "document.getElementById('atlas4Message').textContent.startsWith('Nenhum dado novo')", 20)
    check(len(ditos) == n, 'dados: sem nada novo, não pergunta')
    c.close()


def leitura(b):
    """Letras miúdas e links: tamanho mínimo nos gráficos e contraste de 4,5 no claro e no escuro."""
    for tema in ('light', 'dark'):
        c = b.new_context(viewport={'width': 360, 'height': 740}, color_scheme=tema)
        p = begin(goto(c, SAUDE))
        p.evaluate("""()=>{const M=1/111320;for(const dias of [1,8,15]){const t=Date.now()-dias*864e5,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2500,50+20*Math.sin(i/40)]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}))}}""")
        mede = """([sel,min])=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),C=c=>{cv.clearRect(0,0,1,1);cv.fillStyle=c;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;return [d[0],d[1],d[2],d[3]/255]},
          lum=c=>{const f=x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
          const E=[...document.querySelectorAll(sel)].filter(e=>e.checkVisibility()),o=[];for(const e of E){const s=getComputedStyle(e),svg=e.closest('svg'),px=parseFloat(s.fontSize)*(svg?e.getScreenCTM().a:1);let n=e;while(n&&C(getComputedStyle(n).backgroundColor)[3]<1)n=n.parentElement;
           const f=lum(C(svg?s.fill:s.color)),g=lum(n?C(getComputedStyle(n).backgroundColor):[255,255,255]),k=(Math.max(f,g)+.05)/(Math.min(f,g)+.05)*+s.opacity;if(px<min||k<4.5)o.push([e.textContent.slice(0,20),+px.toFixed(1),+k.toFixed(2)])}return [E.length,o]}"""
        p.evaluate("()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.evol\"]').click()}")
        until(p, "document.querySelector('#ev109 svg text')")
        r = [p.evaluate(mede, ['#ev109 svg text', 11])]
        p.evaluate("document.querySelector('[data-a73=prev]').click()")
        r.append(p.evaluate(mede, ['.wk73 small', 12]))
        check('1 atividade' in p.inner_text('.wk73') and p.evaluate("document.getElementById('a64dlg').scrollWidth<=document.getElementById('a64dlg').clientWidth"), f'leitura {tema}: semanas anteriores dizem o que o número conta, sem rolar para o lado')
        p.evaluate("()=>{A64.resetNav();A64.detail(state.act64.acts.at(-1).id)}")
        r.append(p.evaluate(mede, ['.a64-elev text', 11]))
        p.evaluate("()=>{A64.resetNav();A64.show('Teste','<p class=\"muted\">Mapa de <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a></p>')}")
        r.append(p.evaluate(mede, ['#a64body p a', 11]))
        check(all(n and not ruim for n, ruim in r), f'leitura {tema}: gráficos, semanas e links legíveis {r}')
        c.close()


def gravacao_leve(b):
    """Gravando, o relógio e o ritmo mudam a cada segundo sem recriar pedaços da página (isso fazia o app rever a tela toda e gastar bateria)."""
    c = b.new_context(viewport={'width': 390, 'height': 800}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>A64.startRec('run','')")
    p.wait_for_timeout(1500)
    r = p.evaluate("""async()=>{const m=[],t=()=>document.getElementById('a64t').textContent,a=t(),d=()=>document.getElementById('a64d').textContent,k0=d(),o=new MutationObserver(L=>L.forEach(x=>m.push(x.target.id||x.target.className)));o.observe(document.getElementById('a64dlg'),{childList:true,subtree:true});
      const T=Date.now();for(let i=0;i<4;i++){for(let j=0;j<20;j++)A64.feed([-30+(i*20+j)*3/111320,-51,T+(i*20+j)*1000,50,5]);A64.draw();await new Promise(r=>setTimeout(r,700))}o.disconnect();return {recriou:[...new Set(m)],andou:a!==t(),km:[k0,d()]}}""")
    check(not r['recriou'] and r['andou'] and r['km'][0] != r['km'][1], f'gravação leve: tempo e distância andam sem recriar a tela {r}')
    p.evaluate("()=>{A64.pauseRec();A64.draw()}")
    check(p.inner_text('#a64pause').strip() == 'Continuar' and 'Pausado' in p.inner_text('#a64gps'), 'gravação leve: pausar troca o botão e o aviso')
    p.evaluate("()=>{A64.pauseRec();A64.draw()}")
    check(p.inner_text('#a64pause').strip() == 'Pausar', 'gravação leve: continuar devolve o botão')
    c.close()


def app_vazio(b):
    """Quem acabou de instalar: a escolha da modalidade cabe na tela, sem a pista zerada, e Evolução explica o que vai aparecer."""
    c = b.new_context(viewport={'width': 360, 'height': 760})
    p = goto(c, SAUDE)
    p.wait_for_selector('#atlas-overlay h1')
    r = p.evaluate("""()=>[...document.querySelectorAll('#atlas-overlay .atlas-check')].map(d=>{const i=d.querySelector('input').getBoundingClientRect(),g=document.createRange();g.selectNodeContents(d.querySelector('label'));const l=g.getClientRects()[0];return [Math.round((i.top+i.height/2)-(l.top+l.height/2)),d.offsetHeight]})""")
    check(len(r) == 3 and all(abs(a) <= 3 and h >= 44 for a, h in r), f'app vazio: caixas dos termos alinhadas com o texto e fáceis de tocar {r}')
    p = begin(p)
    until(p, "document.querySelector('#prof84 [data-p84=save]')?.offsetHeight>0")
    p.wait_for_timeout(900)  # a entrada dos cartões desloca alguns pixels
    r = p.evaluate("()=>({botao:document.querySelector('#prof84 [data-p84=save]').getBoundingClientRect().bottom,barra:document.getElementById('nav90').getBoundingClientRect().top,larga:document.documentElement.scrollWidth,corta:[...document.querySelectorAll('.pf84g:not([hidden]) button')].filter(b=>b.scrollWidth>b.clientWidth).length})")
    check(r['botao'] <= r['barra'] and r['larga'] <= 360 and not r['corta'], f'app vazio: escolher e começar sem rolar a tela {r}')
    check(p.locator('#summary').is_hidden(), 'app vazio: sem a pista zerada embaixo da escolha')
    evol = "()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.evol\"]').click()}"
    p.evaluate(evol)
    check(p.locator('#vz130').is_visible() and p.locator('[data-c84=year]').is_hidden() and not p.evaluate(AUDIT), 'app vazio: Evolução explica o que vai aparecer, sem botões que abrem telas vazias')
    p.click('#vz130 button')
    check(p.inner_text('dialog[open] #a64title') == 'Nova atividade', 'app vazio: o botão leva a gravar')
    p.evaluate("()=>{document.querySelector('dialog[open]').close();const M=1/111320,t=Date.now()-864e5,L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*8*M,-53.8,t+i*2500,50]);A64.saveAct(A64.buildAct(L,{sport:'run',src:'gps'}))}")
    p.evaluate(evol)
    check(p.locator('#vz130').count() == 0 and p.locator('[data-c84=year]').is_visible(), 'app vazio: com a primeira atividade, a mensagem sai e os botões voltam')
    c.close()


def muitos_anos(b):
    """Cofre grande: 700 corridas com mapa (antes, perto de 450 o app parava de salvar), reabrindo inteiro; o cofre antigo continua abrindo e o cofre pequeno não muda de formato."""
    c = b.new_context(viewport={'width': 390, 'height': 800})
    p = begin(goto(c, SAUDE))
    cofre = "()=>JSON.parse(__cofre('atlas.vault.v2.saude'))"
    olha = "()=>{const G=Storage.prototype.getItem;window.__cofre=k=>{const f=document.createElement('iframe');document.body.append(f);const v=G.call(f.contentWindow.localStorage,k);f.remove();return v}}"
    p.evaluate(olha)
    enche = """async n=>{const mk=k=>{const P=[],t=Date.UTC(2020,0,1)+k*864e5;let la=-29.68,lo=-51.1,a=k,s=k+1;for(let i=0;i<=900;i++){s=s*16807%2147483647;a+=(s/2147483647-.5)*.4;la+=8*Math.cos(a)/111320;lo+=8*Math.sin(a)/96700;P.push([la,lo,t+i*3000,50+20*Math.sin(i/60)])}return A64.buildAct(P,{sport:'run',src:'gps'})};
      const L=[],de=state.act64?.acts?.length||0;for(let i=0;i<n;i++)L.push(mk(de+i));mutate(s=>{s.act64=A64.base64(s);s.act64.acts.push(...L)});await atlasShell.flush();return [state.act64.acts.length,JSON.stringify(state).length,document.getElementById('atlas-banner')?.textContent||'']}"""
    r = p.evaluate(enche, 20)
    check(p.evaluate(cofre)['v'] == 2 and not r[2], f'muitos anos: cofre pequeno continua no formato de sempre {r}')
    p.reload()
    until(p, "window.A64&&state.act64?.acts?.length===20", 15)
    p.evaluate(olha)
    r = p.evaluate(enche, 680)
    v = p.evaluate(cofre)
    check(r[0] == 700 and r[1] > 4.5e6 and not r[2] and v['v'] == 3 and len(v['ct']) < 2.5e6, f"muitos anos: 700 corridas com mapa são salvas, sem aviso de falha {r} cofre {len(v['ct'])}")
    antes = p.evaluate("()=>JSON.stringify(state.act64)")
    p.reload()
    until(p, "window.A64&&state.act64?.acts?.length===700", 20)
    check(p.evaluate("()=>JSON.stringify(state.act64)") == antes, 'muitos anos: reabre com tudo igual, mapas incluídos')
    # sem compressão no navegador, o cofre ainda cabe e abre
    p.evaluate(olha)
    p.evaluate("async()=>{const C=window.CompressionStream;window.CompressionStream=undefined;mutate(s=>{s.act64.acts[0].name='Marca'});await atlasShell.flush();window.CompressionStream=C}")
    v = p.evaluate(cofre)
    p.reload()
    until(p, "window.A64&&state.act64?.acts?.length===700", 20)
    check(v['z'] == 0 and p.evaluate("state.act64.acts[0].name") == 'Marca', 'muitos anos: sem compressão no navegador, também salva e reabre')
    # apagar quase tudo volta ao formato de sempre
    p.evaluate(olha)
    p.evaluate("async()=>{mutate(s=>{s.act64.acts=s.act64.acts.slice(0,3)});await atlasShell.flush()}")
    check(p.evaluate(cofre)['v'] == 2, 'muitos anos: com poucos dados, volta ao formato de sempre')
    c.close()


def sem_corrida(b):
    """Quem não corre: musculação conta em tempo, sem 0 km, meta de corrida, mapa de calor nem segmentos."""
    for sp in ('workout', 'swim', 'run'):
        c = b.new_context(viewport={'width': 320, 'height': 800})
        p = begin(goto(c, SAUDE))
        p.evaluate("""sp=>{for(const d of [0,7,14]){const t=new Date(Date.now()-d*864e5);A64.saveAct({id:'x'+d,sport:sp,name:'T'+d,start:t.toISOString().slice(0,19),src:'manual',gear:'',rpe:0,notes:'',dist:sp==='workout'?0:1500,moving:2700,elapsed:2700,gain:0,splits:[],best:{}})}
          mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}]}});render()}""", sp)
        semana = p.evaluate("document.getElementById('w73').textContent")
        calor = p.evaluate("document.querySelector('[data-c84=heat]').hidden")
        p.evaluate("()=>{document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}")
        t = p.inner_text('#a64body')
        barras = p.evaluate("Math.max(...[...document.querySelectorAll('.a64-wbar i')].map(e=>parseInt(e.style.height)))")
        check(barras == 100 and calor and p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()"), f'{sp}: o gráfico das semanas tem barras, e mapa de calor só aparece com trajeto')
        if sp == 'workout':
            check('km' not in semana and '45:00' in semana and 'Semana passada' in semana, f'musculação: a semana é contada em tempo {semana!r}')
            check('em minutos' in t and 'corrida' not in t and p.locator('#a64body [data-a64=segs]').count() == 0, 'musculação: progresso em minutos, sem meta de corrida nem segmentos')
        elif sp == 'swim':
            check('1.500 m' in semana and 'em metros' in t and ' km' not in semana and 'corrida' not in t, 'natação: conta em metros, sem meta de corrida')
            check('1.500' in p.evaluate("document.querySelector('#ev109 svg').textContent"), 'natação: o gráfico mostra 1.500, em metros')
        else:
            check('Meta semanal de corrida' in t and p.locator('#a64body [data-a64=segs]').count() == 1, 'corrida: meta e segmentos continuam')
        if sp == 'workout':
            regular = "n=>{mutate(s=>{const m=s.act64.acts[0];s.act64.acts=[];for(let d=n;d>=0;d-=3){const t=new Date(Date.now()-d*864e5);s.act64.acts.push({...m,id:'r'+d,rpe:5,start:t.toISOString().slice(0,19)})}});A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}"
            p.evaluate(regular, 30)
            check(p.locator('.a64-fit').count() == 0 and 'ansaço acima' not in p.inner_text('#a64body'), 'condicionamento: um mês de treino regular não vira aviso de cansaço')
            p.evaluate(regular, 60)
            check('Treinando bem' in p.inner_text('#a64body'), 'condicionamento: dois meses regulares, treinando bem')
        p.evaluate("()=>{A64.resetNav();document.querySelector('[data-a73=prev]').click()}")
        t = p.inner_text('#a64body')
        check(('km' in t) == (sp != 'workout') and ('Previsões' in t) == (sp == 'run'), f'{sp}: últimas 8 semanas na medida certa')
        c.close()


def treinos_do_esporte(b):
    """Treinos e planos: quem não corre vê primeiro o que pratica, e o aviso de cansaço não freia quem faz pouco."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    perfil = "L=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:L.map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});render();A64.resetNav();WO69.hub()}"
    ve = "[...document.querySelectorAll('#a64body :is([data-a69=pick],[data-src=tpl])')].filter(e=>e.checkVisibility()).map(e=>e.dataset.id)"
    n = lambda: p.evaluate("document.querySelectorAll('#a64body :is([data-a69=pick],[data-src=tpl])').length")
    p.evaluate(perfil, ['run'])
    tudo = n()
    check(len(p.evaluate(ve)) == tudo and p.locator('.mais137').count() == 0 and 'Previsões' in p.inner_text('#a64body'), f'treinos: quem corre vê tudo, como antes ({tudo})')
    p.evaluate(perfil, ['ride'])
    check(p.evaluate(ve) == [] and p.locator('.mais137').count() == 1 and n() == tudo and 'Previsões' not in p.inner_text('#a64body'), 'treinos: quem pedala não recebe plano de corrida como sugestão, mas ainda encontra')
    check(p.evaluate("document.getElementById('hMode4').value") == 'Ciclismo', 'calculadora: começa no esporte da pessoa')
    p.click('.mais137 summary')
    check(len(p.evaluate(ve)) == tudo and p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()"), 'treinos: os planos de corrida abrem e cabem em 320 px')
    p.click('#a64dlg [data-a69=new]')
    check(p.input_value('#sp69') == 'ride', 'treinos: criar treino começa no pedal')
    check(p.evaluate("!document.querySelector('#mis122 [data-a69=hub]')"), 'início: sem corrida nem caminhada, não oferece escolher plano')
    p.evaluate(perfil, ['walk'])
    v = p.evaluate(ve)
    check(v[:2] == ['3k', '5k'] and '42k' not in v and len(v) == 3, f'treinos: quem caminha vê os planos do zero e o treino de caminhada {v}')
    prog = "([sp,min,rpe])=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[60,45,33,5,3,1].map(d=>({id:'c'+d,sport:sp,name:'C',start:new Date(Date.now()-d*864e5).toISOString().slice(0,19),src:'manual',gear:'',rpe,notes:'',dist:3000,moving:min*60,elapsed:min*60,gain:0,splits:[],best:{}}))});A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}"
    p.evaluate(prog, ['walk', 40, 0])
    check('ansaço acima' not in p.inner_text('#a64body'), 'condicionamento: três caminhadas de 40 minutos na semana não viram cansaço')
    p.evaluate(prog, ['walk', 90, 8])
    check('Cansaço acima' in p.inner_text('#a64body'), 'condicionamento: três treinos longos e fortes depois de semanas parado, avisa')
    c.close()


def desafios_do_tamanho(b):
    """Desafios: a meta sugerida segue o que a pessoa fez, e no fim do mês o convite é para o mês seguinte."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 15, 0))
    perfil = "L=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:L.map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))};s.chal78=[]});render()}"
    acts = "([sp,km,dias])=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=dias.map((d,i)=>({id:'d'+i,sport:sp,name:'D',start:d+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:km*1000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))});render()}"
    of = "[...document.querySelectorAll('#chal78 [data-join]')].map(e=>e.textContent.trim())"
    p.evaluate(perfil, ['run'])
    check(p.evaluate(of) == ['Correr 10 km', '4 dias ativos', '8 dias ativos'], f'desafios: quem está começando recebe metas pequenas {p.evaluate(of)}')
    p.evaluate(acts, ['run', 8, ['2026-11-%02d' % d for d in (14, 17, 20, 23, 26, 29)] + ['2026-12-02', '2026-12-05', '2026-12-08']])
    v = p.evaluate(of)
    check(v == ['Correr 80 km', '12 dias ativos', '16 dias ativos'], f'desafios: quem corre 72 km em 30 dias recebe meta do seu tamanho {v}')
    p.evaluate("NAV90.go('treinos')")
    p.click('#sg101 [data-s101="treinos.desafios"]')
    p.click('#chal78 [data-join^=dist]')
    t = p.inner_text('#chal78')
    check('por semana' in t and 'por dia' not in t and 'Correr' not in ' '.join(p.evaluate(of)), 'desafios: o que falta vem por semana, sem mandar treinar todo dia')
    p.click('.cc78 summary')
    p.select_option('#ck78', 'days')
    check(not p.is_visible('#cs78') and p.inner_text('[for=cg78]') == 'Meta em dias', 'desafios: meta em dias não pergunta a modalidade')
    p.fill('#cg78', '10')
    p.click('#cj78')
    check('10 dias ativos' in p.inner_text('.cl78w') and p.locator('#chal78 [data-join]').count() == 0, 'desafios: criar o próprio desafio funciona')
    p.evaluate(perfil, ['workout'])
    check(p.evaluate("[...document.querySelectorAll('#ck78 option')].map(o=>o.value).join()") == 'days' and all('dias' in x for x in p.evaluate(of)), 'desafios: só musculação não oferece distância')
    p.evaluate(perfil, ['run'])
    p.clock.set_fixed_time(dt.datetime(2026, 12, 26, 15, 0))
    p.evaluate('render()')
    check('janeiro' in p.inner_text('.cn78') and p.locator('#chal78 [data-join]').count() == 3, 'desafios: na última semana o convite é para janeiro')
    p.click('#chal78 [data-join^=dist]')
    t = p.inner_text('#chal78')
    check(p.evaluate('state.chal78[0].month') == '2027-01' and 'em janeiro' in t and 'Começa em 1º de janeiro' in t and '1 para janeiro' in t, 'desafios: o de janeiro fica guardado e diz quando começa')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'desafios: cabe em 320 px')
    p.clock.set_fixed_time(dt.datetime(2027, 1, 2, 15, 0))
    p.evaluate('render()')
    check('0 de' in p.inner_text('.cl78w') and 'por semana' in p.inner_text('.cl78w'), 'desafios: em janeiro ele passa a contar')
    c.close()


def ficha_do_zero(b):
    """Musculação: sem ficha o app mostra só o próximo passo, e todo exercício novo aparece no treino do dia."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});render();NAV90.go('treinos')}")
    p.click('#sg101 [data-s101="treinos.ferr"]')
    p.get_by_role('button', name='Treino do dia').click()
    check(not p.is_visible('#save34') and not p.is_visible('#sheet34') and not p.is_visible('#repeat55'), 'ficha: sem ficha, não mostra um formulário que não dá para usar')
    p.click('#criar136')
    check(p.is_visible('#sheetName33') and not p.is_visible('#exName33') and not p.is_visible('#sheetDel33') and not p.is_visible('#nova136>summary'), 'ficha: a primeira ficha pede só o nome')
    p.fill('#sheetName33', 'Treino A')
    p.click('#sheetAdd33')
    check(p.is_visible('#exName33') and not p.is_visible('#ir136') and p.evaluate("document.activeElement.id") == 'exName33', 'ficha: criada, vai direto para os exercícios')
    for nome in ('Agachamento', 'Remada'):
        p.fill('#exName33', nome)
        p.fill('#exSets33', '2')
        p.fill('#exReps33', '10')
        p.click('#exAdd33')
    p.click('#ir136')
    check(p.locator('#form34 fieldset').count() == 2, 'ficha: os dois exercícios aparecem para registrar')
    p.locator('#form34 input[data-k=kg]').first.fill('40')
    p.evaluate("addItem33(state.sheets33[0].id,'Supino',2,10)")
    check(p.locator('#form34 fieldset').count() == 3 and p.locator('#form34 input[data-k=kg]').first.input_value() == '40', 'ficha: exercício novo entra sem apagar a carga digitada')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()"), 'ficha: cabe em 320 px')
    p.click('#save34')
    p.wait_for_timeout(600)
    p.click('[data-f163=outro]')
    check(p.evaluate('state.log34.length===1&&state.log34[0].items.length===3') and p.is_visible('#repeat55') and p.evaluate("/\\d\\d\\/\\d\\d\\/\\d{4}/.test(document.getElementById('hist34').textContent)"), 'ficha: treino salvo com os três, com a data em dia, mês e ano')
    p.click('.atlas-sheet-x')
    check(p.evaluate("(()=>{const m=today().slice(0,7),n=activeDays55(state,m).size;const s=structuredClone(state);s.act64=A64.base64(s);s.act64.acts=[{start:m+'-31T08:00:00'}];return n===1&&activeDays55(s,m).size>=1&&activeDays55({rows:[],act64:s.act64},m).size===1})()"), 'calendário do mês: conta também o que foi gravado no app')
    c.close()


def assessoria(b):
    """Assessoria em demonstração: avisa que é exemplo, funciona nos dois papéis e não grava nem envia nada."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 700})
    cabe = "(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))"
    antes = p.evaluate('JSON.stringify(state)')
    pedidos = []
    p.on('request', lambda r: pedidos.append(r.url))
    p.evaluate("()=>{window.__zap=[];AtlasNative.shareText=(t,w)=>__zap.push(t);NAV90.go('treinos')}")
    p.click('#ass135 button')
    check('Em breve' in p.inner_text('.de135') and 'Nada é salvo nem enviado' in p.inner_text('.de135'), 'assessoria: avisa que é demonstração')
    for papel, abas in (('atleta', ['inicio', 'eventos', 'conversa', 'dados']), ('treinador', ['inicio', 'eventos', 'conversa', 'painel'])):
        p.click(f'[data-a135=papel][data-k={papel}]')
        for a in abas:
            p.click(f'[data-a135=aba][data-k={a}]')
            check(p.locator('.de135').is_visible() and p.evaluate(cabe) and not p.evaluate(AUDIT), f'assessoria: {papel}, {a}: aviso à vista, acessível e sem rolagem lateral em 320px')
    p.click('[data-a135=aba][data-k=eventos]')
    p.locator('[data-a135=vou]').nth(1).click()
    check(p.locator('[data-a135=vou][aria-pressed=true]').count() == 1 and p.evaluate("document.activeElement.dataset.i==='1'"), 'assessoria: marca presença e mantém o foco')
    p.click('[data-a135=aba][data-k=conversa]')
    p.fill('#fa135', '<img src=x onerror=alert(1)>')
    p.press('#fa135', 'Enter')
    check(p.locator('#as135 img').count() == 0 and '<img' in p.inner_text('#as135') and 'Ninguém recebeu' in p.inner_text('#a64msg'), 'assessoria: mensagem vira texto e o app diz que ninguém recebeu')
    p.click('[data-a135=aba][data-k=painel]')
    p.locator('[data-a135=sim]').first.click()
    check('Júlia Moreira' in p.inner_text('#as135') and p.locator('[data-a135=sim]').count() == 1, 'assessoria: treinador aprova um pedido')
    check(p.evaluate('JSON.stringify(state)') == antes and not pedidos and p.evaluate('__zap.length') == 0, f'assessoria: nada gravado nem enviado {pedidos}')
    p.click('#as135 [data-t114=semana]')
    p.locator('#ns114').wait_for()
    p.click('.a64-back')
    check(p.locator('[data-a135=aba][data-k=painel][aria-pressed=true]').count() == 1, 'assessoria: ao voltar da semana, continua no painel')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('inicio')}")
    check(not p.locator('#ass135').is_visible(), 'assessoria: a linha só aparece em Treinar')
    # enviar minha semana: função de verdade, com o texto à vista e só o que a pessoa escolheu
    p.evaluate("""()=>{NAV90.go('treinos');const M=1/111320,L=n=>Array.from({length:401},(_,i)=>[-29.68+i*8*M,-53.8,n+i*2000,50]);
      const a=A64.buildAct(L(Date.now()-9e5),{sport:'run',name:'Volta da minha rua',src:'gps'});a.start=today()+'T07:00:00';A64.saveAct(a);
      const b=JSON.parse(JSON.stringify(a));Object.assign(b,{id:'velha135',start:shift(today(),-7)+'T07:00:00',sport:'walk',hr:{avg:151,max:178,z:[1,2,3,4,5],n:9,fcmax:190}});mutate(s=>{s.act64.acts.push(b)})}""")
    p.click('#ass135 button')
    p.click('[data-a135=sem]')
    check(p.evaluate(cabe) and not p.evaluate(AUDIT), 'assessoria: Minha semana acessível e sem rolagem lateral em 320px')
    visto = p.inner_text('.tx135')
    p.click('[data-a135=whats]')
    foi = p.evaluate('__zap.at(-1)')
    check(foi == visto and 'Corrida, 3,20 km em 13:20' in foi and 'Total: 1 atividade' in foi, f'assessoria: vai exatamente o texto mostrado {foi!r}')
    check('rua' not in foi and '-29' not in foi, 'assessoria: nome e trajeto da atividade não vão')
    p.uncheck('#nu135')
    p.click('[data-a135=whats]')
    foi = p.evaluate('__zap.at(-1)')
    check('km' not in foi and '13:20' not in foi and ': Corrida' in foi, f'assessoria: sem distância e tempo quando a pessoa desmarca {foi!r}')
    p.click('[data-a135=qual][data-k="1"]')
    p.click('[data-a135=whats]')
    foi = p.evaluate('__zap.at(-1)')
    check('Caminhada' in foi and 'Corrida' not in foi and '151' not in foi, f'assessoria: semana passada, sem batimentos {foi!r}')
    p.evaluate("()=>mutate(s=>{s.act64.acts=[]})")
    p.click('[data-a135=qual][data-k="0"]')
    check(p.locator('[data-a135=whats]').count() == 0 and 'Nenhuma atividade' in p.inner_text('#se135'), 'assessoria: semana vazia não oferece envio')
    p.click('.a64-back')
    check(p.locator('#as135').count() == 1, 'assessoria: volta para a demonstração')
    c.close()


def deitado(b):
    """Celular deitado: gravando, distância, tempo, ritmo e botões cabem juntos na tela; em pé com o teclado aberto nada muda."""
    c = b.new_context(viewport={'width': 760, 'height': 360}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    livre = "()=>document.getElementById('nav90').getBoundingClientRect().height+document.querySelector('body>header').getBoundingClientRect().height"
    r = p.evaluate(livre)
    check(r <= 120 and p.evaluate("[...document.querySelectorAll('#nav90 button')].every(b=>b.offsetHeight>=44)") and not p.evaluate(AUDIT), f'deitado: as barras ocupam no máximo um terço da tela {r}')
    p.evaluate("()=>{A64.startRec('run','');const T=Date.now();A64.state().t0=T-4e6;for(let j=0;j<700;j++)A64.feed([-30+j*18/111320,-51,T-39e5+j*5000,50,5]);A64.draw()}")
    p.wait_for_timeout(700)
    cabe = """()=>{const o={},d=document.getElementById('a64dlg').getBoundingClientRect(),pe=document.querySelector('.a64-ctl').getBoundingClientRect();for(const q of ['a64d','a64t','a64c','a64p','a64g']){const g=document.createRange();g.selectNodeContents(document.getElementById(q));const r=g.getBoundingClientRect();o[q]=r.top>=d.top&&r.bottom<=pe.top+8&&r.left>=d.left&&r.right<=d.right}o.pe=pe.bottom<=innerHeight+1;o.larga=document.getElementById('a64dlg').scrollWidth<=document.getElementById('a64dlg').clientWidth;return o}"""
    r = p.evaluate(cabe)
    check(all(r.values()) and p.inner_text('#a64d').startswith('12,'), f'deitado: gravação inteira à vista, sem rolar {r}')
    p.evaluate("()=>document.documentElement.classList.add('atlas-fs1')")
    p.wait_for_timeout(300)
    r = p.evaluate(cabe)
    check(r['larga'] and r['pe'] and r['a64d'] and r['a64t'], f'deitado: com letra maior, distância, tempo e botões continuam à vista {r}')
    p.evaluate("()=>{document.documentElement.classList.remove('atlas-fs1');for(let i=0;i<2&&A64.state();i++)document.querySelector('#a64dlg [data-a64=discard]').click();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.evaluate("()=>{WO69.startWo(WO69.TPL[0],null,{});const T=Date.now();A64.feed([-30,-51,T,50,5]);A64.draw()}")
    p.wait_for_timeout(700)
    r = p.evaluate("()=>{const w=document.querySelector('#a64wo .wo69').getBoundingClientRect(),g=document.querySelector('.a64-grid4').getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect();return [w.left>=g.right-1,w.top<c.top-120,g.bottom<=c.top+8]}")
    check(all(r), f'deitado: no treino, a etapa fica ao lado da distância {r}')
    p.evaluate("()=>{for(let i=0;i<2&&A64.state();i++)document.querySelector('#a64dlg [data-a64=discard]').click();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.set_viewport_size({'width': 390, 'height': 340})
    check(p.evaluate("getComputedStyle(document.querySelector('#nav90 .rec90')).marginTop") == '-22px', 'deitado: em pé com o teclado aberto, a tela continua a de sempre')
    p.set_viewport_size({'width': 760, 'height': 360})
    p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());scrollTo(0,0);NAV90.go('treinos');atlasShell.tool(document.getElementById('panel33'))}")
    p.wait_for_timeout(700)
    r = p.evaluate("()=>{const b=document.getElementById('atlas-menu-btn').getBoundingClientRect(),e=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return [e.id||e.className,getComputedStyle(document.querySelector('body>header')).position]}")
    check(r[0] != 'atlas-menu-btn' and r[1] == 'relative', f'deitado: o botão de menu não fica por cima da janela aberta {r}')
    c.close()


def janelas_estreitas(b):
    """Aparência e Divulgar uma prova em 320 px, com letra normal e maior: nada rola para o lado nem corta nome."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    p = begin(goto(c, SAUDE))
    ruim = []
    for fs in ('', 'atlas-fs2'):
        for q in ('#apb89', '#rdv81'):
            p.evaluate("([q,f])=>{document.documentElement.classList.toggle('atlas-fs2',!!f);document.querySelectorAll('dialog[open]').forEach(d=>d.close());if(q==='#rdv81')NAV90.go('provas');document.querySelector(q).click()}", [q, fs])
            p.wait_for_timeout(300)
            ruim += p.evaluate("([q,f])=>{const d=[...document.querySelectorAll('dialog[open]')].pop(),o=[];if(d.scrollWidth>d.clientWidth+1)o.push(q+f+' rola '+d.scrollWidth);for(const e of d.querySelectorAll('.bg89 button'))if(e.scrollWidth>e.clientWidth+1)o.push(f+e.textContent.trim()+' cortado');return o}", [q, fs])
    check(not ruim, f'janelas estreitas: Aparência e Divulgar uma prova cabem em 320 px {ruim or ""}')
    c.close()


def treino_conta(b):
    """Musculação: o descanso aparece na tela do treino, e o treino com duração entra nos registros e na semana."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});render();const k=createSheet33('Treino A','');addItem33(k,'Flexão',2,10);addItem33(k,'Remada',2,10);NAV90.go('treinos')}")
    p.click('#sg101 [data-s101="treinos.ferr"]')
    p.get_by_role('button', name='Treino do dia').click()
    p.locator('#form34 [data-rest]').first.click()
    tela = "(()=>{const r=document.getElementById('des138').getBoundingClientRect();return r.height>0&&r.top>=0&&r.bottom<=innerHeight})()"
    check(p.evaluate(tela) and re.match(r'1:(30|2\d)$', p.inner_text('#dt138')), 'descanso: a contagem aparece na própria tela do treino')
    p.click('[data-d138=mais]')
    check(re.match(r'(2:00|1:5\d)$', p.inner_text('#dt138')), 'descanso: dá para somar 30 segundos')
    p.evaluate('rest35.end=Date.now()-1;tick35()')
    check('Próxima série' in p.inner_text('#des138') and not p.is_visible('[data-d138=fim]'), 'descanso: avisa quando acabou')
    p.locator('#form34 [data-rest]').nth(1).click()
    p.click('[data-d138=fim]')
    check(not p.is_visible('#des138'), 'descanso: Parar esconde a contagem')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()"), 'treino: cabe em 320 px')
    p.fill('#min138', 'x')
    p.click('#save34')
    check(p.evaluate('!state.log34') and 'minutos' in p.inner_text('#msg34'), 'treino: duração errada não salva pela metade')
    p.fill('#min138', '45')
    p.locator('#form34 [data-k=kg]').nth(2).fill('30')
    p.click('#save34')
    p.click('[data-t149=todas]')
    a = p.evaluate('state.act64.acts[0]')
    check(a['name'] == 'Treino A' and a['moving'] == 2700 and p.evaluate("M85.week('workout').x") == 1, 'treino: com duração, conta na semana e nos registros')
    h = p.inner_text('#hist34').replace('\xa0', ' ')
    check('2 × 10 reps' in h and '2 × 10 · 30 kg' in h and '0×0' not in h and ' 0 kg' not in h and p.locator('#form34 [data-k=kg]').first.input_value() == '', f'treino: série sem carga não vira 0 kg {h!r}')
    p.wait_for_timeout(600)
    p.click('[data-f163=outro]')
    check(not p.is_visible('#min138') and 'Já há' in p.inner_text('#aj138'), 'treino: não conta duas vezes o mesmo dia')
    p.click('[data-del34]')
    check(p.evaluate('!state.log34&&!state.act64.acts.length') and p.is_visible('#min138'), 'treino: excluir tira também dos registros')
    p.fill('#min138', '')
    check('não conta' in p.inner_text('#aj138'), 'treino: apagar a duração avisa que não conta na semana')
    p.click('#save34')
    check(p.evaluate('state.log34.length===1&&!state.act64.acts.length'), 'treino: sem duração continua salvando as cargas')
    c.close()


def tenis(b):
    """Equipamentos: conta o que já rodou, entra sozinho nas próximas atividades e pode ser corrigido ou excluído."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['run','ride'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});render()}")
    lista = "()=>{A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=gearv]').click()}"
    p.evaluate(lista)
    check(p.input_value('#a64gsport') == 'run' and p.input_value('#a64glim') == '700' and p.locator('#a64gsport option[value=yoga]').count() == 0, 'equipamento: começa no esporte da pessoa, sem yoga na lista')
    p.select_option('#a64gsport', 'ride')
    check(p.input_value('#a64glim') == '', 'equipamento: bicicleta não recebe o aviso de 700 km do tênis')
    p.select_option('#a64gsport', 'run')
    p.fill('#a64gname', 'Azul')
    p.fill('#a64gini', '640')
    p.click('[data-a64=addgear]')
    check('640 km de 700 km' in p.text_content('.a64-gear') and 'Perto' in p.text_content('.a64-gear'), 'equipamento: soma o que já tinha rodado e avisa perto do limite')
    novo = "([sp,d,km])=>{A64.resetNav();document.getElementById('a64more').click();const v=(i,x)=>{const e=document.getElementById(i);e.value=x;e.dispatchEvent(new Event('change',{bubbles:true}))};v('a64msport',sp);v('a64mdist',km);v('a64mmin','400');v('a64mdate',shift(today(),d));document.querySelector('[data-a64=manual]').click();return state.act64.acts.at(-1).gear===state.act64.gear[0].id}"
    check(p.evaluate(novo, ['run', 0, '60']), 'equipamento: a corrida nova já entra com o tênis')
    check(not p.evaluate(novo, ['ride', 0, '20']) and not p.evaluate(novo, ['run', -9, '7']), 'equipamento: não entra no pedal nem em corrida antiga')
    check(p.evaluate("(()=>{A64.startRec('run','',{indoor:true});const a=A64.state().gear===state.act64.gear[0].id;A64.pauseRec?.();return a})()"), 'equipamento: gravar com um toque também leva o tênis')
    p.evaluate("()=>{document.querySelector('#a64dlg [data-a64=discard]')?.click();document.querySelector('#a64dlg [data-a64=discard]')?.click()}")
    p.evaluate(lista)
    check('700 km de 700 km' in p.text_content('.a64-gear') and 'Chegou' in p.text_content('.a64-gear'), 'equipamento: avisa quando chega ao limite')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()") and not p.evaluate(AUDIT), f'equipamento: acessível e sem rolagem lateral em 320 px {p.evaluate(AUDIT)}')
    p.click('[data-a64=gearedit]')
    p.fill('#a64glim', '900')
    p.click('[data-a64=gearsave]')
    check('de 900 km' in p.text_content('.a64-gear'), 'equipamento: dá para corrigir')
    p.click('[data-a64=gearedit]')
    p.click('[data-a64=geardel]')
    p.click('[data-a64=geardel]')
    check(p.evaluate("state.act64.gear.length===0&&state.act64.acts.length===3&&state.act64.acts.every(a=>!a.gear)"), 'equipamento: excluir não apaga as atividades')
    c.close()


def prova_muda(b):
    """Prova salva: segue a data nova do calendário e não some quando sai dele."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    dia = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
    br = lambda n: (dt.date.today() + dt.timedelta(days=n)).strftime('%d/%m')
    base = {'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5], 'fonte': 'Teste'}
    cal = {'versao': 1, 'atualizado': dia(0), 'corridas': [{**base, 'id': 'a', 'nome': 'Rústica A', 'data': dia(5)}, {**base, 'id': 'b', 'nome': '3ª Corrida B 2026', 'data': dia(20)}, {**base, 'id': 'z', 'nome': 'Corrida Z', 'data': dia(30)}]}
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json=cal, headers={'Access-Control-Allow-Origin': '*'}))
    p = begin(goto(c, SAUDE))
    p.evaluate("async()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'run',obj:'prova',lvl:'ama'}]}});await RUN81.load(true)}")
    until(p, "RUN81.races().length===3")
    p.evaluate("()=>{for(const i of ['a','b','z'])RUN81.toggleFav(i);RUN81.setMy('a',x=>({...x,meta:{km:5,t:1500}}))}")
    cal['corridas'] = [{**base, 'id': 'a', 'nome': 'Rústica A', 'data': dia(6)}, {**base, 'id': 'b2', 'nome': '3ª Corrida B 2027', 'data': dia(60)}]
    p.evaluate("()=>RUN81.load(true)")
    until(p, "RUN81.races().length===2")
    check(p.evaluate("(x=>[x.data,x.meta.t,x.era.de])(RUN81.my('a'))") == [dia(6), 1500, dia(5)], 'prova adiada: a data salva acompanha o calendário e a meta continua')
    t = p.inner_text('#dia94')
    check('Faltam 6 dias' in t and f'era {br(5)}, agora é {br(6)}' in t, f'prova adiada: o Início conta certo e avisa {t!r}')
    check('A data mudou' in p.evaluate("atlasDigestExtra.map(f=>f(today())).join(' ')"), 'prova adiada: o lembrete do dia avisa')
    p.evaluate("()=>{NAV90.go('provas');RUN81.F.fav=true;RUN81.draw()}")
    t = p.inner_text('#rl81')
    check('Rústica A' in t and 'A data mudou' in t and '3ª Corrida B 2026' in t and 'Corrida Z' in t and 'Confirme a data' in t, 'prova fora do calendário: continua em Salvas, com aviso')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'prova fora do calendário: acessível e sem rolagem lateral em 320 px')
    p.click('[data-k140=troca]')
    check(p.evaluate("state.fav81.includes('b2')&&!state.fav81.includes('b')&&!RUN81.my('b')") and 'nova data' in p.inner_text('#rm81'), 'prova com nova data: troca com um toque')
    p.click('[data-s140=z] [data-k140=tira]')
    check(p.locator('.su140').count() == 0 and p.evaluate("!RUN81.my('z')"), 'prova fora do calendário: dá para remover')
    # a mesma prova ganhou outro identificador (mudou de mês ou de número de etapa): tudo o que a pessoa salvou acompanha
    cal['corridas'] = [{**base, 'id': 'a', 'nome': 'Rústica A', 'data': dia(6)}, {**base, 'id': 'v1', 'nome': 'Circuito – 5ª etapa', 'data': dia(90)}, {**base, 'id': 'w1', 'nome': '1ª Meia W', 'data': dia(40)}]
    p.evaluate("()=>RUN81.load(true)")
    until(p, "RUN81.races().length===3")
    p.evaluate("()=>{for(const i of ['v1','w1'])RUN81.toggleFav(i);RUN81.setMy('v1',x=>({...x,meta:{km:5,t:1500}}));const r=RUN81.my('v1'),f=R90.fit(r,5,false);mutate(s=>{s.dia94={v1:{chk:['kit']}};s.wo69={custom:[],plan:{id:f.id,start:f.start,dow:[2,4,6],manual:{},skip:{},race:{id:'v1',nome:r.nome,data:r.data,km:5}}}})}")
    cal['corridas'] = [{**base, 'id': 'a', 'nome': 'Rústica A', 'data': dia(6)}, {**base, 'id': 'v2', 'nome': 'Circuito – 8ª etapa', 'data': dia(120), 'antes': ['v1']}, {**base, 'id': 'w2', 'nome': '2ª Meia W', 'data': dia(40), 'antes': ['w1']}]
    p.evaluate("()=>RUN81.load(true)")
    until(p, "RUN81.races().some(r=>r.id==='v2')")
    check(p.evaluate("(x=>[x.data,x.meta.t,x.era.de,x.nome])(RUN81.my('v2'))") == [dia(120), 1500, dia(90), 'Circuito – 8ª etapa'] and p.evaluate("state.fav81.includes('v2')&&state.fav81.includes('w2')&&!state.fav81.includes('v1')&&!state.fav81.includes('w1')&&!RUN81.my('v1')&&!RUN81.my('w1')&&!RUN81.my('w2').era"), 'prova com outro identificador: continua salva, com a meta e a data nova')
    check(p.evaluate("JSON.stringify(state.dia94)") == '{"v2":{"chk":["kit"]}}' and p.evaluate("(r=>[r.id,r.data,r.era.de])(state.wo69.plan.race)") == ['v2', dia(120), dia(90)], 'prova com outro identificador: preparativos e plano de treino acompanham')
    p.evaluate("()=>{RUN81.F.fav=true;RUN81.draw()}")
    check(p.locator('[data-s140=v1],[data-s140=w1],[data-s140=v2],[data-s140=w2]').count() == 0 and 'Circuito – 8ª etapa' in p.inner_text('#rl81'), 'prova com outro identificador: não aparece como fora do calendário')
    p.evaluate("()=>NAV90.go('inicio')")
    t = p.inner_text('#hoje90')
    check('A data da prova mudou' in t and 'Faltam 120 dias' in t, f'plano: avisa que a prova mudou de data {t!r}')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'plano com data nova: acessível e sem rolagem lateral em 320 px')
    p.click('[data-e90=refaz]')
    check('Treinar para a prova' in p.inner_text('dialog[open]') and 'Faltam 120 dias' in p.inner_text('dialog[open]'), 'plano: refazer abre com a data nova')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.click('[data-e90=fica]')
    check(p.locator('[data-e90]').count() == 0 and p.evaluate("!state.wo69.plan.race.era&&state.wo69.plan.race.data") == dia(120), 'plano: manter tira o aviso e guarda a data nova')
    c.close()


def seguir_percurso(b):
    """Refazer um percurso: começo longe, curvas, fora da rota, sentido contrário, ida e volta e chegada."""
    c, p = gravar(b)
    p.evaluate("""()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);const o=[-29.68,-51.13],ll=(x,y)=>[o[0]+y/111195,o[1]+x/(111195*Math.cos(o[0]*Math.PI/180))];
      window.__linha=(W,t0)=>{let t=t0;const L=[];for(let i=1;i<W.length;i++){const [a,b]=[W[i-1],W[i]],n=Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/6);for(let k=1;k<=n;k++)L.push([...ll(a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n),t+=2000,20,5])}return L};
      window.__salva=(W,n)=>{const a=A64.buildAct(__linha(W,Date.now()-864e5),{sport:'run',name:n,src:'gps'});A64.saveAct(a);return a.id};
      window.__anda=W=>{for(const q of __linha(W,window.__t)){window.__t=q[2];A64.feed(q)}};
      window.__segue=id=>{A64.resetNav();A64.detail(id);document.querySelector('[data-r136=refaz]').click();document.getElementById('lj118')?.click();window.__t=Date.now()-36e5;A64.state().t0=__t;__said.length=0};
      window.__fim=()=>{A64.finishRec();localStorage.removeItem('atlas.rec64')}}""")
    quad = '[[0,0],[0,600],[600,600],[600,0],[0,0]]'
    p.evaluate(f"window.__q=__salva({quad},'Quadra')")
    p.evaluate("__segue(__q)")
    check(p.locator('#rt136').is_visible() and p.evaluate("!!JSON.parse(localStorage.getItem('atlas.rec64')).rt136"), 'percurso: a gravação começa com o percurso na tela e guardado')
    p.evaluate("__anda([[-300,0],[-100,0]])")
    d = ' '.join(p.evaluate('__said'))
    check('O percurso está a' in d and 'em frente' in d and 'saiu' not in d, f'percurso: quem começa longe ouve onde ele está {d!r}')
    p.evaluate("()=>{__said.length=0;__anda([[-100,0],[0,0],[0,500]])}")
    d = p.evaluate('__said')
    check(any('Você está no percurso. São 2,4 quilômetros' in x for x in d) and not any('saiu' in x or 'contrário' in x or 'completo' in x for x in d), f'percurso: começa no início, sem aviso à toa {d}')
    check(not p.evaluate(AUDIT), 'percurso: auditoria de acessibilidade na gravação')
    p.evaluate("()=>{__said.length=0;__anda([[0,500],[0,600],[200,600]])}")
    d = p.evaluate('__said')
    check(any('vire à direita' in x for x in d) and not any('saiu' in x for x in d), f'percurso: avisa a curva {d}')
    p.evaluate("()=>{__said.length=0;__anda([[200,600],[200,800]])}")
    d = p.evaluate('__said')
    check(sum('Você saiu do percurso' in x for x in d) == 1 and 'Fora do percurso: ele está a' in p.inner_text('#rt136'), f'percurso: avisa uma vez quem saiu {d}')
    p.evaluate("()=>{__said.length=0;__anda([[200,800],[200,600],[500,600]])}")
    check(any('De volta ao percurso' in x for x in p.evaluate('__said')), 'percurso: avisa a volta')
    p.evaluate("()=>{__said.length=0;__anda([[500,600],[200,600]])}")
    d = p.evaluate('__said')
    check(any('sentido contrário' in x for x in d) and not any('saiu' in x for x in d), f'percurso: avisa o sentido contrário {d}')
    p.evaluate("()=>{__said.length=0;__anda([[200,600],[600,600],[600,0],[300,0]])}")
    d = p.evaluate('__said')
    check(any('Faltam 500 metros' in x for x in d) and not any('completo' in x for x in d), f'percurso: diz quanto falta {d}')
    p.evaluate("()=>{__said.length=0;__anda([[300,0],[0,0]])}")
    check(any(x.startswith('Percurso completo.') for x in p.evaluate('__said')) and p.evaluate("!!A64.state()&&!A64.state().rt136") and p.locator('#rt136').count() == 0, 'percurso: avisa o fim e a gravação continua')
    p.evaluate("__fim()")
    # volta fechada feita ao contrário: não pode dar o percurso como completo
    p.evaluate("()=>{__segue(__q);__anda([[0,0],[600,0],[600,300]])}")
    d = p.evaluate('__said')
    check(any('sentido contrário' in x for x in d) and not any('completo' in x for x in d), f'percurso: volta ao contrário não conta como completa {d}')
    p.locator('#rt136 [data-r136=para]').click()
    check(p.locator('#rt136').count() == 0 and p.evaluate("!!A64.state()&&!A64.state().rt136"), 'percurso: dá para parar de seguir sem parar de gravar')
    p.evaluate("__fim()")
    # ida e volta pela mesma rua
    p.evaluate("()=>{window.__r=__salva([[0,0],[0,900],[0,0]],'Ida e volta');__segue(__r);__anda([[0,0],[0,600]])}")
    f = p.evaluate("RT136.G().falta")
    check(abs(f - 1200) < 60, f'percurso: em ida e volta, não pula para a volta ({f:.0f} m)')
    p.evaluate("__anda([[0,600],[0,900],[0,300]])")
    f, d = p.evaluate("RT136.G().falta"), p.evaluate('__said')
    check(abs(f - 300) < 60 and any('faça o retorno' in x for x in d) and not any('contrário' in x or 'saiu' in x for x in d), f'percurso: avisa o retorno e acompanha a volta ({f:.0f} m) {d}')
    p.evaluate("()=>A64.pauseRec()")
    p.evaluate("()=>A64.pauseRec()")
    p.reload()
    until(p, "window.RT136&&A64.state()?.rt136")
    check(p.evaluate("(A64.state().rt136.k||0)>100"), 'percurso: continua de onde estava se o app for fechado')
    p.evaluate("()=>A64.finishRec()")
    c.close()
    # percurso de uma prova do calendário
    c, p = gravar(b)
    cal = json.loads((ROOT / 'data/corridas.json').read_text(encoding='utf-8'))
    p.evaluate("d=>{const q=JSON.parse(JSON.stringify(d.corridas.filter(r=>r.percurso)));window.__p=q;RUN81.races=()=>q}", cal)
    ruins = p.evaluate("()=>window.__p.flatMap(r=>PC106.of(r).map(q=>[r.nome,q.km,(RT136.linha(PC106.pts(q.ll))?.tot||0)/1000])).filter(x=>Math.abs(x[2]/x[1]-1)>.06)")
    check(not ruins, f'percurso: todos os percursos do calendário dão para seguir {ruins}')
    r = p.evaluate("""()=>{const r=RUN81.races().find(r=>PC106.of(r).length);if(!r)return null;PC106.open(r.id);document.querySelector('[data-r136=prova]').click();document.getElementById('lj118')?.click();
      const P=PC106.pts(PC106.at().p.ll),v=A64.state(),t0=Date.now()-36e5;v.t0=t0;const q=RT136.linha(P);let t=t0;for(let i=0;i<60;i++){const [x,y]=q.T[i];A64.feed([q.o[0]+y/111195,q.o[1]+x/(111195*Math.cos(q.o[0]*Math.PI/180)),t+=4000,20,5])}
      return {n:v.rt136.n===r.nome,tot:q.tot/1000,km:PC106.at().p.km,falta:RT136.G().falta/1000,off:!!v.rt136.off}}""")
    check(r and r['n'] and abs(r['tot'] - r['km']) < r['km'] * .06 and abs(r['tot'] - r['falta'] - .6) < .1 and not r['off'], f'percurso: segue o desenho de uma prova {r}')
    c.close()


def contra_o_tempo(b):
    """Refazer um percurso diz se a pessoa está à frente ou atrás da outra vez."""
    c, p = gravar(b)
    p.evaluate("""()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);const o=[-29.68,-51.13];
      window.__faz=(W,ms,t0)=>{let t=t0;const L=[];for(let i=1;i<W.length;i++){const [a,b]=[W[i-1],W[i]],n=Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/6);for(let k=1;k<=n;k++)L.push([o[0]+(a[1]+(b[1]-a[1])*k/n)/111195,o[1]+(a[0]+(b[0]-a[0])*k/n)/(111195*Math.cos(o[0]*Math.PI/180)),t+=ms,20,5])}return L};
      window.__segue=id=>{A64.resetNav();A64.detail(id);document.querySelector('[data-r136=refaz]').click();document.getElementById('lj118')?.click();window.__t=Date.now()-72e5;A64.state().t0=__t;__said.length=0};
      window.__anda=(W,ms)=>{for(const q of __faz(W,ms,window.__t)){window.__t=q[2];A64.feed(q)}A64.draw()};
      const a=A64.buildAct(__faz([[0,0],[0,2600]],2000,Date.now()-864e5),{sport:'run',name:'Reta',src:'gps'});A64.saveAct(a);window.__a=a.id;window.__m=a.moving}""")
    chip = "document.querySelector('.cp183')?.hidden?'':document.querySelector('.cp183')?.textContent"
    p.evaluate("()=>{__segue(__a);__anda([[0,0],[0,100]],1800)}")
    check(p.evaluate(chip) == '', 'contra o tempo: nos primeiros metros não compara')
    p.evaluate("__anda([[0,100],[0,1700]],1800)")
    t, d = p.evaluate(chip), ' '.join(p.evaluate('__said'))
    n = re.match(r'(\d+) s à frente da outra vez$', t)
    check(n and 48 <= int(n[1]) <= 62, f'contra o tempo: 10% mais rápido por 1,7 km dá uns 57 s à frente {t!r}')
    check('do percurso. Você está' in d and 'segundos à frente da outra vez' in d, f'contra o tempo: a voz diz no quilômetro {d!r}')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=innerWidth") and not p.evaluate(AUDIT), 'contra o tempo: acessível na gravação')
    # parada no sinal não conta; e o app fechado no meio não perde a comparação
    p.evaluate("()=>{window.__t+=90000;__anda([[0,1700],[0,1800]],1800);A64.pauseRec();A64.pauseRec()}")
    n2 = re.match(r'(1min)?(\d+)', p.evaluate(chip))
    check(n2 and int(n2[2]) + (60 if n2[1] else 0) >= int(n[1]) - 2, f'contra o tempo: parada não atrasa {p.evaluate(chip)!r}')
    check(p.evaluate("!!JSON.parse(localStorage.getItem('atlas.rec64')).rt136.tt"), 'contra o tempo: guardado com a gravação')
    p.evaluate("()=>{__said.length=0;__anda([[0,1800],[0,2600]],1800)}")
    d = p.evaluate('__said')
    check(any(re.match(r'Percurso completo\. 1 minuto e \d+ segundos? mais rápido que da outra vez\.', x) for x in d), f'contra o tempo: resultado na chegada {d}')
    p.evaluate("()=>{A64.finishRec();localStorage.removeItem('atlas.rec64');__segue(__a);__anda([[0,0],[0,900]],2400)}")
    check(p.evaluate(chip).endswith('atrás da outra vez'), f'contra o tempo: mais devagar fica atrás {p.evaluate(chip)!r}')
    # quem corta caminho não ganha tempo
    p.evaluate("()=>{A64.finishRec();localStorage.removeItem('atlas.rec64');const a=A64.buildAct(__faz([[0,0],[0,900],[500,900],[500,0]],2000,Date.now()-1728e5),{sport:'run',name:'U',src:'gps'});A64.saveAct(a);__segue(a.id);__anda([[0,0],[0,400],[500,400],[500,200]],2000)}")
    check(p.evaluate("!!A64.state().rt136&&!A64.state().rt136.tt") and p.evaluate(chip) == '', 'contra o tempo: quem corta caminho deixa de ser comparado')
    p.evaluate("()=>A64.finishRec()")
    c.close()


def juntar_atividades(b):
    """Gravação partida em duas vira uma só, sem somar o intervalo, e dá para separar de novo."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const D=864e5,B=Date.now()-D;window.__f=(m0,m,t0,ms,sport='run',x)=>{const L=[];for(let k=0;k<=m/6;k++)L.push([-29.68+(m0+k*6)/111195,-51.13,t0+k*ms,20]);const a=A64.buildAct(L,{sport,name:'Corrida '+m0,src:'gps'});Object.assign(a,x);mutate(s=>{s.act64=A64.base64(s);s.act64.acts.push(a)});return a.id};
      window.__a=__f(0,2400,B,2000,'run',{notes:'Vento',hr:{avg:140,max:160,z:[1,2,3,4,5],n:10,fcmax:190},cad:160});
      window.__b=__f(2500,3000,B+800e3+24e4,2000,'run',{rpe:6,notes:'Calor',hr:{avg:150,max:170,z:[1,1,1,1,1],n:10,fcmax:190},cad:170});
      __f(0,3000,B+6*36e5,2000);__f(3100,3000,B+7*36e5,2000,'walk');
      mutate(s=>{s.aph81=[{id:'f1',act:__b,d:'2026-12-02',data:'data:image/jpeg;base64,/9j/4AAQ'}]})}""")
    foto = "JSON.stringify([state.act64.acts,state.aph81].flat().map(x=>JSON.stringify(Object.entries(x).sort((a,b)=>a[0]<b[0]?-1:1))))"
    antes = p.evaluate(foto)
    p.evaluate("()=>{window.__velha=JSON.parse(JSON.stringify(state));A64.detail(state.act64.acts[2].id)}")
    check(not p.locator('#jt187').count(), 'juntar: outro esporte ou horas depois não é oferecido')
    p.evaluate("()=>{A64.resetNav();A64.detail(__b)}")
    t = p.inner_text('#jt187')
    check('2,40 km' in t.replace('2,4 km', '2,40 km') and '4 minutos antes desta' in t, f'juntar: a segunda parte aponta a primeira {t!r}')
    p.click('[data-j187=ver]')
    t = p.inner_text('#jt187')
    check('em 30:0' in t and '4 minutos e os 100 m entre uma e outra não entram' in t and p.evaluate(foto) == antes, f'juntar: mostra o resultado antes de mudar {t!r}')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320&&[...document.querySelectorAll('#jt187 button')].every(e=>e.offsetHeight>=44)") and not p.evaluate(AUDIT), f'juntar: acessível em 320 px {p.evaluate(AUDIT)}')
    p.evaluate("()=>mutate(s=>{for(const i of [2,3,4])s.aph81.push({...s.aph81[0],id:'f'+i,act:__a})})")
    p.click('[data-j187=junta]')
    check('mais de 3 fotos' in p.inner_text('#a64msg') and p.evaluate('state.act64.acts.length') == 4, 'juntar: avisa quando as fotos passam do limite')
    p.evaluate("()=>mutate(s=>{s.aph81.length=1})")
    p.click('[data-j187=junta]')
    r = p.evaluate("(()=>{const a=state.act64.acts.find(x=>x.id===__a);return {n:state.act64.acts.length,d:a.dist,sp:a.splits,el:a.elapsed,b:a.best,hr:a.hr,cad:a.cad,rpe:a.rpe,no:a.notes,ph:state.aph81[0].act===__a,p:A64.unpackPts(a).every((q,i,l)=>!i||q[2]>=l[i-1][2])}})()")
    check(r['n'] == 3 and abs(r['d'] - 5400) < 25 and len(r['sp']) == 5 and all(325 <= x <= 342 for x in r['sp']) and 2035 <= r['el'] <= 2045, f'juntar: soma distância, parciais e tempo total {r}')
    check(r['b']['5k'] >= 1660 + 235 and 320 <= r['b']['1k'] <= 340, f"juntar: recorde que atravessa o intervalo conta o tempo parado {r['b']}")
    check(r['hr']['max'] == 170 and 144 <= r['hr']['avg'] <= 147 and r['hr']['z'] == [2, 3, 4, 5, 6] and 164 <= r['cad'] <= 167 and r['rpe'] == 6 and r['no'] == 'Vento\nCalor' and r['ph'] and r['p'], 'juntar: batimentos, passos, esforço, notas e fotos vão junto')
    check(p.evaluate("()=>{const q=mergeBackup(state,__velha);return q.act64.acts.length}") == 3, 'juntar: cópia antiga não traz a segunda parte de volta')
    check(p.evaluate("()=>{const q=JSON.parse(JSON.stringify(state));validate(q);q.act64.acts.find(a=>a.jt).jt.b.dist='x';try{validate(q)}catch(e){return e.message}}") == 'Atividades inválidas: junção.', 'juntar: cópia com junção estragada é recusada')
    check(p.evaluate("()=>{try{A64.saveAct({...__velha.act64.acts[1],id:'zz'})}catch(e){return e.message}}").startswith('Esta atividade já está'), 'juntar: a parte importada de novo é reconhecida')
    p.click('[data-j187=separa]')
    check(p.evaluate(foto) == antes and p.locator('[data-j187=ver]').count() == 1, 'juntar: separar devolve as duas como eram')
    c.close()


def marcar_volta(b):
    """Volta marcada à mão ao gravar: tempo e ritmo de cada uma, na voz, na tela e na atividade."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 640})
    p.evaluate("""()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);const D=Date.now.bind(Date);window.__mais=0;Date.now=()=>D()+__mais;
      window.__anda=(m,ms)=>{for(let k=0;k<m/5;k++){window.__y=(window.__y||0)+5;__mais+=ms;A64.feed([-29.68+__y/111195,-51.13,Date.now(),20,5])}A64.draw()}}""")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('lj118')")
    check(not p.locator('#vb188:visible').count(), 'volta: não aparece enquanto o GPS se prepara')
    p.click('#lj118')
    p.evaluate("__anda(400,1200)")
    check(p.evaluate("(()=>{const b=document.getElementById('vb188'),c=document.querySelector('.a64-ctl');return !!(c.compareDocumentPosition(b)&4)})()"), 'volta: antes de usar, o botão fica embaixo dos principais')
    p.click('#vb188')
    p.evaluate("()=>document.getElementById('vb188').click()")
    d = [x for x in p.evaluate('__said') if x.startswith('Volta')]
    check(len(d) == 1 and re.match(r'Volta 1: 1 minuto e 3[5-9] segundos\.$', d[0]), f'volta: a voz diz o tempo, e o toque duplo não conta {d}')
    p.evaluate("__anda(200,1200)")
    t = p.inner_text('#vb188')
    check(re.search(r'1ª: 1:3\d · agora 0:4\d · (19|20|21)\d m', t), f'volta: mostra a última e a que está correndo {t!r}')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg'),b=document.getElementById('vb188').getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect();return d.scrollWidth<=d.clientWidth&&b.height>=44&&b.bottom<=c.top+1})()") and not p.evaluate(AUDIT), f'volta: depois de usar, fica acima dos botões e acessível em 320 px {p.evaluate(AUDIT)}')
    p.evaluate("()=>{A64.pauseRec();__mais+=6e4;A64.draw()}")
    p.evaluate("document.getElementById('vb188').click()")
    check(p.evaluate('A64.state().vm.length') == 1, 'volta: na pausa não marca')
    p.evaluate("()=>{A64.pauseRec();__anda(200,1200)}")
    p.click('#vb188')
    check(p.evaluate("JSON.parse(localStorage.getItem('atlas.rec64')).vm.length") == 2, 'volta: guardada com a gravação')
    p.evaluate("__anda(100,1200)")
    v = p.evaluate("()=>{const q=A64.finishRec();window.__a=q.a.id;return {v:q.a.vm,d:q.a.dist}}")
    check(len(v['v']) == 3 and abs(sum(x['d'] for x in v['v']) - v['d']) <= 1 and 92 <= v['v'][1]['t'] <= 102, f'volta: a pausa não entra no tempo, e o resto vira a última {v}')
    p.evaluate("()=>{A64.resetNav();A64.detail(__a)}")
    t = p.inner_text('.vm188')
    check('Volta 3' in t and '/km' in t and p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320") and not p.evaluate(AUDIT), f'volta: a atividade mostra cada volta {t!r}')
    c.close()


def historico_do_percurso(b):
    """Mesmo percurso é o mesmo caminho; em Meus percursos aparece quantas vezes, a melhor e a última."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const o=[-29.68,-51.13];window.__f=(W,dia,ms,j=0,sport='run')=>{const L=[];let t=Date.now()-dia*864e5;for(let i=1;i<W.length;i++){const [a,b]=[W[i-1],W[i]],n=Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/6);for(let k=1;k<=n;k++)L.push([o[0]+(a[1]+(b[1]-a[1])*k/n+j)/111195,o[1]+(a[0]+(b[0]-a[0])*k/n)/(111195*Math.cos(o[0]*Math.PI/180)),t+=ms,20])}
        const a=A64.buildAct(L,{sport,name:'Dia '+dia,src:'gps'});mutate(s=>{s.act64=A64.base64(s);s.act64.acts.push(a);s.act64.acts.sort((x,y)=>x.start.localeCompare(y.start))});return a.id};
      const N=[[0,0],[0,700],[700,700],[700,0],[0,0]],S=[[0,0],[0,-700],[-700,-700],[-700,0],[0,0]];
      __f(N,30,2200);__f(N,20,1900,12);window.__a=__f(N,10,2000,-10);window.__s=__f(S,5,1500);__f(N,3,2500,0,'walk')}""")
    p.evaluate("A64.detail(__a)")
    t = p.inner_text('.mt86')
    check('2ª mais rápida de 3 vezes' in t, f'percurso: outra volta saindo do mesmo lugar não conta como a mesma {t[:120]!r}')
    p.evaluate("()=>{A64.resetNav();A64.detail(__s)}")
    check(not p.locator('.mt86').count(), 'percurso: a volta diferente não ganha uma melhor vez falsa')
    p.evaluate("()=>{A64.resetNav();A64.detail(__a)}")
    p.click('[data-p157=novo]')
    p.click('[data-p157=guarda]')
    t = p.inner_text('#a64body')
    check('Você já fez 3 vezes' in t and p.locator('.vz189 li').count() == 3 and p.locator('.vz189 li', has_text='melhor tempo').inner_text().find('14:4') > 0, f"percurso: vezes, a melhor e as últimas {p.inner_text('.vz189')!r}")
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320&&[...document.querySelectorAll('.vz189 button')].every(e=>e.offsetHeight>=44)") and not p.evaluate(AUDIT), 'percurso: acessível em 320 px')
    p.click('.vz189 button >> nth=0')
    check('Dia 10' in p.inner_text('#a64title'), 'percurso: tocar abre a atividade')
    p.evaluate("()=>document.querySelector('#a64dlg .a64-back').click()")
    check(p.locator('.vz189').count() == 1, 'percurso: voltar mostra o percurso de novo')
    p.evaluate("()=>document.querySelector('#a64dlg .a64-back').click()")
    p.evaluate("()=>{A64.resetNav();document.querySelector('#per157 button').click()}")
    check('3 vezes' in p.inner_text('.l157'), 'percurso: a lista diz quantas vezes')
    n = p.evaluate("()=>{const L=state.act64.acts,b=L[0];for(let i=0;i<300;i++)L.push({...b,id:'x'+i});const t=performance.now();A64.detail(b.id);return performance.now()-t}")
    check(n < 1500, f'percurso: 300 atividades no mesmo lugar abrem sem demora ({n:.0f} ms)')
    c.close()


def meta_com_tempo(b):
    """5 km em 30 min: à frente ou atrás a cada km; e a meta e as voltas sobrevivem ao app fechado."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 640})
    prep = """()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);const D=Date.now.bind(Date);window.__mais=0;Date.now=()=>D()+__mais;
      window.__anda=(m,ms)=>{for(let k=0;k<m/5;k++){window.__y=(window.__y||0)+5;__mais+=ms;A64.feed([-29.68+__y/111195,-51.13,Date.now(),20,5])}A64.draw()}}"""
    p.evaluate(prep)
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('lj118')")
    check(not p.locator('#ms190').count(), 'meta com tempo: só aparece depois de escolher a distância')
    p.select_option('#ms184', 'd3000')
    check('18:00 (6:00 /km)' in p.inner_text('#ms190') and p.locator('#ms190').is_visible() and not p.evaluate(AUDIT), 'meta com tempo: os tempos dizem o ritmo')
    p.select_option('#ms190', '1080')
    p.click('#lj118')
    p.evaluate("__anda(1050,1700)")
    t, d = p.inner_text('#mp184'), p.evaluate('__said')
    n = re.search(r'· (\d+) s à frente', t)
    check(n and 12 <= int(n[1]) <= 30, f'meta com tempo: mostra quanto está à frente {t!r}')
    i = [k for k, x in enumerate(d) if 'à frente do tempo que escolheu' in x]
    check(len(i) == 1 and any(x.startswith('1 quilômetro') for x in d[:i[0]]), f'meta com tempo: a voz diz a cada km, depois do aviso de sempre {d}')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg'),q=document.getElementById('mp184').getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect();return d.scrollWidth<=d.clientWidth&&q.bottom<=c.top&&q.height<48})()") and not p.evaluate(AUDIT), 'meta com tempo: uma linha só, acima dos botões, em 320 px')
    p.click('#vb188')
    # o Android fecha o app no meio: a gravação volta com a meta, o tempo e as voltas
    p.reload()
    until(p, "window.A64?.state()?.pts?.length>50")
    check(p.evaluate("(({mt184:g,vm})=>g?.v===3000&&g.a===1080&&vm?.length===1)(A64.state())"), f"gravação retomada: meta e voltas continuam {p.evaluate('[A64.state().mt184,A64.state().vm]')}")
    p.evaluate(prep)
    p.evaluate("()=>{window.__y=1050;__mais=A64.state().pts.at(-1)[2]-Date.now();__anda(2000,1700)}")
    p.evaluate("()=>{const q=A64.finishRec();A64.resetNav();A64.detail(q.a.id)}")
    t = p.inner_text('#fm122')
    check(re.search(r'Meta cumprida: 3 km em 1[67]:\d\d, (1 minuto|\d+ segundos)[^.]* antes do tempo que você escolheu\.', t), f'meta com tempo: o resumo conta a meta cumprida {t!r}')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('ms184')")
    check('Como na última vez: 3 km em 18:00' in p.inner_text('#ms184'), 'meta com tempo: oferece a meta da última vez')
    p.select_option('#ms184', 'u')
    check(p.input_value('#ms184') == 'd3000' and p.input_value('#ms190') == '1080' and p.evaluate('A64.state().mt184.a') == 1080, 'meta com tempo: repete a distância e o tempo')
    p.evaluate("()=>A64.finishRec()")
    c.close()


def gravacao_tudo_cabe(b):
    """Meta, tempo e volta juntos: tudo acima de Pausar em tela pequena, letra grande e deitado."""
    c, p = gravar(b)
    p.evaluate("""()=>{const D=Date.now.bind(Date);window.__mais=0;Date.now=()=>D()+__mais;
      window.__anda=(m,ms)=>{for(let k=0;k<m/5;k++){window.__y=(window.__y||0)+5;__mais+=ms;A64.feed([-29.68+__y/111195,-51.13,Date.now(),20,5])}A64.draw()}}""")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('lj118')")
    p.select_option('#ms184', 'd21000')
    p.select_option('#ms190', index=6)
    p.click('#lj118')
    p.evaluate("()=>{__anda(1300,2000);document.getElementById('vb188').click();__anda(700,1700)}")
    ruim = []
    for fs in ('', 'atlas-fs2'):
        for w, h in ((320, 568), (360, 640), (412, 915), (740, 360)):
            p.evaluate("f=>{document.documentElement.classList.remove('atlas-fs2');if(f)document.documentElement.classList.add(f)}", fs)
            p.set_viewport_size({'width': w, 'height': h})
            p.wait_for_timeout(250)
            m = p.evaluate("""()=>{A64.draw();const d=document.getElementById('a64dlg'),y=e=>document.querySelector(e).getBoundingClientRect(),t=y('.a64-ctl').top;
              return [d.scrollWidth-d.clientWidth,Math.round(t-y('#mp184').bottom),Math.round(t-y('#vb188').bottom),Math.round(innerHeight-y('.a64-ctl').bottom),document.querySelector('.a64-live').className]}""")
            if m[0] > 0 or min(m[1:4]) < -1 or p.evaluate(AUDIT):
                ruim.append((fs, w, h, m))
            if (fs, w) == ('', 412):
                check('f191a' not in m[4], 'gravação cheia: onde há espaço, os números continuam grandes')
    check(not ruim, f'gravação cheia: meta e volta inteiras acima de Pausar em 8 telas {ruim}')
    p.evaluate("()=>{A64.finishRec();localStorage.removeItem('atlas.rec64')}")
    c.close()


def gravacao_esquecida(b):
    """Parado há 10 minutos ou de carro: avisa uma vez e oferece concluir na hora em que parou."""
    prep = """()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);const D=Date.now.bind(Date);window.__mais=0;Date.now=()=>D()+__mais;
      window.__anda=(n,m,ms)=>{for(let k=0;k<n;k++){window.__y=(window.__y||0)+m;__mais+=ms;A64.feed([-29.68+__y/111195,-51.13,Date.now(),20,5])}A64.draw()};
      window.__alerta=()=>__said.filter(x=>/parado há|Rápido demais/.test(x))}"""

    def comeca():
        c, p = gravar(b)
        p.set_viewport_size({'width': 320, 'height': 640})
        p.evaluate(prep)
        p.click('#nav90 .rec90')
        p.locator('#a64dlg [data-sport="run"]').click()
        until(p, "document.getElementById('lj118')")
        p.click('#lj118')
        p.evaluate("__anda(200,6,2000)")
        return c, p

    c, p = comeca()
    p.evaluate("document.getElementById('vb188').click()")
    p.evaluate("__anda(50,6,2000)")
    p.evaluate("__anda(18,0,30000)")
    check(p.evaluate('__alerta()') == [] and not p.locator('#gv195').count(), 'esquecida: 9 minutos parado ainda não avisa')
    p.evaluate("__anda(4,0,30000)")
    p.evaluate("()=>{atlasShell.onGpsTick();atlasShell.onGpsTick()}")
    check(len(p.evaluate('__alerta()')) == 1 and 'Já terminou?' in p.inner_text('#gv195'), f"esquecida: avisa uma vez {p.evaluate('__alerta()')}")
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg'),b=document.getElementById('gv195').getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect();return d.scrollWidth<=d.clientWidth&&b.bottom<=c.top+1})()") and not p.evaluate(AUDIT), f'esquecida: inteiro acima dos botões em 320 px {p.evaluate(AUDIT)}')
    p.click('[data-g195=segue]')
    p.evaluate("__anda(20,0,30000)")
    check(len(p.evaluate('__alerta()')) == 1 and not p.locator('#gv195').count(), 'esquecida: quem toca em Continuo não é avisado de novo no mesmo lugar')
    p.evaluate("()=>{__anda(50,6,2000);__anda(24,0,30000)}")
    check(len(p.evaluate('__alerta()')) == 2, 'esquecida: parou em outro lugar, avisa de novo')
    p.evaluate("__anda(3,6,2000)")
    p.evaluate("__anda(20,6,2000)")
    check(not p.locator('#gv195').count(), 'esquecida: voltou a andar, o aviso some')
    p.evaluate("()=>{A64.pauseRec();for(let i=0;i<24;i++){__mais+=3e4;A64.feed([-29.68+__y/111195,-51.13,Date.now(),20,5])}A64.draw()}")
    check(len(p.evaluate('__alerta()')) == 3, 'esquecida: na pausa também avisa')
    d = p.evaluate("A64.state().sum.dist")
    p.click('[data-g195=fim]')
    a = p.evaluate("state.act64.acts.at(-1)")
    check(abs(a['dist'] - d) <= 20 and len(a['vm']) == 2 and p.evaluate('!A64.state()') and p.locator('.vm188').count() == 1, f"esquecida: conclui e abre a atividade {a['dist']} {d} {a['vm']}")
    c.close()

    c, p = comeca()
    p.evaluate("__anda(24,0,30000)")
    p.click('[data-g195=fim]')
    a = p.evaluate("state.act64.acts.at(-1)")
    check(395 <= a['elapsed'] <= 402 and abs(a['dist'] - 1200) < 25, f"esquecida: os 12 minutos parados não entram {a['elapsed']} {a['dist']}")
    c.close()

    c, p = comeca()
    p.evaluate("__anda(60,14,1000)")
    check(p.evaluate('__alerta()') == [], 'esquecida: um minuto rápido não é carro')
    p.evaluate("__anda(60,14,1000)")
    check(len(p.evaluate('__alerta()')) == 1 and 'Está de carro?' in p.inner_text('#gv195'), 'esquecida: percebe o carro')
    p.click('[data-g195=fim]')
    a = p.evaluate("state.act64.acts.at(-1)")
    check(1150 <= a['dist'] <= 1650, f"esquecida: o trecho de carro fica de fora {a['dist']}")
    c.close()


def meta_de_hoje(b):
    """Meta ao gravar: distância ou tempo, com voz na metade, perto do fim e ao cumprir."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 640})
    p.evaluate("""()=>{window.__said=[];AtlasNative.speak=t=>__said.push(t);
      window.__anda=(m,ms)=>{for(let k=0;k<m/6;k++){window.__y=(window.__y||0)+6;A64.feed([-29.68+__y/111195,-51.13,window.__t+=ms,20,5])}A64.draw()};
      window.__meta=()=>__said.filter(x=>/meta/i.test(x))}""")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('lj118')")
    check(p.locator('#ms184').is_visible(), 'meta: dá para escolher enquanto o GPS se prepara')
    check(not p.evaluate(AUDIT), f'gravação: "Começar já" se lê sobre o destaque claro {p.evaluate(AUDIT)}')
    p.select_option('#ms184', 'd3000')
    p.click('#lj118')
    p.evaluate("()=>{window.__t=Date.now()-36e5;A64.state().t0=__t;__anda(1400,2000)}")
    check('Falta 1,6 km · termina em ' in p.inner_text('#mp184') and p.evaluate('__meta()') == [], f"meta: mostra quanto falta {p.inner_text('#mp184')!r}")
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg'),q=document.getElementById('mp184').getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect();return d.scrollWidth<=d.clientWidth&&q.bottom<=c.top})()") and not p.evaluate(AUDIT), 'meta: acima dos botões e acessível em 320 px')
    p.evaluate("__anda(200,2000)")
    check(re.match(r'Metade da meta\. Falta 1,5 quilômetro\. Neste ritmo, você termina em .+\.$', p.evaluate('__meta()')[0]) and len(p.evaluate('__meta()')) == 1, f"meta: avisa na metade {p.evaluate('__meta()')}")
    check(p.evaluate("JSON.parse(localStorage.getItem('atlas.rec64')).mt184.v") == 3000, 'meta: guardada com a gravação')
    p.evaluate("__anda(1000,2000)")
    p.evaluate("__anda(600,2000)")
    d = p.evaluate('__meta()')
    check(len(d) == 3 and d[1] == 'Falta pouco: 500 metros para a sua meta.' and d[2].startswith('Meta cumprida: 3 quilômetros em ') and 'Meta de 3 km cumprida' in p.inner_text('#mp184'), f'meta: perto do fim e ao cumprir, uma vez cada {d}')
    p.select_option('#ms184', 'd2000')
    check('já passou de 2 km' in p.inner_text('#a64msg') and p.input_value('#ms184') == 'd3000', 'meta: não aceita o que já foi feito')
    p.evaluate("()=>{__said.length=0;const r=A64.state();r.t0=Date.now()-16*6e4;r.pausedMs=0}")
    p.select_option('#ms184', 't1800')
    p.evaluate("()=>{A64.state().t0=Date.now()-25.5*6e4;A64.draw();A64.draw()}")
    p.evaluate("()=>{A64.state().t0=Date.now()-30.1*6e4;atlasShell.onGpsTick();atlasShell.onGpsTick()}")
    d = p.evaluate('__meta()')
    check(d == ['Falta pouco: 5 minutos para a sua meta.', 'Meta cumprida: 30 minutos, com 3,2 quilômetros. Conclua ou continue, como preferir.'], f'meta: por tempo, também com a tela apagada {d}')
    p.select_option('#ms184', '')
    check(not p.locator('#mp184').count() and p.evaluate('!A64.state().mt184'), 'meta: dá para tirar')
    p.evaluate("()=>{A64.finishRec();localStorage.removeItem('atlas.rec64')}")
    c.close()


def guia_a_vista(b):
    """Seguindo um percurso ou voltando ao início, seta, distância que falta e desenho ficam acima dos botões, em pé e deitado, sem recriar a tela a cada segundo."""
    c, p = gravar(b)
    p.evaluate("""()=>{const o=[-29.68,-51.13],T=Date.now(),F=(x,y,t)=>[o[0]+y/111195,o[1]+x/96600,t,20,5];const L=[];for(const [a,b,c,d] of [[0,0,0,600],[0,600,600,600],[600,600,600,0],[600,0,0,0]])for(let k=1;k<=100;k++)L.push(F(a+(c-a)*k/100,b+(d-b)*k/100,T-864e5+L.length*2000));
      const a=A64.buildAct(L,{sport:'run',name:'Quadra',src:'gps'});A64.saveAct(a);A64.resetNav();A64.detail(a.id);document.querySelector('[data-r136=refaz]').click();document.getElementById('lj118')?.click();A64.state().t0=T-6e5;for(let k=1;k<=60;k++)A64.feed(F(0,k*8,T-6e5+k*3000));A64.draw()}""")
    visto = "q=>{const g=document.querySelector(q).getBoundingClientRect(),c=document.querySelector('.a64-ctl').getBoundingClientRect(),d=document.getElementById('a64dlg');return [Math.round(c.top-g.bottom),g.top>=0&&g.height>20&&d.scrollWidth<=d.clientWidth+1]}"
    for w, h in ((360, 740), (320, 640), (760, 360)):
        p.set_viewport_size({'width': w, 'height': h})
        p.wait_for_timeout(400)
        r = p.evaluate(visto, '#rt136 .mp136')
        check(r[0] >= 0 and r[1], f'guia à vista: percurso inteiro acima dos botões em {w} x {h} {r}')
    m = p.evaluate("()=>new Promise(ok=>{const m=[],o=new MutationObserver(L=>L.forEach(x=>m.push(x.target.tagName+x.target.id)));o.observe(document.getElementById('rt136'),{childList:true,subtree:true});for(let i=0;i<5;i++)A64.draw();setTimeout(()=>{o.disconnect();ok(m)},50)})")
    check(not m, f'guia à vista: redesenhar não recria o percurso {m}')
    p.evaluate("()=>{document.querySelector('[data-r136=para]').click();document.querySelector('[data-v111=liga]').click();A64.draw()}")
    for w, h in ((360, 740), (760, 360)):
        p.set_viewport_size({'width': w, 'height': h})
        p.wait_for_timeout(400)
        r = p.evaluate(visto, '#vt111 p')
        check(r[0] >= 0 and r[1], f'guia à vista: volta ao início acima dos botões em {w} x {h} {r}')
    p.evaluate("()=>{const r=A64.state(),d=WO69.TPL[1];r.wo={name:d.name,steps:WO69.expand(d.steps),i:0,laps:[],started:false,done:false};A64.draw()}")
    acima = "L=>{const c=document.querySelector('.a64-ctl').getBoundingClientRect().top;return L.map(q=>Math.round(c-document.querySelector(q).getBoundingClientRect().bottom))}"
    for w, h in ((360, 740), (760, 360)):
        p.set_viewport_size({'width': w, 'height': h})
        p.wait_for_timeout(400)
        r = p.evaluate(acima, ['#vt111 p', '#a64wo .wo69', '.a64-grid4'])
        check(min(r) >= 0, f'guia à vista: com treino, a volta e a etapa aparecem juntas em {w} x {h} {r}')
    p.evaluate("()=>{document.documentElement.classList.add('atlas-fs2');A64.draw()}")
    p.wait_for_timeout(400)
    r = p.evaluate(acima, ['#vt111 b', '.a64-grid4'])
    check(min(r) >= 0, f'guia à vista: letra muito grande, deitado, tempo e distância até o início à vista {r}')
    p.evaluate("()=>{document.documentElement.classList.remove('atlas-fs2');delete A64.state().wo}")
    r = p.evaluate("()=>{const g=VT111.geo;return [0,90,-90,180].map(g.siga)}")
    check(r == ['Siga a seta: em frente.', 'Siga a seta: à sua direita.', 'Siga a seta: à sua esquerda.', 'Siga a seta: atrás de você.'], f'guia escrita: o texto diz para onde a seta aponta {r}')
    # com a voz desligada, o aviso chega ao leitor de tela; com ela ligada, não repete
    r = p.evaluate("""async()=>{const le=()=>document.querySelector('#a64dlg .lt119')?.textContent||'',ok=()=>new Promise(f=>setTimeout(f,300));AtlasNative.speak=()=>{};
      mutate(s=>{s.act64.prefs={...s.act64.prefs,voice:true}});A64.say('Vire à direita.');await ok();const com=le();mutate(s=>{s.act64.prefs={...s.act64.prefs,voice:false}});A64.say('Vire à direita.');await ok();return [com,le()]}""")
    check(r == ['', 'Vire à direita.'], f'leitor de tela: com a voz desligada, recebe os avisos da gravação {r}')
    c.close()


def ideias_concorrentes(b):
    """Seu ano no Início em dezembro e janeiro, tela travada contra toque acidental e atalho do app de música."""
    def pagina(dia, extra='', w=360, h=740):
        c = b.new_context(viewport={'width': w, 'height': h}, has_touch=True)
        c.clock.install(time=dt.datetime.fromisoformat(dia))
        c.add_init_script(GPS + extra)
        p = begin(goto(c, SAUDE))
        p.evaluate("()=>mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}})")
        return c, p
    grava = """L=>{for(const [id,d] of L)A64.saveAct({id,sport:'run',name:'Rua '+id,start:d+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}});render()}"""
    ano26 = [['a1', '2026-03-02'], ['a2', '2026-05-04'], ['a3', '2026-12-10']]
    c, p = pagina('2026-12-24T10:00:00')
    p.evaluate(grava, ano26[:2])
    check(p.locator('#ano141').count() == 0, 'seu ano: com só 2 atividades, o cartão não aparece')
    p.evaluate(grava, ano26[2:] + [['v1', '2025-06-01']])
    t = p.inner_text('#ano141')
    check('Seu 2026 no esporte' in t and '3 atividades, 15,00 km e 3 dias ativos' in t and 'Até aqui' in t, f'seu ano: em dezembro, aparece no Início com os números do ano {t!r}')
    check(p.evaluate("document.getElementById('rit89').nextElementSibling.id==='ano141'") and not p.evaluate(AUDIT), 'seu ano: vem logo depois da semana e passa na auditoria de acessibilidade')
    p.click('#ano141 [data-n141=ver]')
    check(p.inner_text('#a64title') == 'Seu 2026 no esporte', 'seu ano: o botão abre a retrospectiva')
    p.click('.an141 [data-y="2025"]')
    check(p.inner_text('#a64title') == 'Seu 2025 no esporte', 'seu ano: dá para ver os anos anteriores')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('treinos')}")
    check(not p.locator('#ano141').is_visible(), 'seu ano: fica só no Início')
    p.evaluate("()=>NAV90.go('inicio')")
    p.click('#ano141 [data-n141=fim]')
    p.evaluate('()=>render()')
    check(p.locator('#ano141').count() == 0, 'seu ano: Ocultar vale até o ano seguinte')
    c.close()
    c, p = pagina('2027-01-08T10:00:00')
    p.evaluate(grava, ano26 + [['n1', '2027-01-05']])
    check('Seu 2026 no esporte' in p.inner_text('#ano141'), 'seu ano: em janeiro, a primeira atividade do ano novo não esconde o ano que passou')
    c.close()
    c, p = pagina('2027-02-01T10:00:00')
    p.evaluate(grava, ano26 + [['n1', '2027-01-05']])
    check(p.locator('#ano141').count() == 0, 'seu ano: em fevereiro, o cartão sai do Início')
    c.close()

    java = (ROOT / 'app/src/main/java/br/com/atlasia/shell/MainActivity.java').read_text(encoding='utf-8')
    check(re.search(r'@JavascriptInterface\s+public void openMusic\(\)', java), 'música: o atalho existe na parte Android')
    c = b.new_context(viewport={'width': 320, 'height': 640}, has_touch=True)
    c.add_init_script(GPS + 'window.__m=0;window.AtlasNative.openMusic=()=>{__m++};')
    p = begin(goto(c, SAUDE))
    inicia = "()=>{A64.startRec('run','');const T=Date.now();A64.state().t0=T-6e5;for(let j=0;j<100;j++)A64.feed([-30+j*18/111320,-51,T-5e5+j*5000,50,5]);A64.draw()}"
    p.evaluate(inicia)
    p.click('#tb141 [data-n141=musica]')
    check(p.evaluate('__m') == 1 and p.evaluate('!!A64.state()'), 'música: o botão abre o app de música e a gravação continua')
    for fs in ('', 'atlas-fs2'):
        p.evaluate("f=>{document.documentElement.classList.remove('atlas-fs2');if(f)document.documentElement.classList.add(f)}", fs)
        r = p.evaluate("()=>{const d=document.getElementById('a64dlg'),D=d.getBoundingClientRect();return [d.scrollWidth<=d.clientWidth,...[...d.querySelectorAll('.a64-top button:not([hidden])')].map(b=>{const r=b.getBoundingClientRect();return r.width>=43&&r.height>=43&&r.right<=D.right+1&&b.scrollWidth<=b.clientWidth+1})]}")
        check(all(r) and len(r) == 4, f'gravação: música, travar e fechar cabem em 320 px {fs} {r}')
    p.evaluate("()=>document.documentElement.classList.remove('atlas-fs2')")
    p.click('#tb141 [data-n141=trava]')
    check(p.locator('#tv141 button').is_visible() and not p.locator('#a64pause').is_visible() and p.locator('#a64d').is_visible() and p.inner_text('#a64title') == 'Gravando' and not p.evaluate(AUDIT), 'tela travada: os números ficam, Pausar e Concluir saem')
    p.evaluate("()=>{for(const q of ['pause','finish','discard','close'])document.querySelector(`#a64dlg [data-a64=${q}]`).click()}")
    p.keyboard.press('Escape')
    check(p.evaluate("A64.state()&&!A64.state().paused&&document.getElementById('a64dlg').open&&TV141.on()"), 'tela travada: nenhum toque pausa, conclui, descarta ou fecha')
    q = p.locator('#tv141 button').bounding_box()
    x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2
    p.mouse.click(x, y)
    check(p.evaluate('TV141.on()') and 'Continue segurando' in p.inner_text('#tv141'), 'tela travada: um toque curto não destrava e explica o que fazer')
    p.mouse.move(x, y)
    p.mouse.down()
    p.wait_for_timeout(1000)
    p.mouse.up()
    check(p.evaluate("!TV141.on()&&A64.state()&&!A64.state().paused") and p.locator('#a64pause').is_visible(), 'tela travada: segurar destrava, sem pausar a gravação')
    p.click('#tb141 [data-n141=trava]')
    p.keyboard.press('Enter')
    check(not p.evaluate('TV141.on()'), 'tela travada: teclado e leitor de tela destravam com o acionamento normal')
    p.click('#tb141 [data-n141=trava]')
    p.evaluate('()=>{A64.finishRec()}')
    check(not p.evaluate('TV141.on()'), 'tela travada: a trava acaba junto com a gravação')
    c.close()
    c = b.new_context(viewport={'width': 760, 'height': 360}, permissions=['geolocation'], geolocation={'latitude': -30, 'longitude': -51})
    p = begin(goto(c, SAUDE))
    p.evaluate(inicia)
    check(p.locator('#tb141 [data-n141=musica]').count() == 0, 'música: no navegador, o botão não aparece')
    p.click('#tb141 [data-n141=trava]')
    r = p.evaluate("()=>{const f=q=>document.querySelector(q).getBoundingClientRect(),v=f('#tv141');return [v.bottom<=innerHeight+1,...['#a64d','#a64t','#a64p'].map(q=>f(q).bottom<=v.top+8)]}")
    check(all(r), f'tela travada: deitado, distância, tempo e ritmo continuam à vista {r}')
    c.close()


def palavras_inteiras(b):
    """Com a letra muito grande em 320 px, botões da prova e campos da meta não partem palavras nem passam da borda."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 640})
    p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.documentElement.classList.add('atlas-fs2');mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ama',obj:Object.keys(MOD84.objs('run'))[0]}],at:today()}});render()}")
    partidas = """q=>{const L=[...document.querySelectorAll(q)].filter(e=>e.offsetWidth),ruim=[];for(const e of L){if(e.getBoundingClientRect().right>innerWidth+1)ruim.push('borda '+e.textContent);const w=document.createTreeWalker(e,4);let n;while(n=w.nextNode())for(const m of n.data.matchAll(/[\\p{L}-]{4,}/gu)){const g=document.createRange();g.setStart(n,m.index);g.setEnd(n,m.index+m[0].length);if(new Set([...g.getClientRects()].filter(r=>r.width>1).map(r=>Math.round(r.top/6))).size>1)ruim.push(m[0])}}return [L.length,[...new Set(ruim)]]}"""
    p.evaluate("()=>NAV90.go('provas')")
    p.wait_for_timeout(900)
    r = p.evaluate(partidas, '.rca81 button')
    check(r[0] >= 3 and not r[1], f'letra muito grande: botões da prova com palavras inteiras {r}')
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.perfil\"]')?.click();}")
    p.wait_for_timeout(400)
    p.evaluate("()=>{document.querySelector('#prof84 [data-p84=cancel]')?.click();document.querySelector('#prof84 [data-p84=edit]').click()}")
    p.wait_for_timeout(600)
    r = p.evaluate(partidas, '.pf84w3 label')
    check(r[0] >= 2 and not r[1], f'letra muito grande: campos da meta com palavras inteiras {r}')
    p.evaluate("()=>{WO69.startWo(WO69.TPL[0],null,{});A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.wait_for_timeout(600)
    r = p.evaluate("()=>[...document.querySelectorAll('#nav90 button')].map(b=>{const g=document.createRange();g.selectNodeContents([...b.childNodes].filter(n=>n.textContent.trim()).pop());const q=g.getBoundingClientRect();return [q.left,q.right]})")
    check(len(r) == 5 and all(b[0] - a[1] >= 2 for a, b in zip(r, r[1:])), f'letra muito grande: gravando, os nomes da barra de baixo não encostam {[[round(x) for x in q] for q in r]}')
    c.close()


def como_foi_a_prova(b):
    """Quem correu a prova sem gravar registra o resultado no dia seguinte, em dois campos."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    dia = lambda *a: (p.clock.set_fixed_time(dt.datetime(*a)), p.evaluate("()=>{render();NAV90.go('inicio')}"))
    p.clock.set_fixed_time(dt.datetime(2027, 1, 16, 9, 0))
    p.evaluate("""()=>mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ama',obj:Object.keys(MOD84.objs('run'))[0]}],at:'2026-12-01'};s.act64=A64.base64(s);
      s.my82=[{id:'px',nome:'Prova X',data:'2027-01-17',dist:[21.1,5]}];s.dia94={px:{hora:'07:00'}}})""")
    dia(2027, 1, 17, 6, 0)
    check(p.locator('#dia94 [data-f159]').count() == 0 and p.locator('#dia94 [data-d94=go]').count() == 1, 'como foi a prova: antes da largada, nada muda')
    dia(2027, 1, 17, 10, 0)
    check(p.inner_text('#dia94 [data-f159=abre]') == 'Já corri', 'como foi a prova: depois da largada, dá para dizer que já correu')
    dia(2027, 1, 18, 10, 0)
    t = p.inner_text('#dia94')
    check('Ontem' in t and 'Como foi a prova?' in t and 'Prova X' in t and not p.evaluate(AUDIT), f'como foi a prova: no dia seguinte, pergunta no Início {t!r}')
    dia(2027, 1, 21, 10, 0)
    check(p.locator('#dia94').count() == 0, 'como foi a prova: depois de 3 dias, não pergunta mais')
    dia(2027, 1, 18, 10, 0)
    # o lembrete do celular diz o mesmo que o Início
    av = "d=>[WO69.dayText(d,false),LEMBRA154(d,false),atlasDigestExtra.map(f=>f(d,false)).filter(Boolean).join('|')]"
    p.evaluate("WO69.comeca('10k','2027-01-11',[1,3,5])")
    t = [p.evaluate(av, d) for d in ('2027-01-18', '2027-01-20')]
    check(t[0][0] == '' and t[0][2] == 'Como foi a prova? Registre no app o resultado de Prova X.' and t[1][0].startswith('Treino do plano') and t[1][2] == '', f'depois da prova: o lembrete pergunta o resultado a quem não gravou {t}')
    antes = p.evaluate('JSON.stringify(state)')
    p.click('#dia94 [data-f159=nao]')
    check(p.locator('#dia94').count() == 0 and p.evaluate("()=>{validate(JSON.parse(JSON.stringify(state)));return state.act64.acts.length}") == 0, 'como foi a prova: "Não corri" encerra a pergunta sem criar atividade')
    p.evaluate("t=>{const o=JSON.parse(t);mutate(s=>{s.dia94=o.dia94})}", antes)
    p.click('#dia94 [data-f159=abre]')
    check(not p.evaluate(AUDIT) and p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth+1})()"), 'como foi a prova: a tela cabe em 320 px e passa na auditoria')
    p.fill('#t159', '1:58:00')
    p.click('[data-f159=ok]')
    check('distância' in p.inner_text('#a64msg') and p.evaluate('state.act64.acts.length') == 0, 'como foi a prova: pede a distância quando há mais de uma')
    p.click('[data-f159=km][data-v="21.1"]')
    p.fill('#t159', '5')
    p.click('[data-f159=ok]')
    check('1:58:00' in p.inner_text('#a64msg') and p.evaluate('state.act64.acts.length') == 0, 'como foi a prova: não aceita tempo impossível')
    p.fill('#t159', '1:58:00')
    p.press('#t159', 'Enter')
    a = p.evaluate("()=>{validate(JSON.parse(JSON.stringify(state)));const a=state.act64.acts[0];return [state.act64.acts.length,a.name,a.sport,a.start,a.dist,a.moving,a.src]}")
    t = p.inner_text('#a64body')
    check(a == [1, 'Prova X', 'run', '2027-01-17T07:00:00', 21098, 7080, 'manual'] and 'Prova concluída' in t and '1:58:00' in t, f'como foi a prova: o resultado vira uma corrida e abre a tela da prova {a}')
    p.evaluate("()=>{document.getElementById('a64dlg').close();render()}")
    check(p.locator('#dia94').count() == 0 and 'Recuperação da prova' in p.inner_text('main'), 'como foi a prova: com o resultado, começa a recuperação')
    t = [p.evaluate(av, d) for d in ('2027-01-18', '2027-01-19', '2027-01-22', '2027-02-01')]
    check(t[0] == ['', 'Dia de descanso depois da prova. Uma caminhada curta já basta.', ''] and t[1][1] == t[0][1] and 'Faça a versão leve' in t[2][0] and 'só leve' in t[2][1] and t[3][0].startswith('Treino do plano') and 'leve: você' not in t[3][0] and 'prova' not in t[3][1], f'depois da prova: o lembrete respeita o descanso e a fase leve {t}')
    check(not erros, f'como foi a prova: sem erros {erros}')
    c.close()


def volta_da_pausa(b):
    """Quem volta depois de semanas parado começa leve, e não pelo treino em que parou."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.clock.set_fixed_time(dt.datetime(2027, 3, 1, 9, 0))  # segunda-feira
    poe = """n=>{const run=(id,d,sp='run')=>({id,sport:sp,name:'V',start:d+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}});
      const u=shift(today(),-n);mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ama',obj:Object.keys(MOD84.objs('run'))[0]}],at:'2026-12-01'};s.act64=A64.base64(s);s.act64.acts=[run('a1',shift(u,-3)),run('a2',u)]});
      WO69.comeca('10k',shift(u,-14),[1,3,5]);mutate(s=>{for(const x of WO69.planState(s).all)if(x.date<=u)s.wo69.plan.manual[x.key]=true});NAV90.go('inicio');render()}"""
    ini = lambda: p.inner_text('#hoje90')
    p.evaluate(poe, 9)
    check('Recomece' not in ini() and 'Treino de hoje' in ini(), 'volta: até 2 semanas, o plano segue como antes')
    p.evaluate(poe, 21)
    t = ini()
    check('Recomece com calma' in t and 'Faz 21 dias' in t and 'Repetir a semana' in t and 'Longo' not in t and 'para trás' not in t and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'volta: depois de 3 semanas, treino leve e repetir a semana {t!r}')
    check('Volte com calma' in p.evaluate("(()=>{const x=WO69.planState(state).all.find(x=>!x.done&&x.date>today());return WO69.dayText(x.date,false)})()"), 'volta: o lembrete também não manda o treino pesado')
    p.click('#hoje90 [data-g91=see]')
    check('De volta depois da pausa' in p.inner_text('#a64dlg'), 'volta: Treino leve abre a corrida guiada da volta')
    p.evaluate("()=>{document.getElementById('a64dlg').close();mutate(s=>s.act64.acts.push({...s.act64.acts[1],id:'a3',start:today()+'T08:00:00'}))}")
    check('Você voltou a correr depois de 21 dias' in ini(), f'volta: depois da primeira corrida, o cartão continua leve {ini()!r}')
    p.click('#hoje90 [data-g91=redo]')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    check('Recomece' not in ini() and 'para trás' not in ini(), f'volta: repetida a semana, o plano segue {ini()!r}')
    p.evaluate(poe, 60)
    check('Faz 60 dias' in ini() and 'Plano novo' in ini() and 'Repetir' not in ini(), f'volta: depois de 6 semanas, plano novo {ini()!r}')
    check('plano' not in p.evaluate("document.getElementById('w73').textContent"), 'volta: a semana não conta treinos do plano de semanas passadas')
    p.evaluate('()=>WO69.hub()')
    check('Montar plano novo' in p.inner_text('#a64body .bk91'), 'volta: a tela do plano oferece o plano novo')
    p.click('#a64body [data-v161=novo]')
    p.click('.op143[data-v="5"]')
    p.click('.op143[data-v="0"]')
    p.click('[data-q143="3"]')
    p.click('[data-q143="4"]')
    check('substitui o atual, 10 km' in p.inner_text('#a64body') and p.evaluate('state.wo69.plan.id') == '10k', 'volta: o plano antigo só sai quando a pessoa confirma')
    p.click('[data-q143=ok]')
    check(p.evaluate('()=>{validate(JSON.parse(JSON.stringify(state)));return [state.wo69.plan.id,state.act64.acts.length]}') == ['5k', 2], 'volta: o plano novo entra e as corridas continuam')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());mutate(s=>{s.wo69.plan=null});NAV90.go('inicio')}")
    check('15 minutos já valem' in p.inner_text('main'), 'volta: sem plano, a missão do dia também pede pouco')
    check(not erros, f'volta: sem erros {erros}')
    c.close()


def volta_na_ficha(b):
    """Musculação depois de semanas parado: a ficha oferece menos carga, e só muda com um toque."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.clock.set_fixed_time(dt.datetime(2027, 1, 4, 9, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ama'}]}});for(const n of ['Treino A','Treino B']){const k=createSheet33(n,'');addItem33(k,'Agachamento',2,10);addItem33(k,'Rosca',2,12)}
      logWorkout54(today(),'Treino A',[{name:'Agachamento',sets:[{reps:10,kg10:550},{reps:10,kg10:525}]},{name:'Rosca',sets:[{reps:12,kg10:75},{reps:12,kg10:0}]}]);render()}""")
    kg = "()=>[...document.querySelectorAll('#form34 [data-k=kg]')].map(i=>i.value)"
    def dia(*a):
        p.clock.set_fixed_time(dt.datetime(*a))
        p.evaluate("()=>{document.querySelector('#atlas-sheet:not([hidden]) button')?.click();render();NAV90.go('treinos');document.querySelector('#sg101 [data-s101=\"treinos.ferr\"]')?.click();document.querySelector('[data-t149=abre]').click()}")
    dia(2027, 1, 14, 9, 0)
    check(p.locator('#vt162').is_hidden() and p.evaluate(kg) == ['55', '52,5', '7,5', ''], 'volta na ficha: até 3 semanas, nada muda')
    dia(2027, 1, 25, 9, 0)
    t = p.inner_text('#vt162')
    check('Faz 21 dias' in t and '20% a menos' in t and p.evaluate(kg)[0] == '55' and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'volta na ficha: oferece menos carga sem mudar sozinha {t!r}')
    p.click('[data-t149=mantem]')
    check(p.locator('#vt162').is_hidden() and p.evaluate(kg)[0] == '55', 'volta na ficha: Manter deixa como estava')
    p.reload()
    until(p, "window.INI149&&document.getElementById('nav90')")
    dia(2027, 3, 5, 9, 0)
    check('Usar metade da carga' in p.inner_text('#vt162'), 'volta na ficha: depois de um mês, metade da carga')
    p.click('[data-t149=menos]')
    v = p.evaluate(kg)
    check(v == ['27,5', '25', '3,5', ''] and p.locator('#vt162').is_hidden(), f'volta na ficha: ajusta no passo dos discos e deixa vazio o que não tinha carga {v}')
    check(p.evaluate("()=>{validate(JSON.parse(JSON.stringify(state)));return state.tr149.l.map(x=>x[3])}") == v and p.evaluate("state.log34[0].items[0].sets[0].kg10") == 550, 'volta na ficha: o ajuste fica no rascunho, e o histórico não muda')
    check(not erros, f'volta na ficha: sem erros {erros}')
    c.close()


def ficha_salva(b):
    """Musculação: depois de salvar, o resumo entra no lugar do formulário e um segundo toque não grava outra ficha."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, has_touch=True)
    p = begin(goto(c, SAUDE))
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ama'}]}});for(const n of ['Treino A','Treino B']){const k=createSheet33(n,'');addItem33(k,'Agachamento',2,10);addItem33(k,'Remada',2,10);addItem33(k,'Prancha',1,10)}
      const t=(d,n,a,r)=>logWorkout54(shift(today(),-d),n,[{name:'Agachamento',sets:[{reps:10,kg10:a},{reps:10,kg10:a}]},{name:'Remada',sets:[{reps:10,kg10:r},{reps:10,kg10:r}]},{name:'Prancha',sets:[{reps:10,kg10:0}]}]);
      t(9,'Treino B',600,300);t(6,'Treino A',400,300);t(3,'Treino B',400,300);render();NAV90.go('treinos')}""")
    p.click('[data-t149=abre]')
    kg = p.locator('#form34 [data-k=kg]')
    kg.nth(0).fill('45')
    p.locator('#form34 [data-k=reps]').nth(4).fill('12')
    p.locator('#save34').scroll_into_view_if_needed()
    r = p.locator('#save34').bounding_box()
    for _ in range(2):
        p.touchscreen.tap(r['x'] + 60, r['y'] + 20)
    p.wait_for_timeout(600)
    check(p.evaluate('state.log34.length') == 4, 'ficha salva: toque duplo em Salvar grava um treino só')
    t = p.inner_text('#fim163')
    check(all(x in t for x in ('Treino A, 3 exercícios', '45 kg, 5 kg a mais que na última vez', '2 segundos a mais', 'Próxima ficha: Treino B', '1.500')) and 'recorde' not in t and 'Remada' not in t, f'ficha salva: resumo certo, só com o que melhorou {t!r}')
    check(not p.is_visible('#save34') and not p.is_visible('#form34') and p.is_visible('#hist34'), 'ficha salva: o formulário sai da frente')
    check(not p.evaluate(AUDIT) and p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth&&e.scrollTop===0})()"), 'ficha salva: acessível e cabe em 320 px')
    p.click('[data-f163=ver]')
    check(p.is_visible('#a64dlg') and 'Treino A' in p.inner_text('#a64dlg') and p.locator('#atlas-sheet').is_hidden(), 'ficha salva: Ver e compartilhar abre a atividade')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('[data-t149=abre]')
    check(p.is_visible('#save34') and not p.is_visible('#fim163') and p.evaluate("document.getElementById('sheet34').selectedOptions[0].text") == 'Treino B', 'ficha salva: na próxima vez abre no formulário da ficha seguinte')
    kg.nth(0).fill('62,5')
    p.click('#save34')
    p.wait_for_timeout(600)
    check(p.evaluate("document.activeElement.id") == 'ft163', 'ficha salva: o leitor de tela vai para o resumo')
    check('62,5 kg, seu recorde de carga' in p.inner_text('#fim163') and p.locator('[data-f163=ver]').count() == 0, 'ficha salva: recorde de carga aparece no resumo')
    p.click(f"[data-del34='{p.evaluate('state.log34.at(-1).id')}']")
    check(p.is_visible('#save34') and not p.is_visible('#fim163') and p.evaluate('state.log34.length') == 4, 'ficha salva: excluir volta ao formulário')
    check(not erros, f'ficha salva: sem erros {erros}')
    c.close()


def toque_duplo(b):
    """Toque duplo: o segundo toque não cai no que apareceu no lugar, e tocar rápido no mesmo botão continua valendo."""
    c = b.new_context(viewport={'width': 360, 'height': 760}, has_touch=True)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{window.LOG=[];document.addEventListener('click',e=>LOG.push(e.target.id||e.target.tagName),true);const d=document.createElement('div');d.id='td';d.style='position:fixed;inset:0;z-index:2147483647;background:#fff';document.body.append(d);
      window.caso=h=>{LOG.length=0;d.innerHTML=h;d.onclick=e=>window.acao?.(e)}}""")
    est = 'style="position:absolute;left:40px;top:200px;width:200px;height:60px"'

    def toca(pausa):
        p.touchscreen.tap(140, 230)
        p.wait_for_timeout(pausa)
        p.touchscreen.tap(140, 230)
        p.wait_for_timeout(50)
        return p.evaluate('LOG.join()')
    troca = f"()=>{{caso('<button id=a data-x=salva {est}>Salvar</button>');acao=()=>caso2();window.caso2=()=>{{acao=null;td.innerHTML='<button id=b data-x=exclui {est}>Excluir</button>'}}}}"
    p.evaluate(troca)
    check(toca(60) == 'a', 'toque duplo: o segundo não cai no botão que apareceu')
    p.wait_for_timeout(500)
    p.evaluate(troca)
    check(toca(600) == 'a,b', 'toque duplo: dois toques separados valem os dois')
    p.wait_for_timeout(500)
    p.evaluate(f"()=>{{let n=1;const h=()=>'<button data-m=mes data-v='+n+' {est}>Próximo</button>';caso(h());acao=()=>{{n++;td.innerHTML=h()}}}}")
    check(toca(60) == 'BUTTON,BUTTON', 'toque duplo: seta que muda de valor aceita toques rápidos')
    p.wait_for_timeout(500)
    p.evaluate(f"()=>{{caso('<button id=a data-x=del {est}>Excluir</button>');acao=e=>{{e.target.dataset.sure='1'}}}}")
    check(toca(60) == 'a', 'toque duplo: não confirma sozinho uma exclusão')
    p.wait_for_timeout(500)
    p.evaluate(f"()=>{{caso('<label id=r {est}><span>Marcar esta opção de teste</span><input type=checkbox id=k style=position:absolute;right:0;bottom:0;width:20px;height:20px></label>');acao=null}}")
    p.touchscreen.tap(140, 230)
    p.wait_for_timeout(50)
    check(p.evaluate("[LOG.length,LOG.at(-1),document.getElementById('k').checked].join()") == '2,k,true', 'toque duplo: tocar no rótulo marca o campo')
    c.close()


def icones_registros(b):
    """Registros: todo esporte aparece com o ícone do app, sem emoji, e o filtro de mês cabe inteiro."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const K=Object.keys(A64.SPORTS);mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'yoga',obj:'saude',lvl:'ini'}]};s.act64=A64.base64(s);
      s.act64.acts=K.map((k,i)=>({id:'x'+i,sport:k,name:'Aula',start:shift(today(),i-K.length)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:3000,elapsed:3000,gain:0,splits:[],best:{}}))});render()}""")
    emoji = """()=>{const L=[],w=document.createTreeWalker(document.body,4);while(w.nextNode()){const t=w.currentNode,e=t.parentElement;if(/\\p{Extended_Pictographic}/u.test(t.nodeValue)&&e.offsetHeight&&!e.closest('script,style'))L.push(t.nodeValue.trim().slice(0,30))}return L}"""
    vaza = "id=>{const e=document.getElementById(id),x=document.createElement('canvas').getContext('2d'),s=getComputedStyle(e);x.font=s.font;return x.measureText(e.selectedOptions[0].text).width+parseFloat(s.paddingLeft)+22>e.clientWidth}"
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.reg\"]').click()}")
    until(p, "document.querySelectorAll('.rt109 svg').length===8")
    check(p.evaluate(emoji) == [], f'registros: ícones do app no lugar dos emojis {p.evaluate(emoji)}')
    check(not p.evaluate(vaza, 'fm125') and not p.evaluate(vaza, 'fs125'), 'registros: os filtros cabem inteiros em 320 px')
    p.evaluate("A64.detail('x0')")
    until(p, "document.querySelector('.ph81add svg')")
    check(p.evaluate(emoji) == [], f'atividade: sem emoji {p.evaluate(emoji)}')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();mutate(s=>{for(const a of s.act64.acts)a.sport='yoga'});render()}")
    check(p.evaluate("document.getElementById('fs125').hidden&&document.getElementById('fm125').offsetWidth===document.getElementById('fq125').offsetWidth"), 'registros: com um esporte só, o filtro de mês ocupa a linha')
    p.evaluate("()=>{mutate(s=>{s.act64.acts=s.act64.acts.slice(-3).map((a,i)=>({...a,sport:['run','walk','yoga'][i]}))});render()}")
    n = "()=>[document.querySelectorAll('.rt109').length,document.querySelector('#rec108,#act64')?1:0,(document.body.textContent.match(/3 atividades/)||[]).length]"
    check(p.evaluate(n)[0] == 3 and p.evaluate(n)[2] == 1, f'registros: o que foi feito fora do perfil também aparece e conta {p.evaluate(n)}')
    check(p.evaluate("!MOD84.show('run')"), 'registros: mas as ferramentas de outro esporte continuam de fora')
    p.evaluate("()=>{mutate(s=>{s.arq84=['walk']});render()}")
    check(p.evaluate(n)[0] == 2, 'registros: esporte arquivado continua fora da lista')
    c.close()


def outro_esporte(b):
    """Gravar: esporte fora do perfil fica a um toque, com GPS ou cronômetro, e o cronômetro conclui sem emoji."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    perfil = "L=>{A64.resetNav();document.getElementById('a64dlg')?.close();mutate(s=>{s.prof84={at:'2026-12-01',mods:L.map(sp=>({sp,obj:'saude',lvl:'ini'}))}});render();NAV90.go('inicio')}"
    grava = "()=>[...document.querySelectorAll('#nav90 button')].find(b=>b.innerText.includes('Grava')).click()"
    grade = "q=>[...document.querySelectorAll('#a64body '+q+' [data-sport]')].map(e=>e.dataset.sport)"
    p.evaluate(perfil, ['run', 'workout'])
    p.evaluate(grava)
    check(p.evaluate(grade, '.a64-sports:not(.ou166 *)') == ['run', 'workout'] and 'usar o cronômetro' not in p.inner_text('#a64body'), 'gravar: os esportes do perfil ficam juntos, com ou sem GPS')
    check(not p.is_visible('.ou166 [data-sport=walk]'), 'gravar: os outros começam recolhidos')
    p.click('.ou166>summary')
    L = p.evaluate(grade, '.ou166')
    check('walk' in L and 'yoga' in L and 'run' not in L and 'workout' not in L and 'other' not in L and len(L) == len(set(L)), f'gravar: outro esporte mostra o resto {L}')
    until(p, "document.querySelectorAll('.ou166 [data-sport] svg').length===document.querySelectorAll('.ou166 [data-sport]').length")
    check(not p.evaluate(AUDIT) and p.evaluate("(()=>{const e=document.getElementById('a64dlg');return e.scrollWidth<=e.clientWidth})()"), 'gravar: acessível e cabe em 320 px')
    p.evaluate("()=>mutate(s=>{s.arq84=['walk']})")
    p.evaluate(perfil, ['yoga'])
    p.evaluate(grava)
    check('walk' not in p.evaluate(grade, '.ou166') and 'run' in p.evaluate(grade, '.ou166'), 'gravar: esporte arquivado não volta, e quem faz ioga também pode correr')
    p.click('.ou166>summary')
    p.click('.ou166 [data-sport=swim]')
    p.click('#a64dlg [data-c84=end]')
    until(p, "document.querySelector('.fm166 svg')")
    check(re.search('[^\\x00-\u2fff]', p.inner_text('#a64body')) is None and 'treino A' not in p.get_attribute('#tmr84o', 'placeholder'), 'cronômetro: a tela de concluir usa o ícone e um exemplo que serve para qualquer aula')
    p.fill('#tm131m', '30')
    p.click('[data-c84=save]')
    check(p.evaluate("state.act64.acts.map(a=>a.sport+a.moving).join()") == 'swim1800' and p.evaluate("state.prof84.mods.length") == 1, 'cronômetro: salva sem mudar o perfil')
    c.close()


def em_andamento(b):
    """Início: o treino em andamento fica no topo, com GPS ou cronômetro, e some quando acaba."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 800})
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['run','yoga'].map(sp=>({sp,obj:'saude',lvl:'ini'}))}});render()}")
    fecha = "()=>{A64.resetNav();document.getElementById('a64dlg').close();NAV90.go('inicio')}"
    check(p.locator('#and167').count() == 0 and p.is_visible('#ini115'), 'em andamento: sem treino, o Início convida a começar')
    p.evaluate("C84.tmrStart('yoga')")
    p.evaluate(fecha)
    until(p, "document.getElementById('and167')?.offsetHeight>0")
    t = p.inner_text('#and167')
    check('Yoga' in t and 'em andamento' in t and not p.is_visible('#ini115') and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'em andamento: o cronômetro aparece no topo, acessível em 320 px {t!r}')
    p.click('#sg101 [data-s101="inicio.ativ"]')
    check(not p.is_visible('#and167'), 'em andamento: fica só na parte Hoje')
    r = p.evaluate("()=>{const q=e=>document.querySelector('#tmr84 '+e).getBoundingClientRect(),t=q('#tmr84t');return [t.height<40,q('[data-c84=pause]').top>=t.bottom-1]}")
    check(r == [True, True], f'em andamento: no cartão do cronômetro, o tempo cabe em uma linha e os botões ficam embaixo {r}')
    p.click('#sg101 [data-s101="inicio.hoje"]')
    p.click('#and167 button')
    p.click('.tm131 [data-c84=pause]')
    p.evaluate(fecha)
    until(p, "document.getElementById('and167')?.innerText.includes('pausado')")
    p.evaluate("()=>{C84.tmrStart('yoga')}")
    p.click('.tm131 [data-c84=end]')
    p.fill('#tm131m', '20')
    p.click('[data-c84=save]')
    p.evaluate(fecha)
    check(p.locator('#and167').count() == 0 and p.evaluate("!document.body.classList.contains('anda167')"), 'em andamento: some quando o treino é salvo')
    p.click('#nav90 .rec90')
    p.click('#a64dlg [data-a64=start][data-sport=run]')
    p.click('#lj118')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 500000, 200))
    until(p, 'A64.state().pts.length===200')
    p.evaluate('A64.pauseRec()')
    na_tela = p.inner_text('#a64t')
    p.evaluate(fecha)
    until(p, "document.getElementById('and167')?.innerText.includes('Corrida')")
    t = p.inner_text('#and167')
    check('pausado' in t and na_tela in t, f'em andamento: a corrida com GPS mostra o mesmo tempo da gravação {na_tela} {t!r}')
    p.click('#and167 button')
    check(p.is_visible('#a64dlg') and p.inner_text('#a64title') == 'Gravando', 'em andamento: o botão volta à gravação')
    c.close()


def cronometro_esquecido(b):
    """Cronômetro ligado por 4 horas ou mais: o tempo só é salvo depois que a pessoa escreve ou confirma."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    abre = """h=>{if(!C84.T())C84.tmrStart('yoga');C84.T().t0=Date.now()-h*36e5;TMR157.keep();TMR157.view(true);document.querySelector('.tm131 [data-c84=end]').click()}"""
    acts = "()=>(state.act64?.acts||[]).map(a=>a.moving)"
    p.evaluate(abre, 3)
    check(p.input_value('#tm131m') == '180' and p.locator('#esq168').count() == 0, 'cronômetro esquecido: com 3 horas, nada muda')
    p.evaluate(abre, 9)
    check(p.input_value('#tm131m') == '' and '9h00' in p.inner_text('#esq168') and not p.evaluate(AUDIT), 'cronômetro esquecido: com 9 horas, pergunta quanto durou')
    p.click('[data-c84=save]')
    check(p.is_visible('#tm131m') and p.evaluate(acts) == [], 'cronômetro esquecido: sem resposta, nada é salvo')
    p.fill('#tm131m', '40')
    p.click('[data-c84=save]')
    until(p, 'state.act64?.acts?.length===1')
    check(p.evaluate(acts) == [2400], 'cronômetro esquecido: salva os 40 minutos escritos')
    p.evaluate(abre, 5)
    p.click('[data-e168]')
    check(p.input_value('#tm131m') == '300', 'cronômetro esquecido: dá para confirmar um treino longo')
    p.click('[data-c84=save]')
    until(p, 'state.act64?.acts?.length===2')
    p.evaluate(abre, 60)
    check(p.locator('[data-e168]').count() == 0, 'cronômetro esquecido: acima de 48 horas não oferece confirmar')
    p.fill('#tm131m', '3600')
    p.click('[data-c84=save]')
    check(p.is_visible('#tm131m') and len(p.evaluate(acts)) == 2, 'cronômetro esquecido: acima de 48 horas não salva')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();NAV90.go('inicio')}")
    until(p, "document.getElementById('and167')?.innerText.includes('mais de 4 horas')")
    check(True, 'cronômetro esquecido: o Início avisa')
    p.evaluate("()=>{document.querySelector('#and167 button').click();document.querySelector('.tm131 [data-c84=end]').click()}")
    p.click('[data-c84=discard]')
    if p.locator('[data-c84=discard]').is_visible():
        p.click('[data-c84=discard]')
    until(p, '!C84.T()')
    p.evaluate("()=>{A64.startRec('run','',{indoor:true});A64.state().t0-=10*36e5;A64.store();document.querySelector('#a64dlg [data-a64=finish]').click()}")
    check(p.is_visible('#esq168') and p.input_value('#tm131m') == '' and p.evaluate('!!A64.state()'), 'cronômetro esquecido: a esteira também pergunta, sem perder a gravação')
    p.click('#a64dlg [data-a64=finish]')
    check(p.is_visible('#tm131m') and len(p.evaluate(acts)) == 2, 'cronômetro esquecido: na esteira, sem resposta nada é salvo')
    p.fill('#tm131m', '35')
    p.click('#a64dlg [data-a64=finish]')
    until(p, 'state.act64?.acts?.length===3')
    r = p.evaluate("()=>{const a=state.act64.acts.find(a=>a.sport==='run');return [a.moving,a.elapsed]}")
    check(r == [2100, 2100], f'cronômetro esquecido: a esteira salva os 35 minutos escritos {r}')
    c.close()


def recorde_sem_carro(b):
    """Quem esquece de parar a corrida e volta de carro não ganha recorde; depois do corte, a corrida conta."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    faz = """([id,dia,carro])=>{const pts=[];let la=-29.68,t=Date.parse('2026-06-'+dia+'T07:00:00');const go=(s,v)=>{for(let i=0;i<s;i++){la+=v/111320;t+=1000;pts.push([la,-53.8,t,100,5])}};
      go(1800,carro?2.8:3);if(carro){go(120,0);go(500,11)}const a=A64.buildAct(pts,{sport:'run',src:'gps'});a.id=id;return A64.saveAct(a)}"""
    r = p.evaluate(faz, ['carro1', '10', True])
    recs = "()=>{const r=A64.records(state.act64.acts).rec;return Object.fromEntries(Object.entries(r).map(([k,v])=>[k,v.id]))}"
    check(r == [] and p.evaluate(recs) == {}, f'recorde sem carro: trecho de carro não vira recorde {r}')
    p.evaluate("A64.detail('carro1')")
    check(p.locator('.a64-pr').count() == 0 and 'depois do corte' in p.inner_text('.cx110') and not p.evaluate(AUDIT), 'recorde sem carro: a tela explica e não comemora')
    p.click('.cx110 [data-c110=abre]')
    p.click('[data-c110=save]')
    until(p, 'state.act64.acts[0].cut')
    r = p.evaluate('A64.records(state.act64.acts).rec')
    check(set(r) == {'400m', '1k', '3k', '5k'} and r['1k']['t'] > 300, f'recorde sem carro: depois do corte, vale o tempo corrido {r}')
    r = p.evaluate(faz, ['limpa1', '12', False])
    check('1k' in r and p.evaluate(recs)['1k'] == 'limpa1', f'recorde sem carro: corrida normal segue ganhando recorde {r}')
    c.close()


def erro_de_digitacao(b):
    """Distância e tempo que não combinam com o esporte pedem conferência antes de salvar."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    n = '()=>(state.act64?.acts||[]).length'
    abre = "sp=>{A64.resetNav();openHub64('add');const e=document.getElementById('a64msport');e.value=sp;e.dispatchEvent(new Event('change',{bubbles:true}))}"
    abre = abre.replace("openHub64('add')", "document.getElementById('a64more').click()")
    p.evaluate(abre, 'run')
    p.fill('#a64mdist', '52')
    p.fill('#a64mmin', '30')
    p.click('[data-a64=manual]')
    m = p.inner_text('#a64msg')
    check(p.evaluate(n) == 0 and '52,00 km em 30:00' in m and p.locator('#a64msg').is_visible() and not p.evaluate(AUDIT), f'digitação: 52 km em 30 min pede conferência {m!r}')
    p.fill('#a64mdist', '5,2')
    p.click('[data-a64=manual]')
    until(p, 'state.act64?.acts?.length===1')
    check(p.evaluate('state.act64.acts[0].dist') == 5200, 'digitação: valor corrigido salva no primeiro toque')
    p.evaluate(abre, 'swim')
    p.fill('#a64mdist', '9000')
    p.fill('#a64mmin', '60')
    p.click('[data-a64=manual]')
    check(p.evaluate(n) == 1, 'digitação: natação confere em metros')
    p.click('[data-a64=manual]')
    until(p, 'state.act64.acts.length===2')
    check(True, 'digitação: o segundo toque salva o que a pessoa confirmou')
    p.evaluate("()=>{C84.tmrStart('ibike');C84.T().t0-=20*6e4;document.querySelector('.tm131 [data-c84=end]').click()}")
    p.fill('#tmr84d', '80')
    p.click('[data-c84=save]')
    check(p.evaluate(n) == 2 and p.evaluate('!!C84.T()') and 'bike indoor' in p.inner_text('#a64msg'), 'digitação: o cronômetro também confere, sem perder o tempo')
    c.close()


def conferir_carga(b):
    """Musculação: carga muito acima do máximo da pessoa pede conferência antes de virar recorde."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ama'}]}});const k=createSheet33('Treino A','');addItem33(k,'Rosca direta',2,10);
      logWorkout54(shift(today(),-3),'Treino A',[{name:'Rosca direta',sets:[{reps:10,kg10:200},{reps:10,kg10:200}]}]);render();NAV90.go('treinos')}""")
    p.click('[data-t149=abre]')
    kg = p.locator('#form34 [data-k=kg]')
    kg.nth(1).fill('225')
    p.click('#save34')
    m = p.inner_text('#msg34')
    check(p.evaluate('state.log34.length') == 1 and '225 kg na série 2' in m and '20 kg' in m and kg.nth(1).evaluate('e=>e===document.activeElement'), f'conferir carga: 225 kg pede conferência e leva ao campo {m!r}')
    check(not p.evaluate(AUDIT), 'conferir carga: acessível')
    kg.nth(1).fill('22,5')
    p.click('#save34')
    until(p, 'state.log34.length===2')
    check(p.evaluate('state.log34[1].items[0].sets[1].kg10') == 225, 'conferir carga: valor corrigido salva no primeiro toque')
    p.click('[data-f163=ver]')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('[data-t149=abre]')
    kg.nth(0).fill('100')
    p.click('#save34')
    check(p.evaluate('state.log34.length') == 2, 'conferir carga: 100 kg com máximo de 22,5 pede conferência')
    p.click('#save34')
    until(p, 'state.log34.length===3')
    check(True, 'conferir carga: o segundo toque confirma')
    c.close()


def vira_o_dia(b):
    """App aberto de um dia para o outro: ao voltar, a semana e as datas são as de hoje, sem perder o que está sendo digitado."""
    c = b.new_context(viewport={'width': 360, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2027, 1, 10, 22, 0))  # domingo
    p.evaluate("()=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[{id:'d1',sport:'run',name:'V',start:'2027-01-10T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}]});NAV90.go('inicio')}")
    volta = "document.dispatchEvent(new Event('visibilitychange'))"
    p.evaluate(volta)
    w = lambda: p.inner_text('#w73')
    check('1 atividade' in w(), f'vira o dia: domingo tem 1 atividade {w()!r}')
    p.clock.set_fixed_time(dt.datetime(2027, 1, 11, 7, 0))
    p.evaluate("()=>{const i=document.createElement('input');i.id='tst174';document.body.append(i);i.focus()}")
    p.evaluate(volta)
    check('1 atividade' in w(), 'vira o dia: com um campo em uso, espera')
    p.evaluate("()=>{document.getElementById('tst174').blur()}")
    until(p, "document.getElementById('w73').textContent.includes('Nenhuma atividade ainda')")
    check(p.evaluate("document.getElementById('to7').value") == '2027-01-11', 'vira o dia: na segunda, a semana recomeça e o relatório vai até hoje')
    c.close()


def campos_no_escuro(b):
    """Tema escuro: os campos seguem o fundo escolhido, com texto, exemplo e borda legíveis."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    mede = """([bg,mode])=>{document.getElementById('a64dlg')?.close();R89.setLook({bg,mode,cor:'auto'});document.getElementById('ap89')?.close();A64.resetNav();document.getElementById('a64more').click();
      const x=document.createElement('canvas').getContext('2d'),l=c=>{x.clearRect(0,0,1,1);x.fillStyle=c;x.fillRect(0,0,1,1);const f=[...x.getImageData(0,0,1,1).data].slice(0,3).map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*f[0]+.7152*f[1]+.0722*f[2]},r=(a,b)=>(Math.max(l(a),l(b))+.05)/(Math.min(l(a),l(b))+.05);
      const e=document.getElementById('a64mdist'),s=getComputedStyle(e),f=s.backgroundColor;const fundo=getComputedStyle(document.documentElement).getPropertyValue('--mr-bg').trim();return [r(s.color,f)>=7,r(getComputedStyle(e,'::placeholder').color,f)>=4.5,r(s.borderTopColor,getComputedStyle(document.getElementById('a64dlg')).backgroundColor)>=3,r(f,fundo)<1.01]}"""
    for bg in ('impacto', 'nevoa', 'sol'):
        r = p.evaluate(mede, [bg, 'dark'])
        check(r == [True] * 4, f'campos no escuro: {bg}, texto, exemplo, borda e fundo {r}')
    c.close()


def barras_no_impacto(b):
    """Visual Impacto: barras dos gráficos em roxo legível, e a agenda das provas com o ícone do app."""
    c = b.new_context(viewport={'width': 360, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{R89.setLook({bg:'impacto',mode:'dark',cor:'auto'});document.getElementById('ap89')?.close();
      mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[1,8,15,22,40].map(d=>({id:'b'+d,sport:'run',name:'V',start:shift(today(),-d)+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}})).reverse()});NAV90.go('voce');document.querySelector('[data-s101="voce.evol"]').click()}""")
    until(p, "document.querySelector('#ev109 path:not(.on,.b109)')")
    check(p.evaluate("getComputedStyle(document.querySelector('#ev109 path:not(.on,.b109)')).fill") == 'rgb(125, 92, 208)', 'barras: semanas anteriores em roxo no Impacto')
    p.evaluate("()=>{NAV90.go('provas');[...document.querySelectorAll('#run81 button')].find(b=>b.textContent.trim()==='Todas')?.click()}")
    until(p, "document.querySelector('.rcic81 svg')")
    check('📅' not in p.inner_text('.rcic81 >> nth=0') and 'agenda' in p.get_attribute('.rcic81 >> nth=0', 'aria-label') and not p.evaluate(AUDIT), 'agenda: a prova usa o ícone do app e mantém o nome para leitor de tela')
    c.close()


def imagens_com_a_marca(b):
    """As imagens que o app gera saem nas cores do RUN by MR, com o logo desenhado, qualquer que seja a cor da Aparência."""
    c = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.FOTO92&&window.R89&&window.MR88')
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];for(let i=0;i<=700;i++)L.push([-29.68+i*6*M,-53.8+Math.sin(i/40)*300*M,t+i*2000,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Volta no parque',src:'gps'});A64.saveAct(a);window.__a=a.id;
      A64.saveAct({id:'yo',sport:'yoga',name:'Yoga',start:shift(today(),-1)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:1800,elapsed:1800,gain:0,splits:[],best:{}});
      // quantos pontos de cada cor há num pedaço da imagem
      window.__px=async(u,x,y,w,h)=>{const i=new Image();i.src=u;await i.decode();const k=document.createElement('canvas');k.width=i.width;k.height=i.height;const g=k.getContext('2d');g.drawImage(i,0,0);const d=g.getImageData(x,y,w,h).data,n={limao:0,claro:0,velho:0};
        for(let j=0;j<d.length;j+=4){const [r,v,b]=[d[j],d[j+1],d[j+2]];if(Math.abs(r-215)<9&&Math.abs(v-255)<9&&Math.abs(b-63)<14)n.limao++;if(r>235&&v>230&&b>245)n.claro++;if(Math.abs(r-255)<6&&Math.abs(v-209)<6&&Math.abs(b-102)<8)n.velho++}n.topo=[...g.getImageData(4,4,1,1).data].slice(0,3);return n}}""")
    px = lambda i, x, y, w, h: p.evaluate("([i,x,y,w,h])=>__px(A64.shareImg(state.act64.acts.find(a=>a.id===i)),x,y,w,h)", [i, x, y, w, h])
    a = p.evaluate('__a')
    rota = px(a, 60, 220, 960, 640)
    check(rota['limao'] > 2000 and not rota['velho'], f'imagem da atividade: percurso na cor da marca {rota}')
    pe = px(a, 60, 1220, 280, 110)
    check(pe['claro'] > 500 and pe['limao'] > 80, f'imagem da atividade: logo no rodapé {pe}')
    check(px('yo', 560, 860, 480, 440)['limao'] > 5000, 'imagem da atividade: sem percurso, o ícone do esporte ocupa o vazio')
    check(px(a, 560, 860, 480, 140)['limao'] == 0, 'imagem da atividade: com percurso, o ícone não entra por cima dos números')
    topo = px(a, 0, 0, 9, 9)['topo']
    p.evaluate("R89.setLook({cor:'pink',bg:'menta'})")
    check(px(a, 0, 0, 9, 9)['topo'] == topo, 'imagem da atividade: a marca não muda com a Aparência')
    check(p.evaluate("FOTO92.prefs().rc") == 'limao', 'foto com dados: o percurso começa na cor da marca')
    # etapa forte do treino guiado: rosa sobre roxo, e não vermelho translúcido, que ficava marrom
    p.evaluate("R89.setLook({bg:'impacto',cor:'auto',mode:'dark'})")
    etapa = p.evaluate("""()=>{const e=document.createElement('div');document.body.append(e);const f=k=>{e.className='wo69 k69-'+k;return getComputedStyle(e).backgroundColor};const r=[f('work'),f('rest'),f('walk')];e.remove();return r}""")
    check(etapa == ['rgb(88, 26, 112)', 'rgb(63, 27, 140)', 'rgb(63, 27, 140)'], f'treino guiado: etapas nas cores do Impacto {etapa}')
    # abertura, barras do sistema e widget do Android acompanham o fundo do app
    app = Path(__file__).resolve().parents[1]
    fundo = '#1b0645'
    cores = lambda q: dict(re.findall(r'<color name="(\w+)">(#\w+)<', (app / q).read_text(encoding='utf-8').lower()))
    dia, noite = cores('app/src/saude/res/values/colors.xml'), cores('app/src/saude/res/values-night/colors.xml')
    barra = next(q for q in json.loads((app / 'atlas.config.json').read_text(encoding='utf-8'))['products'] if q['id'] == 'saude')['bar']
    check(dia['atlas_splash'] == dia['atlas_bg'] == noite['w_fundo'] == barra == fundo, 'Android: abertura, barras e widget com o fundo do app')
    p.evaluate("localStorage.setItem('atlas.mr.foto92',JSON.stringify({rc:'laranja'}))")
    p.reload()
    until(p, 'window.FOTO92')
    check(p.evaluate("FOTO92.prefs().rc") == 'laranja', 'foto com dados: a cor que a pessoa escolheu continua')
    c.close()

def medalhas_por_familia(b):
    """Medalhas com cor por família, legíveis sobre o fundo; paradas no movimento reduzido; rodapé com o nome do app."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.MOD84')
    p.evaluate("""()=>mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[0,1,2,3,4].map(i=>({id:'m'+i,sport:'run',name:'Corrida',start:shift(today(),-7*i-1)+'T06:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5200,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))})""")
    p.evaluate('R89.openMed()')
    cor = p.evaluate("Object.fromEntries([...document.querySelectorAll('.md89 .ok')].map(e=>[e.dataset.m,getComputedStyle(e.querySelector('.mdr')).color]))")
    check(cor.get('run') == 'rgb(215, 255, 63)' and cor.get('cal') == 'rgb(255, 134, 191)' and cor.get('sun') == 'rgb(195, 169, 255)', f'medalhas: uma cor por família {cor}')
    check(p.evaluate("getComputedStyle(document.querySelector('.md89 .ok .mdr')).animationName") == 'md183', 'medalhas: entram em sequência')
    p.evaluate("R89.setLook({mov:'off'});document.querySelectorAll('dialog[open]').forEach(d=>d.close());R89.openMed()")
    check(p.evaluate("getComputedStyle(document.querySelector('.md89 .ok .mdr')).animationName") == 'none', 'medalhas: paradas com o movimento reduzido')
    check(p.evaluate("document.querySelector('body>footer').textContent").startswith('RUN by MR, versão beta.'), 'rodapé: com o nome do app')
    c.close()

def progresso_legivel(b):
    """Progresso: semana atual em destaque, linhas do condicionamento legíveis em cada tema e legenda junto do número."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.MR88')
    p.evaluate("""()=>mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[...Array(24)].map((_,i)=>({id:'p'+i,sport:'run',name:'Corrida',start:shift(today(),-3*(24-i))+'T08:00:00',src:'manual',gear:'',rpe:5,notes:'',dist:6000,moving:2100,elapsed:2100,gain:0,splits:[],best:{}}))})""")
    abre = "()=>{A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}"
    med = """()=>{const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),px=v=>{c.clearRect(0,0,1,1);c.fillStyle=v;c.fillRect(0,0,1,1);return [...c.getImageData(0,0,1,1).data]},
      lum=q=>{const [r,g,b]=q.map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b},k=(a,b)=>{const x=lum(px(a)),y=lum(px(b));return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
      const bg=getComputedStyle(document.getElementById('a64dlg')).backgroundColor,L=[...document.querySelectorAll('.a64-fit polyline')].map(e=>getComputedStyle(e).stroke),D=[...document.querySelectorAll('.lf184 b')].slice(0,2).map(e=>getComputedStyle(e,'::before').backgroundColor);
      return {c:L.map(x=>k(x,bg)),igual:L.join()===D.join(),larg:document.getElementById('a64dlg').scrollWidth}}"""
    for tema in ({'bg': 'impacto', 'mode': 'dark'}, {'bg': 'impacto', 'mode': 'light'}, {'bg': 'nevoa', 'mode': 'dark'}, {'bg': 'nevoa', 'mode': 'light'}):
        p.evaluate("t=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());R89.setLook(t)}", tema)
        p.evaluate(abre)
        m = p.evaluate(med)
        check(len(m['c']) == 2 and min(m['c']) >= 3 and m['igual'] and m['larg'] <= 320, f'progresso: linhas legíveis, com a mesma cor na legenda, em {tema} {m}')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());R89.setLook({bg:'impacto',mode:'dark'})}")
    p.evaluate(abre)
    i = p.evaluate("[...document.querySelectorAll('.a64-wbar i')].map(e=>getComputedStyle(e).backgroundColor)")
    check(i[-1] == 'rgb(215, 255, 63)' and set(i[:-1]) == {'rgb(125, 92, 208)'}, 'progresso: a semana atual em destaque')
    until(p, "document.querySelector('.lg184 .i88')")  # o ícone entra no quadro seguinte ao da abertura da tela
    check(p.locator('.lg184 .i88').count() == 1, 'progresso: mais longas com o ícone do app')
    c.close()

def volta_pelas_telas(b):
    """Janelas com botões na largura toda, controles e trecho do mapa na cor do app, setas iguais e menu com ícones."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.WO69&&window.atlasShell?.aoMenu')
    p.evaluate("()=>WO69.viewWo('tpl',WO69.TPL[1].id)")
    check(p.evaluate("(()=>{const b=[...document.querySelectorAll('#a64body>button')];return b.length>2&&b.every(e=>e.offsetWidth>=e.parentElement.clientWidth-40&&e.offsetHeight>=44)&&document.getElementById('a64dlg').scrollWidth<=320})()"), 'telas: botões do treino na largura toda')
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];for(let i=0;i<=500;i++)L.push([-29.68+i*6*M,-53.8,t+i*2000,50]);const a=A64.buildAct(L,{sport:'run',name:'Reta',src:'gps'});A64.saveAct(a);A64.detail(a.id);document.querySelector('#a64dlg [data-a64=mkseg]').click()}""")
    m = p.evaluate("[getComputedStyle(document.getElementById('a64s1')).accentColor,getComputedStyle(document.querySelector('.a64-segsel')).stroke]")
    check(m == ['rgb(215, 255, 63)', 'rgb(255, 79, 163)'], f'telas: controle e trecho do segmento nas cores do app {m}')
    p.evaluate("()=>{WO69.comeca('10k',today(),[1,3,5]);WO69.hub()}")
    until(p, "document.querySelector('#a64body summary.s186')")
    s = p.locator('#a64body summary.s186').first
    s.click()
    check(p.evaluate("document.querySelector('#a64body summary.s186').parentElement.open") and p.evaluate("document.querySelector('#a64body summary.s186').offsetHeight>=44"), 'telas: a seta nova abre as semanas do plano')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('atlas-menu-btn').click()}")
    check(p.evaluate("(()=>{const b=[...document.querySelectorAll('#atlas-overlay .atlas-menu-item')];return b.length>5&&b.every(e=>e.querySelectorAll('.i186').length===1&&e.querySelector('path').getAttribute('d')!=='M5 12h14'&&e.scrollWidth<=e.clientWidth)})()") and not p.evaluate(AUDIT), 'telas: cada item do menu com o seu ícone, acessível')
    c.close()

def festa_sai_no_toque(b):
    """A comemoração sai do caminho no próximo toque."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.MOD84')
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:shift(today(),-30),mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]}});
      mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[{id:'f1',sport:'run',name:'Corrida',start:today()+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:3200,moving:1200,elapsed:1200,gain:0,splits:[],best:{}}]});render()}""")
    until(p, "document.getElementById('pt89')")
    p.wait_for_timeout(700)
    p.mouse.click(180, 20)
    p.wait_for_timeout(400)
    check(p.locator('#pt89').count() == 0, 'comemoração: o próximo toque tira o aviso do caminho')
    # resumo logo depois de salvar: um Compartilhar só, e altimetria sem degraus
    p.evaluate("""()=>{A64.resetNav();const M=1/111320,t0=Date.now()-16e5;A64.startRec('run','',{});document.getElementById('lj118')?.click();A64.state().t0=t0;for(let i=1;i<=700;i++)A64.feed([-29.68+i*6*M,-53.8,t0+i*2000,Math.round(50+10*Math.sin(i/60)),5]);A64.finishRec();A64.resetNav();A64.detail(state.act64.acts.find(a=>a.id!=='f1').id)}""")
    r = p.evaluate("""()=>{const v=[...document.querySelectorAll('#a64body [data-a64=share]')].filter(e=>e.offsetWidth).length,y=document.querySelector('.a64-elevfill').getAttribute('d').match(/,[\\d.]+/g).map(q=>+q.slice(1)).slice(1,-1);let salto=0;for(let i=1;i<y.length;i++){salto=Math.max(salto,Math.abs(y[i]-y[i-1]))}return {v,card:!!document.getElementById('fm122'),salto}}""")
    check(r['card'] and r['v'] == 1, f'resumo: um Compartilhar só depois de salvar {r}')
    check(r['salto'] < 2, f'altimetria: sem degraus {r}')
    c.close()

def percurso_se_desenha(b):
    """O percurso da prova se desenha ao abrir, fica inteiro no fim e não anima com o movimento reduzido."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.PC106&&window.RUN81&&window.DIA94')
    cal = json.load(open(os.path.join(ROOT, 'data', 'corridas.json'), encoding='utf-8'))
    p.evaluate("d=>{window.__p=d.corridas.filter(r=>r.percurso);RUN81.races=()=>window.__p}", cal)
    abre = """()=>{A64.resetNav();const r=window.__p.find(r=>r.nome.includes('Silvestre'));PC106.open(r.id);return r.id}"""
    anim = """()=>['.mp106 .l','.ev106 .l'].map(q=>{const e=document.querySelector('#a64body '+q);return e?getComputedStyle(e).animationName:'falta'})"""
    rid = p.evaluate(abre)
    r = p.evaluate(anim)
    check(r == ['tr192', 'tr192'], f'percurso: mapa e altimetria se desenham ao abrir {r}')
    p.evaluate("()=>document.getAnimations().forEach(a=>{try{a.finish()}catch{}})")
    d = p.evaluate("()=>getComputedStyle(document.querySelector('#a64body .mp106 .l')).strokeDasharray")
    check(d == 'none', f'percurso: a linha fica inteira no fim {d}')
    p.evaluate("()=>document.body.classList.add('still89')")
    p.evaluate(abre)
    r = p.evaluate(anim)
    check(r == ['none', 'none'], f'percurso: parado com o movimento reduzido {r}')
    p.evaluate("id=>{A64.resetNav();DIA94.openPlan(id)}", rid)
    r = p.evaluate("()=>[...document.querySelectorAll('.op192 button')].map(b=>{const q=b.getBoundingClientRect();return [Math.round(q.top),Math.round(q.width)]})")
    check(len(r) == 2 and r[0] == r[1], f'estratégia: opções lado a lado e do mesmo tamanho {r}')
    c.close()


def claro_na_marca(b):
    """No modo claro, as caixas são lilás como o resto do app, e as setas do menu continuam legíveis sobre o roxo."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.WO69&&window.atlasShell')
    caixa = "()=>{A64.resetNav();WO69.hub();const d=document.createElement('div');d.className='wo69';document.getElementById('a64body').append(d);return getComputedStyle(d).backgroundColor}"
    p.evaluate("()=>{R89.setLook({bg:'impacto',mode:'light',cor:'auto'});document.getElementById('ap89')?.close()}")
    r = p.evaluate(caixa)
    check('91, 31, 214' in r, f'claro: as caixas usam o lilás da marca {r}')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('atlas-menu-btn').click()}")
    p.wait_for_selector('.atlas-menu-item .i186')
    r = p.evaluate("()=>getComputedStyle(document.querySelector('.atlas-menu-item'),'::after').borderTopColor")
    check(r == 'rgb(207, 192, 240)', f'claro: a seta do menu aparece sobre o roxo {r}')
    c.close()


def aparencia_padrao_primeiro(b):
    """Na Aparência, o padrão do app abre cada lista na largura toda, sem opção sozinha no fim; no claro, a gaveta é branca."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.NAV90')
    p.evaluate("()=>R89.setLook({bg:'impacto',mode:'light',cor:'auto',cen:'limpo'})")
    r = p.evaluate("""()=>[...document.querySelectorAll('#ap89 .bg89')].map(g=>{const B=[...g.querySelectorAll('button')],t=B.map(b=>Math.round(b.getBoundingClientRect().top)),n=y=>t.filter(q=>q===y).length;
      return [B[0].dataset.v,B[0].getAttribute('aria-pressed'),Math.abs(B[0].offsetWidth-g.clientWidth)<2,n(t[1]),n(t.at(-1)),B.every(b=>b.scrollWidth<=b.clientWidth+1)]})""")
    check([x[0] for x in r] == ['impacto', 'auto', 'limpo'] and all(x[1] == 'true' and x[2] and x[3] == x[4] and x[5] for x in r), f'aparência: padrão primeiro e linhas completas {r}')
    p.evaluate("()=>{document.getElementById('ap89').close();NAV90.go('treinos');[...document.querySelectorAll('button')].find(e=>/calculadora/i.test(e.textContent)).click()}")
    p.wait_for_selector('.atlas-sheet-card')
    r = p.evaluate("()=>getComputedStyle(document.querySelector('.atlas-sheet-card')).backgroundColor")
    check(r == 'rgb(255, 255, 255)', f'claro: a gaveta é branca como as outras janelas {r}')
    c.close()


def primeiro_uso_na_marca(b):
    """No aceite, as caixas e o foco seguem as cores do app."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    c.add_init_script("sessionStorage.setItem('ab95','1')")
    p = goto(c, SAUDE)
    p.wait_for_selector('#atlas-overlay input[type=checkbox]')
    p.keyboard.press('Tab')
    r = p.evaluate("()=>getComputedStyle(document.activeElement).outlineColor")
    check(r == 'rgb(255, 140, 195)', f'aceite: foco rosa, como no resto do app {r}')
    cor = "()=>{const e=document.querySelector('#atlas-overlay input[type=checkbox]'),q=e.getBoundingClientRect();return [getComputedStyle(e).backgroundColor,q.width>=20&&q.height>=20,e.checked]}"
    r = p.evaluate(cor)
    p.locator('#atlas-overlay input[type=checkbox]').first.check()
    m = p.evaluate(cor)
    check(r == ['rgb(27, 6, 69)', True, False] and m == ['rgb(215, 255, 63)', True, True], f'aceite: caixa roxa vazia e limão quando marcada {r} {m}')
    c.close()


def deitado_e_tablet(b):
    """Com o celular deitado o mapa cabe na tela; no tablet o calendário fica no meio e os cenários enchem a linha."""
    c = b.new_context(viewport={'width': 780, 'height': 360}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.A64&&window.NAV90')
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];for(let i=0;i<=500;i++)L.push([-29.68+Math.sin(i/80)*900*M,-53.8+Math.cos(i/80)*900*M,t+i*2000,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Volta',src:'gps'});A64.saveAct(a);window.__a=a.id;A64.resetNav();A64.detail(a.id)}""")
    h = p.evaluate("()=>document.querySelector('#a64body>.a64-route').getBoundingClientRect().height")
    check(100 < h < 260, f'deitado: o mapa cabe na altura da tela {h}')
    p.set_viewport_size({'width': 820, 'height': 1180})
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}")
    p.wait_for_selector('.g182')
    r = p.evaluate("()=>{const g=document.querySelector('.g182').getBoundingClientRect(),m=document.getElementById('mes182').getBoundingClientRect();return Math.round(g.left-m.left-(m.right-g.right))}")
    check(abs(r) <= 2, f'tablet: calendário no meio {r}')
    p.evaluate("()=>{A64.resetNav();R89.openLook()}")
    n = p.evaluate("()=>new Set([...document.querySelectorAll('.cn100 button')].slice(1).map(b=>Math.round(b.getBoundingClientRect().left))).size")
    check(n == 4, f'tablet: os quatro cenários enchem a linha {n}')
    c.close()


def letra_grande_no_topo(b):
    """Com qualquer tamanho de letra, o logo do topo fica inteiro e fora dos botões; as caixas de marcar têm o desenho do app."""
    c = b.new_context(viewport={'width': 360, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.A64&&document.querySelector("body.h136 .lg136 svg")')
    ruim = []
    for w in (320, 360, 412):
        p.set_viewport_size({'width': w, 'height': 700})
        for f in ('', 'atlas-fs1', 'atlas-fs2'):
            r = p.evaluate("""f=>{const H=document.documentElement;H.classList.remove('atlas-fs1','atlas-fs2');if(f)H.classList.add(f);const l=document.querySelector('.lg136 svg').getBoundingClientRect(),b=document.getElementById('apb89').getBoundingClientRect();return [Math.round(l.width),Math.round(b.left-l.right),H.scrollWidth-innerWidth]}""", f)
            if r[0] < 80 or r[1] < 2 or r[2] > 0:
                ruim.append((w, f, r))
    check(not ruim, f'topo: logo inteiro com qualquer letra {ruim}')
    p.evaluate("()=>{document.documentElement.classList.remove('atlas-fs1','atlas-fs2');[...document.querySelectorAll('button')].find(e=>/relatar problema/i.test(e.textContent)).click()}")
    p.wait_for_selector('#a64body input[type=checkbox]:checked')
    r = p.evaluate("()=>{const e=document.querySelector('#a64body input[type=checkbox]:checked'),c=getComputedStyle(e),q=document.createElement('i');q.style.color='var(--accent)';document.body.append(q);return [c.appearance,c.backgroundColor===getComputedStyle(q).color,e.offsetWidth]}")
    check(r[0] == 'none' and r[1] and r[2] >= 22, f'caixa de marcar na cor do app {r}')
    c.close()


def percurso_plano(b):
    """Sem subida nem descida, a altimetria vira uma frase; e, ao gravar, o tempo da meta aparece inteiro em tela estreita."""
    c, p = gravar(b)
    p.set_viewport_size({'width': 320, 'height': 640})
    p.evaluate("""()=>{const M=1/111195,t=Date.now()-864e5,f=(id,z)=>{const L=[];for(let i=0;i<=400;i++)L.push([-29.68+i*6*M,-53.8,t+i*2000,z(i)]);const a=A64.buildAct(L,{sport:'run',name:id,src:'gps'});a.start=a.start.replace(/T\\d\\d/,id==='plana'?'T06':'T18');mutate(s=>{s.act64=A64.base64(s);s.act64.acts.push(a)});return a.id};window.__p=f('plana',()=>20);window.__m=f('morro',i=>20+i/10)}""")
    p.evaluate("()=>{A64.resetNav();A64.detail(__p)}")
    r = [p.locator('#a64body .a64-elev').count(), p.locator('#a64body .pl198').all_inner_texts()]
    check(r == [0, ['Percurso plano, a 20 m de altitude.']], f'altimetria: percurso plano vira uma frase {r}')
    p.evaluate("()=>{A64.resetNav();A64.detail(__m)}")
    check(p.locator('#a64body .a64-elev').count() == 1 and p.locator('#a64body .pl198').count() == 0, 'altimetria: com subida, o desenho continua')
    p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    until(p, "document.getElementById('ms184')")
    p.select_option('#ms184', label='3 km')
    until(p, "document.getElementById('ms190')")
    r = p.evaluate("()=>{const e=document.getElementById('ms190'),d=document.getElementById('a64dlg');return [e.offsetWidth,d.scrollWidth<=d.clientWidth]}")
    check(r[0] >= 190 and r[1], f'meta: o tempo e o ritmo cabem no campo em 320 px {r}')
    c.close()


def menu_nas_outras_cores(b):
    """Fora do Impacto, o menu segue a cor escolhida, alinhado; no escuro, a seção aberta não fica mais apagada que as outras."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89&&window.NAV90')
    for bg, modo in (('menta', 'light'), ('grafite', 'dark'), ('impacto', 'dark')):
        p.evaluate("([bg,mode])=>{R89.setLook({bg,mode,cor:'auto',cen:'limpo'});document.getElementById('ap89').close()}", [bg, modo])
        p.locator('#atlas-menu-btn').click()
        p.wait_for_selector('.atlas-menu-item .i186')
        r = p.evaluate("""()=>{const v=k=>{const e=document.createElement('i');e.style.color=`var(${k})`;document.body.append(e);const x=getComputedStyle(e).color;e.remove();return x},B=[...document.querySelectorAll('.atlas-menu-item')].filter(e=>e.querySelector('.i186')),x=B.map(e=>Math.round(e.querySelector('.i186').getBoundingClientRect().left));
          return {fundo:getComputedStyle(document.getElementById('atlas-overlay')).backgroundColor===v('--mr-bg'),painel:getComputedStyle(document.querySelector('.atlas-panel')).backgroundColor===v('--mr-paper'),reto:x.length>4&&new Set(x).size===1,meio:B.every(e=>{const a=e.getBoundingClientRect(),i=e.querySelector('.i186').getBoundingClientRect();return Math.abs(a.top+a.bottom-i.top-i.bottom)<4})}}""")
        check(all(r.values()), f'menu em {bg}/{modo}: cor do tema e ícones alinhados {r}')
        p.keyboard.press('Escape')
        p.wait_for_selector('#atlas-overlay', state='hidden')
    p.evaluate("()=>{R89.setLook({bg:'grafite',mode:'dark',cor:'auto'});document.getElementById('ap89').close()}")
    r = p.evaluate("""()=>{const l=e=>{const [r,g,b]=getComputedStyle(e).color.match(/[\\d.]+/g).map(Number);return .3*r+.6*g+.1*b},B=[...document.querySelectorAll('#nav90 button,nav button.nav90')],a=B.find(e=>e.getAttribute('aria-current')==='page'),o=B.find(e=>/Treinos/.test(e.textContent));return [l(a),l(o)]}""")
    check(r[0] >= r[1] - 8, f'grafite no escuro: a seção aberta não fica mais apagada {r}')
    c.close()


def telas_vazias(b):
    """Antes da primeira atividade, as telas convidam em vez de mostrar zeros, e nenhuma termina sem um próximo passo."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "window.A64&&window.NAV90&&document.getElementById('act64')")
    p.evaluate("()=>{mutate(s=>{s.prof84={mods:[{sp:'run',lvl:'ini',obj:Object.keys(MOD84.objs('run'))[0]}],at:today()}});NAV90.go('inicio')}")
    p.locator('#sg101 button', has_text='Atividades').click()
    r = p.evaluate("()=>[document.getElementById('act64').classList.contains('nv300'),document.getElementById('a64week').offsetHeight,document.getElementById('a64sub').textContent]")
    check(r[0] and r[1] == 0 and 'primeira atividade' in r[2] and '—' not in r[2], f'atividades vazias: convite sem zeros {r}')
    p.evaluate("()=>{WO69.hub();document.querySelector('[data-a69=pick]').click()}")
    p.wait_for_selector('.dw69 label')
    r = p.evaluate("()=>{const L=[...document.querySelectorAll('.dw69 label')].map(e=>e.getBoundingClientRect());return [new Set(L.map(x=>Math.round(x.top))).size,new Set(L.map(x=>Math.round(x.width))).size]}")
    check(r == [2, 1], f'plano: os dias da semana ficam em duas linhas iguais {r}')
    p.evaluate("()=>{WO69.hub();[...document.querySelectorAll('#a64body button')].find(e=>/Previsões de prova/.test(e.textContent)).click()}")
    p.locator('#a64body button', has_text='Gravar com GPS').click()
    until(p, "document.getElementById('a64title').textContent==='Nova atividade'")
    p.evaluate("()=>{const d=new Date(),n=[];d.setHours(6,0,0,0);for(let i=0;i<=360;i++)n.push([-29.68+i*.0001,-53.8,d.getTime()+i*5000,20]);A64.saveAct(A64.buildAct(n,{sport:'run',src:'gps'}));document.getElementById('a64dlg').close();render()}")
    r = p.evaluate("()=>[document.getElementById('act64').classList.contains('nv300'),document.getElementById('a64week').hidden]")
    check(r == [False, False], f'atividades: com um treino, a semana volta {r}')
    c.close()


def cronometro_com_anel(b):
    """Nos esportes sem GPS, o cronômetro mostra o ícone do esporte e o anel do minuto, e os botões cabem na tela em pé e deitada."""
    c = b.new_context(viewport={'width': 360, 'height': 640}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.TMR157&&window.MR88')
    p.evaluate("()=>{TMR157.start('ibike');TMR157.T.t0-=30000}")
    until(p, "/^0:3/.test(document.getElementById('tm131t').textContent)&&+document.getElementById('an310').style.strokeDashoffset<=30")
    r = p.evaluate("()=>{const b=document.querySelector('.an310').getBoundingClientRect(),t=document.getElementById('tm131t').getBoundingClientRect();return [!!document.querySelector('.an310 i svg.i88 path'),t.left>b.left+8&&t.right<b.right-8,MR88.ICON['🚲']!==MR88.ICON['🏃']]}")
    check(r == [True, True, True], f'cronômetro: ícone e tempo dentro do anel {r}')
    cabe = "()=>[...document.querySelectorAll('.tm131 button')].every(b=>{const r=b.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.right<=innerWidth})"
    a = p.evaluate(cabe)
    p.set_viewport_size({'width': 740, 'height': 360})
    p.wait_for_timeout(200)
    check(a and p.evaluate(cabe), 'cronômetro: Pausar e Concluir cabem em pé e deitado')
    p.locator('.tm131 [data-c84=pause]').click()
    p.wait_for_selector('.pa310')
    x = p.evaluate("()=>document.getElementById('an310').style.strokeDashoffset")
    p.wait_for_timeout(1300)
    check(x == p.evaluate("()=>document.getElementById('an310').style.strokeDashoffset"), 'cronômetro: em pausa, o anel para')
    c.close()


def anel_das_etapas(b):
    """Nos rounds, o anel esvazia com o tempo da etapa e tudo cabe na tela; “Faça agora” usa a cor da Aparência; “Escolher foto” cabe na prévia."""
    c = b.new_context(viewport={'width': 360, 'height': 640}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.TMR157&&window.VER157&&window.FOTO92')
    p.evaluate("()=>{TMR157.start('fight',[3,180,60]);TMR157.T.t0-=100000}")
    until(p, "document.getElementById('v157')?.dataset.f==='on'")
    r = p.evaluate("""()=>{const b=document.querySelector('.an311').getBoundingClientRect(),t=document.getElementById('q157').getBoundingClientRect(),[m,s]=document.getElementById('q157').textContent.split(':').map(Number);
      return [Math.abs(+document.getElementById('an310').style.strokeDashoffset-60*(1-(m*60+s)/180))<1.5,t.left>b.left+8&&t.right<b.right-8,[...document.querySelectorAll('.tm131 button')].every(x=>x.getBoundingClientRect().bottom<=innerHeight)]}""")
    check(r == [True, True, True], f'rounds: o anel acompanha o tempo que falta e tudo cabe {r}')
    p.evaluate("()=>{const d=document.getElementById('a64dlg');d.close();R89.setLook({bg:'menta',mode:'light',cor:'auto'});document.getElementById('ap89').close()}")
    r = p.evaluate("()=>{const e=document.createElement('dialog');e.id='pl97';e.className='work';document.body.append(e);const x=getComputedStyle(e).backgroundColor;e.remove();return x}")
    check(r == 'rgb(14, 90, 65)', f'força guiada: a cor segue a Aparência {r}')
    c.close()


def resumo_sem_trajeto(b):
    """Sem trajeto, o resumo destaca o número principal com o ícone do esporte; com trajeto, continua igual."""
    c = b.new_context(viewport={'width': 320, 'height': 640}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.TMR157')
    p.evaluate("()=>{TMR157.start('swim');TMR157.T.t0-=2700000;document.querySelector('.tm131 [data-c84=end]').click();document.getElementById('tmr84d').value='1000';[...document.querySelectorAll('#a64dlg button')].find(b=>b.textContent.trim()==='Salvar').click()}")
    p.wait_for_selector('.he312 .ic312')
    r = p.evaluate("()=>{const s=document.querySelector('.he312'),b=s.querySelector('b'),i=s.querySelector('.ic312').getBoundingClientRect(),g=document.createRange();g.selectNodeContents(b);const q=g.getBoundingClientRect();return [b.textContent,parseFloat(getComputedStyle(b).fontSize)>40,q.right<=i.left||q.top>=i.bottom,s.scrollWidth<=s.clientWidth]}")
    check(r == ['1.000 m', True, True, True], f'sem trajeto: número grande ao lado do ícone {r}')
    p.evaluate("()=>{const n=[],d=Date.now()-9e6;for(let i=0;i<=360;i++)n.push([-29.68+i*.0001,-53.8,d+i*5000,20]);const a=A64.buildAct(n,{sport:'run',src:'gps'});A64.saveAct(a);A64.resetNav();A64.detail(a.id)}")
    p.wait_for_selector('#a64body .a64-stats')
    check(p.locator('.he312').count() == 0, 'com trajeto: o resumo continua com o mapa e sem a faixa')
    c.close()


def pagina_do_link(b):
    """A página de quem recebe um link tem o logo e as cores do app; com link incompleto, não manda voltar nem fala de um treino que não existe."""
    cod = base64.urlsafe_b64encode(json.dumps([1, 'Tiros de terça', 0, [[0, 0, 600], [3, 0, 300]]]).encode()).decode().rstrip('=')
    c = b.new_context(viewport={'width': 320, 'height': 640}, service_workers='block')
    p = goto(c, PUB + 'treino.html#t=' + cod)
    r = p.evaluate("()=>[getComputedStyle(document.body).backgroundColor,[...document.querySelectorAll('.g svg')].every(s=>s.getBoundingClientRect().width>30),document.documentElement.scrollWidth<=innerWidth,document.getElementById('k').hidden]")
    check(r == ['rgb(27, 6, 69)', True, True, False], f'página do link: logo e cores do app {r}')
    p.evaluate("()=>{location.hash='t=quebrado0000'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(p.locator('.n:visible').count() == 0 and p.locator('#i').is_visible(), 'página do link: incompleto mostra só o que serve')
    p.evaluate("c=>{location.hash='t='+c}", cod)
    until(p, "document.getElementById('t').textContent==='Tiros de terça'&&!document.getElementById('k').hidden")
    c.close()


def parciais(b):
    """Nas parciais, o km mais rápido aparece marcado, também para o leitor de tela; com todos iguais, nenhum é marcado."""
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64')
    r = p.evaluate("""()=>{let T=1.7e12;const ver=S=>{T+=864e5;const a={...A64.buildAct([[-29.68,-53.8,T,50,5],[-29.65,-53.8,T+1e6,50,5]],{sport:'run',src:'gps'}),splits:S};A64.saveAct(a);A64.resetNav();A64.detail(a.id);const B=document.getElementById('a64body');
        return {marca:[...B.querySelectorAll('.a64-split')].map(x=>x.classList.contains('top315')),frase:B.querySelector('.rp315')?.textContent||'',lido:B.querySelector('.top315')?.getAttribute('aria-label')||'',titulo:[...B.querySelectorAll('h3')].map(x=>x.textContent).find(x=>x.startsWith('Parciais'))}};
      return [ver([330,301,340]),ver([330,330]),ver([330])]}""")
    check(r[0]['marca'] == [False, True, False] and r[0]['frase'] == 'Mais rápido: km 2' and 'o mais rápido' in r[0]['lido'], f'parciais: o km mais rápido fica marcado {r[0]}')
    check(r[0]['titulo'] == 'Parciais por km em min/km', f'parciais: a unidade aparece no título {r[0]}')
    check(not any(x['frase'] or any(x['marca']) for x in r[1:]), f'parciais: sem diferença, nenhum km é marcado {r[1:]}')
    c.close()


def letra_grande_inteira(b):
    """Em 320 px com a letra maior, as palavras não partem no meio e a unidade fica na linha do número."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.TMR157&&window.atlasShell')
    p.evaluate("""()=>{document.documentElement.classList.add('atlas-fs2');mutate(s=>{s.prof84={mods:[{sp:'workout',lvl:'ama',obj:Object.keys(MOD84.objs('workout'))[0]}],at:today()};s.act64=A64.base64(s);s.act64.acts=[{id:'r1',sport:'ride',name:'Pedal',start:shift(today(),-2)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:125000,moving:3600,elapsed:3600,gain:300,splits:[],best:{}}]});
      const k=createSheet33('Treino A','');addItem33(k,'Agachamento',3,10);for(const [d,kg] of [[-20,200],[-6,1250]])logWorkout54(shift(today(),d),'Treino A',[{name:'Agachamento',sets:[1,2,3].map(()=>({reps:10,kg10:kg}))}]);
      window.linhas316=(e,t)=>{const w=document.createTreeWalker(e,4);let n;while(n=w.nextNode()){const i=n.data.indexOf(t);if(i<0)continue;const g=document.createRange();g.setStart(n,i);g.setEnd(n,i+t.length);const q=[...g.getClientRects()].filter(r=>r.width);return new Set(q.map(r=>Math.round(r.top))).size}return 0}}""")
    r = p.evaluate("""()=>{A64.detail('r1');const h=document.querySelector('#a64body .he312'),b=h.querySelector('b'),g=document.createRange();g.selectNodeContents(b);const n=g.getBoundingClientRect(),i=h.querySelector('.ic312').getBoundingClientRect(),H=h.getBoundingClientRect();
      return {linhas:linhas316(b,b.textContent),livre:n.right<=i.left,dentro:[...h.querySelectorAll('b')].every(x=>{g.selectNodeContents(x);return g.getBoundingClientRect().right<=H.right-8})}}""")
    check(r == {'linhas': 1, 'livre': True, 'dentro': True}, f'letra grande: a distância fica em uma linha, sem encostar no ícone nem na borda {r}')
    r = p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());TMR157.start('workout');const B=[...document.querySelectorAll('#a64body button')].filter(b=>/Concluir|Pausar/.test(b.textContent));return B.map(b=>linhas316(b,b.textContent.trim()))}")
    check(r == [1, 1], f'letra grande: Pausar e Concluir inteiros {r}')
    r = p.evaluate("()=>{A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.evol\"]').click()}")
    until(p, "document.querySelector('#cg145 [data-g145]')?.offsetHeight")
    r = p.evaluate("()=>linhas316(document.getElementById('cg145'),'Agachamento')")
    check(r == 1, f'letra grande: o nome do exercício não parte no meio {r}')
    p.evaluate("()=>atlasShell.tool(document.getElementById('panel34'))")
    p.wait_for_timeout(400)
    r = p.evaluate("()=>{[...document.querySelectorAll('#panel34 button')].find(b=>b.textContent.trim()==='Feita').click();const d=document.getElementById('des138');return {palavra:linhas316(d,'Descanso'),linha:new Set([...d.querySelectorAll('button')].map(b=>Math.round(b.getBoundingClientRect().top))).size,alto:[...d.querySelectorAll('button')].every(b=>b.offsetHeight>=44)}}")
    check(r == {'palavra': 1, 'linha': 1, 'alto': True}, f'letra grande: barra do descanso em uma linha {r}')
    c.close()


def cartao_da_prova(b):
    """O selo da inscrição usa a largura do texto, com a letra maior a data fica em cima, e a janela de divulgar segue o tema."""
    c = b.new_context(viewport={'width': 320, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.NAV90&&window.R89')
    p.evaluate("()=>NAV90.go('provas')")
    p.evaluate("()=>[...document.querySelectorAll('main button')].find(x=>x.textContent.trim()==='Todas'&&x.checkVisibility())?.click()")
    until(p, "document.querySelector('.rc81 .rcs81')?.offsetHeight&&document.querySelector('.rc81 .rcic81 .i88')")
    r = p.evaluate("""()=>{const C=[...document.querySelectorAll('.rc81')].filter(x=>x.offsetHeight&&x.querySelector('.rcs81')),B=e=>e.getBoundingClientRect(),c=C[0],s=c.querySelector('summary'),i=B(c.querySelector('.rcic81 .i88')),k=B(c.querySelector('.rcic81'));
      return {linha:C.every(x=>{const q=x.querySelector('.rcs81');return B(q).left===B(x.querySelector('.rcp81')).left}),toque:s.offsetHeight>=44,largo:B(s.querySelector('.rcp81')).width===B(s).width,centro:Math.abs(i.left+i.width/2-k.left-k.width/2)<1.5}}""")
    check(all(r.values()), f'cartão da prova: preço e selo com a largura toda, ícone no centro {r}')
    r = p.evaluate("""()=>{document.documentElement.classList.add('atlas-fs2');const B=e=>e.getBoundingClientRect(),C=[...document.querySelectorAll('.rc81')].filter(x=>x.offsetHeight);
      return {cima:C.every(x=>B(x.querySelector('.rcd81')).bottom<=B(x.querySelector('.rcb81')).top+1),dentro:C.every(x=>[...x.querySelectorAll('button,.rcn81,summary')].filter(e=>e.offsetHeight).every(e=>B(e).right<=B(x).right+1&&B(e).left>=B(x).left-1))}}""")
    check(all(r.values()), f'cartão da prova: letra maior com a data em cima e tudo dentro {r}')
    p.emulate_media(color_scheme='dark')
    r = p.evaluate("""()=>{document.documentElement.classList.remove('atlas-fs2');return ['impacto','menta'].map(bg=>{R89.setLook({bg,mode:'dark',cor:'auto'});document.getElementById('ap89').close();[...document.querySelectorAll('main button')].find(b=>/Divulgar uma prova/.test(b.textContent)).click();const d=document.getElementById('dv81'),x=getComputedStyle(d).backgroundColor;d.close();return x})}""")
    check('rgb(29, 34, 40)' not in r and r[0] != r[1], f'divulgar prova: a janela segue o tema {r}')
    c.close()


def foto_deitada(b):
    """Dados na foto com o celular deitado: a prévia aparece grande e nada fica por cima dos controles."""
    c = b.new_context(viewport={'width': 740, 'height': 340}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.FOTO92')
    p.evaluate("""()=>{const P=[];for(let i=0;i<=1200;i++)P.push([-29.68+i*3/111320,-53.8+Math.sin(i/200)/200,1.7e12+i*1000,50,5]);const a=A64.buildAct(P,{sport:'run',src:'gps'});A64.saveAct(a);A64.detail(a.id);[...document.querySelectorAll('button')].find(b=>/Colocar os dados na foto/.test(b.textContent)).click()}""")
    until(p, "document.querySelector('#fo92[open] #fc92')?.offsetHeight&&document.querySelector('#fo92 .tb92 .i88')")
    M = """()=>{const B=s=>document.querySelector('#fo92 '+s).getBoundingClientRect(),f=B('#fc92'),e=B('#fe92'),k=B('.ct92'),g=B('.go92');return {foto:Math.round(f.height),lado:f.right<=k.left+1,livre:e.right<=k.left+1||e.bottom<=k.top+1,cabe:g.bottom<=innerHeight&&f.bottom<=innerHeight&&k.bottom<=g.top}}"""
    r = p.evaluate(M)
    check(r['foto'] >= 220 and r['lado'] and r['livre'] and r['cabe'], f'foto deitada: prévia ao lado dos controles {r}')
    p.set_viewport_size({'width': 360, 'height': 740})
    r = p.evaluate(M)
    check(r['foto'] >= 200 and not r['lado'] and r['livre'] and r['cabe'], f'foto em pé: continua em cima dos controles {r}')
    c.close()


def aceite_na_marca(b):
    """O aceite abre no título, com o logo e o texto inteiros; no tour, o texto some aos poucos acima dos botões."""
    c = b.new_context(viewport={'width': 320, 'height': 600}, service_workers='block')
    p = goto(c, SAUDE)
    p.wait_for_selector('#atlas-overlay h1')
    r = p.evaluate("""async()=>{await document.fonts.ready;const o=document.getElementById('atlas-overlay'),m=o.querySelector('.atlas-brand'),h=o.querySelector('h1');
      return {foco:document.activeElement===h,semContorno:getComputedStyle(h).outlineStyle==='none',letra:/Saira MR/.test(getComputedStyle(h).fontFamily)&&document.fonts.check('700 26px "Saira MR"'),logo:/data:image/.test(getComputedStyle(m).backgroundImage)&&m.offsetHeight>=30,nome:m.textContent==='RUN by MR',caixas:o.querySelectorAll('input[type=checkbox]:not(:checked)').length===3}}""")
    check(all(r.values()), f'aceite: abre no título, com o logo e sem marcar nada {r}')
    p.keyboard.press('Tab')
    check(p.evaluate("document.activeElement.classList.contains('atlas-link')"), 'aceite: o Tab segue do título para a política')
    begin(p)
    until(p, 'window.TOUR170')
    p.evaluate("()=>TOUR170.abre()")
    r = p.evaluate("()=>{const x=getComputedStyle(document.querySelector('#tour170 .b170'),'::before');return [parseFloat(x.height),x.pointerEvents,/gradient/.test(x.backgroundImage)]}")
    check(r == [28, 'none', True], f'tour: o texto some aos poucos sem atrapalhar o toque {r}')
    c.close()


def relogio_e_pausa(b):
    """Depois de 1 hora o relógio continua mostrando os segundos, cabe na tela, e a gravação pausada fica evidente."""
    c = b.new_context(viewport={'width': 320, 'height': 600}, service_workers='block', permissions=['geolocation'], geolocation={'latitude': -29.68, 'longitude': -53.8})
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.TMR157&&window.R89')
    p.evaluate("""()=>{document.documentElement.classList.add('atlas-fs2');window.cabe320=(e,d)=>{const g=document.createRange();g.selectNodeContents(e);const q=g.getBoundingClientRect(),b=d.getBoundingClientRect();return q.left>=b.left-1&&q.right<=b.right+1&&g.getClientRects().length===1};
      A64.startRec('run','');const r=A64.state(),t=Date.now()-36605000;r.t0=t;for(let i=0;i<300;i++)A64.feed([-29.68+i*3/111320,-53.8,t+i*1000,50,5]);A64.draw()}""")
    r = p.evaluate("()=>{const e=document.getElementById('a64t');return [e.textContent.replace(/\\d$/,'x'),cabe320(e,document.getElementById('a64body')),getComputedStyle(document.getElementById('a64d')).color]}")
    check(r[0] == '10:10:0x' and r[1], f'relógio: 10 horas de gravação com os segundos, sem sair da tela {r}')
    p.evaluate("()=>{A64.pauseRec();A64.draw()}")
    q = p.evaluate("()=>{const g=getComputedStyle(document.getElementById('a64gps'));return [getComputedStyle(document.getElementById('a64d')).color,g.backgroundColor,document.getElementById('a64gps').textContent]}")
    k = p.evaluate("()=>{const s=document.createElement('style');s.textContent='.a64-ctl button{font-family:DejaVu Sans,Verdana,sans-serif!important}';document.head.append(s);const d=document.getElementById('a64body').getBoundingClientRect();return [...document.querySelectorAll('.a64-ctl button')].filter(b=>b.offsetHeight).every(b=>b.getBoundingClientRect().right<=d.right+1&&b.scrollWidth<=b.clientWidth+1)}")
    check(k, 'pausa: Continuar e Concluir dentro da margem com a letra maior, até em fonte larga')
    check(q[0] != r[2] and q[1] == 'rgb(255, 79, 163)' and q[2] == 'Pausado', f'pausa: número sem a cor e aviso em destaque {q}')
    p.evaluate("()=>{A64.pauseRec();A64.draw()}")
    check(p.evaluate("()=>getComputedStyle(document.getElementById('a64d')).color") == r[2], 'pausa: ao continuar, a cor volta')
    p.evaluate("()=>{A64.finishRec();A64.resetNav();document.querySelectorAll('dialog[open]').forEach(d=>d.close());TMR157.start('workout');TMR157.T.t0-=4205000}")
    until(p, "/^1:10:\\d\\d$/.test(document.getElementById('tm131t')?.textContent)")
    check(p.evaluate("()=>cabe320(document.getElementById('tm131t'),document.querySelector('.an310'))"), 'cronômetro: 1:10:05 cabe dentro do anel')
    c.close()


def grade_ferramentas(b):
    """Ferramentas: nome sem palavra partida até em fonte larga, um ícone para cada uma, e abas dentro da pílula."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.NAV90&&window.A64')
    abre = "()=>{NAV90.go('treinos');document.querySelector('#sg101 [data-s101=\"treinos.ferr\"]').click()}"
    p.evaluate(abre)
    until(p, "document.querySelectorAll('#atlas-tools .atlas-tico .i88').length>=4")
    i = p.evaluate("()=>[...document.querySelectorAll('#atlas-tools .atlas-tbtn')].filter(x=>x.offsetWidth).map(x=>x.querySelector('.atlas-tico').innerHTML)")
    check(len(i) >= 4 and len(set(i)) == len(i), f'ferramentas: cada uma com o seu ícone ({len(set(i))} de {len(i)})')
    # Uma palavra partida ocupa mais de uma linha: o trecho dela tem mais de um retângulo.
    parte = """()=>{const r=[];document.querySelectorAll('#atlas-tools .atlas-tname').forEach(e=>{if(!e.offsetWidth)return;const n=e.firstChild;for(const m of n.data.matchAll(/\\S+/g)){const g=document.createRange();g.setStart(n,m.index);g.setEnd(n,m.index+m[0].length);if(new Set([...g.getClientRects()].map(q=>Math.round(q.top))).size>1)r.push(m[0])}if(e.scrollWidth>e.clientWidth+1)r.push(n.data)});return r}"""
    abas = """()=>{const s=document.querySelector('#sg101 .se101'),q=s.getBoundingClientRect(),r=[];s.querySelectorAll('button').forEach(d=>{const b=d.getBoundingClientRect(),g=document.createRange();g.selectNodeContents(d);const x=g.getBoundingClientRect();if(b.right>q.right+.5||b.left<q.left-.5||x.left<b.left-.5||x.right>b.right+.5)r.push(d.textContent)});return r}"""
    for largura, fs2, fonte in ((320, False, ''), (320, False, 'DejaVu Sans'), (360, False, 'DejaVu Sans'), (320, True, ''), (320, True, 'DejaVu Sans')):
        p.set_viewport_size({'width': largura, 'height': 700})
        p.evaluate("([g,f])=>{document.documentElement.classList.toggle('atlas-fs2',g);document.getElementById('zz321')?.remove();if(f){const s=document.createElement('style');s.id='zz321';s.textContent=`body *{font-family:'${f}',Verdana,sans-serif!important}`;document.head.append(s)}}", [fs2, fonte])
        p.evaluate(abre)
        nome = f'{largura} px{", letra grande" if fs2 else ""}{", fonte larga" if fonte else ""}'
        r = p.evaluate(parte)
        check(not r, f'ferramentas: nenhum nome partido ({nome}) {r}')
        for tela in ('treinos', 'voce'):
            p.evaluate('t=>NAV90.go(t)', tela)
            r = p.evaluate(abas)
            check(not r, f'abas de {tela}: todas dentro da pílula ({nome}) {r}')
    c.close()


def anel_descanso(b):
    """Cronômetro de descanso: o anel esvazia com o tempo, o tempo escolhido fica marcado e só aparecem os botões que servem."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "window.NAV90&&document.getElementById('rg322')")
    p.evaluate("()=>{document.documentElement.classList.add('atlas-fs2');NAV90.go('treinos');document.querySelector('#sg101 [data-s101=\"treinos.ferr\"]').click();[...document.querySelectorAll('#atlas-tools .atlas-tbtn')].find(x=>/descanso/.test(x.textContent)).click()}")
    vis = lambda: p.evaluate("()=>['restGo35','restSec35','mais322','restStop35'].map(i=>!!document.getElementById(i).offsetWidth)")
    anel = lambda: p.evaluate("()=>Math.round(parseFloat(document.getElementById('rg322').style.strokeDashoffset))")
    marcado = lambda: p.evaluate("()=>[...document.querySelectorAll('#panel35 [data-sec35][aria-pressed=true]')].map(x=>+x.dataset.sec35)")
    check(vis() == [True, True, False, False] and p.inner_text('#rest35') == '1:30', f'descanso: parado mostra o tempo que vai contar e só Iniciar {vis()}')
    p.fill('#restSec35', '45')
    check(p.inner_text('#rest35') == '0:45', 'descanso: o número acompanha o tempo digitado')
    p.fill('#restSec35', '3')
    p.click('#restGo35')
    check('entre 5 e 900' in p.inner_text('#restStatus35') and vis()[0] and not marcado(), 'descanso: tempo inválido avisa e não começa')
    p.click('#panel35 [data-sec35="60"]')
    check(vis() == [False, False, True, True] and marcado() == [60] and anel() <= 2, f'descanso: contando, só +30 s e Parar, com 1 min marcado {vis()} {marcado()} {anel()}')
    p.evaluate('()=>{rest35.end-=30000;tick35()}')
    check(29 <= anel() <= 32, f'descanso: na metade do tempo, metade do anel {anel()}')
    p.click('#mais322')
    check(18 <= anel() <= 22 and marcado() == [60] and p.inner_text('#rest35') in ('1:00', '0:59', '0:58'), f'descanso: +30 s soma ao total e o anel volta um pouco {anel()} {p.inner_text("#rest35")}')
    cabe = p.evaluate("()=>{const a=document.querySelector('.rg322').getBoundingClientRect(),g=document.createRange();g.selectNodeContents(document.getElementById('rest35'));const n=g.getBoundingClientRect();return n.left>a.left+a.width*.08&&n.right<a.right-a.width*.08}")
    check(cabe, 'descanso: na letra grande o número cabe dentro do anel')
    p.focus('#restStop35')
    p.click('#restStop35')
    check(vis() == [True, True, False, False] and not marcado() and p.evaluate("document.activeElement.id") == 'restGo35', 'descanso: ao parar, o foco vai para Iniciar')
    p.click('#panel35 [data-sec35="30"]')
    p.evaluate('()=>{rest35.end=Date.now()-1;tick35()}')
    check('concluído' in p.inner_text('#restStatus35') and p.inner_text('#rest35') == '0:00' and vis()[0], 'descanso: no fim, avisa e oferece começar de novo')
    c.close()


def series_em_linha(b):
    """Treino do dia: cada série em uma linha, os títulos só no alto do exercício, e a barra acompanha as séries feitas."""
    c = b.new_context(viewport={'width': 320, 'height': 760}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "window.NAV90&&document.getElementById('des138')&&window.createSheet33!==0")
    p.evaluate("()=>{const k=createSheet33('Treino A','');addItem33(k,'Agachamento',3,10);addItem33(k,'Prancha',2,40);NAV90.go('treinos');document.querySelector('#sg101 [data-s101=\"treinos.ferr\"]').click();[...document.querySelectorAll('#atlas-tools .atlas-tbtn')].find(x=>/Treino do dia/.test(x.textContent)).click();const s=$('sheet34');s.value=[...s.options].find(x=>x.textContent.includes('Treino A')).value;s.dispatchEvent(new Event('change',{bubbles:true}))}")
    p.fill('#form34 [data-k=kg][data-ex="0"][data-set="0"]', '102,5')
    med = """()=>[...document.querySelectorAll('#form34 .set34')].map(l=>{const f=l.closest('.ex34').getBoundingClientRect(),q=[...l.querySelectorAll('input,[data-rest]')].map(e=>e.getBoundingClientRect()),i=[...l.querySelectorAll('input')];
      return {linha:q.every(r=>Math.abs(r.bottom-q[0].bottom)<=2),dentro:q.every((r,k)=>r.right<=f.right&&(!k||r.left>=q[k-1].right)),cabe:i.every(e=>e.scrollWidth<=e.clientWidth+1),toque:q.every(r=>r.height>=44&&r.width>=44),titulo:parseFloat(getComputedStyle(l.querySelector('label')).fontSize)>0,nome:i.every(e=>/série \\d+ de/.test(e.getAttribute('aria-label')))}})"""
    for g, larga in ((False, False), (True, False), (False, True), (True, True)):  # a fonte do sistema muda de um celular para outro
        p.evaluate("([g,l])=>{document.documentElement.classList.toggle('atlas-fs2',g);document.getElementById('zz323')?.remove();if(l){const s=document.createElement('style');s.id='zz323';s.textContent=`body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}`;document.head.append(s)}}", [g, larga])
        r = p.evaluate(med)
        nome = ('letra grande' if g else 'letra normal') + (', fonte larga' if larga else '')
        check(len(r) == 5 and all(x['linha'] and x['dentro'] and x['cabe'] and x['toque'] for x in r), f'séries: uma linha por série, com 102,5 kg cabendo ({nome}) {r}')
        check([x['titulo'] for x in r] == [True, False, False, True, False] and all(x['nome'] for x in r), f'séries: título só na primeira, e o leitor de tela continua dizendo qual é cada campo ({nome})')
    barra = lambda: float(p.evaluate("()=>document.getElementById('and149').style.getPropertyValue('--p323')"))
    fim = lambda: p.evaluate("()=>[...document.querySelectorAll('#form34 legend')].map(e=>getComputedStyle(e,'::before').content.includes('✓'))")
    p.click('#form34 .ex34:nth-of-type(1) .set34:nth-of-type(1) [data-rest]')
    until(p, "document.getElementById('and149').style.getPropertyValue('--p323')==='0.2'")  # o andamento é gravado um instante depois do toque
    check(abs(barra() - .2) < .01 and fim() == [False, False], f'séries: 1 de 5 feita enche um quinto da barra {barra()} {fim()}')
    check(float(p.evaluate("()=>document.getElementById('des138').style.getPropertyValue('--r323')")) > .9, 'séries: o aviso de descanso começa cheio')
    for n in (1, 2):
        p.evaluate("n=>document.querySelectorAll('#form34 [data-rest]')[n].click()", n)
    until(p, "document.getElementById('and149').style.getPropertyValue('--p323')==='0.6'")
    check(abs(barra() - .6) < .01 and fim() == [True, False], f'séries: exercício completo ganha o ✓ no nome {barra()} {fim()}')
    c.close()


def calculadora_ritmo(b):
    """Calculadora: tempo com segundos, resultado na hora, distâncias de prova a um toque e o mesmo ritmo em outras distâncias."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "window.atlasShell?.tool&&document.getElementById('rs324')")
    p.evaluate("()=>{atlasShell.tool($('specific4').closest('details'));const s=$('hMode4');s.value='Corrida';s.dispatchEvent(new Event('change',{bubbles:true}))}")
    p.click('[data-d324="5"]')
    p.fill('#t324m', '28')
    p.fill('#t324s', '45')
    t = lambda: p.inner_text('#rs324')
    check('5:45 min/km' in t() and '10,43 km/h' in t() and p.evaluate("document.activeElement.id") == 't324s', f'calculadora: 5 km em 28:45 {t()!r}')
    lista = lambda: p.evaluate("()=>[...document.querySelectorAll('#rs324 li b')].map(x=>x.textContent)")
    check(lista() == ['5:45', '28:45', '57:30', '2:01:19', '4:02:37'], f'calculadora: mesmo ritmo nas outras distâncias, com a medida oficial da meia e da maratona {lista()}')
    p.click('[data-d324="42.195"]')
    check(p.evaluate("document.activeElement.dataset.d324") == '42.195' and p.get_attribute('[data-d324="42.195"]', 'aria-pressed') == 'true', 'calculadora: o atalho fica marcado e com o foco')
    p.fill('#t324m', '75')
    check('Confira o tempo' in p.inner_text('#specificResult4') and not p.is_visible('#rs324') and p.is_disabled('#hSave4'), 'calculadora: tempo inválido avisa e não mostra resultado velho')
    p.fill('#t324m', '')
    p.fill('#t324s', '')
    check(p.inner_text('#specificResult4') == 'Informe o tempo.', 'calculadora: sem tempo, pede o tempo')
    p.fill('#t324h', '4')
    p.fill('#hDist4', '')
    check('distância' in p.inner_text('#specificResult4'), 'calculadora: sem distância, pede a distância')
    p.fill('#hDist4', '40')
    p.select_option('#hMode4', 'Ciclismo')
    check(t().startswith('10,00 km/h') and lista()[4] == '10:00:00', f'calculadora: na bicicleta, a velocidade vem primeiro {t()!r}')
    p.evaluate("()=>{const s=document.createElement('style');s.textContent=`body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}`;document.head.append(s)}")  # a fonte larga é o pior caso
    for g in (False, True):
        p.evaluate("g=>document.documentElement.classList.toggle('atlas-fs2',g)", g)
        for m in ('Corrida', 'Ciclismo'):
            p.select_option('#hMode4', m)
            r = p.evaluate("()=>{const f=document.getElementById('specific4').getBoundingClientRect();return [...document.querySelectorAll('#specific4 :is(button,input,.hr324 *)')].filter(e=>e.offsetWidth&&(e.getBoundingClientRect().right>f.right+1||e.scrollWidth>e.clientWidth+1&&e.tagName!=='SPAN'&&e.tagName!=='SMALL'&&e.tagName!=='B')).map(e=>e.id||e.textContent)}")
            check(not r, f'calculadora: tudo cabe em 320 px ({m}, letra grande {g}) {r}')
    p.fill('#hDist4', '10')
    p.fill('#t324h', '0')
    p.fill('#t324m', '30')
    p.fill('#t324s', '40')
    p.click('#hSave4')
    check(p.input_value('#f_minutes') == '31' and p.input_value('#f_type') == 'Ciclismo', 'calculadora: preparar registro leva os minutos arredondados')
    c.close()


def anilhas(b):
    """Calculadora de anilhas: o desenho segue a conta, na ordem de montar, e cabe na tela."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "window.atlasShell?.tool&&document.getElementById('an325')")
    p.evaluate("()=>{document.documentElement.classList.add('atlas-fs2');atlasShell.tool($('panel55'))}")
    des = lambda: p.evaluate("()=>[...document.querySelectorAll('#an325 b')].map(x=>x.textContent)")
    txt = lambda: p.inner_text('#plOut55')
    check(des() == ['20'] and txt() == 'Em cada lado: 20 kg', f'anilhas: 60 kg com barra de 20 já vem montado {des()} {txt()!r}')
    p.fill('#plTot55', '102,5')
    check(des() == ['25', '15', '1,25'] and '25 kg + 15 kg + 1,25 kg' in txt(), f'anilhas: a conta e o desenho mudam ao digitar {des()} {txt()!r}')
    h = p.evaluate("()=>[...document.querySelectorAll('#an325 b')].map(x=>x.offsetHeight)")
    check(h == sorted(h, reverse=True) and h[0] > h[-1], f'anilhas: a maior vai primeiro e é a mais alta {h}')
    p.click('[data-p325="-25"]')
    check(p.input_value('#plTot55') == '100' and des() == ['25', '15'], f'anilhas: botão de 2,5 kg {p.input_value("#plTot55")} {des()}')
    p.fill('#plTot55', '20')
    check(des() == [] and txt() == 'Somente a barra.' and p.is_disabled('[data-p325="-25"]'), 'anilhas: só a barra, sem baixar do peso dela')
    p.fill('#plTot55', '10')
    check(not p.is_visible('#an325') and 'maior ou igual' in txt(), f'anilhas: total menor que a barra avisa e tira o desenho {txt()!r}')
    p.fill('#plTot55', '390')
    check(txt() == 'Em cada lado: 7 × 25 kg + 10 kg', f'anilhas: as repetidas aparecem juntas no texto {txt()!r}')
    check(len(des()) == 8 and p.evaluate("()=>{const f=document.getElementById('an325').getBoundingClientRect();return [...document.querySelectorAll('#an325 *')].every(x=>x.getBoundingClientRect().right<=f.right+1)&&[...document.querySelectorAll('#an325 b')].every(x=>x.offsetWidth>=14)}"), f'anilhas: carga alta cabe no desenho {des()}')
    c.close()


def desafios_anel(b):
    """Desafios: anel com o andamento, convites em blocos iguais e nada para fora, também na letra grande com fonte larga."""
    c = b.new_context(viewport={'width': 320, 'height': 900}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 25, 12, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['run','swim','ride'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))};s.act64=A64.base64(s);s.act64.acts=[1,2,3].map(i=>({id:'d'+i,sport:'run',name:'Corrida',start:`2026-12-1${i}T07:00:00`,src:'manual',gear:'',rpe:0,notes:'',dist:10000,moving:3600,elapsed:3600,gain:0,splits:[],best:{}}))});
      CHAL78.join('dist','run',120000,'2026-12');CHAL78.join('days','',3,'2026-12');NAV90.go('treinos');document.querySelector('#sg101 [data-s101^="treinos.desa"]').click()}""")
    until(p, "document.querySelectorAll('#chal78 .co78 .i88').length===document.querySelectorAll('#chal78 .co78 button').length&&document.querySelector('.cbd78 .i88')")
    a = p.evaluate("()=>[...document.querySelectorAll('.cl78w li')].map(l=>[l.querySelector('.cp78').textContent,l.querySelector('.cp78').style.getPropertyValue('--p326'),l.querySelector('[role=progressbar]').getAttribute('aria-valuenow'),l.className])")
    check(a == [['25%', '25', '25', ''], ['✓', '100', '100', 'ok']], f'desafios: o anel acompanha o andamento, e o leitor de tela continua com o valor {a}')
    rt = "[...document.querySelectorAll('.cl78w li')].map(l=>[l.querySelector('.rt357 u')?.style.left||'',l.querySelector('.lr357')?.textContent||''])"
    check(p.evaluate(rt) == [['77.4%', 'Ritmo da meta: 92,9 km até ontem'], ['', '']], f'desafios: o traço marca o ritmo da meta, e some no concluído {p.evaluate(rt)}')
    p.evaluate("CHAL78.join('dist','run',38000,'2026-12');CHAL78.join('dist','run',90000,'2027-01');render()")
    check(p.evaluate(rt)[2][1] == 'No ritmo da meta' and p.inner_text('.cl78w li:last-child .cp78').split() == ['7', 'dias'], 'desafios: diz quem está no ritmo e quantos dias faltam para o de janeiro')
    mede = """()=>{const f=document.getElementById('chal78').getBoundingClientRect(),h=[...document.querySelectorAll('#chal78 .co78 button')],r=[];
      document.querySelectorAll('#chal78 :is(li,li b,li small,li button,.co78 button)').forEach(e=>{const g=document.createRange();g.selectNodeContents(e);const q=g.getBoundingClientRect(),d=e.getBoundingClientRect();if(d.right>f.right+1||q.right>d.right+1||e.matches('small')&&d.width<90)r.push(e.textContent.trim().slice(0,30))});
      return [r,new Set(h.map(e=>Math.round(e.getBoundingClientRect().width))).size,Math.min(...[...document.querySelectorAll('#chal78 [data-leave]')].map(e=>Math.min(e.offsetHeight,e.offsetWidth)))]}"""
    for g, larga in ((False, False), (True, False), (True, True)):
        p.evaluate("([g,l])=>{document.documentElement.classList.toggle('atlas-fs2',g);if(l){const s=document.createElement('style');s.textContent=`body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}`;document.head.append(s)}}", [g, larga])
        r = p.evaluate(mede)
        check(r[0] == [] and r[1] == 1 and r[2] >= 44, f'desafios: blocos iguais e textos dentro (letra grande {g}, fonte larga {larga}) {r}')
    c.close()


def peso_claro(b):
    """Peso: gráfico com valores, datas e meta; barra do ponto de partida até a meta; histórico com a diferença entre medidas."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    poe = """([meta,L])=>{mutate(s=>{s.body71={prof:{h:175,sex:null,by:null},goal:meta,scale:null,list:L.map((g,i)=>({id:'p'+i,at:shift(today(),-10*(L.length-1-i))+'T07:30',g,src:'manual'}))}});NAV90.go('voce');document.querySelector('#sg101 [data-s101="voce.evol"]').click();return document.getElementById('body71').innerText}"""
    t = p.evaluate(poe, [70000, [80000, 78000, 76000, 75000]])
    larg = lambda: p.evaluate("document.querySelector('.bm328 i')?.style.width")
    hoje = p.evaluate("today().split('-').reverse().slice(0,2).join('/')")
    check('80,00' in t and 'Meta\n70,00' in t and hoje in p.inner_text('.ex328'), f'peso: o gráfico diz os valores, a meta e as datas {t!r}')
    check('faltam 5' in t and 40 <= int(larg()[:-1]) <= 60 and 'Ritmo' in p.inner_text('.rt328'), f'peso: a barra vai de onde a pessoa começou até a meta {larg()}')
    until(p, "document.querySelector('#body71 .gl71 .i88')")
    check('🎯' not in p.inner_text('#body71'), 'peso: ícone do app no lugar do emoji')
    for g in (False, True):
        p.evaluate("g=>document.documentElement.classList.toggle('atlas-fs2',g)", g)
        r = p.evaluate("()=>{const f=document.getElementById('body71').getBoundingClientRect();return [...document.querySelectorAll('#body71 *')].filter(e=>e.getBoundingClientRect().right>f.right+1).map(e=>e.className)}")
        check(not r, f'peso: nada sai do cartão (letra grande {g}) {r}')
    p.click('#body71 [data-b71=hist]')
    check(p.input_value('#gl71') == '70' and p.locator('.df328').all_text_contents() == ['Diferença: −1,00', 'Diferença: −2,00', 'Diferença: −2,00'], f"peso: histórico com a diferença para a anterior {p.locator('.df328').all_text_contents()}")
    p.fill('#gl71', '71,5')
    p.click('[data-b71=prof]')
    check(p.evaluate('state.body71.goal') == 71500, 'peso: a meta aceita vírgula')
    p.fill('#gl71', 'abc')
    p.click('[data-b71=prof]')
    check(p.evaluate('state.body71.goal') == 71500 and 'Meta entre' in p.inner_text('#a64msg'), 'peso: meta inválida avisa e não apaga a que existe')
    p.locator('[data-b71=del]').first.click()
    check(p.evaluate('state.body71.list.length') == 4 and p.locator('[data-b71=del]').first.inner_text() == 'Confirmar', 'peso: excluir ainda pede confirmação')
    t = p.evaluate("()=>{document.getElementById('a64dlg').close()}") or p.evaluate(poe, [None, [80000]])
    check(not p.locator('.bm328').count() and not p.locator('.gr328').count() and '80,00' in t, 'peso: com uma medida e sem meta, não inventa gráfico nem barra')
    c.close()


def medalhas_meses(b):
    """Medalhas em três colunas com a mais perto no alto; mês a mês com valores e o mês atual em destaque."""
    semente = """()=>{const a=(i,d,m,s)=>({id:'q'+i,sport:'run',name:'Corrida da manhã',start:shift(today(),-d)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:m,moving:s,elapsed:s,gain:0,splits:[],best:{}});
      mutate(s=>{s.prof84={at:shift(today(),-60),mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]};s.act64=A64.base64(s);s.act64.acts=[a(1,0,10560,3019),a(2,7,13200,3672),a(3,40,8000,2300)]});render()}"""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        erros = []
        p.on('pageerror', lambda e: erros.append(str(e)))
        p.evaluate(semente)
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("()=>{NAV90.go('voce');document.querySelector('#sg101 [data-s101=\"voce.evol\"]').click();document.querySelectorAll('.mm86').forEach(d=>d.open=true)}")
        m = p.evaluate("""()=>{const s=[...document.querySelectorAll('.mm86b>span')],on=s.filter(x=>x.classList.contains('on329')),cor=x=>getComputedStyle(x.querySelector('i')).backgroundColor;
          return {n:s.length,on:on.length,ult:s.at(-1)===on[0],val:s.at(-1).querySelector('em').textContent,zero:s[0].querySelector('em').textContent,dif:cor(s[0])!==cor(s.at(-1)),cabe:s.every(x=>x.querySelector('em').scrollWidth<=x.clientWidth+8)}}""")
        check(m['n'] == 6 and m['on'] == 1 and m['ult'] and m['dif'], f'mês a mês {r}: só o mês atual em destaque {m}')
        check(m['val'] and m['zero'] == '' and m['cabe'], f'mês a mês {r}: valor sobre a coluna, vazio sem número {m}')
        p.evaluate("()=>NAV90.go('inicio')")
        until(p, "document.querySelector('[data-r89=med]')")
        p.evaluate("()=>document.querySelector('[data-r89=med]').click()")
        p.locator('#md89 .px329').wait_for()
        d = p.evaluate("""()=>{const l=[...document.querySelectorAll('#md89 .md89 li')],y=l[0].getBoundingClientRect().top;return {col:l.filter(x=>Math.abs(x.getBoundingClientRect().top-y)<2).length,
          sobra:l.filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent),lado:document.querySelector('#md89').scrollWidth-document.querySelector('#md89').clientWidth,
          perto:document.querySelector('.px329 b').textContent,falta:l.filter(x=>!x.classList.contains('ok'))[0].querySelector('b').textContent}}""")
        check(d['col'] == (2 if fs else 3) or (w == 320 and d['col'] == 2), f'medalhas {r}: colunas {d["col"]}')
        check(not d['sobra'] and d['lado'] <= 1, f'medalhas {r}: nomes inteiros {d}')
        check(d['perto'] == d['falta'], f'medalhas {r}: a do alto é a mais perto {d}')
        p.evaluate("()=>{document.getElementById('md89').close();NAV90.go('inicio')}")
        check(not erros, f'medalhas {r}: sem erro de página {erros}')
        c.close()


def registrar_ritmo(b):
    """Registrar à mão: segundos, ritmo na hora e data em um toque; ações da atividade em lista com ícone."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        abre = "()=>{A64.resetNav();document.getElementById('create').click()}"
        p.evaluate(abre)
        p.select_option('#a64msport', 'run')
        check(not p.is_visible('#rt330'), f'registrar {r}: sem distância e tempo, não mostra ritmo')
        p.fill('#a64mdist', '5'); p.fill('#a64mmin', '27'); p.fill('#a64mseg', '30')
        check(p.inner_text('#rt330').split() == ['Ritmo', '5:30', '/km'], f'registrar {r}: ritmo aparece ao digitar {p.inner_text("#rt330")!r}')
        p.select_option('#a64msport', 'ride')
        check('Velocidade' in p.inner_text('#rt330') and '10,9 km/h' in p.inner_text('#rt330'), f'registrar {r}: bicicleta mostra velocidade {p.inner_text("#rt330")!r}')
        p.select_option('#a64msport', 'yoga')
        check(not p.is_visible('#rt330'), f'registrar {r}: esporte sem distância não mostra ritmo')
        p.select_option('#a64msport', 'run')
        check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))") and not p.evaluate(AUDIT), f'registrar {r}: nada cortado e acessível')
        p.click('[data-d330="1"]')
        check(p.evaluate("document.getElementById('a64mdate').value===shift(today(),-1)&&[...document.querySelectorAll('[data-d330]')].map(x=>x.getAttribute('aria-pressed')).join()==='false,true,false'"), f'registrar {r}: Ontem muda a data')
        p.fill('#a64mseg', '75'); p.click('[data-a64=manual]')
        check('0 a 59' in p.inner_text('#a64dlg') and p.evaluate('(state.act64?.acts||[]).length') == 0, f'registrar {r}: segundos inválidos são avisados')
        p.fill('#a64mseg', '30'); p.click('[data-a64=manual]')
        check(p.evaluate("(a=>[a.moving,a.start.slice(0,10)===shift(today(),-1)])(state.act64.acts.at(-1))") == [1650, True], f'registrar {r}: salva os segundos e a data')
        l = p.evaluate("[...document.querySelectorAll('.l331>button')].map(x=>[x.textContent,!!x.querySelector('svg[aria-hidden]'),x.getBoundingClientRect().height>=44,x.scrollWidth<=x.clientWidth+1])")
        check([x[0] for x in l][0] == 'Editar' and 'Excluir' in l[-1][0] and all(all(x[1:]) for x in l), f'atividade {r}: ações em lista, com ícone e sem corte {l}')
        p.evaluate(abre)
        p.click('.rp158 button')
        check([p.input_value('#a64mmin'), p.input_value('#a64mseg')] == ['27', '30'], f'repetir {r}: traz os segundos')
        until(p, "!document.getElementById('rt330').hidden")
        check('5:30' in p.inner_text('#rt330'), f'repetir {r}: mostra o ritmo')
        c.close()


def desenho_do_treino(b):
    """Treinos e planos: distância do plano em destaque e desenho do treino, só visual para o leitor de tela."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("""()=>{mutate(s=>{s.wo69={custom:[{id:'um',name:'Contínuo',sport:'run',steps:[{k:'easy',by:'time',v:1800}]},{id:'bici',name:'Pedal',sport:'ride',steps:[{k:'warm',by:'time',v:600},{rep:20,steps:[{k:'work',by:'dist',v:1000},{k:'rest',by:'time',v:60}]}]}],plan:null}});WO69.hub()}""")
        k = p.evaluate("[...document.querySelectorAll('.pl332')].map(x=>x.dataset.id.replace(/\\D/g,'')===x.querySelector('.km332 b').textContent)")
        check(len(k) == p.evaluate('Object.keys(WO69.PLANS).length') and all(k), f'planos {r}: cada um com a sua distância {k}')
        d = p.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('.wb69')].map(x=>[x.dataset.id,[...x.querySelectorAll('.pf332 i')].map(i=>[i.className,i.offsetHeight,i.getBoundingClientRect().width])]))""")
        t = d['t400']
        check([x[0] for x in t] == ['k-warm'] + ['k-work', 'k-rest'] * 4 + ['k-cool'], f'treino {r}: uma coluna por etapa {t}')
        check(t[1][1] > t[0][1] > t[2][1] and t[0][2] > t[1][2] > t[2][2], f'treino {r}: forte é mais alto, etapa longa é mais larga {t}')
        check(d['um'] == [] and len(d['bici']) == 41, f'treino {r}: etapa única não ganha desenho; muitas etapas cabem')
        check(p.evaluate("[...document.querySelectorAll('.pf332,.km332')].every(x=>x.getAttribute('aria-hidden')==='true')&&[...document.querySelectorAll('.pf332')].every(x=>x.scrollWidth<=x.clientWidth+1)"), f'treino {r}: desenho não passa do cartão nem é lido')
        check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64dlg'))") and not p.evaluate(AUDIT), f'treinos e planos {r}: nada cortado e acessível')
        p.click('.wb69[data-id=t400]')
        check(p.locator('.gd332 .pf332 i').count() == 10 and p.locator('.st69 li').count() == 3, f'treino {r}: desenho e lista de etapas ao abrir')
        c.close()


def provas_curtas(b):
    """Lista de provas: previsão, percurso, terreno e parecidas dividem a linha; inscrição fechada tira o destaque do botão."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("()=>{NAV90.go('provas');[...document.querySelectorAll('main button')].find(x=>x.textContent.trim()==='Todas'&&x.checkVisibility())?.click()}")
        until(p, "document.querySelector('.rc81 .ax333 .tr90')?.offsetHeight")
        # os botões variam com a data e a previsão: aqui o teste monta os três casos no primeiro cartão
        x = p.evaluate("""()=>{const B=e=>e.getBoundingClientRect(),C=[...document.querySelectorAll('.rc81')].filter(e=>e.offsetHeight),c=C[0],a=c.querySelector('.ax333'),n=t=>`<button type="button" class="tr90${t[0]==='N'?' bt107':''}" ${t[0]==='V'?'data-pc106':''}>${t}</button>`;
          const mede=L=>{a.innerHTML=L.map(n).join('');const T=[...a.children];return {linhas:new Set(T.map(e=>Math.round(B(e).top))).size,ok:T.every(e=>B(e).right<=B(c).right&&B(e).left>=B(c).left&&e.scrollWidth<=e.clientWidth+1&&e.offsetHeight>=44)}};
          const dois=mede(['Na largada 22°, sem chuva prevista','Terreno']),tres=mede(['Na largada 22°, sem chuva prevista','Ver percurso e subidas','Provas parecidas']);a.innerHTML='';
          return {dois,tres,vazio:a.offsetHeight,todos:C.slice(1).every(k=>[...k.querySelectorAll('.ax333>*')].every(e=>B(e).right<=B(k).right&&B(e).left>=B(k).left))}}""")
        check(x['dois']['ok'] and x['tres']['ok'] and x['todos'] and x['vazio'] == 0, f'provas {r}: nada sai do cartão nem fica cortado {x}')
        if not fs:
            check(x['dois']['linhas'] == 1 and x['tres']['linhas'] == 2, f'provas {r}: dois botões em uma linha e três em duas {x}')
        d = p.evaluate("""()=>{const c=[...document.querySelectorAll('.rc81')].find(e=>e.offsetHeight),s=c.querySelector('.rcp81')||c,g=()=>getComputedStyle(c.querySelector('.rca81 .primary')).backgroundColor;c.querySelectorAll('.rcs81').forEach(e=>e.remove());const a=g();s.insertAdjacentHTML('beforeend','<span class="rcs81 no">Inscrições encerradas</span>');return [a,g()]}""")
        check(d[0] != d[1] and d[1] == 'rgba(0, 0, 0, 0)', f'provas {r}: inscrição fechada não destaca o botão do site {d}')
        c.close()


def equipamento_claro(b):
    """Equipamentos: quanto falta e cor pelo desgaste; aposentado recolhido e sem aviso. Segmentos: posição e diferença para o melhor."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-9*864e5,volta=(d,v)=>{const L=[];for(let i=0;i<=300;i++)L.push([-29.68+i*8*M,-53.8,t+d*864e5+i*v,50]);const a=A64.buildAct(L,{sport:'run',name:'Reta',src:'gps'});A64.saveAct(a);return a};
          volta(0,3000);volta(2,2500);
          mutate(s=>{const e=(id,name,ini,retired=false)=>({id,name,sport:'run',ini,limit:700,retired});s.act64=A64.base64(s);s.act64.gear=[e('novo','Novo',100),e('quase','Quase no fim',650),e('fim','<b>Gasto</b>',710),e('velho','Velho',900,true)];
            const P=s.act64.acts[0];s.act64.segs=[{id:'s1',name:'Reta do parque',sport:'run',a:[-29.68+20*8*M,-53.8],b:[-29.68+250*8*M,-53.8],len:1840}]});
          A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=gearv]').click()}""")
        g = p.evaluate("[...document.querySelectorAll('#a64body>.g335')].map(x=>[x.querySelector('.t335 b').textContent,x.querySelector('.n335').textContent,x.querySelectorAll('.a64-warn').length,getComputedStyle(x.querySelector('.a64-bar span')).backgroundColor])")
        check([x[:3] for x in g] == [['Novo', '100 km de 700 kmfaltam 600 km', 0], ['Quase no fim', '650 km de 700 kmfaltam 50 km', 1], ['<b>Gasto</b>', '710 km de 700 km', 1]], f'equipamentos {r}: diz quanto falta {g}')
        check(len({x[3] for x in g}) == 3, f'equipamentos {r}: a cor da barra muda com o desgaste {g}')
        check(p.locator('.ap335 .g335').count() == 1 and not p.locator('.ap335 .g335').is_visible() and p.locator('.ap335 .a64-warn').count() == 0, f'equipamentos {r}: aposentado recolhido e sem aviso')
        check(not p.is_visible('#a64gname'), f'equipamentos {r}: o formulário fica recolhido quando já há um em uso')
        p.click('.ap335>summary'); p.click('.nv335>summary')
        check(p.is_visible('.ap335 [data-a64=retire]') and p.is_visible('#a64gname'), f'equipamentos {r}: os dois abrem com um toque')
        cabe = "(d=>d.scrollWidth<=d.clientWidth+1&&[...d.querySelectorAll('button,summary')].filter(e=>e.offsetHeight).every(e=>e.offsetHeight>=44&&e.scrollWidth<=e.clientWidth+1))(document.getElementById('a64body'))"
        check(p.evaluate(cabe) and not p.evaluate(AUDIT), f'equipamentos {r}: nada cortado e acessível')
        p.click('#a64dlg [data-a64=segs]')
        s = p.evaluate("[...document.querySelectorAll('.s335 li')].map(x=>[x.querySelector('i').textContent,x.querySelector('span').textContent])")
        check(len(s) == 2 and s[0] == ['1', 'melhor'] and s[1][0] == '2' and s[1][1].startswith('+'), f'segmentos {r}: melhor passagem e a diferença das outras {s}')
        check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64body'))") and not p.evaluate(AUDIT), f'segmentos {r}: nada cortado e acessível')
        c.close()


def desenho_em_todo_lugar(b):
    """O desenho do treino aparece na corrida guiada, no plano, ao enviar e ao criar um treino, e muda com o que é digitado."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        ok = lambda: p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64body'))") and not p.evaluate(AUDIT)
        p.evaluate("()=>{WO69.hub();document.querySelector('[data-a69=new]').click()}")
        n = "document.querySelectorAll('#pv336 .pf332 i').length"
        check(p.evaluate(n) == 12 and '2 km' in p.inner_text('#pv336'), f'criar treino {r}: já abre com o desenho e o total {p.text_content("#pv336")!r}')
        p.fill('#rp69', '3')
        until(p, n + '===8')
        p.select_option('#wb69', 'time')
        until(p, "!/km/.test(document.getElementById('pv336').textContent)")
        p.fill('#rp69', '0')
        until(p, "document.getElementById('pv336').hidden")
        p.fill('#rp69', '4')
        until(p, n + '===10')
        check(ok(), f'criar treino {r}: o desenho acompanha os campos, some com valor inválido e nada fica cortado')
        p.fill('#n69', 'Meu'); p.click('[data-a69=savew]')
        check(p.locator('.gd332').count() == 1 and p.locator('.gd332 i').count() == 10, f'treino {r}: um desenho só ao abrir')
        p.click('[data-t114=envia]')
        check(p.locator('.tr114 .gd332 i').count() == 10 and ok(), f'enviar treino {r}: mostra o desenho')
        p.evaluate("()=>{WO69.comeca('3k',today(),[1,3,6]);WO69.hub()}")
        x = [p.locator('.nx69 .pf332[aria-hidden=true] i').count(), p.evaluate("(d=>[d.scrollWidth,d.clientWidth])(document.getElementById('a64body'))"), p.evaluate(AUDIT)]
        check(x[0] == 18 and x[1][0] <= x[1][1] + 1 and not x[2], f'plano {r}: próximo treino com desenho, sem corte {x}')
        p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();NAV90.go('treinos');document.querySelector('[data-g91][data-id=primeira]').click()}")
        check(p.locator('.gd332 .pf332 i').count() == 12 and p.locator('.st69 li').count() == 3 and ok(), f'corrida guiada {r}: desenho e etapas')
        c.close()


def inicio_baixo(b):
    """Início: na letra normal, os botões da missão têm uma linha; com fonte larga ou letra maior, nada fica cortado."""
    for w, fs, larga in ((360, '', False), (320, '', True), (320, 'atlas-fs2', True)):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:%s!important}" % ("'DejaVu Sans',Verdana,sans-serif" if larga else "'Liberation Sans',Arial,sans-serif"))
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("""()=>{mutate(s=>{s.prof84={at:shift(today(),-60),mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]};s.act64=A64.base64(s);
          for(let i=0;i<10;i++)s.act64.acts.push({id:'q'+i,sport:'run',name:'Corrida',start:shift(today(),-7*(9-i)-1)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}})});NAV90.go('inicio');render()}""")
        until(p, "document.querySelector('#mis122 .a64-row button')?.offsetHeight&&document.querySelector('.r89f')?.offsetHeight")
        x = p.evaluate("""()=>{const B=[...document.querySelectorAll('#mis122 .a64-row>button')],f=document.querySelector('.r89f');return {alt:B.map(e=>e.offsetHeight),corta:[...B,f,...document.querySelectorAll('.r89n b,.r89n small')].filter(e=>e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>e.textContent),frase:f.offsetHeight,texto:f.textContent,lado:document.documentElement.scrollWidth-innerWidth}}""")
        check(all(h >= 44 for h in x['alt']) and not x['corta'] and x['lado'] <= 0, f'início {r}: botões com 44 px e nada cortado {x}')
        if not larga:
            check(max(x['alt']) < 60 and x['frase'] < 34, f'início {r}: missão e semanas seguidas em uma linha {x}')
        c.close()


def plano_inteiro(b):
    """Plano: todas as semanas com o dia de cada treino, o que foi feito, pulado e o próximo; inteiro também em 320 px e letra maior."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        for plano in ('5kr', '5k', '42k'):
            p.evaluate("""k=>{mutate(s=>{s.wo69={custom:[],plan:null}});WO69.comeca(k,shift(monday54(today()),-14),[1,3,6]);const q=WO69.planState(state).all;mutate(s=>{s.wo69.plan.manual[q[0].key]=true;s.wo69.plan.skip={[q[1].key]:true}});WO69.hub();[...document.querySelectorAll('#a64body details')].find(d=>d.querySelector('.wk338')).open=true}""", plano)
            x = p.evaluate("""()=>{const L=[...document.querySelectorAll('.wk338 li')],ps=WO69.planState(state);return {n:L.length===ps.all.length,cls:L.slice(0,4).map(e=>e.className),txt:L.slice(0,3).map(e=>e.querySelector('em').textContent),prox:document.querySelectorAll('.px338').length,
              dia:L.every((e,i)=>e.querySelector('small').textContent.endsWith(ps.all[i].date.split('-').reverse().slice(0,2).join('/'))),corta:L.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body'))}}""")
            check(x['n'] and x['dia'] and x['cls'] == ['fe338', 'sk338', 'px338', ''] and x['txt'] == ['✓ feito', 'pulado', 'próximo'] and x['prox'] == 1, f'plano {plano} {r}: cada treino com o dia e a situação {x}')
            check(not x['corta'] and x['lado'] <= 1 and not p.evaluate(AUDIT), f'plano {plano} {r}: nada cortado e acessível {x["corta"]} {p.evaluate(AUDIT)}')
        c.close()


def montar_semana(b):
    """Montar semana mostra o desenho do treino escolhido e a conta de dias; Ajustar plano mostra a versão leve e os 7 dias lado a lado."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("()=>{WO69.comeca('5kr',shift(monday54(today()),7),[1,3,6]);WO69.hub();document.querySelector('[data-t114=semana]').click()}")
        check(p.text_content('#t339') == 'Nenhum treino escolhido ainda' and p.locator('.v339 .pf332').count() == 0, f'montar semana {r}: começa vazia')
        p.locator('#d1140').select_option(index=1)
        p.locator('#d1145').select_option(index=2)
        x = p.evaluate("()=>({t:document.getElementById('t339').textContent,d:[...document.querySelectorAll('[data-v339]')].map(e=>!!e.querySelector('.pf332')),rot:[...document.querySelectorAll('.l339 label')].filter(e=>e.scrollWidth>e.clientWidth+1).length,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body'))})")
        check(x['t'] == '2 treinos e 5 dias de descanso' and x['d'] == [True, False, False, False, False, True, False] and not x['rot'] and x['lado'] <= 1 and not p.evaluate(AUDIT), f'montar semana {r}: desenho só nos dias com treino, nada cortado {x} {p.evaluate(AUDIT)}')
        p.locator('#d1140').select_option(index=0)
        check(p.text_content('#t339') == '1 treino e 6 dias de descanso' and p.locator('.v339 .pf332').count() == 1, f'montar semana {r}: tirar o treino tira o desenho')
        p.evaluate("()=>{A64.resetNav();WO69.hub();document.querySelector('[data-g91=adj]').click()}")
        p.locator('[data-g91=dow][data-v="3"]').click()
        falta = p.text_content('#q339')
        p.locator('[data-g91=dow][data-v="4"]').click()
        x = p.evaluate("()=>{const B=[...document.querySelectorAll('.d339 button')];return {q:document.getElementById('q339').textContent,linhas:new Set(B.map(e=>e.offsetTop)).size,alt:Math.min(...B.map(e=>e.offsetHeight)),corta:B.filter(e=>e.scrollWidth>e.clientWidth+1).length,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body'))}}")
        check(falta == 'Escolha 3 dias. Falta 1.' and x['q'] == '3 dias escolhidos.' and x['linhas'] == (2 if fs else 1) and x['alt'] >= 44 and not x['corta'] and x['lado'] <= 1 and not p.evaluate(AUDIT), f'ajustar plano {r}: 7 dias lado a lado e aviso de quantos faltam {falta} {x} {p.evaluate(AUDIT)}')
        c.close()


def estrategia_ajuste(b):
    """Estratégia da prova: − e + mudam a meta sem teclado, e a tabela cabe em qualquer largura."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        until(p, "window.DIA94&&window.PC106&&window.AG108")
        p.evaluate("()=>{const q={id:'teste340',nome:'Prova de teste',data:shift(today(),30),cidade:'Santa Maria',uf:'RS',dist:[10,42.2]};RUN81.races=()=>[q];DIA94.openPlan(q.id)}")
        menos, mais, campo = p.locator('[data-d94=aj][data-v="-1"]'), p.locator('[data-d94=aj][data-v="1"]'), p.locator('#t94')
        campo.fill('')
        check(menos.is_disabled() and mais.is_disabled(), f'estratégia {r}: sem tempo, os botões não agem')
        campo.fill('50:07')
        v = []
        for alvo in (mais, menos, menos):
            alvo.click()
            v.append(campo.input_value())
        campo.fill('59:50')
        mais.click()
        v.append(campo.input_value())
        mais.click()
        v.append(campo.input_value())
        menos.click()
        menos.click()
        v.append(campo.input_value())
        check(v == ['50:15', '50:00', '49:45', '1:00:00', '1:01:00', '59:45'], f'estratégia {r}: de 15 em 15 segundos até 1 hora, depois de minuto em minuto {v}')
        check('59:45' in p.inner_text('#b94') and mais.get_attribute('aria-label') == 'Aumentar 15 segundos', f'estratégia {r}: a tabela acompanha e o botão diz quanto muda')
        campo.fill('20:00')
        check(menos.is_disabled() and mais.is_enabled(), f'estratégia {r}: não desce de um ritmo impossível')
        p.locator('[data-d94=km][data-v="42.2"]').click()
        campo.fill('4:50:00')
        x = p.evaluate("()=>{const L=[...document.querySelectorAll('.tb94 td')];return {quebra:L.filter(e=>{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect().height>e.clientHeight||e.scrollWidth>e.clientWidth+1}).length,alt:Math.max(...[...document.querySelectorAll('.tb94 .r340')].map(e=>e.offsetHeight)),n:L.length,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body')),tab:document.querySelector('.tb94').offsetWidth-document.querySelector('#b94').clientWidth}}")
        check(x['n'] > 10 and not x['quebra'] and x['alt'] < (70 if fs else 50) and x['lado'] <= 1 and x['tab'] <= 1 and not p.evaluate(AUDIT), f'estratégia {r}: maratona cabe na tabela {x} {p.evaluate(AUDIT)}')
        c.close()


def resultado_e_peso(b):
    """Resultado da prova mostra ritmo e diferença para a meta; Registrar peso muda de 100 em 100 gramas a partir do último."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        until(p, "window.DIA94&&window.BODY71")
        p.evaluate("()=>{const q={id:'teste341',nome:'Prova de teste',data:today(),cidade:'Santa Maria',dist:[5,10],meta:{km:10,t:3000}};mutate(s=>{s.my82=[q]});const b=document.createElement('button');b.dataset.f159='abre';b.dataset.id=q.id;document.body.append(b);b.click();b.remove()}")
        ver, v = lambda: p.text_content('#r341'), []
        for x in ('48:20', '51:00', '50:00', '5'):
            p.fill('#t159', x)
            v.append(ver())
        check(v[0].startswith('4:50/km') and '1:40 mais rápido que a meta de 50:00' in v[0] and '1:00 mais lento' in v[1] and 'Exatamente a sua meta' in v[2] and v[3] == '', f'resultado {r}: ritmo e meta na hora {v}')
        p.fill('#t159', '25:00')
        p.click('[data-f159=km][data-v="5"]')
        check(ver() == '5:00/km de ritmo médio' and not p.evaluate(AUDIT), f'resultado {r}: outra distância não compara com a meta {ver()} {p.evaluate(AUDIT)}')
        abre = "()=>{const b=document.createElement('button');b.dataset.b71='manual';document.body.append(b);b.click();b.remove()}"
        p.evaluate(abre)
        check(p.locator('[data-q341]').count() == 0, f'peso {r}: sem registro anterior, sem botões')
        p.fill('#mk71', '72,45')
        p.click('[data-b71=savem]')
        p.evaluate(abre)
        v = []
        for k in ('1', '-1', '-1'):
            p.click(f'[data-q341="{k}"]')
            v.append([p.input_value('#mk71'), p.text_content('#p341')])
        p.fill('#mk71', '72,45')
        v.append(p.text_content('#p341'))
        p.fill('#mk71', '7x')
        v.append(p.text_content('#p341'))
        check([v[0][0], v[1][0], v[2][0], v[3], v[4]] == ['72,6', '72,5', '72,4', 'Igual ao último', ''] and 'a mais' in v[0][1] and 'a menos' in v[2][1], f'peso {r}: − e + partem do último e mostram a diferença {v}')
        check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('a64body'))") and not p.evaluate(AUDIT), f'peso {r}: cabe e acessível {p.evaluate(AUDIT)}')
        check(p.evaluate('state.body71.list.length') == 1, f'peso {r}: nada é salvo sem tocar em Salvar')
        c.close()


def primeira_semana(b):
    """Antes de criar o plano, a primeira semana aparece com dia, total e desenho, e bate com o plano criado."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        abre = "([d,km])=>{const q={id:'t342'+d,nome:'Prova de teste',data:shift(today(),d),cidade:'Santa Maria',uf:'RS',dist:[km]};RUN81.races=()=>[q];RUN81.toggleFav=()=>{};const b=document.createElement('button');b.dataset.r90=q.id;document.body.append(b);b.click();b.remove()}"
        dias = "()=>[...document.querySelectorAll('.s342 li')].flatMap(e=>e.querySelector('small').textContent.match(/\\d\\d\\/\\d\\d/g))"
        real = "()=>{const ps=WO69.planState(state),L=ps.all.filter(x=>!x.skip&&x.date>=today()),w=L[0].w;return L.filter(x=>x.w===w).map(x=>x.date.slice(8)+'/'+x.date.slice(5,7))}"
        for d, km in ((120, 5), (50, 5)):
            p.evaluate(abre, [d, km])
            p.evaluate("()=>{const b=document.querySelector('[data-p90=run][data-v=\"1\"]');b&&b.click()}")
            x = p.evaluate("()=>({n:document.querySelectorAll('.s342 li').length,des:[...document.querySelectorAll('.s342 li')].map(e=>e.textContent+!!e.querySelector('.pf332')),lin:new Set([...document.querySelectorAll('.d339 button')].map(e=>e.offsetTop)).size,larg:document.querySelector('.d339').offsetWidth/document.querySelector('.p90s').offsetWidth,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body'))})")
            check(x['n'] and x['lin'] == (2 if fs else 1) and x['larg'] > .95 and x['lado'] <= 1 and not p.evaluate(AUDIT), f'primeira semana {r}, prova em {d} dias: cabe, com desenho {x} {p.evaluate(AUDIT)}')
            v = p.evaluate(dias)
            p.locator('[data-p90=dow][aria-pressed=true]').first.click()
            check(p.locator('.s342').count() == 0 and 'Falta 1' in p.inner_text('#a64body'), f'primeira semana {r}: com 2 dias, avisa que falta 1 e não mostra a semana')
            p.locator('[data-p90=dow][data-v="1"]').click()
            v = p.evaluate(dias)
            p.click('[data-p90=ok]')
            check(v and v == p.evaluate(real), f'primeira semana {r}, prova em {d} dias: datas iguais às do plano criado {v} {p.evaluate(real)}')
        c.close()


def ritmo_pontos(b):
    """Evolução: um ponto por corrida nas últimas 8 semanas, na metade certa, com o mais rápido no alto; inteiro em 320 px."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        p.evaluate("""()=>{const a=(d,t,i,m=5000)=>({id:'p343'+i,sport:'run',name:'Corrida',start:shift(today(),-d)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:m,moving:t,elapsed:t,gain:0,splits:[],best:{}});
          mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[a(55,1800,1),a(40,1750,2),a(28,1700,3),a(27,1650,4),a(10,1500,5),a(0,1600,6),a(5,300,7,800),a(70,1200,8)]});render();NAV90.go('voce');document.querySelector('[data-s101="voce.evol"]').click()}""")
        until(p, "document.querySelector('.pt343')")
        x = p.evaluate("()=>{const C=[...document.querySelectorAll('.pt343 circle')].map(e=>({x:+e.getAttribute('cx'),y:+e.getAttribute('cy'),on:e.classList.contains('on')}));return {n:C.length,on:C.filter(q=>q.on).length,lado:C.every(q=>q.on===q.x>156),dentro:C.every(q=>q.x>4&&q.x<308&&q.y>4&&q.y<104),topo:C.reduce((a,q)=>q.y<a.y?q:a).x,ord:C.map(q=>q.y),lin:[...document.querySelectorAll('.a343')].map(e=>+e.getAttribute('y1')),rot:[...document.querySelectorAll('.rc124 small:first-child')].map(e=>e.textContent),larg:document.documentElement.scrollWidth-innerWidth}}")
        check(x['n'] == 6 and x['on'] == 3 and x['lado'] and x['dentro'] and x['ord'][4] == min(x['ord']) and x['ord'][0] == max(x['ord']), f'ritmo em pontos {r}: só as corridas que contam, na metade certa {x}')
        check(x['lin'][1] < x['lin'][0] and x['rot'] == ['4 semanas antes', 'Últimas 4 semanas'], f'ritmo em pontos {r}: a média nova fica mais alta e os números seguem a ordem do desenho')
        check(x['larg'] <= 0 and not p.evaluate(AUDIT), f'ritmo em pontos {r}: cabe e acessível {p.evaluate(AUDIT)}')
        p.evaluate("()=>mutate(s=>{for(const a of s.act64.acts)a.moving=a.elapsed=1800,a.dist=5000})")
        check(p.evaluate("()=>[...document.querySelectorAll('.pt343 circle')].every(e=>isFinite(+e.getAttribute('cy')))"), f'ritmo em pontos {r}: todas iguais não quebra o desenho')
        c.close()


def ano_botao(b):
    """Cartão roxo do ano: o botão principal se destaca do fundo nos temas claro e escuro."""
    c = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[1,2,3,4,5,6,7,8,9,10,11,12].map(i=>({id:'n'+i,sport:'run',name:'Corrida',start:shift(today(),-i)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))});render()}""")
    for m in ('light', 'dark'):
        p.evaluate("m=>{R89.setLook({bg:'impacto',mode:m,cor:'auto'});document.getElementById('ap89')?.close();const o=document.createElement('section');o.id='ano141';o.innerHTML='<button class=primary>Ver meu ano</button>';document.getElementById('ano141')||document.querySelector('main').append(o)}", m)
        x = p.evaluate("()=>{const e=document.querySelector('#ano141 .primary'),s=getComputedStyle(e);return [s.backgroundColor,s.color]}")
        check(x == ['rgb(215, 255, 63)', 'rgb(27, 6, 69)'], f'ano no esporte ({m}): botão limão com letra escura {x}')
    c.close()


def tempo_horas(b):
    """Tempo na prova: hora a hora só com o que a previsão traz, faixa nas horas da prova e chuva só quando há."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} px {fs}'.strip()
        until(p, "window.TP107&&window.RUN81")
        abre = """([chuva,passo])=>{const h=[];for(let i=0;i<24;i+=passo)h.push([i,14+i,14+i,10,chuva&&i===8?1.5:0,passo===1?1:6,'cloudy',2]);const q={id:'t345',nome:'Prova de teste',data:shift(today(),2),hora:'07:30',cidade:'Santa Maria',uf:'RS',pais:'BR',dist:[10],tempo:{em:new Date().toISOString().slice(0,16)+'Z',h}};RUN81.races=()=>[q];A64.resetNav();TP107.open(q.id)}"""
        p.evaluate(abre, [True, 1])
        x = p.evaluate("()=>{const s=document.querySelector('.hr345'),R=s.querySelector('rect').getBoundingClientRect(),C=[...s.querySelectorAll('circle')].map(e=>e.getBoundingClientRect().x),T=[...s.querySelectorAll('text')].map(e=>e.getBoundingClientRect()),S=s.getBoundingClientRect();return {al:s.getAttribute('aria-label'),n:C.length,mm:[...s.querySelectorAll('.c')].map(e=>e.textContent),dentro:C.filter(v=>v>R.left&&v<R.right).length,fora:T.filter(q=>q.left<S.left-1||q.right>S.right+1||q.bottom>S.bottom+1).length,bate:T.some((a,i)=>T.some((b,j)=>j>i&&a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-4&&b.top<a.bottom-4)),leg:s.nextElementSibling.textContent,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body'))}}")
        check(x['n'] >= 5 and '8h, 22°, 1,5 mm de chuva' in x['al'] and x['mm'].count('1,5') == 1 and x['dentro'] >= 2 and 'das 7h30 às' in x['leg'], f'tempo hora a hora {r}: temperatura, chuva e faixa da prova {x}')
        check(not x['fora'] and not x['bate'] and x['lado'] <= 1 and not p.evaluate(AUDIT), f'tempo hora a hora {r}: textos inteiros e sem bater {p.evaluate(AUDIT)}')
        p.evaluate(abre, [False, 1])
        check(p.locator('.hr345 .c').count() == 0 and 'chuva' not in p.text_content('.hr345 + p'), f'tempo hora a hora {r}: sem chuva, sem a linha de chuva')
        p.evaluate(abre, [False, 6])
        check(p.locator('.hr345').count() == 0, f'tempo hora a hora {r}: previsão de 6 em 6 horas não vira desenho')
        c.close()


def botoes_visiveis(b):
    """Em todas as abas, botão principal não some no fundo e texto de botão se lê, em temas e fundos diferentes."""
    c = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    c.clock.install(time=dt.datetime.fromisoformat('2026-12-24T10:00:00'))  # em dezembro o cartão do ano aparece no Início
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]};s.act64=A64.base64(s);s.act64.acts=[1,2,3,4,5,6,7,8,9,30,31,32].map(i=>({id:'n'+i,sport:'run',name:'Corrida',start:shift(today(),-i)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))});render()}""")
    check(p.locator('#ano141').count() == 1, 'botões: o cartão do ano está na tela medida')
    ruins = p.evaluate("""()=>{const P=s=>[...String(s).matchAll(/rgba?\\(([^)]+)\\)/g)].map(m=>m[1].split(/[ ,\\/]+/).map(Number)),op=c=>c[3]===undefined||c[3]>.9,
      lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},K=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)},
      bg=e=>{for(;e;e=e.parentElement){const s=getComputedStyle(e),g=P(s.backgroundImage).filter(op);if(g.length)return g;const c=P(s.backgroundColor)[0];if(c&&op(c))return [c]}return [[255,255,255]]},out=[];let n=0;
      for(const f of ['impacto','branco','limao','grafite'])for(const mode of ['light','dark']){R89.setLook({bg:f,cor:'auto',mode,mov:'off'});document.getElementById('ap89')?.close();
        for(const t of ['inicio','treinos','treinos.ferr','voce','voce.evol']){NAV90.go(t.split('.')[0]);document.querySelector(`[data-s101="${t}"]`)?.click();
          for(const e of document.querySelectorAll('main button,nav button')){if(!e.offsetWidth||e.disabled)continue;n++;const s=getComputedStyle(e),o=bg(e),q=bg(e.parentElement),c=P(s.color)[0];const kt=Math.min(...o.map(x=>K(c,x))),kf=Math.min(...o.flatMap(x=>q.map(y=>K(x,y))));
            if(kt<4.3||e.matches('.primary,[aria-pressed=true],[aria-selected=true]')&&kf<1.6)out.push([f,mode,t,e.textContent.trim().slice(0,20),+kt.toFixed(2),+kf.toFixed(2)].join(' '))}}}
      return [n,[...new Set(out)].slice(0,8)]}""")
    check(ruins[0] > 200 and not ruins[1], f'botões: nenhum some no fundo em 4 fundos e 2 temas {ruins}')
    c.close()


def treino_ao_vivo(b):
    """Durante o treino, o desenho mostra o que já foi, a etapa de agora enchendo e o que falta, sem tirar o Pausar da tela."""
    for w, h, fs in ((360, 640, ''), (360, 740, ''), (320, 700, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w}x{h} {fs}'.strip()
        p.evaluate("()=>{const q=WO69.TPL[0];WO69.startWo({name:q.name,sport:'run',steps:q.steps},null,{indoor:true})}")
        until(p, "document.querySelector('.wo69 .pf332')")
        ler = "()=>{const L=[...document.querySelectorAll('.wo69 .pf332 i')],k=c=>L.filter(e=>e.classList.contains(c)).length,b=[...document.querySelectorAll('#a64dlg button')].find(e=>/Pausar/.test(e.textContent)).getBoundingClientRect();return {n:L.length===A64.state().wo.steps.length,f:k('ft346'),a:L.findIndex(e=>e.classList.contains('ag346')),v:k('vem346'),pausar:b.top>=0&&b.bottom<=innerHeight,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64body')),t:L.length}}"
        x = p.evaluate(ler)
        check(x['n'] and x['f'] == 0 and x['a'] == 0 and x['v'] == x['t'] - 1, f'treino ao vivo {r}: começa na primeira etapa {x}')
        p.evaluate("()=>{const q=A64.state();q.t0-=300000;A64.draw()}")
        check(45 <= p.evaluate("()=>parseFloat(document.querySelector('.ag346').style.getPropertyValue('--p'))") <= 55, f'treino ao vivo {r}: a etapa de agora enche com o tempo')
        for _ in range(3):
            p.locator('[data-a69=skip]').click()
        x = p.evaluate(ler)
        check(x['f'] == 3 and x['a'] == 3 and x['v'] == x['t'] - 4 and x['pausar'] and x['lado'] <= 1 and not p.evaluate(AUDIT), f'treino ao vivo {r}: três feitas, a quarta em andamento, e Pausar na tela {x} {p.evaluate(AUDIT)}')
        c.close()


def forca_enxuta(b):
    """Musculação: data e descanso lado a lado, histórico resumido e, na ficha, registrar o treino antes de mudar a ficha."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} {fs}'.strip()
        p.evaluate("()=>atlasShell.tool(document.getElementById('panel34'))")
        check(not p.is_visible('#l347') and p.is_visible('#criar136'), f'força {r}: sem ficha, nada de data nem descanso')
        p.evaluate("""()=>{document.querySelector('.atlas-sheet-x').click();const k=createSheet33('Treino A','');addItem33(k,'Agachamento livre',3,10);addItem33(k,'Prancha',2,30);
          const s=(n,k)=>[...Array(n)].map(()=>({reps:10,kg10:k}));logWorkout54(shift(today(),-9),'Treino A',[{name:'Agachamento livre',sets:s(3,600)}]);
          logWorkout54(shift(today(),-2),'Treino A',[{name:'Agachamento livre',sets:s(3,575)},{name:'Prancha',sets:[{reps:30,kg10:0},{reps:20,kg10:0}]}]);
          document.getElementById('sheet34').dataset.shown='';refresh34();atlasShell.tool(document.getElementById('panel34'))}""")
        x = p.evaluate("()=>{const f=i=>document.getElementById(i).getBoundingClientRect(),d=f('date34'),s=f('sd151'),b=document.getElementById('atlas-sheet-body');return {par:Math.abs(d.top-s.top)<3,data:d.width,desc:s.width,lado:b.scrollWidth-b.clientWidth,intro:!!document.querySelector('#panel34>p.some347'),ult:document.querySelector('#form34 .ex34 p').textContent,h:[...document.querySelectorAll('#hist34 .h149 span')].map(e=>e.textContent)}}")
        check((x['par'] or fs or w == 320) and x['data'] >= 110 and x['desc'] >= 110 and x['lado'] <= 1 and x['intro'], f'força {r}: data e descanso cabem {x}')
        check('3 × 10 · 57,5 kg · melhor carga 60 kg' in x['ult'].replace('\xa0', ' ') and x['h'] == ['Agachamento livre: 3 × 10 · 57,5 kg', 'Prancha: 30 s, 20 s', 'Agachamento livre: 3 × 10 · 60 kg'], f'força {r}: séries iguais em uma conta só, diferentes por extenso {x}')
        p.locator('#form34 [data-rest]').first.click()
        until(p, "document.getElementById('at149').offsetWidth")
        x = p.evaluate("()=>{const q=document.getElementById('at149').getBoundingClientRect(),b=document.querySelector('[data-t149=larga]').getBoundingClientRect();return {q:q.width,ao:b.left>=q.right,d:b.right<=innerWidth}}")
        check(x['ao'] and x['d'] and x['q'] >= 90, f'força {r}: Descartar ao lado do andamento {x}')
        p.evaluate("()=>{document.querySelector('.atlas-sheet-x').click();atlasShell.tool(document.getElementById('panel33'))}")
        x = p.evaluate("()=>{const t=i=>document.getElementById(i).getBoundingClientRect().top;return {ordem:t('sheetItems33')<t('ir136')&&t('ir136')<t('exName33'),tela:t('ir136')<innerHeight,x:!!document.querySelector('#panel33>p.some347')}}")
        check(x['ordem'] and x['tela'] and x['x'], f'força {r}: registrar vem antes de mudar a ficha {x}')
        c.close()


def forca_guiada_marcas(b):
    """Treino guiado de força: uma marca por exercício, quanto falta e o que vem depois, com os botões na tela."""
    for w, h, fs in ((360, 640, ''), (320, 568, ''), (360, 740, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': h}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w}x{h} {fs}'.strip()
        p.evaluate("()=>F97.start(F97.CI[1])")
        ler = "()=>{const d=document.getElementById('pl97'),M=[...d.querySelectorAll('.sg348 i')],b=d.querySelector('[data-f97=pause]').getBoundingClientRect();return {n:M.length,w:F97.state().L.filter(x=>x.k==='work').length,f:M.filter(e=>e.className.includes('ft')).length,a:M.findIndex(e=>e.classList.contains('ag')),v:M.filter(e=>e.classList.contains('nv')).length,falta:d.querySelector('.fl348').lastChild.textContent,dep:d.querySelector('.dp348')?.textContent||'',tela:b.bottom<=innerHeight,lado:d.scrollWidth-d.clientWidth,baixo:d.scrollHeight-d.clientHeight}}"
        x = p.evaluate(ler)
        check(x['n'] == x['w'] and x['f'] == 0 and x['a'] == 0 and x['v'] == 1 and x['falta'] == 'faltam 8 min' and not x['dep'], f'força guiada {r}: começo {x}')
        for _ in range(3):
            p.evaluate("()=>document.querySelector('#pl97 [data-f97=next]').click()")
        x = p.evaluate(ler)
        check(x['f'] == 1 and x['a'] == 1 and x['dep'] == 'Depois: lado esquerdo' and x['tela'] and x['lado'] <= 1 and x['baixo'] <= 1, f'força guiada {r}: segundo exercício {x}')
        for _ in range(16):
            p.evaluate("()=>document.querySelector('#pl97 [data-f97=next]').click()")
        x = p.evaluate(ler)
        check(x['f'] == x['n'] - 1 and x['falta'] == 'último minuto' and x['dep'] == 'Último exercício', f'força guiada {r}: último exercício {x}')
        c.close()


def onde_treinar_visual(b):
    """Onde treinar: distância em destaque, tipos em uma faixa; previsão de tempos em lista."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} {fs}'.strip()
        p.evaluate("()=>{localStorage.setItem('atlas.loc112',JSON.stringify({uf:'RS',cid:'Santa Maria'}));LOC112.open()}")
        until(p, "document.querySelectorAll('#lo112 li').length>3")
        x = p.evaluate("()=>{const q=s=>[...document.querySelectorAll('#lo112 '+s)],d=document.getElementById('a64body'),k=q('.km349'),c=q('.ch112 button').map(e=>e.getBoundingClientRect().top);return {km:k.length===q('li').length&&k.every(e=>/^\\S+\\s+k?m$/.test(e.textContent.trim())&&e.scrollWidth<=e.clientWidth+1),faixa:Math.max(...c)-Math.min(...c)<2,lado:d.scrollWidth-d.clientWidth,nome:Math.min(...q('li>div').map(e=>e.offsetWidth)),t:k[0]?.textContent}}")
        check(x['km'] and x['faixa'] and x['lado'] <= 1 and x['nome'] >= 75, f'onde treinar {r}: distância ao lado do nome e tipos em uma faixa {x}')
        p.click('#lo112 [data-k=g]')
        x = p.evaluate("()=>{const q=document.querySelector('#lo112 [data-k=g]').getBoundingClientRect();return q.left>=0&&q.right<=innerWidth}")
        check(x and not p.evaluate(AUDIT), f'onde treinar {r}: o tipo escolhido fica à vista {p.evaluate(AUDIT)}')
        c.close()


def meses_na_lista(b):
    """A lista de atividades separa os meses e mostra o total de cada mês inteiro, sem repetir o título ao filtrar."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block')
        c.clock.install(time=dt.datetime.fromisoformat('2026-12-20T10:00:00'))
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} {fs}'.strip()
        ids = "[...document.querySelectorAll('%s .ms351')].map(e=>e.textContent.replace(/\\s+/g,' ').trim())"
        p.evaluate("""()=>{let n=0;const f=(d,sport,dist)=>A64.saveAct({id:'m351'+n++,sport,name:'Treino '+n,start:d+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:1800,elapsed:1800,gain:0,splits:[],best:{}});
          for(let i=1;i<=10;i++)f('2026-12-'+String(i+2).padStart(2,'0'),'run',5000);for(let i=1;i<=7;i++)f('2026-11-'+String(i+2).padStart(2,'0'),'run',4000);f('2025-12-30','yoga',0);render();NAV90.go('voce');document.querySelector("[data-s101='voce.reg']").click()}""")
        until(p, "document.querySelector('#ls125 .ms351')")
        x = p.evaluate(ids % '#ls125')
        check(x == ['Dezembro 10 atividades · 50,00 km'], f'meses {r}: o total é do mês inteiro, mesmo com 8 na tela {x}')
        p.click('#reg109 .mais109')
        x = p.evaluate(ids % '#ls125')
        check(x[1:] == ['Novembro 7 atividades · 28,00 km', 'Dezembro de 2025 1 atividade · 30:00'] and p.evaluate("document.documentElement.scrollWidth<=innerWidth") and not p.evaluate(AUDIT), f'meses {r}: ano só quando é outro, e tempo quando não há distância {x} {p.evaluate(AUDIT)}')
        p.select_option('#fm125', '2026-11')
        check(p.locator('#ls125 .ms351').count() == 0 and p.locator('#ls125 .rg109').count() == 7, f'meses {r}: com um mês só, sem título repetido')
        p.evaluate("NAV90.go('inicio')")
        p.evaluate("document.getElementById('a64all').click()")
        x = p.evaluate(ids % '#a64body')
        check(len(x) == 3 and p.locator('#a64body .a64-item').count() == 18, f'meses {r}: a lista aberta pelo Início também separa {x}')
        c.close()


def media_nas_parciais(b):
    """Detalhe da atividade: a legenda das cores fica colada no trajeto, e o traço da média bate com o ritmo médio."""
    for w, fs in ((360, ''), (320, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 740}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        r = f'{w} {fs}'.strip()
        # 4 km de corrida e, com o app esquecido ligado, 5,4 km de carro no fim
        x = p.evaluate("""()=>{const M=1/111320,L=[];let t=Date.now()-6e6,m=0;for(let i=0;i<=400;i++){L.push([-29.68+m*M,-53.8,t,50]);t+=3000;m+=i<200?11:9}for(let i=0;i<150;i++){L.push([-29.68+m*M,-53.8,t,50]);t+=3000;m+=36}
          const a=A64.buildAct(L,{sport:'run',src:'gps'});A64.saveAct(a);A64.resetNav();A64.detail(a.id);const B=document.getElementById('a64body'),q=s=>B.querySelector(s),g=getComputedStyle(q('.top315 .a64-sbar'),'::after');
          return {n:a.splits.length,aviso:/Esqueceu de parar/.test(B.textContent),junto:q('.a64-route').nextElementSibling.className,media:q('.md352')?.textContent.replace('Média: ',''),ritmo:[...B.querySelectorAll('.a64-stats>div')].find(e=>/Ritmo médio/.test(e.textContent)).querySelector('b').textContent,m:parseFloat(q('.a64-splits').style.getPropertyValue('--m')),lado:B.scrollWidth-B.clientWidth,traco:g.width}}""")
        check(x['aviso'] and x['junto'] == 'lr314', f'detalhe {r}: o aviso não separa a legenda do trajeto {x}')
        check(x['media'] and x['ritmo'].startswith(x['media']) and 0 < x['m'] < 100 and x['traco'] == '2px' and x['lado'] <= 1 and not p.evaluate(AUDIT), f'detalhe {r}: a média das parciais é o ritmo médio {x} {p.evaluate(AUDIT)}')
        c.close()


def filtros_das_provas(b):
    """Ciclo 353: busca primeiro, opções inteiras nas listas, distância só com ponto de partida e os dois "mostrar só" como chips."""
    for w, fs2 in ((360, False), (320, False), (320, True)):
        c = b.new_context(viewport={'width': w, 'height': 780}, has_touch=True)
        p = begin(goto(c, SAUDE))
        if fs2:
            p.evaluate("document.body.classList.add('atlas-fs2')")
        p.evaluate("NAV90.go('provas')")
        p.wait_for_selector('[data-f90=mais]', state='visible')
        p.locator('[data-f90=mais]').click()
        p.wait_for_selector('#rfq81', state='visible')
        n = f'filtros das provas {w}{" letra grande" if fs2 else ""}'
        check(p.evaluate("document.querySelector('.rf81').firstElementChild.contains(document.querySelector('#rfq81'))"), n + ': a busca vem primeiro')
        check(not p.is_visible('#rfr81') and p.is_visible('#rfoc81') and not p.is_visible('#rff81'), n + ': sem ponto de partida, só o convite para definir')
        check(p.evaluate("['rfu81','rfc81','rfd81'].map(i=>document.getElementById(i)).every(s=>s.options[0].text.length<17)"), n + ': a primeira opção é curta')
        p.check('#rfa81')
        p.check('#rfm81')
        check(p.evaluate("RUN81.F.ab&&RUN81.F.med") and p.locator('.so353 label:visible').count() == 2, n + ': os dois chips filtram')
        check(p.evaluate("[...document.querySelectorAll('.so353 label')].filter(x=>x.offsetWidth).every(x=>x.getBoundingClientRect().height>=43.5&&x.scrollWidth<=x.clientWidth+1)"), n + ': chips com área de toque e texto inteiro')
        check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'), n + ': sem rolagem lateral')
        p.click('#lf90 button')
        check(not p.is_checked('#rfa81') and not p.is_checked('#rfm81'), n + ': Limpar desmarca os dois')
        p.click('#rfoc81')
        p.click('#ros81')
        check(p.is_visible('#rfr81') and p.is_enabled('#rfr81') and 'Partindo de' in p.inner_text('#rfon81'), n + ': com a cidade salva, a distância aparece')
        c.close()


def cabecalho_da_prova(b):
    """Ciclo 354: as telas de uma prova abrem com o mesmo cabeçalho, sem executar o nome e sem sair da largura."""
    dia = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
    base = {'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5, 10], 'fonte': 'Teste', 'hora': '07:30', 'lat': -29.68, 'lon': -53.8}
    R = [{**base, 'id': f'd{n}', 'nome': f'Meia Maratona Internacional <img src=x onerror=window.__xss=1> {n}', 'data': dia(n), 'lugar': {'h': 3, 't': [21, 26, 30], 'chuva': 2, 'relevo': 1}} for n in (0, 1, 90)]
    for w, fs2 in ((360, False), (320, True)):
        c = b.new_context(viewport={'width': w, 'height': 780}, has_touch=True)
        for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
            c.route(rota, lambda r: r.fulfill(json={'versao': 1, 'atualizado': dia(0), 'corridas': R}, headers={'Access-Control-Allow-Origin': '*'}))
        p = begin(goto(c, SAUDE))
        if fs2:
            p.evaluate("document.documentElement.classList.add('atlas-fs2')")
        p.evaluate("NAV90.go('provas')")
        until(p, "document.querySelectorAll('.rc81').length>=2")
        n = f'cabeçalho da prova {w}'
        falta = [p.evaluate("i=>{SP180.open(i);return document.querySelector('dialog[open] .fa354').textContent}", i) for i in ('d0', 'd1', 'd90')]
        check(falta == ['É hoje', 'É amanhã', 'Faltam 90 dias'], n + f': conta os dias {falta}')
        check(p.evaluate("(d=>getComputedStyle(d.querySelector('small')).color===getComputedStyle(d).color&&d.querySelector('b').textContent.length===2)(document.querySelector('.da354'))"), n + ': dia e mês legíveis no quadro')
        t = p.inner_text('dialog[open]')
        check('07:30' in t and 'Santa Maria · RS' in t and '10 km' in t and '<img' in t and not p.evaluate('window.__xss'), n + ': hora, lugar e distância, e o nome entra só como texto')
        check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))") and not p.evaluate(AUDIT), n + ': cabe na largura')
        p.click('[data-sv180=d90]')
        p.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        check('Salva' in p.inner_text('.rc81[data-r=d90] [data-ra=fav]').split(), n + ': salvar por aqui atualiza o cartão na lista')
        for sel, tit in (('[data-r90=d90]', 'Treinar para a prova'), ('[data-d94=plan][data-id=d90]', 'Estratégia da prova')):
            p.locator(f'.rc81[data-r=d90] {sel}').click()
            x = p.inner_text('dialog[open]')
            check(tit in x and p.locator('dialog[open] .tp354').count() == 1 and 'Faltam 90 dias' in x, n + f': o mesmo em {tit}')
            p.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        k = p.locator('.rc81[data-r=d90]')
        check(k.locator('.fa354').inner_text() == 'Faltam 90 dias' and p.locator('.rc81[data-r=d1] .fa354').count() == 0, n + ': a salva mostra os dias que faltam')
        check(p.evaluate("(c=>[...c.querySelectorAll('.sv355 button')].map(b=>b.textContent).join()==='Meta,Treinar,Estratégia'&&[...c.querySelectorAll('.sv355 button')].every(b=>b.offsetHeight>=43&&b.scrollWidth<=b.clientWidth+1&&b.getBoundingClientRect().right<=c.getBoundingClientRect().right))(document.querySelector('.rc81[data-r=d90]'))"), n + ': meta, treino e estratégia cabem no cartão')
        k.locator('[data-g=open]').click()
        k.locator('[data-g=t]').fill('55:00')
        k.locator('[data-g=ok]').click()
        check('55:00' in k.locator('.rgm82').inner_text() and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), n + ': a meta salva aparece no cartão, sem passar da largura')
        c.close()


def perfil_com_resumo(b):
    """Ciclo 356: o Perfil mostra nível, medalhas e totais; sem atividade não inventa nada e segue a modalidade escolhida."""
    for w, fs2 in ((360, False), (320, True)):
        c = b.new_context(viewport={'width': w, 'height': 780}, has_touch=True)
        p = begin(goto(c, SAUDE))
        if fs2:
            p.evaluate("document.documentElement.classList.add('atlas-fs2')")
        n = f'perfil {w}'
        p.evaluate("""()=>mutate(s=>{s.prof84={at:shift(today(),-60),mods:['run','ride'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}})""")
        p.evaluate("NAV90.go('voce');document.querySelector('[data-s101=\"voce.perfil\"]')?.click()")
        check(p.locator('.vc356').count() == 0, n + ': sem atividade, não aparece resumo')
        p.evaluate("""()=>{for(const [sp,d,h] of [['run',6000,1],['run',5000,2],['ride',30000,3]])A64.saveAct({id:crypto.randomUUID(),sport:sp,name:'T',start:shift(today(),-h)+'T08:00:00',src:'manual',dist:d,moving:3600,elapsed:3600,gain:0,rpe:0,notes:'',splits:[],best:{}});render()}""")
        p.wait_for_selector('.vc356', state='visible')
        tot = lambda: [x.replace('\n', ' ') for x in p.locator('.tt356 div').all_inner_texts()]
        check(tot() == ['3 atividades', '41 km no total', '3 h de treino'], n + f': totais de todas {tot()}')
        q = p.evaluate("(()=>{const c=R89.calc(),l=R89.level(c.total);return [l.n,l.name,R89.medals(c).filter(x=>x.ok).length]})()")
        t = p.inner_text('.nv356')
        check(f'Nível {q[0]}' in t and q[1] in t and f'{q[2]} de ' in t, n + f': nível e medalhas iguais aos do Início {t!r}')
        check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and p.evaluate("[...document.querySelectorAll('.tt356 div')].every(e=>e.scrollWidth<=e.clientWidth+1)") and not p.evaluate(AUDIT), n + ': cabe na largura')
        p.evaluate("document.querySelector('[data-p84=foco][data-sp=ride]').click()")
        until(p, "/30/.test(document.querySelector('.tt356')?.textContent||'')")
        check(tot() == ['1 atividade', '30 km no total', '1 h de treino'], n + f': só a modalidade escolhida {tot()}')
        p.click('.nv356')
        p.wait_for_selector('dialog[open]')
        check('Suas medalhas' in p.inner_text('dialog[open]'), n + ': o toque abre as medalhas')
        c.close()


def menu_por_assunto(b):
    """Ciclo 358: o menu agrupa os itens por assunto, sem perder nenhum, com títulos legíveis em qualquer tema."""
    lum = """()=>{const L=c=>{const [r,g,b]=c.match(/[\\d.]+/g).map(Number).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*r+.7152*g+.0722*b},a=L(getComputedStyle(document.querySelector('.gm358 h2')).color),z=L(getComputedStyle(document.querySelector('.atlas-panel')).backgroundColor);return (Math.max(a,z)+.05)/(Math.min(a,z)+.05)}"""
    for w, fs2 in ((360, False), (320, True)):
        c = b.new_context(viewport={'width': w, 'height': 780}, has_touch=True)
        p = begin(goto(c, SAUDE))
        until(p, 'window.R89&&window.NAV90')
        if fs2:
            p.evaluate("document.documentElement.classList.add('atlas-fs2')")
        for bg, modo in (('impacto', 'dark'), ('impacto', 'light'), ('menta', 'light')):
            p.evaluate("([bg,mode])=>{R89.setLook({bg,mode,cor:'auto',cen:'limpo'});document.getElementById('ap89').close()}", [bg, modo])
            p.click('#atlas-menu-btn')
            p.wait_for_selector('.gm358')
            k = p.evaluate(lum)
            check(k >= 4.5 and not p.evaluate(AUDIT), f'menu {w} {bg}/{modo}: títulos legíveis {k:.1f}')
            r = p.evaluate("[...document.querySelectorAll('.gm358')].map(s=>[s.querySelector('h2').textContent,s.querySelectorAll('button').length])")
            check([x[0] for x in r] == ['Aplicativo', 'Seus dados', 'Ajuda'] and all(x[1] for x in r) and p.locator('.atlas-panel>.atlas-menu-item').count() == 0, f'menu {w} {bg}/{modo}: três assuntos e nenhum item fora {r}')
            check(p.evaluate("document.activeElement.classList.contains('atlas-menu-item')&&document.documentElement.scrollWidth<=innerWidth"), f'menu {w} {bg}/{modo}: foco no primeiro item e sem sobra lateral')
            p.keyboard.press('Escape')
            p.wait_for_selector('#atlas-overlay', state='hidden')
        p.click('#atlas-menu-btn')
        p.get_by_role('button', name='Trocar de celular').click()
        check('Trocar de celular' in p.inner_text('#atlas-ov-title'), f'menu {w}: o item agrupado continua abrindo a sua tela')
        check(p.evaluate("getComputedStyle(document.querySelector('#atlas-overlay .atlas-brand')).backgroundColor") == 'rgb(27, 6, 69)', f'menu {w}: fora do Impacto o logotipo tem fundo escuro e não some')
        x = p.evaluate("(()=>{const o=document.getElementById('atlas-overlay');return [o.querySelectorAll('.atlas-steps li').length,[...o.querySelectorAll('.atlas-lado')].map(h=>h.textContent+': '+h.nextElementSibling.textContent),document.documentElement.scrollWidth<=innerWidth]})()")
        check(x == [4, ['Neste celular: Criar backup protegido', 'No celular novo: Restaurar backup protegido'], True] and not p.evaluate(AUDIT), f'menu {w}: Trocar de celular em passos, com um botão para cada aparelho {x}')
        p.get_by_role('button', name='Voltar').click()
        p.get_by_role('button', name='Tamanho do texto').click()
        for alvo in (2, 0):
            p.click(f'[data-fs="{alvo}"]')
            z = p.evaluate("(()=>{const k=+getComputedStyle(document.body).zoom;return [...document.querySelectorAll('[data-fs]')].map(b=>Math.round(parseFloat(getComputedStyle(b).fontSize)*k*10)/10)})()")
            check(z == [17, 19, 21.3] and p.get_attribute(f'[data-fs="{alvo}"]', 'aria-pressed') == 'true' and not p.evaluate(AUDIT), f'menu {w}: cada tamanho aparece como vai ficar, qualquer que seja o atual {z}')
        c.close()


def registro_em_um_toque(b):
    """Ciclo 390: esportes de sempre em botões, esforço em escada e o mesmo desenho em "Como foi?"."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR', has_touch=True)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>mutate(s=>{A64.A?.(s);s.act64=s.act64||{acts:[],gear:[],segs:[],goal:{}};['run','walk'].forEach((sp,i)=>s.act64.acts.push({id:'r390'+i,sport:sp,name:'Treino '+i,start:shift(today(),-i)+'T06:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))})""")
    p.evaluate("()=>{A64.resetNav();document.getElementById('create').click()}")
    marc = "[...document.querySelectorAll('[data-e390]')].map(b=>b.dataset.e390+':'+b.getAttribute('aria-pressed')).join()"
    until(p, "document.querySelector('[data-e390][aria-pressed=true]')")
    check(p.evaluate(marc) == 'run:true,walk:false', f'registrar: os esportes já usados viram botões e o atual vem marcado {p.evaluate(marc)}')
    p.click('[data-e390=walk]')
    check(p.input_value('#a64msport') == 'walk' and p.evaluate(marc) == 'run:false,walk:true', 'registrar: o botão troca o esporte da lista')
    p.select_option('#a64msport', 'yoga')
    check('true' not in p.evaluate(marc) and not p.is_visible('#a64mdist'), 'registrar: escolher outro na lista desmarca os botões')
    p.click('[data-e390=run]')
    check(p.is_visible('#a64mdist'), 'registrar: voltar para corrida pelo botão traz a distância')
    p.evaluate("()=>{A64.resetNav();A64.detail('r3900')}")
    until(p, "document.querySelector('.fe93')")
    check(p.evaluate("[...document.querySelectorAll('.fe93 button')].map(b=>b.querySelectorAll('.nv390 .on').length).join()") == '1,2,3,4,5', 'como foi: cada resposta mostra de um a cinco degraus')
    p.evaluate("()=>[...document.querySelectorAll('#a64dlg button')].find(b=>/^\\W*Editar/.test(b.textContent)).click()")
    until(p, "document.getElementById('a64erpe')")
    p.locator('.es390').scroll_into_view_if_needed()
    cx = p.locator('.es390').bounding_box()
    acesos = "document.querySelectorAll('.br390 .on').length"
    check(p.evaluate(acesos) == 0, 'esforço: sem resposta, nenhum degrau aceso')
    for v in (1, 7, 10, 0):
        p.mouse.click(cx['x'] + cx['width'] * (v + .5) / 11, cx['y'] + cx['height'] / 2)
        check(p.input_value('#a64erpe') == str(v) and p.evaluate(acesos) == v, f"esforço: tocar no degrau {v} escolhe {v} {p.input_value('#a64erpe')}")
    p.focus('#a64erpe'); p.keyboard.press('ArrowRight')
    check(p.evaluate(acesos) == 1, 'esforço: as setas do teclado também sobem a escada')
    p.click('[data-a64=saveedit]')
    check(p.evaluate("state.act64.acts.find(a=>a.id==='r3900').rpe") == 1, 'esforço: o degrau escolhido fica salvo')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'esforço: nada passa da largura em 320 px')
    p.evaluate("()=>{A64.resetNav();document.querySelector('.rec90').click()}")
    until(p, "document.querySelector('#op121>summary')")
    p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
    for fs in ('', 'atlas-fs2'):
        if fs:
            p.evaluate("k=>document.documentElement.classList.add(k)", fs)
        x = p.evaluate("""()=>{const s=document.querySelector('#op121>summary'),R=s.getBoundingClientRect(),z=R.width/s.offsetWidth,t=s.querySelector('span').getBoundingClientRect(),a=getComputedStyle(s,'::after');return {fim:Math.round((R.right-t.right)/z),seta:a.position,alt:t.height,linha:parseFloat(getComputedStyle(s.querySelector('span')).lineHeight)*z||24*z}}""")
        check(x['fim'] >= 20 and x['seta'] == 'absolute' and x['alt'] < 2 * x['linha'], f'gravar: em Voz, pausa e água a frase fica inteira e a seta não passa por cima {fs} {x}')
    c.close()


def semana_em_barras(b):
    """Ciclo 391: a semana se compara em duas barras, e "Mês a mês" se mostra como uma linha que abre."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    # 5 km no primeiro dia desta semana e 10 km no mesmo dia da anterior
    p.evaluate("""()=>{const d=A64.weeks([],today(),2)[1].ws;mutate(s=>{s.act64=s.act64||{acts:[],gear:[],segs:[],goal:{}};[[0,5000],[-7,10000]].forEach(([n,dist],i)=>s.act64.acts.push({id:'s391'+i,sport:'run',name:'Treino '+i,start:shift(d,n)+'T00:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:dist*.36,elapsed:dist*.36,gain:0,splits:[],best:{}}))})}""")
    p.evaluate("()=>{NAV90.go('voce');document.querySelector('[data-s101=\"voce.evol\"]').click()}")
    until(p, "document.querySelector('.cp391')")
    check(p.evaluate("[...document.querySelectorAll('.cp391 i')].map(i=>i.style.width).join()") == '50%,100%', 'evolução: 5 km contra 10 km dá meia barra')
    check('5,00 km' in p.inner_text('#w73') and '10,00 km' in p.inner_text('#w73'), 'evolução: os números continuam escritos junto das barras')
    check(p.evaluate("document.querySelector('.cp391').getAttribute('aria-hidden')") == 'true', 'evolução: o leitor de tela lê só o texto')
    s = p.locator('#mm86h summary')
    s.scroll_into_view_if_needed()
    check(s.bounding_box()['height'] >= 48, 'evolução: Mês a mês tem altura de toque')
    s.click()
    check(p.is_visible('.mm86b'), 'evolução: tocar na linha abre os meses')
    p.evaluate("()=>mutate(s=>{s.act64.acts=s.act64.acts.filter(a=>a.id!=='s3911')})")
    check(p.evaluate("!document.querySelector('.cp391')"), 'evolução: sem semana anterior, não há barras')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'evolução: nada passa da largura em 320 px')
    c.close()


def provas_abertas_a_vista(b):
    """Ciclo 392: prazo perto do fim aparece em dias, e as provas já encerradas não escondem as abertas."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    pz = "(n,h=today())=>PRAZO392({inscricao:{status:'abertas',prazo:shift(h,n)}}).replace(/<[^>]*>/g,'')"
    check([p.evaluate(f"({pz})({n})") for n in (0, 1, 7, 8, -1)] == ['Último dia para se inscrever', '1 dia para se inscrever', '7 dias para se inscrever', '', ''], 'prazo: conta os dias só na última semana e some depois de vencer')
    check(p.evaluate("PRAZO392({inscricao:{status:'esgotadas',prazo:shift(today(),3)}})") == '', 'prazo: prova esgotada não diz que faltam dias')
    p.evaluate("()=>NAV90.go('provas')")
    p.evaluate("()=>[...document.querySelectorAll('main button')].find(b=>b.textContent.trim()==='Todas')?.click()")
    until(p, "document.querySelector('#rl81 .rc81')")
    # as quatro primeiras encerradas e o resto aberto
    p.evaluate("()=>{RUN81.filtered().forEach((r,i)=>r.inscricao={status:i<4?'encerradas':'abertas'});RUN81.draw()}")
    n = p.evaluate("RUN81.filtered().length")
    ab = p.evaluate("RUN81.filtered().filter(r=>RUN81.sit(r).k==='ab').length")
    t = p.inner_text('.at392')
    check('As 4 primeiras já encerraram a inscrição' in t and f'Ver as {ab} abertas' in t, f'provas: o aviso conta as encerradas do começo e as abertas {t!r}')
    p.click('[data-ab392]')
    check(p.evaluate("RUN81.filtered().length") == ab and p.evaluate("!document.querySelector('.rc81 .rcs81.no')"), 'provas: o atalho deixa só as abertas')
    until(p, "document.activeElement.matches('#lf90 button')")
    check(p.evaluate("!document.querySelector('.at392')"), 'provas: o foco vai para Limpar filtros, que desfaz')
    p.keyboard.press('Enter')
    check(p.evaluate("RUN81.filtered().length") == n, 'provas: Limpar filtros traz a lista de volta')
    p.evaluate("()=>{RUN81.filtered().forEach((r,i)=>r.inscricao={status:i<2?'encerradas':'abertas'});RUN81.draw()}")
    check(p.evaluate("!document.querySelector('.at392')"), 'provas: com só duas encerradas no começo, nada aparece')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'provas: nada passa da largura em 320 px')
    c.close()


def meus_dados_claro(b):
    """Ciclo 393: em Meus dados a cópia está a um toque, e apagar não se parece com voltar."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    abre = "()=>{document.getElementById('atlas-menu-btn').click();[...document.querySelectorAll('#atlas-overlay button')].find(b=>/^Meus dados/.test(b.textContent)).click()}"
    p.evaluate(abre)
    B = lambda n: p.locator('#atlas-overlay button', has_text=n)
    cor = "e=>getComputedStyle(e).borderTopColor+getComputedStyle(e).color"
    check(B('Apagar todos').evaluate(cor) != B('Voltar').evaluate(cor), 'meus dados: apagar tem cor própria')
    check(p.evaluate("[...document.querySelectorAll('#atlas-overlay h2')].map(h=>h.textContent).join()") == 'Guardar uma cópia,Apagar tudo', 'meus dados: cópia e apagar em partes separadas')
    check(p.evaluate("(()=>{const o=document.getElementById('atlas-overlay');return o.scrollWidth<=o.clientWidth})()"), 'meus dados: nada passa da largura em 320 px')
    p.evaluate("()=>document.getElementById('atlas4Export').addEventListener('click',e=>{e.stopImmediatePropagation();window.name='copia'},true)")
    B('Criar backup').click()
    check(p.evaluate("window.name") == 'copia' and not p.is_visible('#atlas-overlay'), 'meus dados: o botão leva direto à cópia protegida')
    c.close()


def convite_direto(b):
    """Ciclo 394: o convite abre com a mensagem do app e o botão à vista; os outros apps ficam recolhidos."""
    c = b.new_context(viewport={'width': 360, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{document.getElementById('atlas-menu-btn').click();[...document.querySelectorAll('#atlas-overlay button')].find(b=>/^Convidar/.test(b.textContent)).click()}")
    check(not p.is_visible('#inv-casa') and 'RUN by MR' in p.input_value('#atlas-inv-text') and 'casa.ia' not in p.input_value('#atlas-inv-text'), 'convite: a mensagem já vem só com o RUN by MR')
    y = p.locator('#atlas-overlay button', has_text='Abrir no WhatsApp').bounding_box()
    check(y['y'] + y['height'] <= 800, f'convite: o botão aparece sem rolar em 360 por 800 {y}')
    check(p.evaluate("document.activeElement.textContent") == 'Abrir no WhatsApp', 'convite: o foco não abre o teclado ao entrar')
    p.click('.atlas-mais>summary')
    p.check('#inv-casa')
    check('casa.ia' in p.input_value('#atlas-inv-text'), 'convite: abrir a lista e marcar outro app muda a mensagem')
    p.evaluate("()=>{mutate(s=>{s.body71={list:[{id:'p1',at:today()+'T08:00',g:82300,src:'manual'}],prof:{h:178,sex:null,by:null},goal:null,scale:null}});document.querySelector('[data-b71=manual]').click()}")
    check(p.get_attribute('#mk71', 'placeholder') == '82,30' and p.input_value('#mk71') == '', 'peso: o campo mostra o último peso sem preencher por conta própria')
    c.close()


def sem_palavra_partida(b):
    """Ciclo 395: com a letra no maior tamanho em 320 px, nenhuma palavra das telas principais quebra no meio."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:shift(today(),-60),mods:['run','workout'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))};s.act64=s.act64||{acts:[],gear:[],segs:[],goal:{}};
      [[2,10000,2460],[9,5000,1200],[16,8000,2100]].forEach(([n,dist,t],i)=>s.act64.acts.push({id:'s395'+i,sport:'run',name:'Corrida da manhã',start:shift(today(),-n)+'T06:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:t,elapsed:t,gain:0,splits:[],best:{}}))});document.documentElement.classList.add('atlas-fs2')}""")
    parte = """()=>{const R=new Set(),W=document.createTreeWalker(document.querySelector('main'),4);let t;while(t=W.nextNode()){const e=t.parentElement;if(!e.offsetWidth||e.closest('svg,script,style,textarea,.sr117'))continue;
      for(const m of t.data.matchAll(/[\\p{L}\\d]{2,}/gu)){const r=document.createRange();r.setStart(t,m.index);r.setEnd(t,m.index+m[0].length);if(new Set([...r.getClientRects()].filter(x=>x.width>0).map(x=>Math.round(x.top/6))).size>1)R.add(m[0])}}return [...R]}"""
    ruins = {}
    for aba in ('inicio.hoje', 'provas.', 'treinos.treinar', 'treinos.forca', 'treinos.desafios', 'treinos.ferr', 'voce.perfil', 'voce.evol', 'voce.reg'):
        p.evaluate("t=>{NAV90.go(t.split('.')[0]);document.querySelector(`[data-s101=\"${t}\"]`)?.click();document.querySelectorAll('main details').forEach(d=>{if(d.offsetWidth)d.open=true})}", aba)
        p.wait_for_timeout(400)
        r = p.evaluate(parte)
        if r:
            ruins[aba] = r
    check(not ruins, f'letra grande em 320 px: nenhuma palavra quebrada no meio {ruins}')
    check(p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'letra grande em 320 px: nada passa da largura')
    c.close()


def previa_dos_treinos(b):
    """Ciclo 396: na prévia, cada etapa fica em uma linha com a cor do desenho e o tempo à direita; a mensagem de enviar segue em texto corrido."""
    for w, h, fs, esquema in ((360, 780, '', 'dark'), (320, 800, 'atlas-fs2', 'light')):
        c = b.new_context(viewport={'width': w, 'height': h}, locale='pt-BR', color_scheme=esquema)
        p = begin(goto(c, SAUDE))
        p.evaluate("([m,f])=>{R89.setLook({bg:'impacto',mode:m,cor:'auto'});if(f)document.documentElement.classList.add(f);NAV90.go('treinos');document.querySelector('[data-g91][data-id=acelera]').click()}", [esquema, fs])
        mede = """()=>{const d=document.getElementById('a64body'),cor=e=>getComputedStyle(e,e.matches('.e396')?'::before':null).backgroundColor,L=[...d.querySelectorAll('.et396>li')];
          return {t:L.map(x=>x.textContent.trim().replace(/\u00a0/g,' ')),igual:[...d.querySelectorAll('.e396')].every(e=>{const k=[...e.classList].find(x=>x.startsWith('k-')),i=d.querySelector('.gd332 i.'+k);return !i||cor(i)===cor(e)}),
          cores:new Set([...d.querySelectorAll('.e396')].map(cor)).size,dir:[...d.querySelectorAll('.e396')].every(e=>{const a=e.querySelector('span').getBoundingClientRect(),z=e.querySelector('b').getBoundingClientRect();return (z.left>=a.right-1||z.top>=a.bottom-1)&&Math.abs(z.right-e.getBoundingClientRect().right)<2}),
          corta:[...d.querySelectorAll('*')].some(e=>e.scrollWidth>e.clientWidth+2&&e.clientWidth>1&&!e.matches('.m396')&&getComputedStyle(e).display!=='inline'),total:d.querySelector('.gv91 p small')?.textContent}}"""
        p.wait_for_timeout(300)
        m = p.evaluate(mede)
        check(m['t'] == ['Aquecimento 8 min', '8 × Aceleração 30 s + Recuperação 1 min 30 s', 'Desaquecimento 4 min'] and m['total'] == '28 min no total', f'prévia {w}: etapas e total {m}')
        check(m['igual'] and m['cores'] == 2 and m['dir'] and not m['corta'], f'prévia {w}: cor igual à do desenho, tempo à direita e nada cortado {m}')
        p.evaluate("()=>{mutate(s=>{s.wo69={...(s.wo69||{}),custom:[{id:'c396',name:'Tiros',sport:'run',steps:[{k:'warm',by:'time',v:600},{rep:5,steps:[{k:'work',by:'dist',v:400,p:[290,310]},{k:'rest',by:'time',v:90}]},{k:'cool',by:'time',v:300}]}]}});A64.resetNav();WO69.viewWo('custom','c396')}")
        p.wait_for_timeout(300)
        m = p.evaluate(mede)
        check(m['t'] == ['Aquecimento 10 min leve', '5 × Tiro 400 m · alvo 4:50–5:10/km + Recuperação 1 min 30 s', 'Desaquecimento 5 min leve'] and m['igual'] and m['dir'] and not m['corta'], f'prévia {w}: treino próprio com alvo de ritmo {m}')
        c.close()


def detalhe_mais_claro(b):
    """Ciclo 397: altimetria com distância, atividades parecidas curtas (sem perder a aberta nem a melhor) e um só botão principal sem foto."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const o=[-29.68,-51.13];mutate(s=>{s.act64=A64.base64(s);for(let v=0;v<8;v++){const L=[],t0=Date.now()-(v*2+1)*864e5;for(let i=0;i<=600;i++)L.push([o[0]+i*3/111195,o[1],t0+i*(v===6?900:1000+v*20),50+Math.round(20*Math.sin(i/90)),5]);const a=A64.buildAct(L,{sport:'run',name:'V'+v,src:'gps'});a.id='v397'+v;s.act64.acts.push(a)}s.act64.acts.sort((x,y)=>x.start.localeCompare(y.start))});document.documentElement.classList.add('atlas-fs2')}""")
    ve = "()=>({t:[...document.querySelectorAll('.mt86>ol>li')].map(x=>x.textContent),d:document.querySelectorAll('.mv397 li').length,s:document.querySelector('.mv397>summary').innerText.trim(),e:document.querySelector('.ex397')?.innerText.split(/\\s*\\n\\s*/).join('|'),p:[...document.querySelectorAll('#a64body button.primary')].filter(x=>x.offsetWidth).length,x:document.getElementById('a64dlg').scrollWidth<=document.getElementById('a64dlg').clientWidth+1})"
    p.evaluate("A64.detail('v3975')")
    until(p, "document.querySelector('.mt86 .mv397')")
    r = p.evaluate(ve)
    check(len(r['t']) == 5 and r['d'] == 3 and r['s'] == 'Ver mais 3', f'detalhe: três recentes, a aberta e a melhor à vista {r}')
    check(sum('esta' in x for x in r['t']) == 1 and sum('melhor' in x for x in r['t']) == 1, f'detalhe: a aberta e a melhor vêm marcadas {r["t"]}')
    check(r['e'] == '0 km|0,9|1,8 km' and r['p'] == 1 and r['x'], f'detalhe: distância na altimetria, um botão principal e nada cortado {r}')
    p.click('.mv397>summary')
    check(p.inner_text('.mv397>summary').strip() == 'Ver menos' and p.locator('.mv397 li').first.is_visible(), 'detalhe: Ver mais abre o resto da lista')
    c.close()


def medalhas_em_grupos(b):
    """Ciclo 398: medalhas ganhas e por ganhar em grupos com contagem; sem nenhuma ganha, só aparece o segundo grupo."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    ve = "()=>[...document.querySelectorAll('#md89 .mt398')].map(h=>({t:h.firstChild.data.trim(),n:+h.querySelector('span').textContent,li:h.nextElementSibling.querySelectorAll('li').length,ok:h.nextElementSibling.querySelectorAll('li.ok').length,s:h.nextElementSibling.querySelectorAll('small').length}))"
    abre = "()=>{const e=document.createElement('button');e.dataset.r89='med';document.querySelector('main').append(e);e.click();e.remove()}"
    p.evaluate(abre)
    r = p.evaluate(ve)
    check(len(r) == 1 and r[0]['t'] == 'Para conquistar' and r[0]['n'] == r[0]['li'] == r[0]['s'] and r[0]['ok'] == 0, f'medalhas: sem atividade, só as que faltam {r}')
    p.evaluate("()=>{document.getElementById('md89').close();mutate(s=>{s.act64=A64.base64(s);[1,3,8].forEach(n=>s.act64.acts.push({id:'m398'+n,sport:'run',name:'C',start:shift(today(),-n)+'T06:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}))})}")
    p.evaluate(abre)
    r = p.evaluate(ve)
    check([x['t'] for x in r] == ['Conquistadas', 'Para conquistar'] and all(x['n'] == x['li'] > 0 for x in r) and r[0]['ok'] == r[0]['li'] and r[0]['s'] == 0 and r[1]['ok'] == 0, f'medalhas: dois grupos com contagem certa {r}')
    check(p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.getElementById('md89'))"), 'medalhas: nada passa da largura')
    p.evaluate("()=>{const d=document.getElementById('md89');d.scrollTop=d.scrollHeight}")
    p.click('#md89 [data-r89=x]')
    check(not p.evaluate("document.getElementById('md89').open"), 'medalhas: o botão de fechar continua à mão no fim da lista')
    c.close()


def gravar_esportes_primeiro(b):
    """Ciclo 399: em Gravar, os esportes vêm antes; seguir treino e registrar o que já foi feito são duas linhas que continuam funcionando."""
    c = b.new_context(viewport={'width': 320, 'height': 740}, locale='pt-BR')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:shift(today(),-60),mods:['run','workout'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});document.documentElement.classList.add('atlas-fs2')}")
    abre = "()=>{A64.resetNav();document.getElementById('a64dlg')?.close();document.querySelector('.rec90').click()}"
    p.evaluate(abre)
    until(p, "document.querySelector('.pk399')")
    m = p.evaluate("""()=>{const y=s=>document.querySelector('#a64body '+s).getBoundingClientRect(),g=document.getElementById('a64dlg');
      return {ordem:y('.a64-sports').bottom<=y('.ou166').top+1&&y('.ou166').bottom<=y('.pk399').top+1&&y('.pk399').bottom<=y('.vt113').top+1,n:document.querySelectorAll('.pk399>button').length,h:Math.min(...[...document.querySelectorAll('.pk399>button')].map(x=>x.offsetHeight)),lado:g.scrollWidth<=g.clientWidth+1,uma:document.querySelectorAll('#a64body [data-a69=hub]').length}}""")
    check(m == {**m, 'ordem': True, 'n': 2, 'lado': True, 'uma': 1} and m['h'] >= 48, f'gravar: esportes primeiro e dois atalhos embaixo {m}')
    p.click('.pk399 [data-a69=hub]')
    until(p, "document.getElementById('a64title').textContent==='Treinos e planos'")
    p.evaluate(abre)
    p.click('.pk399 .ja169')
    until(p, "document.getElementById('a64title').textContent!=='Nova atividade'||[...document.querySelectorAll('dialog[open]')].length>1||!document.getElementById('a64dlg').open")
    check(True, 'gravar: os dois atalhos abrem')
    c.close()


def esteira_mostra_a_etapa(b):
    """Ciclo 400: no treino na esteira, o que falta na etapa é o maior número, sem distância zerada nem ritmos vazios; com GPS nada muda."""
    ve = "()=>{const v=id=>{const e=document.getElementById(id);return !!(e&&e.offsetWidth)},f=e=>parseFloat(getComputedStyle(e).fontSize),s=document.querySelector('.wh69>span'),pa=document.getElementById('a64pause').getBoundingClientRect(),sk=document.querySelector('[data-a69=skip]').getBoundingClientRect();return {vis:['a64d','a64c','a64p','a64g','a64t'].filter(v),maior:f(s)>f(document.getElementById('a64t')),pausar:pa.top>=0&&pa.bottom<=innerHeight,pular:sk.bottom<=pa.top+1,lado:(d=>d.scrollWidth-d.clientWidth)(document.getElementById('a64dlg'))}}"
    for w, h, fs in ((360, 740, ''), (320, 700, 'atlas-fs2'), (740, 360, '')):
        c = b.new_context(viewport={'width': w, 'height': h}, locale='pt-BR', service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        p.evaluate("k=>{if(k)document.documentElement.classList.add(k);const q=WO69.TPL[0];WO69.startWo({name:q.name,sport:'run',steps:q.steps},null,{indoor:true})}", fs)
        until(p, "document.querySelector('.es400 .wh69>span')")
        p.evaluate("()=>{A64.state().t0-=65000;A64.draw()}")
        r = p.evaluate(ve)
        check(r['vis'] == ['a64t'] and r['pausar'] and r['lado'] <= 1 and (w > h or r['maior'] and r['pular']), f'esteira {w}x{h}: só o que a esteira mede, com a etapa em destaque {r}')
        c.close()
    c = b.new_context(viewport={'width': 360, 'height': 740}, locale='pt-BR', service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{const q=WO69.TPL[0];WO69.startWo({name:q.name,sport:'run',steps:q.steps},null,{})}")
    until(p, "document.querySelector('.wh69>span')")
    r = p.evaluate(ve)
    check(r['maior'] and r['pausar'] and r['lado'] <= 1, f'na rua, o que falta na etapa é maior que o tempo total, com Pausar na tela {r}')
    check(r['vis'] == ['a64d', 'a64c', 'a64p', 'a64g', 'a64t'] and p.locator('.es400').count() == 0, f'na rua, a tela segue com distância e ritmos {r}')
    c.close()


def visual_leve(b):
    """Ciclo 402: Início, Provas e Treinos sem caixa dentro de caixa, sem passar da tela, e com as animações de aviso terminando sozinhas."""
    for w, fs in ((360, ''), (320, 'atlas-fs2')):
        c = b.new_context(viewport={'width': w, 'height': 760}, locale='pt-BR', service_workers='block')
        p = begin(goto(c, SAUDE))
        p.add_style_tag(content="body *{font-family:'DejaVu Sans',Verdana,sans-serif!important}")
        p.evaluate("k=>{if(k)document.documentElement.classList.add(k);NAV90.go('treinos');document.querySelector('[data-s101=\"treinos.treinar\"]')?.click()}", fs)
        until(p, "document.querySelector('#act64>.ini402')&&document.querySelector('#act64>.fim402')")
        r = p.evaluate("()=>{const f=e=>getComputedStyle(e),a=document.getElementById('act64'),v=[...a.children].filter(e=>e.offsetHeight),l=v.slice(v.findIndex(e=>e.matches('.ini402')));return {fundo:f(a).backgroundColor,ini:v.filter(e=>e.matches('.ini402')).length,fim:v.filter(e=>e.matches('.fim402')).length,cartao:f(a.querySelector('.ini402')).backgroundColor,lado:document.documentElement.scrollWidth-innerWidth}}")
        check(r['fundo'] == 'rgba(0, 0, 0, 0)' and r['cartao'] != r['fundo'] and r['ini'] == r['fim'] == 1 and r['lado'] <= 0, f'treinos {w}px: cartões direto na página e ferramentas em um cartão só {r}')
        p.evaluate("()=>NAV90.go('provas')")
        until(p, "document.querySelector('#run81 .rc81')")
        r = p.evaluate("()=>{const e=document.getElementById('run81'),x=document.querySelector('#run81 .rc81');return {fundo:getComputedStyle(e).backgroundColor,prova:getComputedStyle(x).backgroundColor,sobra:e.clientWidth-x.offsetWidth,lado:document.documentElement.scrollWidth-innerWidth}}")
        check(r['fundo'] == 'rgba(0, 0, 0, 0)' and r['prova'] != r['fundo'] and r['sobra'] <= 2 and r['lado'] <= 0, f'provas {w}px: cada prova é um cartão na largura toda {r}')
        c.close()
    c = b.new_context(viewport={'width': 360, 'height': 760}, locale='pt-BR', service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, "document.querySelector('#nav90 .rec90 i')")
    check(p.evaluate("()=>{const r=document.querySelector('#nav90 .rec90');r.classList.add('on');const n=getComputedStyle(r.querySelector('i'));const ok=n.animationName==='rec90'&&n.animationIterationCount==='12';r.classList.remove('on');return ok}"), 'gravando: o botão pulsa e depois descansa, para poupar bateria')
    c.close()


def virada(b):
    """Virada do ano: a retrospectiva do ano que acabou continua à mão depois da primeira atividade do ano novo."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2027, 1, 2, 15, 0))
    poe = "L=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=L.map(([d,sp,dist],i)=>({id:'v'+i,sport:sp,name:'V',start:d+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:3600,elapsed:3600,gain:0,splits:[],best:{}}))});render()}"
    p.evaluate(poe, [['2025-01-01', 'run', 4000], ['2025-06-10', 'run', 6000], ['2026-05-10', 'run', 5000], ['2026-12-30', 'run', 7000]])
    p.evaluate("NAV90.go('voce')")
    p.click('#sg101 [data-s101="voce.evol"]')
    p.evaluate("document.querySelectorAll('.mm86').forEach(d=>d.open=true)")
    check('Nenhuma atividade neste mês ainda' in p.inner_text('.mm86') and '0,00' not in p.inner_text('.mm86 p'), 'virada: mês que começa vazio não mostra 0 km em 0 atividades')
    p.evaluate(poe, [['2025-01-01', 'run', 4000], ['2025-06-10', 'run', 6000], ['2026-05-10', 'run', 5000], ['2026-12-30', 'run', 7000], ['2027-01-01', 'run', 3000]])
    p.click('#act64 [data-c84=year]')
    t = lambda: p.inner_text('#a64dlg')
    check('Seu 2026 no esporte' in t() and '12,00' in t() and 'Em 2025: 2 atividades, 10,00 km' in t(), f'virada: em janeiro abre o ano que acabou, comparado com o anterior {t()!r}')
    until(p, "document.querySelectorAll('.yr84p .i88,.yr84l span .i88').length")  # os ícones entram no próximo quadro
    g = p.evaluate("()=>{const b=[...document.querySelectorAll('.yr84g div')],h=b.map(x=>Math.round(x.querySelector('i').getBoundingClientRect().height));return {n:b.length,h,on:b.findIndex(x=>x.className==='on'),t:document.querySelector('.yr84g').getAttribute('aria-label'),i:document.querySelectorAll('.yr84p .i88,.yr84l span .i88').length,p:document.querySelectorAll('.yr84p,.yr84l li').length,b:document.querySelector('[data-c84=year]:not(.an141 *)').textContent.trim()}}")
    check(g['n'] == 12 and g['on'] == 4 and g['h'][4] > 60 and g['h'][11] == g['h'][4] and g['h'][0] == 0 and 'maio, 1h00; dezembro, 1h00' in g['t'] and g['i'] == g['p'] and g['b'] == 'Seu 2026', f'virada: o ano mostra os 12 meses em barras e ícones do app {g}')
    p.clock.set_fixed_time(dt.datetime(2027, 1, 5, 15, 0))
    p.evaluate('()=>render()')
    w = p.evaluate("document.getElementById('w73').textContent")
    check('Nenhuma atividade ainda' in w and '0:00' not in w and '0 ativ' not in w, f'virada: a semana vazia é dita em palavras {w!r}')
    p.clock.set_fixed_time(dt.datetime(2027, 2, 2, 15, 0))
    p.evaluate('()=>render()')
    check(p.evaluate("document.querySelector('#act64 [data-c84=year]').textContent.trim()") == 'Seu ano', 'virada: com o app aberto, o botão troca de nome quando o mês muda')
    p.clock.set_fixed_time(dt.datetime(2027, 1, 2, 15, 0))
    p.click('.an141 [data-y="2027"]')
    check('Seu 2027 no esporte' in t() and '\natividade\n' in t() and '1 dia' not in t().replace('dia ativo', '') and 'Em 2026' not in t(), 'virada: o ano novo fica a um toque')
    g = p.evaluate("()=>{const P=CanvasRenderingContext2D.prototype,f=P.fillText,k=P.stroke,T=[];let n=0;P.fillText=function(t,...a){T.push(t);return f.call(this,t,...a)};P.stroke=function(...a){if(a[0] instanceof Path2D)n++;return k.apply(this,a)};const c=HTMLAnchorElement.prototype.click;let u='';HTMLAnchorElement.prototype.click=function(){u=this.href};try{document.querySelector('.an141 [data-y=\"2026\"]').click();document.querySelector('[data-c84=yshare]').click()}finally{P.fillText=f;P.stroke=k;HTMLAnchorElement.prototype.click=c}return {T,n,u:u.slice(0,15)}}")
    check(''.join(x for x in g['T'] if len(x) == 1 and x.isalpha()) == 'JFMAMJJASOND' and 'Corrida' in g['T'] and g['n'] > 0 and not any(ord(ch) > 0x2600 for x in g['T'] for ch in x) and g['u'].startswith('data:image/jpeg'), f'virada: a imagem do ano traz os 12 meses e os ícones do app {g}')
    p.click('.an141 [data-y="2025"]')
    check('Seu 2025 no esporte' in t() and p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()") and not p.evaluate(AUDIT), 'virada: anos antigos também, em 320 px')
    p.evaluate("()=>{document.getElementById('a64dlg').close();mutate(s=>{s.my82=[{id:'x',nome:'Fui',data:'2026-12-30',dist:[7]},{id:'y',nome:'Não fui',data:'2026-08-30',dist:[5]}]})}")
    p.click('#act64 [data-c84=year]')
    check('Provas: 1' in t(), 'retrospectiva: prova salva em que a pessoa não correu não conta')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.evaluate(poe, [['2026-12-30', 'workout', 0]])
    p.click('#act64 [data-c84=year]')
    check('km' not in t() and '1 semana com atividade' in t(), 'retrospectiva: quem não mede distância não vê 0 km')
    c.close()


def hora_errada(b):
    """Um ponto do GPS com a hora adiantada não interrompe a gravação: ele sai, e o resto da corrida continua entrando."""
    c, p = gravar(b)
    r = p.evaluate("""()=>{const o=[-29.68,-51.13],T=Date.now()-36e5,P=k=>[o[0]+k*8/111195,o[1],T+k*3000,20,5];
      const corre=(adianta)=>{if(state.act64)mutate(s=>{s.act64.acts=[]});A64.resetNav();A64.startRec('run','',{});const r=A64.state();r.t0=T;
        for(let k=0;k<200;k++){if(adianta[k])for(const d of adianta[k])A64.feed([o[0],o[1],T+k*3000-1500+d,20,5]);A64.feed(P(k))}
        const v=Math.round(r.sum.dist),n=r.pts.length,visto=r.seen-T;A64.finishRec();const a=state.act64.acts.at(-1);return [n,v,a&&a.dist,visto]};
      return {certo:corre({}),um:corre({100:[864e5]}),dois:corre({100:[864e5,2*864e5]}),comeco:corre({0:[864e5]}),semHora:corre({50:[NaN]})}}""")
    k = r['certo']
    check(k[0] == 200 and k[2] > 1500, f'hora errada: corrida de referência {k}')
    for n in ('um', 'dois', 'comeco', 'semHora'):
        q = r[n]
        check(q[0] == 200 and abs(q[1] - k[1]) <= 2 and abs(q[2] - k[2]) <= 2 and q[3] == k[3], f'hora errada: {n}, a corrida entra inteira {q}')
    c.close()


def outros_esportes(b):
    """Natação em metros, e quem não corre não vê botões que não servem para o esporte."""
    c = b.new_context(viewport={'width': 320, 'height': 800})
    p = begin(goto(c, SAUDE))
    poe = "([sp,dist])=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}]};s.act64=A64.base64(s);s.act64.acts=[9,2].map(d=>({id:'e'+d,sport:sp,name:'Sessão',start:shift(today(),-d)+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:2700,elapsed:2700,gain:0,splits:[],best:{}}))});render();A64.resetNav();A64.detail('e2')}"
    corpo = lambda: p.inner_text('#a64body')
    p.evaluate(poe, ['swim', 1210])
    t = corpo()
    check('1.210 m' in t and '1,21 km' not in t and 'Ritmo médio' in t and '3:43 /100 m' in t.replace('\u00a0', ' '), f'natação: distância em metros {t!r}')
    check(p.locator('#a64body [data-a64=gpx]').count() == 0, 'atividade sem trajeto: não oferece exportar o trajeto')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64all').click()}")
    check('1.210 m' in corpo().replace('\u00a0', ' ') and p.locator('#a64body [data-a64=gearv]').count() == 0, 'natação: lista em metros, sem equipamentos')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('voce')}")
    p.click('#sg101 [data-s101="voce.evol"]')
    check(not p.is_visible('#act64 [data-c84=heat]') and p.is_visible('#act64 [data-c84=year]'), 'evolução: sem trajeto, o mapa de calor some de verdade')
    p.click('#act64 [data-c84=year]')
    check('2.420 m' in corpo(), 'retrospectiva: natação em metros')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('treinos')}")
    p.click('#sg101 [data-s101="treinos.treinar"]')
    check(not p.is_visible('#calc125'), 'natação: sem calculadora de ritmo de corrida')
    p.evaluate(poe, ['run', 5000])
    check('5,00 km' in corpo(), 'corrida: continua em km')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64all').click()}")
    check(p.locator('#a64body [data-a64=gearv]').count() == 1, 'corrida: equipamentos continuam')
    p.evaluate("()=>document.getElementById('a64dlg').close()")
    p.click('#sg101 [data-s101="treinos.treinar"]')
    check(p.is_visible('#calc125'), 'corrida: a calculadora continua')
    c.close()


def meus_percursos(b):
    """Meus percursos: guardar de uma atividade ou GPX, seguir, mandar por link sem mostrar a casa e recusar o que vem adulterado."""
    faz = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')

    def pagina():
        c = b.new_context(viewport={'width': 320, 'height': 700}, has_touch=True)
        c.add_init_script(GPS + "window.__zap=[];window.__arq=[];AtlasNative.shareText=(t,w)=>__zap.push(t);AtlasNative.saveFile=(n,m,d)=>__arq.push([n,m,d]);")
        p = begin(goto(c, SAUDE))
        p.on('pageerror', lambda e: erros.append(str(e)))
        p.evaluate("()=>{mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});render()}")
        return c, p

    erros, ok = [], []
    c, p = pagina()
    tit = lambda: p.inner_text('#a64title')
    msg = lambda: p.inner_text('#a64msg')
    tela = lambda: p.evaluate("()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth+1}") and not p.evaluate(AUDIT)
    p.evaluate("()=>NAV90.go('treinos')")
    check(p.locator('#per157').count() == 0, 'percursos: sem nenhum guardado, a aba Treinos não ganha mais uma linha')
    p.click('#loc112 button')
    p.click('#lo112 [data-p157=abre]')
    ok.append(tela())
    check(tit() == 'Meus percursos' and 'Guardar percurso' in p.inner_text('#a64body'), 'percursos: vazio, explica como guardar')
    # quadra de 1,2 km de lado, com pontos a cada 6 m
    p.evaluate("""()=>{const o=[-29.68,-51.13],ll=(x,y)=>[o[0]+y/111195,o[1]+x/(111195*Math.cos(o[0]*Math.PI/180))],W=[[0,0],[0,1200],[1200,1200],[1200,0],[0,0]],P=[];let t=Date.now()-864e5;for(let i=1;i<W.length;i++)for(let k=1;k<=200;k++)P.push([...ll(W[i-1][0]+(W[i][0]-W[i-1][0])*k/200,W[i-1][1]+(W[i][1]-W[i-1][1])*k/200),t+=2000,20,5]);
      const a=A64.buildAct(P,{sport:'run',name:'Quadra <b>grande</b>',src:'gps'});A64.saveAct(a);window.__a=a.id;A64.resetNav();A64.detail(a.id)}""")
    p.click('[data-p157=novo]')
    ok.append(tela())
    check(tit() == 'Guardar percurso' and p.input_value('#n157') == 'Quadra <b>grande</b>' and p.evaluate('!state.per157'), 'percursos: a atividade vira percurso, com o nome para conferir')
    p.fill('#n157', ' ')
    p.click('[data-p157=guarda]')
    check('nome' in msg(), 'percursos: pede o nome')
    p.fill('#n157', 'Quadra <b>boa</b>')
    p.click('[data-p157=guarda]')
    ok.append(tela())
    g = p.evaluate("()=>{const c=state.per157[0];return {n:state.per157.length,p:RP157.pts(c).length,m:RP157.metros(RP157.pts(c)),k:Object.keys(c).sort().join()}}")
    check(g['n'] == 1 and g['p'] <= 12 and 4700 < g['m'] < 4850 and g['k'] == 'de,id,la,lo,nome,sport', f'percursos: guarda só o desenho, simplificado e sem horários {g}')
    check(p.inner_text('#a64body h3') == 'Quadra <b>boa</b>' and p.locator('#a64body h3 b').count() == 0 and p.locator('#a64body .mp106').count() == 1, 'percursos: mostra o mapa e não interpreta o nome como código')
    p.evaluate("()=>{A64.resetNav();A64.detail(__a)}")
    p.click('[data-p157=novo]')
    check(tit() == 'Percurso' and p.evaluate('state.per157.length') == 1, 'percursos: o mesmo caminho não entra duas vezes')
    # enviar
    p.click('[data-p157=envia]')
    ok.append(tela())
    check(p.is_checked('#h157'), 'percursos: ao enviar um percurso gravado, esconder o começo e o fim já vem marcado')
    p.click('[data-p157=whats]')
    t = p.evaluate('__zap[0]')
    cod = t.rsplit('#t=', 1)[1]
    r = p.evaluate("k=>{const c=RP157.read(k),P=RP157.pts(c),o=RP157.pts(state.per157[0])[0];return {m:RP157.metros(P),perto:Math.min(...P.map(q=>A64.hav(q,o))),k:Object.keys(c).sort().join()}}", cod)
    check(r['perto'] > 190 and 3900 < r['m'] < 4500 and '/treino.html#t=' in t and '-29.68000,-51.13000' not in t, f'percursos: a mensagem não mostra de onde a pessoa saiu {r} {t!r}')
    p.uncheck('#h157')
    p.click('[data-p157=whats]')
    m = p.evaluate("k=>RP157.metros(RP157.pts(RP157.read(k)))", p.evaluate('__zap[1]').rsplit('#t=', 1)[1])
    check(4700 < m < 4850, f'percursos: inteiro, só se a pessoa desmarcar {m}')
    p.click('.a64-back')
    p.click('[data-p157=gpx]')
    n, mime, d = p.evaluate('__arq[0]')
    d = base64.b64decode(d).decode()
    check(n.endswith('.gpx') and '&lt;b&gt;' in d and '<time>' not in d and d.count('<trkpt') == g['p'], 'percursos: o arquivo para o relógio sai sem horários')
    # seguir
    for k, prim in (('segue', 0), ('volta', -1)):
        p.evaluate("()=>RP157.ver(state.per157[0].id,true)")
        p.click(f'[data-p157={k}]')
        p.evaluate("()=>document.getElementById('lj118')?.click()")
        r = p.evaluate("()=>{const r=A64.state().rt136,a=A64.decInts(r.la),c=A64.decInts(state.per157[0].la);return {n:r.n,ig:JSON.stringify(a)===JSON.stringify(c),inv:JSON.stringify(a)===JSON.stringify([...c].reverse())}}")
        check(r['n'] == 'Quadra <b>boa</b>' and (r['ig'] if prim == 0 else r['inv']), f'percursos: {k} começa a gravação com o percurso {r}')
        p.evaluate("()=>{A64.finishRec();localStorage.removeItem('atlas.rec64');document.getElementById('a64dlg').close()}")
    # GPX só desenhado, em rota ou em trilha
    p.evaluate('()=>RP157.abre()')
    pt = lambda tag, i: f'<{tag} lat="{-29.6 + i * 1e-3:.5f}" lon="{-53.8 + (i % 7) * 1e-3:.5f}"/>'
    gpx = lambda corpo, nome='volta_do_lago.gpx': {'name': nome, 'mimeType': 'application/gpx+xml', 'buffer': ('<gpx>' + corpo + '</gpx>').encode()}
    p.set_input_files('#g157', gpx('<rte>' + ''.join(pt('rtept', i) for i in range(40)) + '</rte>'))
    until(p, "document.getElementById('a64title').textContent==='Guardar percurso'")
    check(p.input_value('#n157') == 'volta do lago', 'percursos: GPX sem horário entra, e sem nome usa o do arquivo')
    p.click('[data-p157=guarda]')
    p.click('[data-p157=envia]')
    check(not p.is_checked('#h157'), 'percursos: rota desenhada vai inteira, a não ser que a pessoa peça')
    p.evaluate('()=>RP157.abre()')
    ok.append(tela())
    check(p.evaluate("()=>{const e=document.getElementById('per157');return !!e&&getComputedStyle(e).display==='block'}"), 'percursos: com um guardado, a linha aparece na aba Treinos')
    check(p.locator('.l157 li').count() == 2, 'percursos: a lista mostra os dois')
    for corpo, diz in (('<x/>', 'não tem um percurso'), ('<rte>' + '<rtept lat="95" lon="0"/>' * 3 + '</rte>', 'fora do mapa'), ('<rte>' + pt('rtept', 1) * 5 + '</rte>', 'curto demais'), ('<rte', 'inválido')):
        p.set_input_files('#g157', gpx(corpo))
        until(p, f"document.getElementById('a64msg').textContent.includes('{diz}')")
    check(p.evaluate('state.per157.length') == 2, 'percursos: arquivo ruim é explicado e não entra')
    # percurso longo: cabe no link sem se afastar mais de 20 m, ou pede o arquivo
    r = p.evaluate("""()=>{const faz=(n,z)=>{const P=[];for(let i=0;i<n;i++)P.push([-29.6+i*1e-4+Math.sin(i/9)*z,-53.8+i*8e-5+Math.cos(i/7)*z]);return RP157.novo(P,'ride','Longo','gpx')};const a=faz(3200,3e-4),k=RP157.code(a),q=RP157.read(k);let e='';try{RP157.code(faz(9000,2e-3))}catch(x){e=x.message}return {u:TR114.site().length+14+k.length,d:Math.abs(RP157.metros(RP157.pts(q))-RP157.metros(RP157.pts(a)))/RP157.metros(RP157.pts(a)),menos:RP157.pts(q).length<RP157.pts(a).length,e}}""")
    check(r['u'] <= 2000 and r['d'] < .08 and r['menos'] and 'GPX' in r['e'], f'percursos: o link tem limite {r}')
    # cópia de segurança
    r = p.evaluate("""()=>{const a=JSON.parse(JSON.stringify(state)),b=JSON.parse(JSON.stringify(state));b.per157=[{...b.per157[0],id:'x1'},{...b.per157[0],id:'x2',la:b.per157[1].la,lo:b.per157[1].lo}];const n=mergeBackup(a,b).per157.length,q=a.per157[0];const ruim=x=>{try{validate({...a,per157:x});return false}catch{return true}};return {n,r:[{},[{...q,la:'~'}],[{...q,nome:''}],[q,q],[{...q,sport:'constructor'}],[{...q,la:'<img>'}]].map(ruim),ok:!ruim(a.per157)}}""")
    check(r['n'] == 2 and all(r['r']) and r['ok'], f'percursos: a cópia junta sem repetir e recusa dados inválidos {r}')
    p.click('.l157 li button')
    p.click('[data-p157=nome]')
    p.fill('#n157', 'Lago')
    p.click('[data-p157=guarda]')
    check(p.inner_text('#a64body h3') == 'Lago' and p.evaluate('state.per157.length') == 2, 'percursos: dá para mudar o nome')
    p.click('[data-p157=tira]')
    check(p.evaluate('state.per157.length') == 2, 'percursos: remover pede confirmação')
    p.click('[data-p157=tira]')
    check(p.evaluate('state.per157.length') == 1 and p.evaluate('state.act64.acts.length') >= 1, 'percursos: remove só o percurso')
    c.close()

    # quem recebe
    c, p = pagina()
    p.evaluate("()=>{location.hash='#treino=" + cod + "'}")
    until(p, "document.getElementById('a64title')?.textContent==='Percurso recebido'")
    ok.append(tela())
    check(p.evaluate('!state.per157') and 'seguro' in p.inner_text('#a64body'), 'percursos: recebido, nada é salvo sem o toque')
    p.click('[data-p157=aceita]')
    check(tit() == 'Percurso' and p.evaluate("state.per157[0].de") == 'link', 'percursos: guardado com um toque')
    check(all(ok), f'percursos: as telas cabem em 320 px e passam na auditoria {ok}')
    bom = json.loads(base64.urlsafe_b64decode(cod + '=' * (-len(cod) % 4)))
    def com(i, v):
        d = list(bom)
        d[i] = v
        return d
    ruins = [com(1, ' '), com(1, {}), com(2, 4), com(2, 'length'), com(3, ''), com(3, 5), com(3, bom[3][:-3]), com(3, '~' * 40), com(3, '<svg onload=x>'), com(4, None), com(4, bom[4] + '??'), bom + [1], bom[:4], [4, 'x', 0, '??', '??']]
    r = [p.evaluate('k=>RP157.read(k)', faz(x)) for x in ruins]
    check(p.evaluate('k=>!!RP157.read(k)', faz(bom)) and not any(r), f'percursos: recusa {len(ruins)} links adulterados {[ruins[i] for i, x in enumerate(r) if x]}')
    check(not erros, f'percursos: sem erros {erros}')
    c.close()

    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile')
    pedidos = []
    c.on('request', lambda q: pedidos.append(q.url))
    p = goto(c, PUB + 'treino.html#t=' + cod)
    x = p.inner_text('main')
    check(re.search(r'Percurso recebido · Corrida, (3,9|4,[0-4])', x) and p.locator('#m').is_visible() and p.locator('h1 b').count() == 0 and 'Para receber um percurso' in x, f'página do percurso: mostra o desenho e a distância {x!r}')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and len(pedidos) == 1, 'página do percurso: acessível, sem rolagem lateral e sem outro acesso à rede')
    p.evaluate("()=>{location.hash='#t=" + faz(com(3, '<x>')) + "'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(not p.locator('#m').is_visible(), 'página do percurso: link ruim é avisado')
    c.close()


def treinao_link(b):
    """Convite de treinão por link: quem recebe confere antes de salvar, e o que vem adulterado não entra."""
    faz = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
    larga = "()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth+1}"

    def pagina(dia='2026-12-24T10:00:00', w=320):
        c = b.new_context(viewport={'width': w, 'height': 700}, has_touch=True)
        c.clock.install(time=dt.datetime.fromisoformat(dia))
        c.add_init_script(GPS + "window.__zap=[];window.__ics=[];window.__abre=[];window.__rem=[];AtlasNative.shareText=(t,w)=>__zap.push([t,w]);AtlasNative.saveFile=(n,m,d)=>__ics.push([n,m,d]);AtlasNative.setReminders=x=>{__rem.push(JSON.parse(x))};AtlasNative.requestNotificationPermission=()=>{};window.open=u=>{__abre.push(u)};")
        p = begin(goto(c, SAUDE))
        p.evaluate("()=>{mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});render()}")
        return c, p

    c, p = pagina()
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    msg = lambda: p.inner_text('#a64msg')
    tit = lambda: p.inner_text('#a64title')
    tela = lambda: p.evaluate(larga) and not p.evaluate(AUDIT)
    p.evaluate('()=>WO69.hub()')
    p.click('[data-c156=novo]')
    check(p.input_value('#d156') == '2026-12-26' and p.locator('#s156').count() == 0, 'treinão: sugere o próximo sábado e não pergunta o esporte a quem só tem um')
    ok = [tela()]
    p.click('[data-c156=confere]')
    check('nome' in msg() and p.evaluate("document.activeElement.id") == 'n156', 'treinão: pede o nome e leva ao campo')
    p.fill('#n156', 'Longão <b>da</b> turma')
    p.click('[data-c156=confere]')
    check('ponto de encontro' in msg(), 'treinão: pede o ponto de encontro')
    p.fill('#o156', 'Parque Itaimbé, Santa Maria')
    p.click('[data-c156=testa]')
    check(p.evaluate('__abre.at(-1)') == 'https://www.google.com/maps/search/?api=1&query=Parque%20Itaimb%C3%A9%2C%20Santa%20Maria', 'treinão: dá para conferir o lugar no mapa antes de enviar')
    p.fill('#d156', '2026-12-23')
    p.click('[data-c156=confere]')
    check('já passaram' in msg(), 'treinão: não aceita data passada')
    p.fill('#d156', '2026-12-26')
    p.click('.f156 summary')
    p.fill('#m156', 'https://exemplo.com/maps')
    p.click('[data-c156=confere]')
    check('Google Maps' in msg(), 'treinão: só aceita link do Google Maps')
    p.fill('#m156', '')
    p.fill('[data-g156="0"]', '5 km a 6:30/km')
    p.fill('[data-g156="2"]', '10 km a 5:30/km')
    p.fill('#r156', 'Leve água')
    p.click('[data-c156=confere]')
    ok.append(tela())
    check(tit() == 'Enviar convite' and 'Sábado, 26/12, às 06:30' in p.inner_text('#a64body') and p.locator('#a64body h3 b').count() == 0 and p.evaluate('!state.tre156'), 'treinão: mostra o convite antes, sem interpretar o nome como código e sem salvar')
    p.click('.a64-back')
    check(p.input_value('#n156') == 'Longão <b>da</b> turma' and p.input_value('[data-g156="2"]') == '10 km a 5:30/km', 'treinão: Voltar mantém o que foi escrito')
    p.click('[data-c156=confere]')
    p.click('[data-c156=whats]')
    t, zap = p.evaluate('__zap[0]')
    check(zap and all(x in t for x in ['Longão', 'Sábado, 26/12, às 06:30', 'Onde: Parque Itaimbé', 'Mapa: https://www.google.com/maps/', '• 5 km a 6:30/km', '• 10 km a 5:30/km', 'Leve água', '/treino.html#t=']), f'treinão: a mensagem serve também para quem não tem o app {t!r}')
    cod = t.rsplit('#t=', 1)[1]
    dados = json.loads(base64.urlsafe_b64decode(cod + '=' * (-len(cod) % 4)))
    check(dados == [3, 'Longão <b>da</b> turma', 0, '2026-12-26T06:30', 'Parque Itaimbé, Santa Maria', 0, ['5 km a 6:30/km', '10 km a 5:30/km'], 'Leve água'], f'treinão: o link leva só o que a pessoa escreveu {dados}')
    p.click('.a64-back')
    p.fill('#h156', '07:00')
    p.click('[data-c156=confere]')
    p.click('[data-c156=whats]')
    check(p.evaluate('state.tre156.length') == 1 and p.evaluate('state.tre156[0].quando') == '2026-12-26T07:00', 'treinão: corrigir e enviar de novo não cria outro')
    c.close()

    # quem recebe
    c, p = pagina()
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.evaluate("()=>{location.hash='#treino=" + cod + "'}")
    p.clock.run_for(1000)
    until(p, "document.getElementById('a64title')?.textContent==='Convite recebido'")
    ok.append(tela())
    check(p.evaluate('!state.tre156') and 'conhece quem organiza' in p.inner_text('#a64body'), 'treinão: ao receber, nada é salvo sem o toque')
    p.click('[data-c156=salva]')
    ok.append(tela())
    check(tit() == 'Treinão' and p.evaluate('state.tre156.length') == 1, 'treinão: Eu vou salva o convite')
    p.click('[data-c156=vou]')
    check(p.evaluate('__zap.at(-1)[0]') == 'Eu vou no Longão <b>da</b> turma, sábado, 26/12, às 06:30.', 'treinão: avisa quem convidou')
    p.click('[data-c156=agenda]')
    n, m, d = p.evaluate('__ics[0]')
    d = base64.b64decode(d).decode()
    check(n.endswith('.ics') and m == 'text/calendar' and 'DTSTART:20261226T063000\r\n' in d and 'LOCATION:Parque Itaimbé\\, Santa Maria' in d and all(len(x.encode()) <= 75 for x in d.split('\r\n')), 'treinão: vai para a agenda com hora e lugar')
    check(all(ok), f'treinão: as telas cabem em 320 px e passam na auditoria {ok}')
    p.evaluate("c=>TR114.acha('#t='+c)&&(document.getElementById('a64dlg').close(),location.hash='#treino='+c)", cod)
    p.clock.run_for(1000)
    until(p, "document.getElementById('a64dlg').open")
    check(tit() == 'Treinão' and p.evaluate('state.tre156.length') == 1, 'treinão: o mesmo convite não entra duas vezes')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('inicio');render()}")
    check(p.locator('#cv156').is_visible() and 'Treinão, sábado, 26/12, às 06:30' in p.inner_text('#cv156') and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'treinão: aparece no Início na semana do encontro')
    p.evaluate("()=>NAV90.go('treinos')")
    check(not p.locator('#cv156').is_visible(), 'treinão: fica só no Início')
    p.evaluate("()=>atlasShell.salvaLembrete('06:00')")
    p.clock.run_for(2500)
    av = lambda: p.evaluate("()=>__rem.at(-1).map(x=>[new Date(x.at).getDate(),x.body])")
    check([25, 'Amanhã, às 06:30: Longão <b>da</b> turma'] in av() and any(x[0] == 26 and 'Hoje, às 06:30' in x[1] for x in av()), f'treinão: o lembrete avisa na véspera e no dia {av()}')
    p.evaluate("()=>atlasShell.salvaLembrete('08:00')")
    for _ in range(4):  # gravar os dados termina no tempo real e recomeça a espera do aviso, que corre no relógio simulado
        p.clock.run_for(2500)
        if not any('Hoje, às' in x[1] for x in av()): break
        p.wait_for_timeout(200)
    check(not any('Hoje, às' in x[1] for x in av()), f'treinão: não avisa depois que o treinão começou {av()}')
    r = p.evaluate("""()=>{const a=JSON.parse(JSON.stringify(state)),b=JSON.parse(JSON.stringify(state));b.tre156=[{...b.tre156[0],id:'outro'},{...b.tre156[0],id:'novo',nome:'Mais um'}];const m=mergeBackup(a,b).tre156.map(x=>x.id);const ruim=x=>{try{validate({...a,tre156:x});return false}catch{return true}};const q=a.tre156[0];return {n:m.length,novo:m.includes('novo'),ruins:[{},[{...q,mapa:'javascript:alert(1)'}],[{...q,quando:'2026-02-31T07:00'}],[q,q],[{...q,sport:'constructor'}]].map(ruim)}}""")
    check(r['n'] == 2 and r['novo'] and all(r['ruins']), f'treinão: a cópia de segurança junta sem repetir e recusa dados inválidos {r}')
    p.evaluate("()=>{CV156.ver(state.tre156[0].id,true)}")
    p.click('[data-c156=tira]')
    check(p.evaluate('state.tre156.length') == 1, 'treinão: remover pede confirmação')
    p.click('[data-c156=tira]')
    check(p.evaluate('!state.tre156') and p.locator('#cv156').count() == 0, 'treinão: removido, sai da lista e do Início')

    bom = [3, 'x', 0, '2026-12-26T06:30', 'Praça', 0, [], 0]
    def com(i, v):
        d = list(bom)
        d[i] = v
        return d
    ruins = [com(1, ' \u202e '), com(1, {}), com(2, 9), com(2, 'length'), com(3, '2026-13-01T06:30'), com(3, '2026-02-30T06:30'), com(3, '2026-12-26T25:00'), com(3, 1), com(4, ''), com(6, ['a'] * 5), com(6, [1]), com(6, ['']), com(6, 'abc'), com(7, 5), bom + [1], bom[:7]]
    ruins += [com(5, u) for u in ['javascript:alert(1)', 'http://www.google.com/maps', 'https://www.google.com/url?q=https://mau.com', 'https://www.google.com.mau.com/maps', 'https://a@www.google.com/maps', 'https://maps.app.goo.gl@mau.com/x', 'https://goo.gl/abc', 'https://www.google.com/mapsx', 'https://www.google.com/maps/../url?q=x', 1]]
    r = [p.evaluate('c=>CV156.read(c)', faz(x)) for x in ruins]
    check(p.evaluate('c=>!!CV156.read(c)', faz(bom)) and not any(r), f'treinão: recusa {len(ruins)} convites adulterados {[ruins[i] for i, x in enumerate(r) if x]}')
    check(all(p.evaluate('u=>CV156.mapaOK(u)', u) for u in ['https://maps.app.goo.gl/AbC123', 'https://www.google.com/maps/place/X/@-29.6,-53.8,17z', 'https://maps.google.com/?q=-29.6,-53.8', 'https://goo.gl/maps/abc']), 'treinão: aceita os formatos comuns de link do Google Maps')
    p.evaluate('c=>TR114.cola()')
    p.fill('#cl114', t)
    p.click('[data-t114=ver]')
    check(tit() == 'Convite recebido', 'treinão: dá para colar a mensagem inteira')
    p.evaluate("()=>CV156.recebe({nome:'Velho',sport:'run',quando:'2026-12-01T06:30',onde:'Praça',grupos:[]})")
    check('já passou' in p.inner_text('#a64body') and p.locator('[data-c156=salva]').count() == 0, 'treinão: convite antigo não é salvo')
    check(not erros, f'treinão: sem erros {erros}')
    c.close()

    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile')
    pedidos = []
    c.on('request', lambda q: pedidos.append(q.url))
    p = goto(c, PUB + 'treino.html#t=' + cod)
    x = p.inner_text('main')
    check(p.inner_text('h1') == 'Longão <b>da</b> turma' and p.locator('h1 b').count() == 0 and 'Sábado, 26/12/2026, às 06:30' in x and 'Onde: Parque Itaimbé' in x and 'Para receber um convite' in x, f'página do convite: mostra dia, hora, lugar e grupos {x!r}')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and len(pedidos) == 1, 'página do convite: acessível, sem rolagem lateral e sem outro acesso à rede')
    p.evaluate("()=>{location.hash='#t=" + faz(com(3, 'amanhã')) + "'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(True, 'página do convite: link ruim é avisado')
    c.close()


def plano_4_perguntas(b):
    """Plano em 4 perguntas: a indicação parte do que a pessoa corre hoje, e o lembrete só liga com o pedido dela."""
    def pagina(dia='2026-12-24T10:00:00', mods="[{sp:'run',obj:'cond',lvl:'ini'}]", w=320, extra=''):
        c = b.new_context(viewport={'width': w, 'height': 640}, has_touch=True)
        c.clock.install(time=dt.datetime.fromisoformat(dia))
        c.add_init_script(GPS + "window.__pede=0;window.__rem=[];window.AtlasNative.setReminders=x=>{__rem.push(JSON.parse(x))};window.AtlasNative.requestNotificationPermission=()=>{__pede++;setTimeout(()=>atlasShell.onNotifyPermission(!window.__nega),20)};" + extra)
        p = begin(goto(c, SAUDE))
        p.evaluate("()=>{mutate(s=>{s.prof84={mods:%s}});render()}" % mods)
        return c, p
    titulo = lambda p: p.inner_text('#a64title')
    larga = "()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth+1}"

    c, p = pagina()
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    ind = p.evaluate("()=>{const o={};for(const k of ['ini','5','10','21','42','rap'])o[k]=[0,3,5,10,21].map(b=>PL143.indica(k,b,false).id).join(' ');o.ini42=PL143.indica('42',21,true).id;return o}")
    check(ind == {'ini': '3k 5k 10k 10k 10k', '5': '5k 5k 5kr 5kr 5kr', '10': '5k 5k 10k 10k 10k', '21': '5k 5k 10k 21k 21k', '42': '5k 5k 10k 21k 42k', 'rap': '3k 3kr 5kr 5kr 5kr', 'ini42': '21k'}, f'plano em 4 perguntas: nunca indica mais do que a base de hoje {ind}')
    p.evaluate('()=>WO69.hub()')
    p.click('[data-q143=abre]')
    check(titulo(p) == 'Pergunta 1 de 4' and p.evaluate("document.activeElement.id==='t143'") and p.locator('.op143').count() == 6, 'plano em 4 perguntas: abre na primeira, com o foco na pergunta')
    ok = [p.evaluate(larga) and not p.evaluate(AUDIT)]
    p.click('.op143[data-v="10"]')
    check(titulo(p) == 'Pergunta 2 de 4' and p.locator('.op143[aria-pressed=true]').count() == 0, 'plano em 4 perguntas: sem histórico, nenhuma resposta vem marcada')
    ok.append(p.evaluate(larga) and not p.evaluate(AUDIT))
    p.click('.op143[data-v="5"]')
    p.click('.dw143 input[value="6"]')
    p.click('[data-q143="3"]')
    check(titulo(p) == 'Pergunta 3 de 4' and '3 dias' in p.inner_text('#a64msg'), 'plano em 4 perguntas: pede exatamente 3 dias')
    ok.append(p.evaluate(larga) and not p.evaluate(AUDIT))
    p.click('.dw143 input[value="0"]')
    p.click('[data-q143="3"]')
    check(p.input_value('[name=c143]:checked') == '2026-12-28', 'plano em 4 perguntas: com um dia da semana já passado, sugere a segunda-feira')
    check(not p.is_checked('#l143') and p.evaluate('__pede') == 0, 'plano em 4 perguntas: o lembrete vem desligado e nada pede permissão antes')
    ok.append(p.evaluate(larga) and not p.evaluate(AUDIT))
    p.click('.a64-back')
    p.click('.a64-back')
    check(titulo(p) == 'Pergunta 2 de 4' and p.get_attribute('.op143[aria-pressed=true]', 'data-v') == '5', 'plano em 4 perguntas: Voltar mostra a resposta dada')
    p.click('.op143[data-v="5"]')
    check(p.is_checked('.dw143 input[value="0"]') and not p.is_checked('.dw143 input[value="6"]'), 'plano em 4 perguntas: os dias escolhidos continuam ao voltar')
    p.click('[data-q143="3"]')
    p.check('#l143')
    p.fill('#h143', '06:30')
    p.click('[data-q143="4"]')
    t = p.inner_text('#a64body')
    check(titulo(p) == 'Seu plano' and '10 km' in t and '8 semanas' in t and 'Terça, quinta e domingo' in t and 'em 29/12' in t and '06:30' in t and 'dor no peito' in t, f'plano em 4 perguntas: mostra plano, dias, primeiro treino, lembrete e o aviso de parada {t!r}')
    ok.append(p.evaluate(larga) and not p.evaluate(AUDIT))
    check(all(ok), f'plano em 4 perguntas: todas as telas cabem em 320 px e passam na auditoria {ok}')
    check(p.evaluate('!state.wo69?.plan') and p.evaluate('__pede') == 0, 'plano em 4 perguntas: nada é salvo antes de Começar plano')
    p.click('[data-q143=ok]')
    p.clock.run_for(2500)
    pl = p.evaluate("()=>state.wo69.plan")
    check(pl == {'id': '10k', 'start': '2026-12-28', 'dow': [2, 4, 0], 'manual': {}} or (pl['id'], pl['start'], sorted(pl['dow'])) == ('10k', '2026-12-28', [0, 2, 4]), f'plano em 4 perguntas: salva o plano escolhido {pl}')
    rem = p.evaluate("()=>({n:__pede,l:__rem.at(-1).map(x=>[new Date(x.at).getDay(),new Date(x.at).getHours()*100+new Date(x.at).getMinutes(),x.body])})")
    check(rem['n'] == 1 and [x[:2] for x in rem['l']] == [[2, 630]] and 'Treino do plano' in rem['l'][0][2], f'plano em 4 perguntas: o lembrete sai no horário, só nos dias de treino {rem}')
    p.evaluate('()=>atlasShell.abreLembretes()')
    check('já entram' in p.inner_text('#atlas-overlay') and p.input_value('#atlas-rem-time') == '06:30', 'plano em 4 perguntas: a tela de lembretes explica que os treinos já entram')
    p.evaluate("()=>[...document.querySelectorAll('#atlas-overlay button')].find(x=>x.textContent==='Salvar').click()")
    p.clock.run_for(100)
    check('Lembretes ativados' in p.inner_text('#atlas-rem-msg'), 'plano em 4 perguntas: dá para mudar o horário sem escolher outros dias')
    p.evaluate("()=>{document.getElementById('atlas-overlay').hidden=true;document.body.classList.remove('atlas-locked')}")
    p.evaluate('()=>PL143.abre()')
    check(titulo(p) == 'Treinos e planos' and 'já segue um plano' in p.inner_text('#a64msg') and p.locator('[data-q143=abre]').count() == 0, 'plano em 4 perguntas: não troca um plano em andamento')
    p.evaluate("()=>{mutate(s=>{for(const x of WO69.planState(s).all)s.wo69.plan.manual[x.key]=true});WO69.hub()}")
    p.click('[data-q143=abre]')
    check(titulo(p) == 'Pergunta 1 de 4', 'plano em 4 perguntas: com o plano concluído, oferece o próximo')
    check(not erros, f'plano em 4 perguntas: sem erros {erros}')
    c.close()

    # começar no meio da semana: entra no próximo dia de treino, sem nada para trás
    c, p = pagina()
    e = p.evaluate("()=>[['2026-12-24',[1,3,5]],['2026-12-24',[1,2,3]],['2026-12-27',[1,3,0]],['2026-12-27',[1,3,5]],['2026-12-21',[1,3,5]]].map(([i,d])=>{const x=WO69.entrada('10k',i,d);return [x.p.start,Object.keys(x.p.skip||{}).length,x.um.date,x.um.name]})")
    check(e == [['2026-12-24', 2, '2026-12-25', 'Longo 6 km'], ['2026-12-28', 0, '2026-12-28', 'Leve 30 min'], ['2026-12-27', 2, '2026-12-27', 'Longo 6 km'], ['2026-12-28', 0, '2026-12-28', 'Leve 30 min'], ['2026-12-21', 0, '2026-12-21', 'Leve 30 min']], f'plano no meio da semana: entra no próximo dia de treino ou na segunda {e}')
    m = p.evaluate("""()=>{const d=new Date(today()+'T12:00:00').getDay(),D=[(d+6)%7,d,(d+1)%7];WO69.comeca('10k',today(),D);validate(JSON.parse(JSON.stringify(state)));const ps=WO69.planState(state);NAV90.go('inicio');WO69.hub();
      return {tarde:ps.all.filter(x=>!x.done&&!x.skip&&x.date<today()).length,prox:ps.next.date>=today(),aviso:document.querySelectorAll('.bk91').length,antes:document.querySelector('.wk338').textContent}}""")
    check(m['tarde'] == 0 and m['prox'] and m['aviso'] == 0 and 'antes do começo' in m['antes'] and 'pulado' not in m['antes'], f'plano no meio da semana: não começa com treino para trás {m}')
    # trocar os dias de treino não cria atraso, com o plano no começo ou já andando
    t = p.evaluate("""()=>{const d=new Date(today()+'T12:00:00').getDay(),N=[1,2,3],H=[d,(d+1)%7,(d+2)%7],out=[];
      const troca=()=>{WO69.hub();document.querySelector('[data-g91=adj]').click();for(const v of N){const b=document.querySelector(`[data-g91=dow][data-v="${v}"]`);if(b.getAttribute('aria-pressed')!=='true')b.click()}for(const b of document.querySelectorAll('[data-g91=dow][aria-pressed=true]'))if(!N.includes(+b.dataset.v))b.click();document.querySelector('[data-g91=days]').click();
        validate(JSON.parse(JSON.stringify(state)));const ps=WO69.planState(state);out.push([[...ps.p.dow].sort().join(),ps.all.filter(x=>!x.done&&!x.skip&&x.date<today()).length,ps.next.date>=today(),ps.next.w,ps.n])};
      WO69.comeca('10k',today(),H);troca();
      WO69.comeca('10k',shift(today(),-7),H);mutate(s=>{for(const x of WO69.planState(s).all)if(x.date<today())s.wo69.plan.manual[x.key]=true});troca();return [d,out]}""")
    check(t[0] in (4, 5, 6) and [x[:3] for x in t[1]] == [['1,2,3', 0, True]] * 2 and t[1][0][3] == 0 and t[1][1][3] == 1 and t[1][1][4] == 3, f'plano: trocar os dias não cria treino para trás {t}')
    c.close()

    # maratona: exige o longo recente. Histórico marca a resposta. Permissão negada é avisada
    c, p = pagina(mods="[{sp:'run',obj:'prova',lvl:'ama'}]", extra='window.__nega=1;')
    p.evaluate("()=>{A64.saveAct({id:'m1',sport:'run',name:'Meia',start:'2026-11-05T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:21200,moving:7600,elapsed:7600,gain:0,splits:[],best:{}});PL143.abre()}")
    p.click('.op143[data-v="42"]')
    check(p.get_attribute('.op143[aria-pressed=true]', 'data-v') == '21', 'plano em 4 perguntas: a corrida mais longa recente marca a resposta')
    p.click('.op143[data-v="21"]')
    p.click('[data-q143="3"]')
    p.check('#l143')
    p.click('[data-q143="4"]')
    p.click('[data-q143=ok]')
    check(titulo(p) == 'Seu plano' and '14 km' in p.inner_text('#a64msg') and p.evaluate('!state.wo69?.plan'), 'plano em 4 perguntas: a maratona pede o longo do último mês')
    p.check('#b143')
    p.click('[data-q143=ok]')
    p.clock.run_for(100)
    check(p.evaluate("state.wo69.plan.id") == '42k' and 'não permitiu notificações' in p.inner_text('#a64msg') and not p.evaluate('atlasShell.lembretes().on'), 'plano em 4 perguntas: sem permissão, o plano fica e a tela avisa')
    c.close()

    c, p = pagina(mods="[{sp:'swim',obj:'cond',lvl:'ini'}]")
    p.evaluate('()=>WO69.hub()')
    check(p.locator('[data-q143=abre]').count() == 0, 'plano em 4 perguntas: quem não corre nem caminha não vê o convite')
    c.close()
    c, p = pagina(mods="[{sp:'walk',obj:'cond',lvl:'ini'}]")
    p.evaluate('()=>PL143.abre()')
    check(p.locator('.op143').count() == 3, 'plano em 4 perguntas: quem só caminha vê os objetivos iniciais')
    c.close()


def fim_do_plano(b):
    """Plano: o que ficou para trás aparece no cartão, repetir a semana repete tudo e o fim aponta o próximo passo."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    dia = lambda n: p.clock.set_fixed_time(dt.datetime(2026, 12, 7, 9, 0) + dt.timedelta(days=n))
    comeca = lambda pid: p.evaluate("""id=>{mutate(s=>{s.wo69={custom:[],plan:{id,start:'2026-12-07',dow:[1,3,5],manual:{}}}});WO69.hub()}""", pid)
    feito = lambda n: p.evaluate("n=>{const L=WO69.planState(state).all.slice(0,n);mutate(s=>{for(const x of L)s.wo69.plan.manual[x.key]=true});WO69.hub()}", n)
    dia(0)
    comeca('5k')
    check(p.locator('#a64body .bk91').count() == 0, 'plano em dia: sem aviso de atraso')
    feito(1)
    dia(3)
    p.evaluate('WO69.hub()')
    t = p.inner_text('#a64body .bk91')
    check('1 treino ficou' in t and 'Seguir em frente' in t, f'plano: um treino perdido aparece no cartão {t!r}')
    feito(5)
    dia(30)
    p.evaluate('WO69.hub()')
    check('Repetir a semana' in p.inner_text('#a64body .bk91') and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'plano parado: oferece repetir a semana, acessível em 320 px')
    p.click('#a64body [data-g91=redo]')
    r = p.evaluate("(ps=>({n:ps.n,w:ps.next.w,j:ps.next.j,d:ps.next.date,b:G91.back(ps).length}))(WO69.planState(state))")
    check(r == {'n': 3, 'w': 1, 'j': 0, 'd': '2027-01-11', 'b': 0}, f'repetir a semana: volta ao 1º treino dela, sem atraso {r}')
    feito(24)
    t = p.inner_text('#a64body .fim143')
    check('todos os 24' in t and '10 km' in t and p.locator('[data-g91=adj]').count() == 0, f'plano concluído: aponta o próximo {t!r}')
    check(not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'plano concluído: acessível em 320 px')
    check('Ver o próximo passo' in p.evaluate("document.getElementById('a69strip').textContent"), 'plano concluído: o atalho em Treinos avisa')
    p.click('#a64body .fim143 [data-id="10k"]')
    check(p.locator('#a64body [data-a69=startplan][data-id="10k"]').count() == 1, 'plano concluído: o próximo abre com um toque')
    dia(0)
    comeca('5k')
    feito(6)
    p.evaluate("()=>{const L=WO69.planState(state).all.slice(6);mutate(s=>{s.wo69.plan.skip={};for(const x of L)s.wo69.plan.skip[x.key]=true});WO69.hub()}")
    t = p.inner_text('#a64body .fim143')
    check('6 dos 24' in t and 'Vale repetir' in t and 'Parabéns' not in t, f'plano quase todo pulado: sugere repetir {t!r}')
    c.close()
    c, p = gravar(b)
    p.evaluate("""()=>{mutate(s=>{s.wo69={custom:[],plan:{id:'5k',start:'2026-01-05',dow:[1,3,5],manual:{}}}});const L=WO69.planState(state).all;mutate(s=>{for(const x of L.slice(0,-1))s.wo69.plan.manual[x.key]=true});const u=L.at(-1);WO69.startWo({name:u.name,sport:'run',steps:u.steps},u.key,{})}""")
    p.evaluate("""()=>{const r=A64.state(),t=Date.now()-1300000;delete r.esp;r.t0=t;
      for(let i=0;i<=1200;i++)A64.feed([-29.68+i*3/111320,-53.8,t+i*1000,20,5]);document.querySelector('#a64dlg [data-a64=finish]').click()}""")
    until(p, "!A64.state()&&document.querySelector('#fm122')")
    t = p.inner_text('#fm122')
    check('Era o último treino do plano Do zero aos 5 km' in t and 'Ver o próximo passo' in t, f'fim do último treino: avisa que o plano acabou {t!r}')
    c.close()


def celular_novo(b):
    """Trocar de celular: o primeiro uso leva à cópia, a tela explica em palavras simples e o perfil antigo volta."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    antigo = {'version': 1, 'kind': 'health', 'rows': [], 'prof84': {'at': '2026-12-01', 'mods': [{'sp': 'run', 'obj': 'prova', 'lvl': 'ama', 'mv': 30, 'mu': 'km', 'mp': 'w'}, {'sp': 'swim', 'obj': 'saude', 'lvl': 'ini'}]}, 'arq84': ['ride']}
    selada = p.evaluate("async d=>JSON.stringify(await atlas4Seal(d,'senha ficticia 1'))", antigo)
    junto = p.evaluate("""d=>{const b={version:1,kind:'health',rows:[],prof84:{at:'2026-12-24',mods:[{sp:'run',obj:'saude',lvl:'ini'},{sp:'volley',obj:'saude',lvl:'ini'}]}},
      cheio={...b,body71:{prof:{h:null,sex:null,by:null},scale:null,list:[{id:'x',at:'2026-12-20T09:00',g:70000,src:'manual'}]}},f=x=>mergeBackup(x,d).prof84.mods.map(m=>m.sp+m.lvl+(m.mv||'')).join();return [f(b),mergeBackup(b,d).arq84,f(cheio)]}""", antigo)
    check(junto == ['runama30,swimini,volleyini', ['ride'], 'runini,volleyini'], f'celular novo: vale o perfil da cópia, e quem já tem registros mantém o seu {junto}')
    p.click('[data-t143=in]')
    t = p.inner_text('#atlas4Dialog')
    check('Trazer seus dados' in t and 'outro celular' in t and 'conflito' not in t.lower() and not p.evaluate(AUDIT), f'trazer dados: explica em palavras simples {t!r}')
    p.fill('#atlas4Pass', 'senha ficticia 1')
    p.check('#ver143')
    check(p.get_attribute('#atlas4Pass', 'type') == 'text', 'trazer dados: dá para ver a senha digitada')
    p.set_input_files('#atlas4File', {'name': 'c.atlasbackup', 'mimeType': 'application/json', 'buffer': selada.encode()})
    p.click('#atlas4Go')
    until(p, 'state.prof84?.mods.length===2', 20)
    p.click('#atlas4Cancel')
    until(p, "document.getElementById('atlas4Pass').type==='password'")
    check(p.locator('[data-t143=in]').count() == 0, 'trazer dados: perfil de volta, convite some e a senha volta a ficar escondida')
    p.evaluate("atlas4Show('export')")
    t = p.inner_text('#atlas4Dialog')
    check('Guardar cópia com senha' in t and 'Repita a senha' in t and 'Arquivo da cópia' not in t and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'guardar cópia: textos próprios e cabe em 320 px')
    c.close()


def natacao_no_tempo(b):
    """Evolução e desafios de quem nada, caminha ou pedala: a unidade certa e o ritmo comparado mês a mês."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 15, 0))
    dias = [(dt.date(2026, 12, 9) - dt.timedelta(days=4 * i)).isoformat() for i in range(14)]
    grava = """([sp,dist,novo,velho,dias])=>{mutate(s=>{s.prof84={at:'2026-08-01',mods:[{sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ama'}]};s.chal78=[];s.act64=A64.base64(s);
      s.act64.acts=dias.map((d,i)=>({id:sp+i,sport:sp,name:'T',start:d+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:i<7?novo:velho,elapsed:i<7?novo:velho,gain:0,splits:[],best:{}})).reverse()});render()}"""
    p.evaluate(grava, ['swim', 1500, 2400, 2550, dias])
    t = p.evaluate("document.getElementById('ev109')?.textContent||''")
    check('Metros por semana' in t and '1.500' in t and 'Ritmo na natação' in t and '10 s por 100 m mais rápido' in t and '2:40 /100 m' in t and 'km' not in t, f'evolução de quem nada: tudo em metros {t!r}')
    t = p.evaluate("['w73','a64week','a64sub'].map(i=>document.getElementById(i).textContent).join(' ')+document.querySelector('.mm86').textContent")
    check(' m' in t and ' km' not in t, f'semana, total e meses de quem nada: em metros {t!r}')
    check('prova' not in p.evaluate("document.querySelector('.pf84t').textContent"), 'dicas: quem nada não é mandado para o calendário de provas')
    ofertas = p.evaluate("[...document.querySelectorAll('#chal78 [data-join]')].map(e=>e.textContent.trim())")
    check(any('Nadar' in o and o.endswith('.000 m') for o in ofertas), f'desafios: natação tem distância, em metros {ofertas}')
    p.evaluate("NAV90.go('treinos')")
    p.click('#sg101 [data-s101="treinos.desafios"]')
    p.click('.cc78 summary')
    check(p.inner_text('[for=cg78]') == 'Meta em metros', 'desafios: criar o de natação pede metros')
    p.fill('#cg78', '12.500')
    p.click('#cj78')
    t = p.inner_text('.cl78w')
    check('Nadar 12.500 m' in t and 'de 12.500 m' in t and p.evaluate('state.chal78[0].goal') == 12500, f'desafios: aceita ponto de milhar {t!r}')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'desafios de natação: acessível e sem rolagem lateral em 320 px')
    p.evaluate("A64.detail('swim0')")
    p.click('#a64dlg [data-c116=abre]')
    check(p.input_value('#di116') == '1500' and 'metros' in p.inner_text('[for=di116]'), 'corrigir distância: natação em metros')
    p.fill('#di116', '1.750')
    p.click('#a64dlg [data-c116=salva]')
    check(p.evaluate("state.act64.acts.find(a=>a.id==='swim0').dist") == 1750 and '1.750 m' in p.inner_text('#a64body') and ' km' not in p.inner_text('#a64body').split('Entenda')[0], f'corrigir distância: salva 1.750 m {p.inner_text("#a64body")!r}')
    p.evaluate("document.getElementById('a64dlg').close()")
    for sp, dist, novo, velho, quer in (('walk', 4000, 2640, 2760, ('Km por semana', 'Ritmo das caminhadas', '30 s por km mais rápido')), ('ride', 20000, 3600, 4000, ('Velocidade no pedal', '20,0 km/h', '2,0 km/h mais rápido')), ('run', 5000, 1800, 1800, ('Ritmo das corridas', '6:00 /km'))):
        p.evaluate(grava, [sp, dist, novo, velho, dias])
        t = p.evaluate("document.getElementById('ev109')?.textContent||''")
        check(all(q in t for q in quer) and (sp != 'run' or 'mais rápido' not in t), f'evolução de {sp}: ritmo comparado {t!r}')
    c.close()


def cargas(b):
    """Musculação: o treino da ficha já vem com duração, os antigos podem passar a contar e Evolução mostra as cargas."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});render();NAV90.go('voce')}""")
    p.click('#sg101 [data-s101="voce.evol"]')
    t = p.inner_text('#vz130')
    check('cargas' in t and 'quilômetros' not in t, f'evolução vazia: quem só faz musculação não lê sobre quilômetros {t!r}')
    p.evaluate("""()=>{const k=createSheet33('Treino A','');addItem33(k,'Agachamento',3,10);addItem33(k,'Flexão',3,10);
      for(const [d,kg] of [['2026-11-30',200],['2026-12-03',225],['2026-12-07',250]])logWorkout54(d,'Treino A',[{name:'Agachamento',sets:[1,2,3].map(()=>({reps:10,kg10:kg}))},{name:'Flexão',sets:[1,2,3].map(()=>({reps:10,kg10:0}))}])}""")
    t = p.inner_text('#cg145')
    check('Agachamento' in t and '20 → 25 kg' in t and 'Flexão' not in t and '3 treinos anotados sem duração' in t and p.locator('#vz130').count() == 0, f'cargas: evolução do primeiro ao último treino {t!r}')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'cargas: acessível e sem rolagem lateral em 320 px')
    p.click('[data-c145]')
    check(p.evaluate("state.act64.acts.map(a=>a.moving/60).join()") == '15,15,15' and p.evaluate("M85.week('workout').x") == 1 and p.locator('[data-c145]').count() == 0, 'cargas: os treinos antigos passam a contar só com o toque')
    p.click('[data-g145="Agachamento"]')
    check(p.is_visible('#spark55 svg') and p.input_value('#ex55') == 'Agachamento', 'cargas: tocar no exercício abre o gráfico dele')
    p.evaluate("()=>{document.querySelector('.atlas-sheet-x').click();atlasShell.tool(document.getElementById('panel34'))}")
    check(not p.is_visible('#des138'), 'treino: sem descanso em andamento, a barra do descanso não aparece vazia')
    check(p.input_value('#min138') == '15' and 'número de séries' in p.inner_text('#aj138'), 'treino: a duração já vem calculada pelas séries')
    p.locator('#form34 [data-k=kg]').first.fill('26')
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 42))
    p.locator('#form34 [data-k=kg]').nth(1).fill('26')
    check(p.input_value('#min138') == '42' and 'primeira série' in p.inner_text('#aj138'), 'treino: feito na hora, vale o tempo desde a primeira série')
    p.fill('#min138', '50')
    p.locator('#form34 [data-k=kg]').nth(2).fill('26')
    check(p.input_value('#min138') == '50', 'treino: a duração digitada pela pessoa não muda sozinha')
    p.click('#save34')
    check(p.evaluate("state.act64.acts.at(-1).moving") == 3000 and p.evaluate("M85.week('workout').x") == 2, 'treino: salvo pela ficha, conta na semana')
    c.close()


def meta_de_peso(b):
    """Peso: passar da meta é ter chegado, meta abaixo do peso avisa, e número digitado errado pede confirmação."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    pesos = """([meta,L,gde])=>{mutate(s=>{s.prof84={at:'2026-08-01',mods:[{sp:'walk',obj:'peso',lvl:'ini'}]};s.body71={prof:{h:170,sex:null,by:null},goal:meta,scale:null,...(gde?{gde}:{}),list:L.map((g,i)=>({id:'p'+i,at:shift(today(),-7*(L.length-1-i))+'T07:30',g,src:'manual'}))}});return document.getElementById('body71').innerText}"""
    t = p.evaluate(pesos, [75000, [80000, 78000, 76000, 74000], 0])
    check('Meta alcançada' in t and 'faltam' not in t, f'peso: quem passou da meta chegou lá {t!r}')
    t = p.evaluate(pesos, [75000, [80000, 79500, 79000, 78500], 0])
    check('faltam 3,50 kg' in t and 'previsão' in t, f'peso: antes da meta, continua contando {t!r}')
    t = p.evaluate(pesos, [78000, [80000, 76000, 75000, 75500], 75000])
    check('faltam 2,50 kg' in t, f'peso: meta nova de ganhar conta do peso de quando foi escolhida {t!r}')
    check('Meta alcançada' in p.evaluate(pesos, [78000, [74000, 75000, 77000, 79000], 0]), 'peso: quem queria ganhar e passou também chegou')
    t = p.evaluate(pesos, [50000, [56000, 55500, 55000, 54500], 0])
    check('abaixo do peso (IMC 17,3)' in t and 'profissional de saúde' in t and 'previsão' not in t, f'peso: meta abaixo do peso avisa e não mostra previsão {t!r}')
    t = p.evaluate(pesos, [None, [80000, 79000], 0])
    check('Definir meta de peso' in t, 'peso: quem quer emagrecer e não tem meta vê o convite')
    p.evaluate("NAV90.go('voce')")
    p.click('#sg101 [data-s101="voce.evol"]')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'peso: acessível e sem rolagem lateral em 320 px')
    p.click('#body71 .lnk81')
    p.fill('#gl71', '72')
    p.click('[data-b71=prof]')
    check(p.evaluate('[state.body71.goal,state.body71.gde]') == [72000, 79000], 'peso: guarda de onde a meta partiu')
    junto = p.evaluate("(()=>{const q=mergeBackup({version:1,kind:'health',rows:[]},state).body71;validate({version:1,kind:'health',rows:[],body71:q});return [q.goal,q.gde===state.body71.gde]})()")
    check(junto == [72000, True], 'peso: a cópia leva a meta inteira')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.click('#body71 [data-b71=manual]')
    p.fill('#mk71', '7,85')
    p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.length') == 2 and 'a menos que o último' in p.inner_text('#a64msg'), 'peso: número muito diferente pede confirmação')
    p.fill('#mk71', '78,5')
    p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.some(x=>x.g===78500)') and not p.locator('#a64dlg').is_visible(), 'peso: corrigido, salva de primeira')
    p.click('#body71 [data-b71=manual]')
    p.fill('#mk71', '60')
    p.click('[data-b71=savem]')
    p.click('[data-b71=savem]')
    check(p.evaluate('state.body71.list.some(x=>x.g===60000)'), 'peso: confirmado, salva')
    c.close()


def registrar(b):
    """Registrar atividade: um formulário só, com os esportes da pessoa primeiro, distância e nome."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['futebol','walk'].map(k=>A64.SPORTS[k]?k:Object.keys(A64.SPORTS).find(x=>A64.SPORTS[x].n==='Futebol')).map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});NAV90.go('voce')}")
    p.click('#sg101 [data-s101="voce.reg"]')
    p.locator('#create:visible,#atlas-empty .atlas-empty-b:visible').first.click()
    grupo = p.evaluate("[...document.querySelectorAll('#a64msport optgroup')].map(g=>g.label+': '+[...g.children].map(o=>o.textContent).join(', '))")
    check(p.inner_text('#a64title') == 'Registrar atividade' and 'Futebol' in grupo[0] and 'Caminhada' in grupo[0] and 'Corrida' in grupo[1], f'registrar: os esportes da pessoa vêm primeiro {grupo}')
    check(p.input_value('#a64msport') == p.evaluate("MOD84.chosen()[0]") and not p.is_visible('#a64mdist'), 'registrar: já abre no futebol, sem pedir distância')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()") and not p.evaluate(AUDIT), 'registrar: acessível e sem rolagem lateral em 320 px')
    p.click('#a64dlg [data-a64=manual]')
    check('tempo' in p.inner_text('#a64msg') and p.evaluate('document.activeElement.id') == 'a64mmin', 'registrar: diz o que falta')
    p.fill('#a64mmin', '60')
    p.fill('#a64mnome', 'Pelada de quinta')
    p.press('#a64mnome', 'Enter')
    check(p.evaluate("[state.act64.acts[0].name,state.act64.acts[0].moving,state.rows.length]") == ['Pelada de quinta', 3600, 0], 'registrar: Enter salva, com o nome escolhido')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.wait_for_timeout(200)
    p.evaluate("document.getElementById('create').click()")
    p.select_option('#a64msport', 'walk')
    p.fill('#a64mdist', '4,2')
    p.fill('#a64mmin', '45')
    p.click('#a64dlg [data-a64=manual]')
    check(p.evaluate("state.act64.acts.some(a=>a.dist===4200&&a.name&&a.sport==='walk')"), 'registrar: caminhada com distância e nome automático')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.wait_for_timeout(200)
    p.evaluate("document.getElementById('create').click()")
    p.click('#a64dlg [data-a64=impv]')
    check(p.is_visible('#a64file') and p.is_visible('.a64-back'), 'registrar: importar fica a um toque, com volta')
    p.click('#a64dlg .a64-back')
    check(p.inner_text('#a64title') == 'Registrar atividade' and p.inner_text('#a64mdl') == 'Distância (km)' and p.input_value('#a64msport') == 'walk', 'registrar: voltar traz o formulário pronto')
    p.evaluate("()=>{document.getElementById('a64dlg').close();mutate(s=>s.rows.push({id:'r1',title:'Antigo',type:'Mobilidade',date:today(),minutes:20,status:'pending'}))}")
    p.evaluate("()=>form(state.rows[0])")
    check(p.input_value('#f_title') == 'Antigo', 'registrar: registro antigo ainda pode ser corrigido')
    c.close()


def subida_acumulada(b):
    """Pedal e trilha: a subida aparece na evolução, nos recordes e nos desafios. E a volta depois de uma pausa."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 15, 0))
    grava = """([sp,gain,dias])=>{mutate(s=>{s.prof84={at:'2026-08-01',mods:[{sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ama'}]};s.chal78=[];s.act64=A64.base64(s);
      s.act64.acts=dias.map((d,i)=>({id:sp+i,sport:sp,name:'T',start:d+'T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:10000,moving:3600,elapsed:3600,gain:i?gain:gain*2,splits:[],best:{}})).reverse()});render()}"""
    dias = [(dt.date(2026, 12, 9) - dt.timedelta(days=4 * i)).isoformat() for i in range(14)]
    p.evaluate(grava, ['hike', 300, dias])
    t = p.evaluate("document.getElementById('ev109').textContent")
    check('Subida acumulada' in t and '2.400 m' in t and '2.100 m' in t and 'a maior com 600 m' in t, f'subida: quatro semanas ao lado das anteriores {t!r}')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}")
    t = p.inner_text('#a64body')
    check('Maior subida' in t and 'Trilha: 600 m, em 09/12/2026' in t, f'subida: recorde com a data {t!r}')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('treinos')}")
    p.click('#sg101 [data-s101="treinos.desafios"]')
    p.click('#chal78 [data-join^=gain]')
    t = p.inner_text('.cl78w')
    check('Subir 3.500 m' in t and '1.200 de 3.500 m' in t and 'Faltam 2.300 m' in t, f'desafio de subida: meta pelo costume e progresso em metros {t!r}')
    p.click('.cc78 summary')
    p.select_option('#ck78', 'gain')
    check(p.inner_text('[for=cg78]') == 'Meta em metros de subida' and not p.is_visible('#cs78'), 'desafio de subida: criar pede só os metros')
    p.fill('#cg78', '1.200')
    p.click('#cj78')
    check('Conquistas' in p.inner_text('#chal78') and p.evaluate("state.chal78.map(c=>c.goal).join()") == '3500,1200', 'desafio de subida: meta alcançada vira conquista')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'desafio de subida: acessível e sem rolagem lateral em 320 px')
    check(p.evaluate("(()=>{const q=structuredClone(state);validate(q);q.chal78[0].goal=5;try{validate(q);return false}catch(e){return mergeBackup({...structuredClone(state),chal78:[]},structuredClone(state)).chal78.length===2}})()"), 'desafio de subida: passa na validação e na cópia de segurança')
    p.evaluate(grava, ['run', 40, dias])
    t = p.evaluate("document.getElementById('ev109').textContent+document.getElementById('chal78').textContent")
    check('Subida acumulada' not in t and 'Subir' not in t, 'subida: corrida plana não mostra ruído do GPS como subida')
    primeira = "document.querySelector('.gs91 [data-id]').dataset.id"
    check(p.evaluate(primeira) == 'conversa', 'corridas guiadas: quem corre toda semana mantém a ordem')
    p.evaluate(grava, ['run', 40, [(dt.date(2026, 11, 26) - dt.timedelta(days=4 * i)).isoformat() for i in range(6)]])
    check(p.evaluate(primeira) == 'volta' and p.evaluate("document.querySelectorAll('.gs91 [data-id]').length") == 12, 'corridas guiadas: depois de 14 dias parado, a de volta vem primeiro')
    p.evaluate("()=>{mutate(s=>{s.act64.acts[0].dist=0});A64.detail(state.act64.acts[0].id)}")
    p.click('#a64dlg [data-c116=abre]')
    check(p.inner_text('#a64title') == 'Informar distância' and 'original' not in p.inner_text('#a64body'), 'distância que faltou: pode ser informada depois')
    p.fill('#di116', '5,2')
    p.click('#a64dlg [data-c116=salva]')
    check(p.evaluate("[state.act64.acts[0].dist,state.act64.acts[0].dfix===undefined].join()") == '5200,true' and 'Corrigir distância' in p.inner_text('#a64body'), 'distância que faltou: salva e passa a contar')
    c.close()


def series_feitas(b):
    """Musculação na academia: marcar a série, salvar só o feito, não perder o treino pela metade e abrir na próxima ficha."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});
      for(const n of ['Treino A','Treino B']){const k=createSheet33(n,'');addItem33(k,'Agachamento',2,10);addItem33(k,'Remada',2,12)}
      logWorkout54('2026-12-07','Treino A',[{name:'Agachamento',sets:[{reps:10,kg10:200},{reps:10,kg10:200}]}]);NAV90.go('treinos')}""")
    bt = '#form34 [data-rest]'
    check(p.inner_text('[data-t149=abre]') == 'Começar Treino B', 'fichas: depois do Treino A, o botão leva ao Treino B')
    p.click('[data-t149=abre]')
    check(p.evaluate("document.getElementById('sheet34').selectedOptions[0].text") == 'Treino B' and p.locator(bt).count() == 4, 'fichas: abre já na próxima')
    p.locator('#form34 [data-k=kg]').first.fill('22,5')
    p.locator(bt).first.click()
    check(p.locator(bt).first.get_attribute('aria-pressed') == 'true' and p.is_visible('#des138'), 'série feita: marca e começa o descanso')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'série feita: acessível e cabe em 320 px')
    p.locator(bt).nth(1).click()
    until(p, "state.tr149?.l.filter(x=>x[4]).length===2")
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(200)
    p.reload()
    until(p, "window.FICHA149&&document.querySelector('[data-t149=abre]')")
    p.evaluate("NAV90.go('treinos')")
    check(p.inner_text('[data-t149=abre]') == 'Continuar Treino B', 'treino pela metade: o botão continua de onde parou')
    p.click('[data-t149=abre]')
    check('2 de 4 séries feitas' in p.inner_text('#and149') and p.locator('#form34 [data-k=kg]').first.input_value() == '22,5' and p.locator(bt + '[aria-pressed=true]').count() == 2, 'treino pela metade: séries e carga voltam depois de fechar o app')
    p.click('#save34')
    check('2 de 4' in p.inner_text('#falta149') and p.evaluate('state.log34.length') == 1, 'salvar: com séries sem marcar, pergunta o que entra')
    p.click('[data-t149=so]')
    check(p.evaluate("JSON.stringify(state.log34.at(-1).items)") == '[{"name":"Agachamento","sets":[{"reps":10,"kg10":225},{"reps":10,"kg10":225}]}]', 'salvar: só o que foi feito entra no treino')
    p.wait_for_timeout(600)
    p.click('[data-f163=outro]')
    until(p, "document.getElementById('sheet34').selectedOptions[0].text==='Treino A'")
    check(p.evaluate('state.tr149===undefined') and not p.is_visible('#and149') and not p.is_visible('#falta149') and not p.is_visible('#mais149') and p.locator(bt + '[aria-pressed=true]').count() == 0, 'salvar: limpa o treino em andamento e a próxima ficha é a A')
    for i in range(4):
        p.locator(bt).nth(i).click()
    check('Todas as séries' in p.inner_text('#msg34') and not p.is_visible('#des138'), 'série feita: na última, não manda descansar')
    until(p, 'state.tr149')
    p.click('[data-t149=larga]')
    p.click('[data-t149=larga]')
    check(p.evaluate('state.tr149===undefined') and p.locator(bt + '[aria-pressed=true]').count() == 0, 'descartar: pede um segundo toque e recomeça')
    check(p.evaluate("""(()=>{const a=structuredClone(state),t={k:'x',d:'2026-12-10',i:1,n:'',l:[['Remada',0,'10','',true]]},i={...structuredClone(state),tr149:t};validate(i);if(mergeBackup(a,i).tr149)return 'veio';
      if(!mergeBackup({...a,tr149:t},structuredClone(state)).tr149)return 'sumiu';try{validate({...a,tr149:{...t,l:[1]}});return 'passou'}catch(e){return 'ok'}})()""") == 'ok', 'treino em andamento: validado e só deste aparelho')
    c.close()


def escolher_exercicio(b):
    """Ficha: escolher o exercício por grupo ou pela busca, com o erro no campo certo. E o peso primeiro para quem quer emagrecer."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});createSheet33('Treino A','');atlasShell.tool(document.getElementById('panel33'))}")
    op = "[...document.querySelectorAll('#op150 button')].map(e=>e.textContent)"
    check(p.evaluate(op) == [] and p.locator('[data-g150]').count() == 6, 'exercícios: começa só com os grupos')
    p.click('[data-g150=Peito]')
    p.get_by_role('button', name='Supino inclinado').click()
    check(p.input_value('#exName33') == 'Supino inclinado' and p.evaluate('document.activeElement.id') == 'exSets33' and p.evaluate(op) == [], 'exercícios: um toque escolhe e leva às séries')
    p.click('#exAdd33')
    check(p.evaluate('document.activeElement.id') == 'exSets33' and p.evaluate("(()=>{const a=document.getElementById('msg33').getBoundingClientRect(),b=document.getElementById('exAdd33').getBoundingClientRect();return a.height>0&&a.top-b.bottom<30})()"), 'exercícios: o que falta aparece junto do botão, com o foco no campo')
    p.fill('#exSets33', '3')
    p.press('#exSets33', 'Enter')
    p.keyboard.type('10')
    p.keyboard.press('Enter')
    check(p.evaluate("state.sheets33[0].items.map(x=>x.name+x.sets+x.reps).join()") == 'Supino inclinado310' and p.input_value('#exName33') == '', 'exercícios: Enter segue os campos e adiciona')
    p.fill('#exName33', 'triceps')
    check(len(p.evaluate(op)) == 4 and 'Tríceps na corda' in p.evaluate(op), f'exercícios: a busca ignora acento {p.evaluate(op)}')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'exercícios: acessível e cabe em 320 px')
    p.fill('#exName33', 'supino')
    check('Supino inclinado' not in p.evaluate(op) and len(p.evaluate(op)) == 4, 'exercícios: o que já está na ficha não se repete')
    p.fill('#exName33', 'Meu exercício')
    p.click('#exAdd33')
    check(p.evaluate("state.sheets33[0].items.at(-1).name") == 'Meu exercício', 'exercícios: nome próprio continua valendo, com as séries do anterior')
    p.evaluate("()=>{createSheet33('Treino B','');const s=document.getElementById('sheetSel33');s.value=state.sheets33[1].id;s.dispatchEvent(new Event('change'))}")
    p.fill('#exName33', 'meu')
    check(p.evaluate(op) == ['Meu exercício'], 'exercícios: os nomes da pessoa entram na busca')
    p.evaluate("()=>{document.querySelector('.atlas-sheet-x').click();mutate(s=>{s.prof84.mods=[{sp:'walk',obj:'peso',lvl:'ini'}];s.act64=A64.base64(s);s.act64.acts=[1,8,15].map(i=>({id:'w'+i,sport:'walk',name:'T',start:shift(today(),-i)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:4000,moving:2700,elapsed:2700,gain:0,splits:[],best:{}})).reverse();s.body71={prof:{h:170,sex:null,by:null},goal:75000,scale:null,list:[{id:'p1',at:shift(today(),-1)+'T07:30',g:80000,src:'manual'}]}});NAV90.go('voce')}")
    p.click('#sg101 [data-s101="voce.evol"]')
    check(p.evaluate("document.getElementById('body71').getBoundingClientRect().top<document.getElementById('ev109').getBoundingClientRect().top") and p.is_visible('#body71'), 'evolução: quem quer emagrecer vê o peso primeiro')
    c.close()


def descanso_da_pessoa(b):
    """Descanso: tela acesa só na contagem, tempo escolhido pela pessoa e carga que segue para as séries que faltam."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    c.add_init_script("window.__tela=[];window.__vib=[];window.AtlasNative={keepScreenOn:v=>__tela.push(v),vibrate:p=>__vib.push(p)}")
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const k=createSheet33('Treino A','');addItem33(k,'Agachamento',3,10);addItem33(k,'Remada',2,10);atlasShell.tool(document.getElementById('panel34'));__tela.length=0}")
    bt = '#form34 [data-rest]'
    check(p.input_value('#sd151') == '90', 'descanso: começa em 1 min 30 s, como antes')
    p.select_option('#sd151', '60')
    p.locator(bt).first.click()
    check(re.match(r'(1:00|0:5\d)$', p.inner_text('#dt138')) and p.evaluate('__tela.join()') == 'true', 'descanso: usa o tempo escolhido e mantém a tela acesa')
    p.evaluate('rest35.end=Date.now()-1;tick35()')
    check(p.evaluate('__tela.join()') == 'true,false' and p.evaluate('__vib.join()') == '300,150,300', 'descanso: no fim, vibra pelo aparelho e libera a tela')
    p.select_option('#sd151', '0')
    p.locator(bt).nth(1).click()
    check(not p.evaluate('rest35.end') and p.locator(bt).nth(1).get_attribute('aria-pressed') == 'true' and p.evaluate('__tela.length') == 2, 'descanso: sem contagem, só marca a série')
    kg = "[...document.querySelectorAll('#form34 [data-k=kg]')].map(e=>e.value).join('|')"
    p.locator('#form34 [data-k=kg]').first.fill('20,5')
    check(p.evaluate(kg) == '20,5||20,5||', f'carga: segue para a série que falta, sem mexer na feita nem no outro exercício {p.evaluate(kg)}')
    p.locator('#form34 [data-k=kg]').nth(2).fill('25')
    p.locator('#form34 [data-k=kg]').first.fill('22')
    check(p.evaluate(kg) == '22||25||', 'carga: não troca a que a pessoa já mudou')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'descanso: acessível e cabe em 320 px')
    check(p.evaluate("(()=>{const a=structuredClone(state);validate(a);const b={...structuredClone(a)};delete b.desc151;if(mergeBackup(b,a).desc151!==0)return 1;try{validate({...a,desc151:7});return 2}catch(e){return 0}})()") == 0, 'descanso: validado e levado na cópia de segurança')
    c.close()


def seus_jogos(b):
    """Esportes de jogo: resultado, placar e gols na atividade, e o retrospecto na Evolução."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-08-01',mods:['soccer','tennis'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ama'}))};s.act64=A64.base64(s);
      s.act64.acts=[['t1','tennis',9],['f1','soccer',8],['f2','soccer',4],['f3','soccer',1]].map(([id,sport,i])=>({id,sport,name:'Jogo',start:shift(today(),-i)+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}}))});render()}""")
    check('0,00' not in p.evaluate("document.getElementById('a64sub').textContent") and '4h' in p.evaluate("document.getElementById('a64sub').textContent"), 'atividades sem distância: o total sai em tempo')
    check(p.locator('#re152').count() == 0, 'jogos: sem resultado, não aparece na evolução')
    abre = "i=>{A64.resetNav();A64.detail(i)}"
    p.evaluate(abre, 'f1')
    check(p.locator('.rj152 button').all_inner_texts() == ['Vitória', 'Empate', 'Derrota'], 'futebol: três resultados')
    p.click('.rj152 [data-v=v]')
    check(p.evaluate("JSON.stringify(state.act64.acts.find(a=>a.id==='f1').jogo)") == '{"r":"v"}' and 'Vitória' in p.inner_text('.jo152'), 'futebol: um toque já salva o resultado')
    p.evaluate(abre, 'f2')
    p.click('.jo152 summary')
    p.fill('#ja152', '5')
    p.click('[data-j152=ok]')
    check('dois lados' in p.inner_text('.jm152') and p.evaluate('document.activeElement.id') == 'jb152', 'placar: pede o outro lado')
    p.fill('#jb152', '3')
    p.click('.rj152 [data-v=d]')
    p.click('[data-j152=ok]')
    check('seria vitória' in p.inner_text('.jm152'), 'placar: avisa quando não combina com o resultado')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth})()") and not p.evaluate(AUDIT), 'jogo: acessível e cabe em 320 px')
    p.click('.rj152 [data-v=v]')
    p.fill('#jg152', '2')
    p.fill('#jas152', '1')
    p.click('[data-j152=ok]')
    check('Vitória, 5 a 3 · 2 gols · 1 assistência' in p.inner_text('.jo152'), f'jogo: resumo com placar e gols {p.inner_text(".jo152")!r}')
    p.click('[data-j152=edita]')
    check(p.input_value('#ja152') == '5' and p.input_value('#jg152') == '2', 'jogo: mudar traz o que foi salvo')
    p.evaluate(abre, 'f3')
    p.click('.rj152 [data-v=e]')
    p.evaluate(abre, 't1')
    check(p.locator('.rj152 button').count() == 2 and p.locator('#jg152,#jas152').count() == 0, 'tênis: sem empate e sem gols')
    p.click('.jo152 summary')
    p.fill('#ja152', '1')
    p.fill('#jb152', '2')
    p.click('[data-j152=ok]')
    check(p.evaluate("state.act64.acts.find(a=>a.id==='t1').jogo.r") == 'd', 'tênis: o placar já diz o resultado')
    p.evaluate("()=>{document.getElementById('a64dlg').close();NAV90.go('voce')}")
    p.click('#sg101 [data-s101="voce.evol"]')
    t = p.inner_text('#re152')
    check('3 jogos: 2 vitórias, 1 empate. 2 gols e 1 assistência' in t and '1 jogo: 1 derrota' in t, f'evolução: retrospecto do ano por esporte {t!r}')
    check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), 'retrospecto: acessível e sem rolagem lateral em 320 px')
    check(p.evaluate("(()=>{const a=structuredClone(state);validate(a);a.act64.acts[0].jogo={r:'x'};try{validate(a);return false}catch(e){return true}})()"), 'jogo: validado')
    c.close()


def ficha_estreita(b):
    """Ficha em celular estreito e com letra grande: a carga aparece inteira e nada sai da tela."""
    for w, letra in ((280, 1), (320, 1), (320, 1.1), (320, 1.2), (360, 1), (360, 1.2), (360, 1.5)):
        c = b.new_context(viewport={'width': w, 'height': 800}, service_workers='block')
        p = begin(goto(c, SAUDE))
        p.evaluate("""z=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const k=createSheet33('Treino A','');addItem33(k,'Agachamento livre',2,10);atlasShell.tool(document.getElementById('panel34'));
          for(const e of document.querySelectorAll('.set34 [data-k=kg]'))e.value='102,5';if(z>1){const L=[...document.querySelectorAll('.set34,.set34 *')].map(e=>[e,parseFloat(getComputedStyle(e).fontSize)*z]);for(const [e,f] of L)e.style.setProperty('font-size',f+'px','important')}}""", letra)
        m = p.evaluate("""()=>{const t=document.createElement('canvas').getContext('2d'),e=document.querySelector('.set34 [data-k=kg]'),k=getComputedStyle(e),f=document.querySelector('.atlas-sheet-card');t.font=k.font;
          const falta=t.measureText(e.value).width-(e.clientWidth-parseFloat(k.paddingLeft)-parseFloat(k.paddingRight));return [falta<=0,f.scrollWidth<=f.clientWidth,Math.round(falta),new Set([...document.querySelector('.set34').children].map(x=>Math.round(x.getBoundingClientRect().bottom/30))).size]}""")
        check(m[0] and m[1], f'ficha em {w} px, letra {letra}: 102,5 kg aparece inteiro {m}')
        c.close()


def lembrete_util(b):
    """Lembrete: diz quanto falta para a meta, cala em dia já treinado, respeita a prova e mostra na tela o que vai chegar."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    c.add_init_script(GPS + "window.__rem=null;window.AtlasNative.setReminders=x=>{__rem=JSON.parse(x)};window.AtlasNative.requestNotificationPermission=()=>setTimeout(()=>atlasShell.onNotifyPermission(true),20)")
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 7, 0))  # quinta-feira
    ato = """(L)=>mutate(s=>{const b=s.act64||(s.act64={acts:[],goal:{run:0},gear:[],segs:[]});for(const [i,sp,d,m,km] of L)b.acts.push({id:i,sport:sp,name:'Treino',start:d+'T18:00:00',dist:km*1000,moving:m*60,elapsed:m*60,gain:0,splits:[],rpe:0,notes:'',src:'manual'})})"""
    diz = "([d,h])=>LEMBRA154(d,h)"
    check(p.evaluate(diz, ['2026-12-10', True]).startswith('Hora de se movimentar'), 'lembrete: sem meta nem ficha, o convite de sempre')
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini',mu:'x',mv:3}]}})")
    p.evaluate(ato, [['a1', 'workout', '2026-12-08', 40, 0]])
    t = [p.evaluate(diz, [d, False]) for d in ['2026-12-11', '2026-12-13', '2026-12-14']]
    check('Não precisa compensar' in t[1], f'lembrete: no domingo, não manda compensar a semana {t[1]!r}')
    check( t[0].startswith('Para a meta da semana, faltam 2 treinos de musc'), f'lembrete: quanto falta nesta semana {t[0]!r}')
    check(t[2].startswith('Meta da semana: 3 treinos de musc'), f'lembrete: na segunda a conta recomeça {t[2]!r}')
    p.evaluate(ato, [['a2', 'workout', '2026-12-09', 40, 0]])
    check('falta 1 treino de' in p.evaluate(diz, ['2026-12-11', False]), 'lembrete: singular certo')
    p.evaluate(ato, [['a3', 'workout', '2026-12-10', 40, 0]])
    check(p.evaluate(diz, ['2026-12-10', True]) == '' and 'já está batida' in p.evaluate(diz, ['2026-12-11', False]), 'lembrete: não toca no dia já treinado e reconhece a meta batida')
    # corrida em km, com uma casa e vírgula
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]};s.act64.goal.run=20})")
    p.evaluate(ato, [['a4', 'run', '2026-12-08', 30, 5.55]])
    check('faltam 14,5 km de corrida' in p.evaluate(diz, ['2026-12-11', False]), 'lembrete: km que faltam')
    # tela: dias de costume marcados só para quem nunca configurou, e o próximo aviso como vai chegar
    p.evaluate(ato, [[f'q{i}', 'run', d, 30, 5] for i, d in enumerate(['2026-11-17', '2026-11-24', '2026-12-01', '2026-11-21', '2026-11-28', '2026-12-05'])])
    check(p.evaluate('DIAS154()') == [2, 6], 'lembrete: dias de costume são terça e sábado')
    p.evaluate("atlasShell.abreLembretes()")
    x = p.evaluate("[...document.querySelectorAll('.atlas-day input')].map(i=>i.checked)")
    check(x == [False, False, True, False, False, False, True] and 'dias em que você mais treina' in p.inner_text('#atlas-overlay') and p.locator('#atlas-rem-prox').is_hidden(), f'lembrete: a tela já vem com os dias de costume {x}')
    p.check('#atlas-rem-on')
    p.fill('#atlas-rem-time', '08:30')
    p.click('#atlas-overlay .atlas-primary')
    until(p, "/sábado/.test(document.getElementById('atlas-rem-prox').textContent)")
    t = p.inner_text('#atlas-rem-prox')
    until(p, 'window.__rem&&__rem.length')
    check('08:30' in t and p.evaluate('__rem[0].body') in t and p.evaluate('new Date(__rem[0].at).getDay()') == 6, f'lembrete: a tela mostra o aviso que o celular recebeu {t!r}')
    check(p.evaluate('document.documentElement.scrollWidth<=320'), 'lembrete: sem rolagem lateral')
    p.evaluate("atlasShell.abreLembretes()")
    check('dias em que você mais treina' not in p.inner_text('#atlas-overlay') and p.locator('#atlas-rem-prox').is_visible(), 'lembrete: depois de salvo, vale a escolha da pessoa')
    # dia de prova ou véspera: só a prova
    p.evaluate("()=>{atlasDigestExtra.push(d=>d==='2026-12-12'?'Amanhã: Prova X':'');mutate(s=>{s.act64.goal.run=21})}")
    until(p, "__rem[0].body==='Amanhã: Prova X'")
    check(True, 'lembrete: na véspera da prova, não manda treinar')
    c.close()


def compartilha_esporte(b):
    """Compartilhar jogo e musculação: placar, gols, exercícios e carga na imagem, no texto e na foto; derrota sem placar não aparece."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    c.add_init_script(GPS + "window.__env=[];Object.assign(window.AtlasNative,{shareText:(t,w)=>__env.push(t),saveImage:()=>{}});window.__tx=[];{const f=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(t,x,y){if(this.canvas.width===1080){const m=this.getTransform();__tx.push([t,m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f,this.measureText(t).width*m.a])};return f.apply(this,arguments)}}")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const at=(id,sport,start)=>A64.saveAct({id,sport,name:'Treino '+id,start,src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}});
      at('j1','soccer','2026-12-08T19:00:00');at('j2','soccer','2026-12-09T19:00:00');at('j3','tennis','2026-12-07T19:00:00');at('m1','workout','2026-12-10T18:00:00');at('m2','workout','2026-12-06T18:00:00');
      mutate(s=>{const g=i=>s.act64.acts.find(a=>a.id===i);g('j1').jogo={r:'v',p:[3,2],g:2,as:1};g('j2').jogo={r:'d'};g('j3').jogo={r:'d',p:[1,2]}});
      const n=['Agachamento livre com barra no suporte','Supino','Remada','Rosca','Tríceps','Panturrilha','Prancha','Leg press','Stiff'];
      logWorkout54('2026-12-10','Treino A',n.map((x,i)=>({name:x,sets:i===6?[{reps:30,kg10:0}]:[{reps:10,kg10:1025},{reps:10,kg10:1025},{reps:i?10:8,kg10:1025}]})))}""")
    def img(i):
        return p.evaluate("i=>{__tx.length=0;A64.shareImg(state.act64.acts.find(a=>a.id===i));return __tx}", i)
    def txt(i):
        return p.evaluate("i=>EXTRA155(state.act64.acts.find(a=>a.id===i))?.texto??null", i)
    t = img('j1')
    x = [q[0] for q in t]
    check('3 a 2' in x and 'Vitória' in x and x[x.index('Gols') + 1] == '2' and x[x.index('Assistências') + 1] == '1' and '1h00' in x, f'compartilhar jogo: placar em destaque, com gols e tempo {x}')
    check(txt('j1') == '\nVitória, 3 a 2 · 2 gols · 1 assistência', 'compartilhar jogo: texto')
    check(txt('j2') is None and 'Derrota' not in [q[0] for q in img('j2')], 'compartilhar jogo: derrota sem placar não aparece')
    check(txt('j3') == '\nSets: 1 a 2' and 'Derrota' not in [q[0] for q in img('j3')], 'compartilhar jogo: derrota mostra só o placar, com o nome certo no tênis')
    t2 = img('m1')
    x = [q[0] for q in t2]
    check('10, 10, 8 · 102,5 kg' in x and '3 × 10 · 102,5 kg' in x and 'e mais 3 exercícios' in x and x[x.index('Séries') + 1] == '25', f'compartilhar musculação: exercícios, séries e o que não coube {x}')
    check(all(0 <= q[1] and q[1] + q[3] <= 1081 and q[2] <= 1350 for q in t + t2), 'compartilhar: nada sai da imagem')
    # nenhum texto por cima de outro
    def bate(L):
        L = [q for q in L if q[0]]
        return [(a[0], z[0]) for i, a in enumerate(L) for z in L[i + 1:] if abs(a[2] - z[2]) < 30 and a[1] < z[1] + z[3] and z[1] < a[1] + a[3]]
    check(not bate(t) and not bate(t2), f'compartilhar: nenhum texto por cima de outro {bate(t) + bate(t2)}')
    check(txt('m2') is None, 'compartilhar musculação: treino sem ficha fica como antes')
    p.evaluate("A64.detail('m1')")
    p.click('#a64dlg [data-a64=share]')
    p.click('[data-a64=shtxt]')
    check('9 exercícios, 25 séries, ' in p.evaluate('__env[0]') and 'Supino: 3 × 10 · 102,5 kg' in p.evaluate('__env[0]'), 'compartilhar musculação: texto do WhatsApp')
    p.click('[data-a64=shfoto]')
    y = p.inner_text('#fo92 .cp92')
    check('Séries' in y and 'Carga total' in y and p.locator('#fo92 [data-v=carga]').get_attribute('aria-pressed') == 'true', f'compartilhar musculação: a foto também leva séries e carga {y!r}')
    p.click('#fo92 [data-v=carga]')
    p.click('#fo92 [data-f92=x]')
    check(p.evaluate("(()=>{const v=JSON.parse(localStorage.getItem('atlas.mr.foto92'));return v.n155===true&&!v.f.includes('carga')&&v.f.includes('series')})()"), 'compartilhar: a foto lembra o que a pessoa tirou')
    c.close()


def corrige_treino(b):
    """Treino de musculação salvo: aparece na atividade, é corrigido sem apagar, e cópia antiga não desfaz a correção."""
    c = b.new_context(viewport={'width': 320, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 20, 0))
    k = p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const k=createSheet33('Treino A','');addItem33(k,'Agachamento',2,10);addItem33(k,'Remada <b>',1,12);
      const w=logWorkout54('2026-12-10','Treino A',[{name:'Agachamento',sets:[{reps:10,kg10:9000},{reps:10,kg10:900}]},{name:'Remada <b>',sets:[{reps:12,kg10:400}]}]);ATV138(w,'Treino A','2026-12-10',45);window.__velha=JSON.parse(JSON.stringify(state));return w}""")
    p.evaluate("k=>A64.detail('f'+k)", k)
    t = p.inner_text('.tr156')
    check('Agachamento' in t and '2 × 10 · 900 kg' in t and 'Remada <b>' in t, f'corrigir treino: a atividade mostra os exercícios {t!r}')
    p.click('.tr156 [data-t156=abre]')
    e = '.ed156 fieldset:nth-of-type(1) '
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.ed156 :is(input,button)')].every(x=>x.getBoundingClientRect().height>=44)})()"), 'corrigir treino: cabe em 320 px, com alvos de 44 px')
    p.locator(e + '[data-k=kg]').first.fill('abc')
    p.click('[data-t156=salva]')
    check('carga da série 1 de Agachamento' in p.inner_text('#a64msg') and p.evaluate("document.activeElement.dataset.k") == 'kg', 'corrigir treino: o erro diz a série e leva ao campo')
    p.locator(e + '[data-k=kg]').first.fill('90,5')
    p.click(e + '[data-t156=mais]')
    check(p.locator(e + '[data-k=reps]').nth(2).input_value() == '10' and p.locator(e + '[data-k=kg]').nth(2).input_value() == '90', 'corrigir treino: a série nova copia a anterior')
    p.locator('.ed156 fieldset:nth-of-type(2) [data-k=reps]').fill('')
    p.fill('#dt156', '2026-12-09')
    p.click('[data-t156=salva]')
    w = p.evaluate("state.log34[0]")
    check(w['date'] == '2026-12-09' and w['items'] == [{'name': 'Agachamento', 'sets': [{'reps': 10, 'kg10': 905}, {'reps': 10, 'kg10': 900}, {'reps': 10, 'kg10': 900}]}], f'corrigir treino: salvou {w}')
    check(p.evaluate("state.act64.acts.length===1&&state.act64.acts[0].start.startsWith('2026-12-09T')") and '10' in p.inner_text('.tr156') and 'Remada' not in p.inner_text('.tr156'), 'corrigir treino: a atividade acompanha a data, sem duplicar, e a tela volta atualizada')
    check(p.evaluate("exerciseStats54(state,'Agachamento').best") == 905, 'corrigir treino: o recorde errado sai da conta')
    r = p.evaluate("()=>{const a=mergeBackup(state,__velha),z=mergeBackup(__velha,state);return [a.log34.length,a.log34[0].items[0].sets[0].kg10,a.log34[0].date,z.log34.length,z.log34[0].items[0].sets[0].kg10,z.act64.acts.map(x=>x.start.slice(0,10))]}")
    check(r == [1, 905, '2026-12-09', 1, 905, ['2026-12-09']], f'corrigir treino: cópia antiga não desfaz a correção, e a correção chega ao outro celular {r}')
    check(p.evaluate("()=>{const s=JSON.parse(JSON.stringify(state));s.log34[0].ed='x';try{validate(s);return false}catch{return true}}"), 'corrigir treino: cópia inválida é recusada')
    # pelo histórico da ficha
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();NAV90.go('treinos')}")
    p.click('[data-t149=abre]')
    p.click('#hist34 [data-t156=abre]')
    for i in range(3):
        p.locator(e + '[data-k=reps]').nth(i).fill('')
    p.click('[data-t156=salva]')
    check('pelo menos uma série' in p.inner_text('#a64msg'), 'corrigir treino: não salva treino vazio')
    p.locator(e + '[data-k=reps]').first.fill('8')
    p.click('[data-t156=salva]')
    check(p.locator('#a64dlg').is_hidden() and p.inner_text('#msg34') == 'Treino corrigido.' and '8×90,5 kg' in p.inner_text('#hist34'), 'corrigir treino: volta para a ficha com o histórico certo')
    c.close()


def medalha_e_campos(b):
    """O cartão de medalha sai no primeiro toque, que vale para o que está embaixo; nas ferramentas, os campos têm borda, a barra de descanso não cobre o botão em foco e o escuro vale para o calendário."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block', has_touch=True)
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const k=createSheet33('Treino A','');addItem33(k,'Agachamento',3,10);addItem33(k,'Remada',3,10);atlasShell.tool(document.getElementById('panel34'))}""")
    p.wait_for_timeout(600)
    m = "R89.party('flag','Volta completa!','Teste')"
    p.evaluate(m)
    p.wait_for_timeout(500)
    check(p.is_visible('#pt89'), 'medalha: o cartão aparece')
    p.locator('#form34 [data-rest]').first.tap()
    p.wait_for_timeout(400)
    check(p.locator('#pt89').count() == 0 and p.locator('#form34 [data-rest]').first.get_attribute('aria-pressed') == 'true', 'medalha: um toque fecha o cartão e já marca a série')
    p.evaluate(m)
    p.wait_for_timeout(500)
    p.keyboard.press('Tab')
    p.wait_for_timeout(400)
    check(p.locator('#pt89').count() == 0, 'medalha: o teclado também fecha')
    r = p.evaluate("[...document.querySelectorAll('#panel34 :is(input,select,textarea)')].filter(e=>e.offsetWidth&&parseFloat(getComputedStyle(e).borderTopWidth)<1).map(e=>e.id)")
    check(r == [], f'ferramentas: todos os campos têm borda {r}')
    p.evaluate("()=>document.getElementById('save34').scrollIntoView({block:'end'})")
    p.wait_for_timeout(300)
    r = p.evaluate("()=>[document.getElementById('save34').getBoundingClientRect().bottom,document.getElementById('des138').getBoundingClientRect().top].map(Math.round)")
    check(p.is_visible('#des138') and r[0] <= r[1], f'descanso: a barra não cobre o botão Salvar {r}')
    p.evaluate("R89.setLook('mode','auto');document.getElementById('ap89').close()")  # o visual Impacto começa no escuro
    e = "getComputedStyle(document.getElementById('date34')).colorScheme"
    claro = p.evaluate(e)
    p.emulate_media(color_scheme='dark')
    check('dark' not in claro and p.evaluate(e) == 'dark', 'escuro: calendário e listas do aparelho também ficam escuros')
    r = p.evaluate("""()=>{const a={name:'Teste',start:today()+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}};mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[{...a,id:'q1',sport:'soccer'},{...a,id:'q2',sport:'run',dist:5000}]});
      return ['q1','q2'].map(i=>{A64.resetNav();A64.detail(i);return document.querySelector('#a64dlg .a64-noroute')?.textContent||''})}""")
    check(r == ['', 'Sem trajeto (registro manual)'], f'detalhe: futebol não fala de trajeto, corrida anotada fala {r}')
    r = p.evaluate("""()=>{mutate(s=>{s.act64.acts.push({...s.act64.acts[1],id:'q3',sport:'swim',dist:1500})});return ['q1','q2','q3'].map(i=>{A64.resetNav();A64.detail(i);return document.querySelector('#a64dlg .gl91').textContent})}""")
    check('Tempo em movimento' not in r[0] and 'cada quilômetro' in r[1] and 'cada 100 metros' in r[2] and 'Velocidade' not in r[2], 'entenda os números: explica só o que aparece, e a natação em 100 metros')
    # quem mistura esporte com e sem distância vê as semanas em tempo; quem só corre continua em km
    semanas = """L=>{const b=A64.base64({}),a=(i,sport,dist)=>({id:'w'+i,sport,name:'x',start:shift(today(),-i)+'T00:01:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving:3600,elapsed:3600,gain:0,splits:[],best:{}});mutate(s=>{s.act64={...A64.base64(s),acts:L.map(x=>a(...x))}});
      const e=document.createElement('button');e.dataset.a73='prev';document.body.append(e);e.click();e.remove();const d=document.getElementById('a64dlg');return [[...document.querySelectorAll('.wk73 small')].map(x=>x.innerText),[...document.querySelectorAll('.wk73 i')].map(x=>x.style.width),d.scrollWidth<=d.clientWidth+1]}"""
    p.set_viewport_size({'width': 320, 'height': 640})
    r = p.evaluate(semanas, [[0, 'swim', 1500], [14, 'soccer', 0]])
    check(r[1].count('100%') == 2 and '60 min' in r[0][5].replace('1h00', '60 min') and '1,50 km' in r[0][7] and r[2], f'8 semanas: com jogo e natação, a barra é de tempo e nada fica zerado {r}')
    r = p.evaluate(semanas, [[0, 'run', 10000], [14, 'run', 5000]])
    check(r[0][6] == 'Sem atividades' and p.inner_text('.wk73>div:last-child>span') == 'Agora', f'8 semanas: semana vazia em palavras e a atual marcada {r[0]}')
    check(r[1][5] == '50%' and '5,00 km' in r[0][5] and r[2], f'8 semanas: quem só corre continua em km {r}')
    c.close()


def etapas_com_sinal(b):
    """Cronômetro com etapas: rounds com voz e vibração na troca, pausa, fim no instante certo, retomada e anotação pronta."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    c.add_init_script(GPS + "window.__v=[];window.__tela=[];Object.assign(window.AtlasNative,{speak:t=>__v.push(t),speakFirst:t=>__v.push(t),vibrate:()=>{__v.push('vibra')},keepScreenOn:v=>__tela.push(v)});")
    p = begin(goto(c, SAUDE))
    t0 = dt.datetime(2026, 12, 10, 19, 0)
    def em(s):
        p.clock.set_fixed_time(t0 + dt.timedelta(seconds=s))
        p.wait_for_timeout(700)
    em(0)
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'fight',obj:Object.keys(MOD84.objs('fight'))[0],lvl:'ini'}]}});NAV90.go('treinos')}")
    check(p.inner_text('#esp101 [data-t157=abre]') == 'Rounds com sinal', 'rounds: o botão fica no cartão da modalidade')
    p.click('#esp101 [data-t157=abre]')
    check([p.input_value(i) for i in ('#n157r', '#a157', '#b157')] == ['3', '180', '60'] and '11 min' in p.inner_text('#t157'), 'rounds: começa em 3 de 3 min com 1 de pausa')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.f157r :is(select,button)')].every(x=>x.getBoundingClientRect().height>=44)})()"), 'rounds: cabe em 320 px, com alvos de 44 px')
    p.select_option('#n157r', '2')
    check('7 min' in p.inner_text('#t157'), 'rounds: a duração acompanha')
    p.click('[data-t157=vai]')
    check(p.inner_text('#tm131s') == 'Prepare-se' and p.inner_text('#q157') == '0:10' and p.evaluate('__tela.at(-1)') is True, 'rounds: 10 segundos para se preparar, com a tela acesa')
    em(11)
    v = p.evaluate('__v')
    check(p.inner_text('#tm131s') == 'Round 1 de 2' and p.inner_text('#q157') == '2:59' and 'Round 1. 3 minutos.' in v and 'vibra' in v, f'rounds: a troca fala e vibra {v}')
    em(181)
    check('Dez segundos.' in p.evaluate('__v') and p.evaluate("__v.filter(x=>x==='Dez segundos.').length") == 1, 'rounds: avisa os 10 segundos finais uma vez')
    em(200)
    check(p.inner_text('#tm131s') == 'Pausa' and p.inner_text('#q157') == '0:50' and 'Pausa. 1 minuto.' in p.evaluate('__v') and 'round 2' in p.inner_text('#p157'), f"rounds: pausa {p.evaluate('__v')}")
    p.click('#v157 [data-c84=pause]')
    em(500)
    check('pausado' in p.inner_text('#tm131s') and p.inner_text('#q157') == '0:50' and p.evaluate('__tela.at(-1)') is False, 'rounds: pausado não anda e a tela pode apagar')
    p.click('#v157 [data-c84=pause]')
    em(560)
    check(p.inner_text('#tm131s') == 'Round 2 de 2' and 'Round 2, o último. 3 minutos.' in p.evaluate('__v'), 'rounds: anuncia o último')
    # fecha o app e volta muito depois: parou no instante em que acabou
    p.clock.set_fixed_time(t0 + dt.timedelta(seconds=5000))
    p.reload()
    until(p, "window.TMR157?.T?.paused===true")
    p.evaluate("NAV90.go('treinos')")
    check(p.evaluate('Math.round(TMR157.cru())') == 420, 'rounds: com o app fechado, para quando acabou')
    check(p.evaluate('__v.length') == 0, 'rounds: na volta, não toca sinal atrasado')
    p.evaluate("TMR157.view()")
    check('concluídos' in p.inner_text('#tm131s') and p.inner_text('#q157') == '7:00', 'rounds: mostra o fim')
    p.click('#v157 [data-c84=end]')
    check(p.input_value('#tmr84o') == '2 rounds de 3 min, pausa de 1 min' and p.input_value('#tm131m') == '7', 'rounds: a anotação já vem pronta')
    p.click('[data-c84=save]')
    a = p.evaluate("state.act64.acts.at(-1)")
    check(a['moving'] == 420 and a['notes'].startswith('2 rounds') and a['sport'] == 'fight', 'rounds: salva a atividade')
    check(p.evaluate('[45,60,90,120].map(VOZ157)') == ['45 segundos', '1 minuto', '1 minuto e 30 segundos', '2 minutos'], 'rounds: tempos falados por extenso')
    # lembra a escolha, e parar no meio conta só o que foi feito
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close()}")
    p.click('#esp101 [data-t157=abre]')
    check(p.input_value('#n157r') == '2', 'rounds: lembra a última escolha')
    p.click('[data-t157=vai]')
    em(5000 + 215)
    check(p.evaluate('NOTA157()') == '1 de 2 rounds de 3 min, pausa de 1 min', 'rounds: parar no meio conta só os feitos')
    check(p.evaluate("[[1,60,0],[0,60,0],[1,5,0],[2,60,'x'],null].map(r=>TMR157.OK(r))") == [True, False, False, False, False], 'rounds: valor estragado é recusado')
    c.close()


def repetir_recente(b):
    """Registrar: as atividades que se repetem voltam em um toque, com a data de hoje, para conferir e salvar."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 15, 19, 30))
    p.evaluate("()=>{A64.resetNav();document.getElementById('create').click()}")
    check(p.locator('.rp158').count() == 0, 'repetir: sem atividade, o formulário fica como antes')
    p.evaluate("""()=>{document.getElementById('a64dlg').close();const at=(id,sport,name,start,min,dist,src='manual')=>A64.saveAct({id,sport,name,start,src,gear:'',rpe:0,notes:'',dist,moving:min*60,elapsed:min*60,gain:0,splits:[],best:{}});
      at('a','soccer','Pelada <b>','2026-12-08T18:00:00',60,0);at('b','swim',A64.autoName('swim','2026-12-09T21:00:00'),'2026-12-09T21:00:00',40,1500);at('c','soccer','Pelada <b>','2026-12-01T18:00:00',90,0);
      at('d','run','Corrida gravada','2026-12-10T07:00:00',30,5000,'gps');at('e','walk','Volta no parque','2026-12-05T07:00:00',50,4250);at('f','yoga','Aula','2026-12-04T07:00:00',50,0)}""")
    p.wait_for_timeout(300)
    p.evaluate("()=>{A64.resetNav();document.getElementById('create').click()}")
    t = p.evaluate("[...document.querySelectorAll('.rp158 button')].map(b=>b.innerText.replace(/\\n+/g,' / '))")
    check(t == ['Natação / 40 min · 1.500 m', 'Pelada <b> / 60 min', 'Volta no parque / 50 min · 4,25 km'], f'repetir: as 3 últimas diferentes, sem as gravadas com GPS {t}')
    check(p.evaluate("(()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.rp158 button')].every(x=>x.getBoundingClientRect().height>=44)})()") and not p.evaluate(AUDIT), 'repetir: acessível em 320 px')
    v = "['a64msport','a64mdist','a64mmin','a64mnome','a64mdate','a64mhr'].map(i=>document.getElementById(i).value)"
    p.locator('.rp158 button').nth(2).click()
    check(p.evaluate(v) == ['walk', '4,25', '50', 'Volta no parque', '2026-12-15', '07:00'], f'repetir: preenche tudo {p.evaluate(v)}')
    p.locator('.rp158 button').nth(0).click()
    check(p.evaluate(v) == ['swim', '1500', '40', '', '2026-12-15', ''] and 'metros' in p.inner_text('#a64mdl'), f'repetir: hora que ainda não chegou fica em branco {p.evaluate(v)}')
    p.locator('.rp158 button').nth(1).click()
    check(not p.is_visible('#a64mdist') and p.evaluate("state.act64.acts.length") == 6, 'repetir: só preenche, quem salva é a pessoa')
    p.click('#a64dlg [data-a64=manual]')
    check(p.evaluate("(a=>[a.sport,a.name,a.start,a.moving])(state.act64.acts.at(-1))") == ['soccer', 'Pelada <b>', '2026-12-15T18:00:00', 3600], 'repetir: salva com a data de hoje')
    c.close()


def colagem(b):
    """Foto com dados: modelos de 2, 3 e 4 fotos, fotos por cima, frase, mais dados e estilos; nada sai cortado nem com quadro vazio."""
    c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, accept_downloads=True)
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.FOTO92')
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];for(let i=0;i<=700;i++)L.push([-29.68+i*6*M,-53.8+Math.sin(i/40)*300*M,t+i*2000,50+30*Math.sin(i/90)]);
     const a=A64.buildAct(L,{sport:'run',name:'Volta no parque',src:'gps'});a.hr={avg:151,max:178,z:[1,2,3,4,5],n:9,fcmax:190};a.cad=172;a.rpe=7;a.elapsed=a.moving+300;A64.saveAct(a);
     mutate(s=>s.act64.acts.unshift({id:'ant',sport:'run',name:'Antes',start:a.start.slice(0,10)+'T05:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}));window.__a=a.id}""")
    cores = {'vermelha': '#ff0000', 'verde': '#00ff00', 'azul': '#0000ff', 'cinza': '#808080', 'roxa': '#800080'}
    fs = {}
    for n, cor in cores.items():
        d = p.evaluate("c=>{const x=document.createElement('canvas');x.width=800;x.height=600;const g=x.getContext('2d');g.fillStyle=c;g.fillRect(0,0,800,600);return x.toDataURL('image/png').split(',')[1]}", cor)
        fs[n] = {'name': n + '.png', 'mimeType': 'image/png', 'buffer': base64.b64decode(d)}
    abre = "FOTO92.open(state.act64.acts.find(a=>a.id===__a))"
    def escolhe(alvo, *nomes):
        with p.expect_file_chooser() as fc:
            alvo()
        varias = fc.value.is_multiple()
        fc.value.set_files([fs[n] for n in nomes])
        return varias
    botao = lambda k, v=None: (lambda: p.click(f'#fo92 #fb92 [data-f92={k}]' + (f'[data-v="{v}"]' if v else '')))
    cheias = 'FOTO92.state().f.filter(Boolean).length'
    # cor no centro de cada quadro da imagem que sai do app, sem os números por cima
    cor = """([x,y])=>{const E=FOTO92.state(),o=E.o;E.o=[];const k=document.createElement('canvas');FOTO92.paint(k,true);E.o=o;return [...k.getContext('2d').getImageData(x*k.width,y*k.height,1,1).data].slice(0,3)}"""
    p.evaluate(abre)
    y = p.inner_text('#fb92')
    check(all(t in y for t in ('Tempo total', 'Melhor km', 'Altitude máxima', 'FC máxima', 'Passos por minuto', 'Esforço', 'Na semana', 'Horário', 'Gráfico de altitude')), f'colagem: mais dados para a foto {y!r}')
    check(p.evaluate("FOTO92.state().pe[0].v.semana") == p.evaluate("A64.distTxt(5000+state.act64.acts.find(a=>a.id===__a).dist,'run')"), 'colagem: a semana soma a mesma modalidade até esta corrida')
    check(p.evaluate("FOTO92.prefs().f.join()") == 'dist,ritmo,tempo,placar,pontos,series,carga', 'colagem: os dados novos começam desligados')
    p.click('#fo92 [data-f92=tab][data-v=foto]')
    # três fotos de uma vez viram um modelo de três
    check(escolhe(botao('pick'), 'vermelha', 'verde', 'azul'), 'colagem: a galeria aceita várias fotos')
    until(p, cheias + '===3')
    check(p.get_attribute('#fo92 [data-f92=qt][data-v="3"]', 'aria-pressed') == 'true' and p.evaluate(cor, [.5, .3]) == [255, 0, 0] and p.evaluate(cor, [.25, .8]) == [0, 255, 0] and p.evaluate(cor, [.75, .8]) == [0, 0, 255], 'colagem: 3 fotos entram no modelo de 3, na ordem')
    for n, k in ((2, 3), (3, 4), (4, 4)):
        p.click(f'#fo92 [data-f92=qt][data-v="{n}"]')
        check(p.locator('#fo92 [data-f92=lay]').count() == k, f'colagem: {k} modelos para {n} fotos')
    # quatro quadros com três fotos: avisa, em vez de compartilhar um buraco
    p.click('#fo92 [data-f92=send]')
    check('Falta 1 foto' in p.inner_text('#fm92'), 'colagem: não compartilha com quadro vazio')
    r = p.evaluate("(()=>{const r=document.getElementById('fc92').getBoundingClientRect();return [r.x+r.width*.9,r.y+r.height*.94]})()")
    p.evaluate("FOTO92.state().o.length=0")
    escolhe(lambda: p.touchscreen.tap(*r), 'cinza')
    until(p, cheias + '===4')
    check(p.evaluate(cor, [.75, .75]) == [128, 128, 128], 'colagem: tocar no quadro vazio escolhe a foto dele')
    check(not escolhe(botao('pick'), 'roxa'), 'colagem: trocar uma foto pede só uma')
    until(p, f"({cor})([.75,.75]).join()==='128,0,128'")
    p.click('#fb92 [data-f92=muda]')
    check(p.evaluate(cor, [.25, .25]) == [128, 0, 128] and p.evaluate(cor, [.75, .75]) == [255, 0, 0], 'colagem: mudar de lugar troca as duas fotos')
    p.click('#fb92 [data-f92=gap][data-v=larga]')
    check(p.evaluate(cor, [.5, .5]) == [255, 255, 255], 'colagem: a borda aparece entre as fotos')
    p.click('#fb92 [data-f92=gap][data-v=sem]')
    check(p.evaluate(cor, [.499, .25]) == [128, 0, 128], 'colagem: sem borda, as fotos encostam')
    # foto solta por cima
    escolhe(botao('solta'), 'verde')
    until(p, "FOTO92.state().o.some(o=>o.t==='pic')")
    check('Inclinar' in p.inner_text('#fb92'), 'colagem: a foto por cima tem as próprias opções')
    p.click('#fb92 [data-f92=tira]')
    check(p.evaluate("!FOTO92.state().o.some(o=>o.t==='pic')"), 'colagem: tirar a foto por cima')
    with p.expect_download() as dl:
        p.click('#fo92 [data-f92=save]')
    check(Path(dl.value.path()).read_bytes()[:2] == b'\xff\xd8', 'colagem: salva em JPEG')
    p.click('#fo92 [data-f92=x]')
    # o bloco de números não sai cortado, nem no Destaque com todos os dados, nem ao arrastar para a borda
    p.evaluate(abre)
    p.click('#fb92 [data-f92=nome]')
    check(p.evaluate("FOTO92.state().o.find(o=>o.t==='txt').q") == 'Volta no parque', 'colagem: o nome da atividade vira frase')
    p.fill('#fz92', '')
    check(p.evaluate("!FOTO92.state().o.some(o=>o.t==='txt')"), 'colagem: apagar a frase tira da foto')
    p.click('#fo92 [data-f92=tab][data-v=cor]')
    for m in ('dest', 'grade', 'lin', 'col'):
        p.click(f'#fb92 [data-f92=mod][data-v={m}]')
        for t in ('ArrowRight', 'ArrowDown'):
            p.evaluate("FOTO92.state().sel=FOTO92.state().o[0];document.getElementById('fc92').focus()")
            for _ in range(60):
                p.keyboard.press(t)
        r = p.evaluate("""()=>{const E=FOTO92.state(),n=E.o[0],o=E.o;E.o=[n];E.clear=true;const k=document.createElement('canvas');FOTO92.paint(k,true);E.o=o;E.clear=false;const g=k.getContext('2d'),A=(x,y,w,h)=>g.getImageData(x,y,w,h).data.some((v,i)=>i%4===3&&v>200),W=k.width,H=k.height;return [A(0,0,W,H),A(W-6,0,6,H),A(0,H-6,W,6)]}""")
        check(r == [True, False, False], f'colagem: em {m}, os números não encostam na borda {r}')
    p.click('#fb92 [data-f92=bg][data-v=cla]')
    check(p.evaluate('FOTO92.prefs().tc') == 'preto', 'colagem: no fundo claro, o texto escurece')
    p.set_viewport_size({'width': 320, 'height': 640})
    for t in ('dados', 'cor', 'foto', 'dupla'):
        p.click(f'#fo92 [data-f92=tab][data-v={t}]')
        r = p.evaluate("()=>{const d=document.getElementById('fo92'),c=document.querySelector('.ct92');return [d.scrollWidth<=320,c.scrollWidth<=c.clientWidth,[...d.querySelectorAll('button')].filter(b=>b.offsetWidth&&b.getBoundingClientRect().height<43.5).map(b=>b.textContent)]}")
        check(r == [True, True, []], f'colagem: {t} cabe em 320 px, com alvos de 44 px {r}')
    p.click('#fo92 [data-f92=tab][data-v=foto]')
    p.click('#fo92 [data-f92=qt][data-v="4"]')
    c.close()


def recorde_de_carga(b):
    """Musculação: o recorde de carga ou de repetições aparece ao salvar e na atividade, só contra treinos anteriores."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 15, 19, 30))
    log = "([d,it])=>{const w=logWorkout54(d,'Treino A',it.map(([name,...s])=>({name,sets:s.map(([reps,kg10])=>({reps,kg10}))})));return [w,SALVO159(w)]}"
    a = p.evaluate(log, ['2026-12-01', [['Agachamento', [10, 800]], ['Flexão', [12, 0]], ['Remada', [10, 0]]]])
    check(a[1] == '', 'recorde: a primeira vez não é recorde')
    x = p.evaluate(log, ['2026-12-08', [['agachamento ', [8, 825], [8, 800]], ['Flexão', [15, 0]], ['Remada', [10, 300]]]])
    check(x[1] == 'Treino salvo. Recordes seus: agachamento, 82,5 kg (antes, 80 kg); Flexão, 15 repetições (antes, 12).', f'recorde: carga e repetições {x[1]!r}')
    y = p.evaluate(log, ['2026-12-10', [['Agachamento', [10, 825]], ['Flexão', [14, 0]]]])
    check(y[1] == 'Treino salvo. Recorde seu: Agachamento, 10 repetições com 82,5 kg (antes, 8).', f'recorde: mais repetições com a mesma carga {y[1]!r}')
    z = p.evaluate(log, ['2026-12-12', [['Agachamento', [20, 700]]]])
    check(z[1] == '', 'recorde: carga menor não conta')
    v = p.evaluate(log, ['2026-11-20', [['Agachamento', [10, 900]]]])
    check(v[1] == '', 'recorde: treino antigo lançado depois compara só com os anteriores a ele')
    p.evaluate("k=>{ATV138(k,'Treino A','2026-12-08',45);A64.detail('f'+k)}", x[0])
    t = p.inner_text('.rc159') if p.locator('.rc159').count() else ''
    check('Flexão: 15 repetições (antes, 12)' in t and 'agachamento' not in t, f'recorde: na atividade, a lista se corrige com o que foi lançado depois {t!r}')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320") and not p.evaluate(AUDIT), 'recorde: acessível em 320 px')
    # pelo caminho de verdade: salvar a ficha
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const k=createSheet33('Treino A','');addItem33(k,'Agachamento',1,10);NAV90.go('treinos')}")
    p.click('[data-t149=abre]')
    p.fill('#form34 [data-k=kg]', '95')
    p.click('#save34')
    check(p.inner_text('#msg34') == 'Treino salvo. Recorde seu: Agachamento, 95 kg (antes, 90 kg).', f"recorde: aparece ao salvar a ficha {p.inner_text('#msg34')!r}")
    c.close()


def suas_marcas(b):
    """Progresso de quem não corre: mais rápida, ritmo em 4 semanas, sessão mais longa; número absurdo não vira marca."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 24, 20, 0))
    m = """([sp,L])=>{const d=document.createElement('div');d.innerHTML=MARCAS160(L.map(([dia,dist,min],i)=>({id:'m'+i,sport:sp,name:'T',start:dia+'T08:00:00',dist,moving:min*60})));return [...d.querySelectorAll('dl>div')].map(x=>[...x.querySelectorAll('dt,b,small')].map(e=>e.textContent).join(' | '))}"""
    n = [['2026-12-20', 1000, 20], ['2026-12-15', 1000, 21], ['2026-12-10', 1000, 22], ['2026-11-20', 1000, 24], ['2026-11-15', 1000, 25], ['2026-11-10', 1000, 26], ['2026-11-05', 200, 3], ['2026-12-01', 50000, 30]]
    x = p.evaluate(m, ['swim', n])
    check(x == ['Mais rápida | 2:00 /100 m | 1.000 m em 20/12/2026', 'Ritmo médio | 2:06 /100 m | nas últimas 4 semanas; nas 4 anteriores, 2:26 /100 m'], f'marcas: natação {x}')
    x = p.evaluate(m, ['ride', [['2026-12-20', 30000, 60], ['2026-12-10', 20000, 60], ['2026-12-05', 5000, 8]]])
    check(x == ['Mais rápida | 30 km/h | 30,00 km em 20/12/2026'], f'marcas: pedal curto não vale, e sem período anterior não compara {x}')
    x = p.evaluate(m, ['hike', [['2026-12-20', 4000, 90], ['2026-12-10', 3000, 150]]])
    check(x == ['Mais tempo em movimento | 2h30 | em 10/12/2026'], f'marcas: trilha curta tem o maior tempo {x}')
    x = p.evaluate(m, ['yoga', [['2026-12-20', 0, 30], ['2026-12-15', 0, 75], ['2026-12-17', 0, 30], ['2026-12-02', 0, 40]]])
    check(x == ['Sessão mais longa | 1h15 | em 15/12/2026', 'Semana com mais treinos | 3 treinos | a de 15/12/2026'], f'marcas: yoga {x}')
    check(p.evaluate(m, ['run', n]) == [] and p.evaluate(m, ['yoga', [['2026-12-20', 0, 30]]]) == [], 'marcas: corrida tem as próprias, e uma atividade só não é marca')
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-08-01',mods:[{sp:'swim',obj:Object.keys(MOD84.objs('swim'))[0],lvl:'ini'}]};s.act64=A64.base64(s);['10','14','20'].forEach((d,i)=>s.act64.acts.push({id:'z'+i,sport:'swim',name:'N',start:'2026-12-'+d+'T08:00:00',src:'manual',gear:'',rpe:5,notes:'',dist:1000,moving:1200+i*60,elapsed:1300+i*60,gain:0,splits:[],best:{}}))});A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}""")
    check('em metros' in p.inner_text('#a64body h3'), 'progresso: só natação, o gráfico é em metros')
    p.evaluate("()=>{mutate(s=>s.act64.acts.unshift({id:'y',sport:'yoga',name:'Y',start:'2026-11-25T08:00:00',src:'manual',gear:'',rpe:5,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}}));document.querySelector('#a64dlg [data-a64=feed]').click();}")
    p.evaluate("()=>{mutate(s=>s.prof84.mods.push({sp:'yoga',obj:Object.keys(MOD84.objs('yoga'))[0],lvl:'ini'}));document.querySelector('#a64dlg [data-a64=prog]').click()}")
    check('em minutos' in p.inner_text('#a64body h3') and '60 min' in p.locator('#a64body .a64-weeks').get_attribute('aria-label'), 'progresso: semana só de yoga não aparece zerada')
    p.evaluate("()=>{mutate(s=>{s.prof84.mods.pop();s.act64.acts.shift()});document.querySelector('#a64dlg [data-a64=feed]').click();document.querySelector('#a64dlg [data-a64=prog]').click()}")
    check('Suas marcas' in p.inner_text('#a64body') and '2:00 /100 m' in p.inner_text('.mc160') and p.locator('.mc160 h4').count() == 0, 'marcas: aparecem no Progresso, sem repetir o nome do único esporte')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320") and not p.evaluate(AUDIT), 'marcas: acessível em 320 px')
    c.close()


def ficha_link(b):
    """Ficha de musculação por link: sem cargas, conferida antes de salvar, sem duplicar, e link adulterado não entra."""
    faz = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
    larga = "()=>{const d=document.getElementById('a64dlg');return d.scrollWidth<=d.clientWidth+1}"
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    c.add_init_script(GPS + "window.__zap=[];AtlasNative.shareText=(t,w)=>__zap.push([t,w]);")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});const a=createSheet33('Treino A','');addItem33(a,'Agachamento <b>livre</b>',4,8);addItem33(a,'Supino reto',3,10);const z=createSheet33('Treino B','');addItem33(z,'Remada curvada',3,12);createSheet33('Vazia','');
      logWorkout54(today(),'Treino A',[{name:'Supino reto',sets:[{reps:10,kg10:777}]}]);document.getElementById('sheetSel33').value=a;NAV90.go('treinos');atlasShell.tool(document.getElementById('panel33'))}""")
    p.click('[data-f161=envia]')
    t = p.inner_text('#a64body')
    check('Vazia' not in t and p.locator('#a64body .cd114 input:checked').count() == 1 and '4 × 8' in t, 'ficha por link: a ficha aberta já vem marcada, e a vazia não aparece')
    check(p.evaluate(larga) and not p.evaluate(AUDIT), 'ficha por link: envio acessível em 320 px')
    p.locator('#a64body .cd114 input').nth(0).uncheck()
    p.click('[data-f161=whats]')
    check('pelo menos uma' in p.inner_text('#a64msg') and p.evaluate('__zap.length') == 0, 'ficha por link: sem ficha marcada, não envia')
    p.locator('#a64body .cd114 input').nth(0).check()
    p.locator('#a64body .cd114 input').nth(1).check()
    p.click('[data-f161=whats]')
    m, zap = p.evaluate('__zap[0]')
    cod = re.search(r'treino\.html#t=([\w-]+)', m)[1]
    d = json.loads(base64.urlsafe_b64decode(cod + '=' * (-len(cod) % 4)))
    check(zap and '• Agachamento <b>livre</b>: 4 × 8' in m and 'Treino B' in m and d == [5, '2 fichas', [['Treino A', [['Agachamento <b>livre</b>', 4, 8], ['Supino reto', 3, 10]]], ['Treino B', [['Remada curvada', 3, 12]]]]], f'ficha por link: leva só nomes, séries e repetições {d}')
    check('77' not in m.split('http')[0], 'ficha por link: a carga não vai')
    # quem já tem não duplica
    p.evaluate("c=>{document.getElementById('a64dlg').close();location.hash='#treino='+c}", cod)
    until(p, "document.querySelector('dialog[open] #a64title')?.textContent==='Fichas recebidas'")
    check('Você já tem esta ficha' in p.inner_text('#a64body') and p.locator('[data-f161=salva]').is_disabled(), 'ficha por link: não salva de novo o que já existe')
    c.close()
    # outra pessoa, sem nenhuma ficha
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>createSheet33('Treino B','')")
    p.evaluate("c=>{location.hash='#treino='+c}", cod)
    until(p, "document.querySelector('dialog[open] #a64title')?.textContent==='Fichas recebidas'")
    check(p.locator('#a64body .fx161 span b').count() == 0 and p.evaluate('state.sheets33.length') == 1 and p.evaluate(larga) and not p.evaluate(AUDIT), 'ficha por link: mostra como texto, e nada é salvo sem toque')
    p.click('[data-f161=salva]')
    f = p.evaluate("state.sheets33.map(f=>[f.name,f.items.map(x=>[x.name,x.sets,x.reps])])")
    check(f == [['Treino B', []], ['Treino A', [['Agachamento <b>livre</b>', 4, 8], ['Supino reto', 3, 10]]], ['Treino B (2)', [['Remada curvada', 3, 12]]]], f'ficha por link: salva, e o nome repetido ganha número {f}')
    until(p, "document.getElementById('sheetItems33').offsetParent!==null")
    check('Agachamento' in p.inner_text('#sheetItems33') and '2 fichas salvas' in p.inner_text('#msg33') and p.is_visible('#ir136'), 'ficha por link: abre a ficha salva, pronta para treinar')
    # colar a mensagem inteira
    p.click('[data-f161=recebi]')
    p.fill('#cl114', m)
    p.click('[data-t114=ver]')
    check(p.inner_text('#a64title') == 'Fichas recebidas', 'ficha por link: também aceita a mensagem colada')
    e = ['x', 3, 10]
    ruins = [[5, 'x', []], [5, 'x', [['a', []]]], [5, 'x', [['a', [['x', 0, 10]]]]], [5, 'x', [['a', [['x', 21, 10]]]]], [5, 'x', [['a', [['x', 3, 101]]]]], [5, 'x', [['a', [['x', 3, '10']]]]], [5, 'x', [['a', [['  ', 3, 10]]]]], [5, 'x', [['', [e]]]], [5, 'x', [['a', [e], 1]]], [5, 'x', [['a', [e]]], 1], [5, 'x', [['a', [e]]] * 7], [5, 'x', [['a', [e] * 41]]], [5, 'x', {'0': ['a', [e]]}], [4, 5, [['a', [e]]]], [5, 'x', [None]]]
    x = [p.evaluate('c=>FX161.read(c)', faz(q)) for q in ruins]
    check(not any(x) and p.evaluate('c=>FX161.read(c)', faz([5, 'x', [['a', [e]]]])), f'ficha por link: recusa {len(ruins)} links adulterados')
    check(p.evaluate("""()=>{const f=(n,q)=>({name:'Ficha '+n,items:Array.from({length:q},(_,i)=>({name:'Elevação lateral com halteres '+i,sets:4,reps:12}))});try{FX161.code([f(1,40),f(2,40)]);return false}catch(e){return /grande demais/.test(e.message)}}""") and p.evaluate("()=>FX161.code(['A','B','C'].map(n=>({name:'Treino '+n,items:Array.from({length:8},(_,i)=>({name:'Supino inclinado halter',sets:4,reps:12}))}))).length<1900"), 'ficha por link: três fichas comuns cabem, e grande demais avisa')
    c.close()
    # a página do site
    c = b.new_context(viewport={'width': 320, 'height': 700}, user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile')
    p = goto(c, PUB + 'treino.html#t=' + cod)
    check(p.inner_text('h1') == '2 fichas' and 'Treino A: Agachamento <b>livre</b>, 4 × 8' in p.inner_text('ol') and p.locator('ol b').count() == 0 and p.locator('#a').is_visible() and 'uma ficha' in p.inner_text('#v') and not p.evaluate(AUDIT) and p.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'página do treino: mostra a ficha e abre o app')
    p.evaluate("()=>{location.hash='#t=" + faz(ruins[3]) + "'}")
    until(p, "document.getElementById('t').textContent==='Link incompleto'")
    check(not p.locator('#a').is_visible(), 'página do treino: ficha adulterada não abre o app')
    c.close()


def aviso_ao_atualizar(b):
    """Atualizar: a permissão do aviso é pedida uma vez, antes de baixar, e a recusa não impede a atualização."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    c.add_init_script(GPS + "window.__ped=0;window.__inst=[];Object.assign(window.AtlasNative,{updateCheck:()=>setTimeout(()=>atlasShell.onUpdate('1.0.0-beta.9999'),30),updateInstall:v=>__inst.push(v),updateApply:()=>{},requestNotificationPermission:()=>{__ped++}});")
    p = begin(goto(c, SAUDE))
    p.click('#up98')
    p.wait_for_timeout(300)
    check(p.evaluate('[__ped,__inst.length]') == [1, 0], 'aviso ao atualizar: pede a permissão antes de baixar')
    p.evaluate('()=>atlasShell.onNotifyPermission(false)')
    check(p.evaluate('__inst') == ['1.0.0-beta.9999'], 'aviso ao atualizar: mesmo com a recusa, a atualização segue')
    p.evaluate("()=>atlasShell.onUpdateState('rede',0)")
    p.reload()
    until(p, "typeof mutate==='function'")
    p.click('#up98')
    until(p, '__inst.length===1')
    check(p.evaluate('__ped') == 0, 'aviso ao atualizar: não pergunta de novo')
    c.close()


def abre_do_inicio(b):
    """Início > Atividades: tocar no cartão abre a atividade, com ou sem foto, na foto ou no texto."""
    c = b.new_context(viewport={'width': 360, 'height': 800}, has_touch=True)
    p = begin(goto(c, SAUDE))
    erros = []
    p.on('pageerror', lambda e: erros.append(str(e)))
    p.evaluate("""()=>{const a=(id,n,h)=>({id,sport:'run',name:n,start:shift(today(),-1)+'T'+h+':00:00',src:'manual',gear:'',rpe:0,notes:'',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],best:{}}),k=document.createElement('canvas');k.width=k.height=40;
      mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[a('sem1','Sem foto','07'),a('com1','Com foto','08')];s.aph81=[{id:'foto1',act:'com1',d:today(),data:k.toDataURL('image/jpeg')}]});NAV90.go('inicio');render()}""")
    p.click('[data-s101="inicio.ativ"]')
    p.locator('#a64recent [data-id=com1] img.ph81t').wait_for()
    aberta = "[!!document.getElementById('a64dlg')?.open,document.getElementById('a64title')?.textContent,document.querySelector('#a64dlg .a64-back')?.hidden]"
    for i, nome in (('com1', 'Com foto'), ('sem1', 'Sem foto')):
        for parte in ('.a64-thumb', '.a64-itxt'):
            p.locator(f'#a64recent [data-id={i}] {parte}').tap()
            r = p.evaluate(aberta)
            check(r == [True, nome, True], f'início: tocar em {parte} abre "{nome}" {r}')
            p.click('#a64dlg [data-a64=close]')
            p.wait_for_timeout(500)
    p.focus('#a64recent [data-id=com1]')
    p.keyboard.press('Enter')
    check(p.evaluate(aberta)[:2] == [True, 'Com foto'], 'início: o teclado também abre a atividade')
    p.click('#a64dlg [data-a64=close]')
    fora = p.evaluate("[...document.querySelectorAll('[data-a64]')].filter(e=>!e.closest('#a64dlg,#a64recent')).map(e=>e.dataset.a64)")
    check(fora == [], f'início: nenhum outro botão da janela ficou fora dela, sem ação {fora}')
    check(not erros, f'início: abrir atividade sem erros {erros}')
    c.close()


def logo_mr(b):
    """O MR do topo leva ao Início e nunca abre outra página: no celular, isso abria o app MR ou o navegador."""
    c = b.new_context(viewport={'width': 390, 'height': 844})
    p = begin(goto(c, SAUDE))
    until(p, 'window.NAV90')
    url = p.url
    p.evaluate('()=>{window.__mesma=1}')
    for aba in ('inicio', 'treinos', 'provas', 'voce'):
        p.evaluate('t=>NAV90.go(t)', aba)
        check(p.evaluate('NAV90.tab()') == aba, f'logo MR: a aba {aba} abriu')
        p.get_by_role('button', name='MR: ir para o Início').click()
        p.wait_for_timeout(300)
        check(p.url.split('#')[0] == url.split('#')[0] and p.evaluate("window.__mesma===1&&NAV90.tab()==='inicio'"), f'logo MR: em {aba}, o toque fica no app e mostra o Início')
    p.evaluate('()=>scrollTo(0,150)')
    until(p, 'scrollY>100')
    p.click('.mrk88')
    until(p, 'scrollY===0')
    check(True, 'logo MR: no Início, o toque volta ao topo')
    check(p.locator('body>header a').count() == 0, 'logo MR: o topo não tem link para fora do app')
    c.close()


def sobre_a_prova(b):
    """Clima típico, terreno e provas parecidas: folha completa em 320 px, com dado estragado fora e sem consulta a serviço nenhum."""
    dia = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()
    L = {'h': 3, 't': [21, 26, 30], 'chuva': 2, 'relevo': 1}
    base = {'pais': 'BR', 'uf': 'RS', 'cidade': 'Santa Maria', 'paisNome': 'Brasil', 'dist': [5, 10], 'fonte': 'Teste', 'lat': -29.68, 'lon': -53.8}
    R = [{**base, 'id': 'a', 'nome': 'Prova A', 'data': dia(40), 'lugar': L}, {**base, 'id': 'b', 'nome': 'Prova <i>B</i>', 'data': dia(54), 'dist': [10], 'lat': -30.03, 'lon': -51.2, 'cidade': 'Porto Alegre'},
         {**base, 'id': 'longe', 'nome': 'Longe', 'data': dia(41), 'lat': -3.7, 'lon': -38.5}, {**base, 'id': 'outra', 'nome': 'Outra distância', 'data': dia(41), 'dist': [21]},
         {**base, 'id': 'trilha', 'nome': 'Trilha', 'data': dia(41), 'tags': ['trilha'], 'lugar': {**L, 't': ['<img src=x onerror=alert(1)>', 1, 2]}}, {**base, 'id': 'tarde', 'nome': 'Tarde', 'data': dia(200), 'dist': [5]}, {**base, 'id': 'cheia', 'nome': 'Cheia', 'data': dia(56), 'inscricao': {'status': 'esgotadas'}}]
    c = b.new_context(viewport={'width': 320, 'height': 700})
    for rota in ('**/corridas.json*', 'https://raw.githubusercontent.com/**'):
        c.route(rota, lambda r: r.fulfill(json={'versao': 1, 'atualizado': dia(0), 'corridas': R}, headers={'Access-Control-Allow-Origin': '*'}))
    fora = []
    c.on('request', lambda q: None if re.match(r'(http://(127\.0\.0\.1|localhost)|data:|blob:|https://raw\.githubusercontent\.com/)', q.url) else fora.append(q.url))
    p = begin(goto(c, SAUDE))
    p.locator('#nav90 [data-t90=provas]').click()
    until(p, "document.querySelectorAll('.rc81').length>=5")
    check(p.evaluate("['a','b','trilha','outra'].map(i=>document.querySelector(`.rc81 [data-sp180=${i}]`)?.textContent||'')") == ['Clima, terreno e provas parecidas', 'Provas parecidas', '', ''], 'sobre a prova: o botão diz só o que existe')
    check(p.evaluate("['a','b'].map(i=>SP180.parecidas(RUN81.races().find(r=>r.id===i)).map(o=>o.r.id).join())") == ['b', 'a'], 'sobre a prova: parecida tem a mesma distância e piso, por perto e em data próxima')
    p.click('.rc81 [data-sp180=a]')
    dlg = p.locator('dialog[open]')
    t = dlg.inner_text()
    check(all(k in t for k in ('Às 3h', 'Às 9h', '26°', 'Às 15h', 'bastante chuva', 'já costuma ser quente', 'não é previsão', 'Com subidas leves', 'pode ser diferente', 'Prova <i>B</i>', '2 semanas depois', 'Copernicus')), 'sobre a prova: clima típico, terreno e parecidas na mesma folha')
    check(not p.evaluate(AUDIT) and p.evaluate("(d=>d.scrollWidth<=d.clientWidth+1)(document.querySelector('dialog[open]'))"), 'sobre a prova: folha cabe em 320 px, com alvos grandes')
    p.click('[data-sv180=a]')
    check(p.evaluate("state.fav81") == ['a'] and p.evaluate("document.activeElement.dataset.sv180==='a'&&document.activeElement.textContent.includes('Salva')"), 'sobre a prova: salva sem sair da folha')
    p.click('.pa180 [data-sp180=b]')
    check('Porto Alegre' in dlg.inner_text() and 'Voltar para Prova A' in dlg.inner_text(), 'sobre a prova: a parecida abre com volta para a anterior')
    p.click('[data-vo180]')
    check('Com subidas leves' in dlg.inner_text() and p.locator('[data-vo180]').count() == 0, 'sobre a prova: volta para a primeira')
    check(not fora, f'sobre a prova: nenhum serviço de fora é consultado {fora}')
    c.close()


def treino_na_hora(b):
    """Musculação: série extra, trocar e acrescentar exercício só no treino de hoje, sem mudar a ficha."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 0))
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});
      const k=createSheet33('Treino A','');addItem33(k,'Supino reto com barra',3,10);addItem33(k,'Remada baixa',2,12);
      logWorkout54('2026-12-07','Outra',[{name:'Crucifixo',sets:[{reps:10,kg10:125},{reps:10,kg10:125}]}]);NAV90.go('treinos')}""")
    ficha = p.evaluate('JSON.stringify(state.sheets33)')
    p.click('[data-t149=abre]')
    ex = p.locator('#form34 fieldset')
    check(ex.nth(0).locator('[data-m162]').all_inner_texts() == ['Mais uma série', 'Trocar'], 'na hora: cada exercício tem série extra e troca')
    ex.nth(0).locator('[data-k=kg]').first.fill('40')
    ex.nth(0).locator('[data-rest]').first.click()
    ex.nth(1).locator('[data-m162=mais]').click()
    check(ex.nth(1).locator('.set34').count() == 3 and ex.nth(0).locator('[data-k=kg]').first.input_value() == '40' and ex.nth(0).locator('[aria-pressed=true]').count() == 1 and p.is_visible('#des138'), 'série extra: entra sem perder o que já foi feito nem o descanso')
    ex.nth(0).locator('[data-m162=troca]').click()
    op = p.locator('.op162 button').all_inner_texts()
    check(p.evaluate("document.activeElement.id") == 'nm162' and 'Crucifixo' in op and 'Remada curvada' not in op, 'trocar: sugere exercícios do mesmo grupo')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'trocar: acessível e cabe em 320 px')
    p.fill('#nm162', 'remada baixa')
    p.click('[data-m162=ok]')
    check('já está no treino' in p.inner_text('.er162'), 'trocar: não repete exercício do dia')
    p.fill('#nm162', '')
    p.locator('.op162 button', has_text='Crucifixo').first.click()
    check([t.split(' ·')[0] for t in p.locator('#form34 legend').all_inner_texts()] == ['Supino reto com barra', 'Crucifixo', 'Remada baixa'], 'trocar: a série feita fica no exercício antigo e o resto passa ao novo')
    check(ex.nth(1).locator('[data-k=kg]').evaluate_all('l=>l.map(e=>e.value)') == ['12,5', '12,5'] and ex.nth(0).locator('.set34').count() == 1, 'trocar: vem com a carga da última vez')
    p.click('[data-m162=novo]')
    p.fill('#nm162', 'Prancha')
    p.press('#nm162', 'Enter')
    check(ex.count() == 4 and 'A ficha continua igual' in p.inner_text('#pe162'), 'acrescentar: exercício entra no fim e a tela diz que é só hoje')
    ex.nth(3).locator('[data-m162=tira]').click()
    check(ex.count() == 3, 'acrescentar: dá para tirar')
    ex.nth(1).locator('[data-rest]').first.click()
    until(p, 'state.tr149?.l.filter(x=>x[4]).length===2')
    p.evaluate('atlasShell.flush()')
    p.wait_for_timeout(200)
    p.reload()
    until(p, "window.FICHA149&&document.querySelector('[data-t149=abre]')")
    p.evaluate("NAV90.go('treinos')")
    p.click('[data-t149=abre]')
    check(ex.count() == 3 and p.locator('#form34 [aria-pressed=true]').count() == 2 and '2 de 6' in p.inner_text('#and149'), 'na hora: a mudança volta depois de fechar o app')
    p.click('#save34')
    p.click('[data-t149=so]')
    check(p.evaluate('JSON.stringify(state.log34.at(-1).items)') == '[{"name":"Supino reto com barra","sets":[{"reps":10,"kg10":400}]},{"name":"Crucifixo","sets":[{"reps":10,"kg10":125}]}]', 'na hora: o treino salvo tem o que foi feito')
    until(p, 'state.tr149===undefined')
    check(p.evaluate('JSON.stringify(state.sheets33)') == ficha and ex.count() == 2 and not p.locator('#pe162 p').count(), 'na hora: a ficha não muda e o próximo treino volta a ela')
    check(not p.is_visible('#pe162'), 'na hora: o resumo do treino salvo esconde os botões da ficha')
    p.click('[data-f163=outro]')
    ex.nth(0).locator('[data-m162=mais]').click()
    ex.nth(0).locator('[data-m162=menos]').click()
    check(ex.nth(0).locator('.set34').count() == 3 and not ex.nth(0).locator('[data-m162=menos]').count(), 'série extra: dá para tirar, até o tamanho da ficha')
    check(p.evaluate("""(()=>{const t={k:'x',d:'2026-12-10',i:1,n:'',l:[]};validate({...structuredClone(state),tr149:{...t,x:[['A',1,1]]}});return [[],[['A',0,1]],[['',1,1]],[['A',21,1]],'x'].every(x=>{try{validate({...structuredClone(state),tr149:{...t,x}});return false}catch(e){return true}})})()"""), 'na hora: lista do dia validada')
    c.close()


def exercicio_por_tempo(b):
    """Prancha e isometria: segundos em vez de repetições, com contagem e sinal, em todas as telas."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.install(time=dt.datetime(2026, 12, 10, 18, 0))
    check(p.evaluate("['Prancha','Prancha lateral','Ponte isométrica','Isometria de agachamento'].every(porTempo)&&!['Prancha com toque no ombro','Prancha dinâmica','Agachamento','Remada na prancha'].some(porTempo)"), 'por tempo: o nome do exercício diz a unidade')
    p.evaluate("""()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'workout',obj:Object.keys(MOD84.objs('workout'))[0],lvl:'ini'}]}});
      createSheet33('Core','');logWorkout54('2026-12-07','Outra',[{name:'Prancha',sets:[{reps:25,kg10:0}]}]);refresh33();atlasShell.tool(document.getElementById('panel33'))}""")
    p.fill('#exName33', 'Prancha')
    check(p.inner_text('label[for=exReps33]') == 'Segundos', 'por tempo: a ficha pede segundos')
    p.fill('#exSets33', '2')
    p.fill('#exReps33', '201')
    p.click('#exAdd33')
    check('Segundos: 1 a 200' in p.inner_text('#msg33') and p.evaluate("document.activeElement.id") == 'exReps33', 'por tempo: limite dito em segundos')
    p.fill('#exReps33', '30')
    p.click('#exAdd33')
    check('2 × 30 s' in p.inner_text('#sheetItems33') and p.inner_text('label[for=exReps33]') == 'Repetições', 'por tempo: ficha mostra 30 s e o campo volta a repetições')
    p.click('#ir136')
    f = p.locator('#form34 fieldset')
    check('2 × 30 s' in f.locator('legend').inner_text() and 'Segundos' in f.inner_text() and '25 s' in f.inner_text() and 'Reps' not in f.inner_text(), 'por tempo: treino do dia em segundos')
    p.click('[data-c165]')
    check('Prepare-se' in p.inner_text('#seg165') and 'Cancelar' in p.inner_text('#seg165'), 'por tempo: 5 s para se posicionar')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'por tempo: acessível e cabe em 320 px')
    p.clock.run_for(6000)
    check('Segure' in p.inner_text('#seg165') and re.search('0:2[5-9]', p.inner_text('#seg165')), 'por tempo: conta o tempo')
    p.clock.run_for(30000)
    check(f.locator('[aria-pressed=true]').count() == 1 and not p.is_visible('#seg165') and p.is_visible('#des138'), 'por tempo: no fim marca a série e começa o descanso')
    p.click('[data-c165]')
    check(not p.is_visible('#des138'), 'por tempo: a contagem toma o lugar do descanso')
    p.clock.run_for(2000)
    p.click('[data-p165]')
    check(not p.is_visible('#seg165') and f.locator('[aria-pressed=true]').count() == 1, 'por tempo: cancelar antes de começar não marca nada')
    p.click('[data-c165]')
    p.clock.run_for(26000)
    p.click('[data-p165]')
    check(f.locator('[data-k=reps]').nth(1).input_value() in ('20', '21', '22', '23') and f.locator('[aria-pressed=true]').count() == 2 and not p.locator('[data-c165]').count(), 'por tempo: Parei aqui guarda o tempo segurado')
    f.locator('[data-k=reps]').nth(1).fill('20')
    p.click('#save34')
    p.clock.run_for(1000)
    w = p.evaluate('state.log34.at(-1)')
    check(w['items'] == [{'name': 'Prancha', 'sets': [{'reps': 30, 'kg10': 0}, {'reps': 20, 'kg10': 0}]}] and '25 segundos a mais' in p.inner_text('#fim163'), 'por tempo: treino salvo, e o resumo fala em segundos')
    check('30 segundos (antes, 25)' in p.evaluate('SALVO159(state.log34.at(-1).id)') and p.evaluate('LINHA155(state.log34.at(-1).items[0])[1]') == '30 s, 20 s', 'por tempo: recorde e imagem em segundos')
    check('2 × 30 s' in p.evaluate('FX161.texto(state.sheets33)') and p.evaluate("FX161.read(FX161.code([{name:'A',items:[{name:'Prancha',sets:3,reps:150}]}]))[0].items[0].reps") == 150, 'por tempo: vai no link em segundos')
    c.close()


def ficha_compacta(b):
    """Montar ficha: um exercício por linha, com as ações em Mudar."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.on('dialog', lambda d: d.accept())
    p.evaluate("""()=>{const k=createSheet33('Treino A','');for(const n of ['Leg press','Desenvolvimento com halteres','Prancha'])addItem33(k,n,3,12);atlasShell.tool(document.getElementById('panel33'))}""")
    li = p.locator('#sheetItems33 p')
    nomes = "[...document.querySelectorAll('#sheetItems33 p b')].map(e=>e.textContent).join()"
    check(li.count() == 3 and p.locator('#sheetItems33 [data-a33]:visible').count() == 0 and li.nth(0).bounding_box()['height'] < 62, 'ficha compacta: uma linha por exercício')
    li.nth(0).locator('[data-m166]').click()
    check(p.locator('#sheetItems33 [data-a33]:visible').all_inner_texts() == ['↓', 'Editar', 'Excluir'], 'ficha compacta: Mudar mostra as ações, e o primeiro não sobe')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'ficha compacta: acessível e cabe em 320 px')
    li.nth(0).locator('[data-a33=down]').click()
    check(p.evaluate(nomes) == 'Desenvolvimento com halteres,Leg press,Prancha' and p.evaluate("document.activeElement.dataset.a33") == 'down', 'ficha compacta: descer mantém o exercício aberto')
    p.locator('#sheetItems33 [data-a33=edit]:visible').click()
    check(p.input_value('#exName33') == 'Leg press' and p.evaluate("document.activeElement.id") == 'exName33' and p.is_visible('#exSave33'), 'ficha compacta: editar leva ao campo')
    p.fill('#exReps33', '15')
    p.click('#exSave33')
    check('3 × 15' in li.nth(1).inner_text(), 'ficha compacta: edição salva')
    li.nth(2).locator('[data-m166]').click()
    p.locator('#sheetItems33 [data-a33=del]:visible').click()
    check(li.count() == 2 and p.locator('#sheetItems33 [data-a33]:visible').count() == 0 and p.evaluate("!!document.activeElement.dataset.m166"), 'ficha compacta: excluir fecha as ações e não perde o foco')
    c.close()


def evolucao_exercicio(b):
    """Evolução de cada exercício: valores, datas, histórico, e exercício sem carga."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const L=(d,items)=>logWorkout54(d,'A',items),u=(n,r,k,q=2)=>({name:n,sets:Array(q).fill({reps:r,kg10:k})});
      for(let i=1;i<=7;i++)L(`2026-11-0${i}`,[u('Leg press',10,800+i*50),u('Flexão de braço',8+i,0),u('Prancha',30,0)]);L('2026-11-08',[u('Remada',10,300)]);atlasShell.tool(document.getElementById('panel55'))}""")
    def ve(n):
        p.select_option('#ex55', n)
        return p.inner_text('#spark55')
    t = ve('Leg press')
    check('85 kg → 115 kg' in t and '01/11' in t and '07/11' in t and '07/11/2026' in t and '2 × 10 · 115 kg' in t, f'evolução: de onde saiu, aonde chegou e as datas {t!r}')
    check('uma repetição' in p.inner_text('#e1rm55') and '1RM' not in p.inner_text('#e1rm55'), 'evolução: carga máxima estimada em português claro')
    check(p.evaluate("(()=>{const e=document.querySelector('.atlas-sheet-card');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'evolução: acessível e cabe em 320 px')
    check(p.locator('.hs167 li').count() == 5, 'evolução: mostra os 5 últimos')
    p.click('[data-m167]')
    check(p.locator('.hs167 li').count() == 7 and not p.locator('[data-m167]').count(), 'evolução: abre o histórico inteiro')
    t = ve('Flexão de braço')
    check('9 → 15 repetições' in t and '2 × 15 reps' in t and p.locator('#spark55 svg').count() == 1 and p.locator('.hs167 li').count() == 5 and not p.inner_text('#e1rm55'), 'evolução: exercício sem carga usa as repetições')
    t = ve('Prancha')
    check('30 s\n' in t and '→' not in t and '2 × 30 s' in t, f'evolução: prancha em segundos {t!r}')
    t = ve('Remada')
    check('Com mais um treino' in t and '08/11/2026' in t, 'evolução: com um treino só, mostra o que já tem')
    c.close()


def conta_piscinas(b):
    """Natação: contar as travessias da piscina em vez de fazer a conta dos metros."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['swim','run'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});document.getElementById('create').click()}")
    p.select_option('#a64msport', 'run')
    check(not p.is_visible('.pi168'), 'piscinas: só aparece na natação')
    p.select_option('#a64msport', 'swim')
    p.fill('#pn168', '40')
    check(p.input_value('#a64mdist') == '1000' and '40 × 25 m = 1.000 m' in p.inner_text('#pc168'), 'piscinas: 40 de 25 m são 1.000 m')
    p.select_option('#pt168', '50')
    check(p.input_value('#a64mdist') == '2000' and p.evaluate('state.pisc168') == 50, 'piscinas: trocar o tamanho refaz a conta e fica guardado')
    check(p.evaluate("(()=>{const e=document.getElementById('a64dlg');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'piscinas: acessível e cabe em 320 px')
    p.fill('#a64mdist', '1900')
    check(p.input_value('#pn168') == '' and p.input_value('#a64mdist') == '1900', 'piscinas: digitar os metros vale mais que a conta')
    p.fill('#pn168', '30')
    p.fill('#a64mmin', '40')
    p.click('[data-a64=manual]')
    until(p, '(state.act64?.acts||[]).length===1')
    check(p.evaluate('state.act64.acts[0].dist') == 1500, 'piscinas: atividade salva com 1.500 m')
    p.evaluate("()=>{A64.resetNav();A64.detail(state.act64.acts[0].id)}")
    p.click('#a64dlg [data-c116=abre]')
    check(p.input_value('#pt168') == '50', 'piscinas: lembra o tamanho')
    antes = p.inner_text('#dp116')
    p.fill('#pn168', '32')
    check(p.input_value('#di116') == '1600' and p.inner_text('#dp116') != antes, 'piscinas: ao corrigir, o ritmo acompanha')
    p.click('#a64dlg [data-c116=salva]')
    check(p.evaluate('state.act64.acts[0].dist') == 1600, 'piscinas: correção salva')
    p.evaluate("()=>{A64.resetNav();C84.tmrStart('swim');C84.T().start-=3e6;document.querySelector('[data-c84=end]').click()}")
    p.fill('#pn168', '20')
    check(p.input_value('#tmr84d') == '1000', 'piscinas: também ao concluir o cronômetro')
    p.fill('#tm131m', '25')
    p.click('[data-c84=save]')
    until(p, 'state.act64.acts.length===2')
    check(p.evaluate('state.act64.acts.map(a=>a.dist).sort().join()') == '1000,1600', 'piscinas: cronômetro salva a distância')
    check(p.evaluate("(()=>{const s=structuredClone(state),z={...s};delete z.pisc168;if(mergeBackup(z,s).pisc168!==50||mergeBackup({...s,pisc168:20},s).pisc168!==20)return false;try{validate({...s,pisc168:33});return false}catch(e){return true}})()"), 'piscinas: tamanho validado e levado na cópia')
    c.close()


def ja_treinou(b):
    """Treinou sem o celular: registrar depois, a um toque de Gravar e de Treinos."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("()=>{mutate(s=>{s.prof84={at:'2026-12-01',mods:['walk','soccer'].map(sp=>({sp,obj:Object.keys(MOD84.objs(sp))[0],lvl:'ini'}))}});NAV90.go('treinos')}")
    check(p.locator('[data-m169]:visible').count() == 2, 'já treinou: um atalho em cada esporte')
    check(p.evaluate("[...document.querySelectorAll('.es101')].every(s=>s.querySelector('h3').getBoundingClientRect().left-s.querySelector('.ei101').getBoundingClientRect().right<24)"), 'já treinou: o título do esporte continua ao lado do ícone')
    p.click('[data-m169=soccer]')
    check(p.input_value('#a64msport') == 'soccer' and not p.is_visible('#a64mdist'), 'já treinou: abre com o futebol escolhido e sem distância')
    p.fill('#a64mmin', '60')
    p.click('[data-a64=manual]')
    until(p, '(state.act64?.acts||[]).length===1')
    check(p.evaluate("state.act64.acts[0].sport") == 'soccer', 'já treinou: jogo registrado')
    p.wait_for_timeout(300)
    for quem, abre in (('GPS', "document.getElementById('a64rec').click()"), ('cronômetro', 'C84.tmrPick()')):
        p.evaluate("()=>{A64.resetNav();document.getElementById('a64dlg').close();%s}" % abre)
        check(p.is_visible('#a64dlg [data-m169]') and p.evaluate("(()=>{const e=document.getElementById('a64dlg');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), f'já treinou: também em Gravar ({quem})')
    p.click('#a64dlg [data-m169]')
    check(p.is_visible('#a64msport'), 'já treinou: de Gravar vai para o registro')
    c.close()


def aviso_no_campo(b):
    """Campo que falta ou não serve: aviso do app, em português, embaixo do campo."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("atlas4Show('import')")
    p.click('#atlas4Go')
    check(p.inner_text('.er174') == 'Escolha o arquivo.' and p.evaluate("document.activeElement.id") == 'atlas4File', 'aviso no campo: trazer dados pede primeiro o arquivo')
    check(p.evaluate("(()=>{const e=document.getElementById('atlas4Dialog');return e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'aviso no campo: acessível e cabe em 320 px')
    p.set_input_files('#atlas4File', {'name': 'x.atlasbackup', 'mimeType': 'application/json', 'buffer': b'{}'})
    check(not p.locator('.er174').count(), 'aviso no campo: some quando a pessoa corrige')
    p.click('#atlas4Go')
    check(p.inner_text('.er174') == 'Preencha este campo.' and p.get_attribute('#atlas4Pass', 'aria-invalid') == 'true' and p.get_attribute('#atlas4Pass', 'aria-describedby') == 'e174-atlas4Pass', 'aviso no campo: depois, a senha')
    p.type('#atlas4Pass', 'curta')
    p.click('#atlas4Go')
    check('12 caracteres ou mais. Até agora são 5' in p.inner_text('.er174'), 'aviso no campo: senha curta diz quanto tem')
    p.click('#atlas4Cancel')
    # fechar limpa o formulário logo depois, em outra tarefa: sem esperar, em máquina lenta a limpeza apagava a senha seguinte
    until(p, "document.getElementById('atlas4Pass').value===''")
    p.evaluate("atlas4Show('export')")
    check(not p.locator('.er174').count(), 'aviso no campo: abrir de novo começa limpo')
    # o "close" do diálogo chega depois: reabrir logo em seguida não pode apagar o que já foi digitado
    p.evaluate("atlas4Show('export');atlas4Dialog.close();atlas4Show('export');document.getElementById('atlas4Pass').value='abc'")
    p.wait_for_timeout(100)
    check(p.input_value('#atlas4Pass') == 'abc', 'aviso no campo: reabrir em seguida não apaga a senha digitada')
    p.evaluate("atlas4Dialog.close();atlas4Show('export')")
    check(not p.locator('.er174').count() and p.input_value('#atlas4Pass') == '', 'aviso no campo: abrir de novo começa limpo')
    p.type('#atlas4Pass', 'uma senha bem grande')
    p.click('#atlas4Go')
    check('não coincidem' in p.inner_text('#atlas4Message') and not p.locator('.er174').count(), 'aviso no campo: guardar cópia não pede arquivo')
    c.close()


def desfazer_exclusao(b):
    """Apagou sem querer: atividade, treino, ficha, exercício e foto voltam com Desfazer."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const at=(id,d)=>A64.saveAct({id,sport:'soccer',name:'Jogo '+id,start:d+'T19:00:00',src:'manual',gear:'',rpe:3,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}});at('a','2026-12-01');at('b','2026-12-02');at('c','2026-12-03');
      mutate(s=>{s.aph81=[{id:'f1',act:'b',d:'2026-12-02',data:'data:image/jpeg;base64,/9j/4AAQ'}]});
      for(const n of ['Treino A','Treino B']){const k=createSheet33(n,'');for(const e of ['Leg press','Remada','Prancha'])addItem33(k,e,3,10)}
      window.__w=logWorkout54('2026-12-04','Treino A',[{name:'Remada',sets:[{reps:10,kg10:300}]}]);ATV138(__w,'Treino A','2026-12-04',45)}""")
    p.wait_for_timeout(8500)
    foto = "JSON.stringify([state.act64.acts,state.aph81,state.sheets33,state.log34])"
    tudo = p.evaluate(foto)
    p.evaluate("A64.detail('b')")
    p.click('#a64dlg [data-a64=del]')
    p.wait_for_timeout(500)
    check(not p.locator('#df175').count(), 'desfazer: o primeiro toque só pede confirmação')
    p.click('#a64dlg [data-a64=del]')
    until(p, "document.querySelector('#df175 span')?.textContent==='Atividade excluída.'")
    check(p.evaluate('state.act64.acts.length') == 3, 'desfazer: atividade excluída, com o aviso na tela')
    check(p.evaluate("(()=>{const r=document.getElementById('df175').getBoundingClientRect(),e=document.getElementById('a64dlg');return r.left>=0&&r.right<=innerWidth&&e.scrollWidth<=e.clientWidth})()") and not p.evaluate(AUDIT), 'desfazer: acessível e cabe em 320 px')
    p.click('#df175 button')
    check(p.evaluate(foto) == tudo and 'Jogo b' in p.inner_text('#a64dlg') and not p.locator('#df175').count(), 'desfazer: atividade e foto voltam, e ela abre')
    p.click('#ph81 [data-ph81=del]')
    until(p, "document.querySelector('#df175 span')?.textContent==='Foto removida.'")
    p.click('#df175 button')
    check(p.evaluate(foto) == tudo and p.locator('#ph81 figure').count() == 1, 'desfazer: foto volta para a atividade')
    p.evaluate("()=>{document.getElementById('a64dlg').close();atlasShell.tool(document.getElementById('panel33'))}")
    p.select_option('#sheetSel33', label='Treino A (3)')
    p.locator('#sheetItems33 [data-m166]').nth(1).click()
    p.locator('#sheetItems33 [data-a33=del]:visible').click()
    p.click('#df175 button')
    check(p.evaluate(foto) == tudo, 'desfazer: exercício volta para o mesmo lugar')
    p.evaluate("()=>{document.getElementById('nova136').open=true}")
    p.click('#sheetDel33')
    until(p, "document.querySelector('#df175 span')?.textContent==='Ficha excluída.'")
    p.click('#df175 button')
    check(p.evaluate(foto) == tudo, 'desfazer: ficha volta para o mesmo lugar')
    p.evaluate("()=>atlasShell.tool(document.getElementById('panel34'))")
    p.click('[data-del34]')
    until(p, "document.querySelector('#df175 span')?.textContent==='Treino excluído.'")
    check(p.evaluate('state.act64.acts.length') == 3, 'desfazer: o treino sai com a atividade dele')
    p.click('#df175 button')
    check(p.evaluate(foto) == tudo, 'desfazer: treino e atividade voltam juntos')
    c.close()


def copia_antiga(b):
    """A cópia de segurança antiga volta mesmo com a ficha ou o registro mudado depois dela."""
    c = b.new_context(viewport={'width': 390, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    r = p.evaluate("""()=>{const cp=()=>JSON.parse(JSON.stringify(state)),nomes=o=>(validate(o),o.sheets33.map(f=>f.name+':'+f.items.map(x=>x.name+x.reps).join('+'))),R={};
      A64.saveAct({id:'a',sport:'soccer',name:'Fut',start:'2026-12-03T19:00:00',src:'manual',gear:'',rpe:3,notes:'',dist:0,moving:3600,elapsed:3600,gain:0,splits:[],best:{}});
      const k=createSheet33('Treino A','');addItem33(k,'Remada',3,10);addItem33(k,'Leg press',3,10);const cop=cp();
      R.igual=JSON.stringify(mergeBackup(state,cop))===JSON.stringify(state);
      addItem33(k,'Prancha',3,30);mutate(s=>{s.act64.acts=[]});let o=mergeBackup(state,cop);R.mais=nomes(o);R.volta=o.act64.acts.length;
      mutate(s=>{s.sheets33[0].items[0].reps=12});o=mergeBackup(state,cop);R.mudou=nomes(o);R.denovo=JSON.stringify(mergeBackup(o,cop))===JSON.stringify(o);
      const n=cp();n.sheets33[0].id='outra';R.nome=nomes(mergeBackup(n,cop));
      n.sheets33=Array.from({length:20},(_,i)=>i?{...n.sheets33[0],id:'z'+i,name:'F'+i}:state.sheets33[0]);R.cheio=nomes(mergeBackup(n,cop)).length;
      const linha={...cop,rows:[{...(cop.rows[0]||{id:'r1',title:'Corrida',date:'2026-12-01',type:C.fields.find(f=>f[0]==='type')[3][0],minutes:30,status:'pending'})}]};
      try{validate(linha);const b2={...linha,rows:[{...linha.rows[0],title:'Corrigido'}]};R.linha=mergeBackup(b2,linha).rows.map(x=>x.title)}catch(e){R.linha=e.message}
      try{mergeBackup(state,{});R.ruim='aceitou'}catch(e){R.ruim=e.message}return R}""")
    check(r['igual'], 'cópia: a mesma cópia não muda nada')
    check(r['mais'] == ['Treino A:Remada10+Leg press10+Prancha30'] and r['volta'] == 1, f"cópia: exercício a mais na ficha não impede a volta da atividade {r['mais']} {r['volta']}")
    check(r['mudou'] == ['Treino A:Remada12+Leg press10+Prancha30', 'Treino A (da cópia):Remada10+Leg press10'], f"cópia: ficha mudada fica, e a da cópia entra ao lado {r['mudou']}")
    check(r['denovo'], 'cópia: trazer duas vezes não repete a ficha')
    check(len(r['nome']) == 2 and r['nome'][1].startswith('Treino A (da cópia)'), f"cópia: ficha de mesmo nome, criada em outro celular, entra {r['nome']}")
    check(r['cheio'] == 20, f"cópia: com 20 fichas, o resto da cópia entra {r['cheio']}")
    check(r['linha'] == ['Corrigido'], f"cópia: registro corrigido continua corrigido {r['linha']}")
    check(r['ruim'] != 'aceitou', f"cópia: arquivo inválido continua recusado {r['ruim']!r}")
    c.close()


def folhas_no_tema(b):
    """No tema escuro, folhas, janelas e botões seguem a cor escolhida; o ícone do esporte marcado se lê."""
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const v=document.createElement('i');document.body.append(v);window.cor=(e,k)=>getComputedStyle(typeof e==='string'?document.querySelector(e):e)[k];window.tema=n=>{v.style.color=`var(${n})`;return getComputedStyle(v).color}}""")
    p.evaluate("[...document.querySelectorAll('#prof84 [data-sp=soccer]')][0].click()")
    until(p, "document.querySelector('#prof84 [data-sp=soccer][aria-pressed=true] .i88')")
    check(p.evaluate("cor('#prof84 [data-sp=soccer] .i88','color')===tema('--mr-on')"), 'tema: ícone do esporte marcado na cor que se lê sobre o destaque')
    p.evaluate("()=>{const k=createSheet33('Treino A','');for(const e of ['Remada','Prancha'])addItem33(k,e,3,10);atlasShell.tool(document.getElementById('panel33'))}")
    check(p.evaluate("cor('.atlas-sheet-card','backgroundColor')===tema('--mr-bg')&&cor('#exName33','backgroundColor')===tema('--mr-bg')&&cor('#sheetItems33 [data-m166]','backgroundColor')===tema('--mr-paper')"), 'tema: folha, campos e botões da ficha na cor do tema')
    p.locator('#sheetItems33 [data-m166]').first.click()
    p.locator('#sheetItems33 [data-a33=del]:visible').click()
    until(p, "document.getElementById('df175')")
    until(p, "document.querySelector('#df175 span')?.textContent")
    check(p.evaluate("cor('#df175','backgroundColor')===tema('--mr-text')") and not p.evaluate(AUDIT), 'tema: aviso Desfazer se destaca da folha, com contraste')
    p.reload()
    p.wait_for_timeout(900)
    p.evaluate("atlas4Show('export')")
    check(p.evaluate("(()=>{const d=getComputedStyle(atlas4Dialog),i=getComputedStyle(document.getElementById('atlas4Cancel')),v=k=>{const e=document.createElement('i');e.style.color=`var(${k})`;document.body.append(e);const c=getComputedStyle(e).color;e.remove();return c};return d.backgroundColor===v('--mr-bg')&&i.backgroundColor===v('--mr-paper')})()"), 'tema: janela da cópia na cor do tema')
    c.close()


def seus_dias(b):
    """Progresso: calendário do mês com os dias treinados e as atividades de cada dia."""
    c = b.new_context(viewport={'width': 320, 'height': 800}, service_workers='block')
    p = begin(goto(c, SAUDE))
    p.clock.set_fixed_time(dt.datetime(2026, 12, 24, 20, 0))
    prog = "()=>{A64.resetNav();document.getElementById('a64all').click();document.querySelector('#a64dlg [data-a64=prog]').click()}"
    p.evaluate("()=>{mutate(s=>{s.act64=A64.base64(s)})}")
    p.evaluate(prog)
    check(p.locator('#mes182').count() == 0, 'seus dias: sem atividade, não ocupa a tela')
    p.evaluate("""()=>{mutate(s=>{s.act64=A64.base64(s);[['a','10-31',30],['b','12-01',45],['c','12-14',60],['d','12-14',20]].forEach(([id,d,m])=>s.act64.acts.push({id,sport:'run',name:'Corrida '+id,start:'2026-'+d+'T08:00:00',src:'manual',gear:'',rpe:5,notes:'',dist:5000,moving:m*60,elapsed:m*60,gain:0,splits:[],best:{}}))})}""")
    p.evaluate(prog)
    t = p.inner_text('#mes182')
    check('dezembro de 2026' in t.lower() and '2 dias ativos, 2h05 no total' in t and p.locator('.g182 button').all_inner_texts() == ['1', '14'], f'seus dias: marca os dias e soma o tempo do mês {t[-90:]!r}')
    check(p.evaluate("(()=>{const x=e=>Math.round(e.getBoundingClientRect().left),g=[...document.querySelectorAll('.g182>*')];return x(g.find(e=>e.textContent==='1'))===x(g[1])&&g.find(e=>e.textContent==='24').classList.contains('hj')})()"), 'seus dias: 1º de dezembro de 2026 cai na terça, e hoje está em destaque')
    check(p.get_attribute('.g182 button >> nth=1', 'aria-label') == '14 de dezembro: 2 atividades, 1h20', 'seus dias: o leitor de tela diz o que houve no dia')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320&&[...document.querySelectorAll('#mes182 button')].every(e=>e.offsetHeight>=44)") and not p.evaluate(AUDIT), 'seus dias: acessível em 320 px')
    p.click('.g182 button >> nth=1')
    check(p.locator('.d182 .a64-item').count() == 2 and p.evaluate("document.activeElement.dataset.m182") == '2026-12-14', 'seus dias: tocar no dia mostra as atividades, sem perder o foco')
    u = p.evaluate("()=>{window.__arq=[];const v=C84.save;C84.save=(n,d,s)=>__arq.push([n,d.slice(0,23),s]);document.querySelector('.im201').click();C84.save=v;return __arq}")
    check(u == [['meu-mes-2026-12.jpg', 'data:image/jpeg;base64,', True]], f'seus dias: compartilha a imagem do mês {u}')
    n = p.evaluate("""async()=>{const i=new Image();i.src=MES182.imagem('2026-12');await i.decode();const k=document.createElement('canvas');k.width=i.width;k.height=i.height;const g=k.getContext('2d');g.drawImage(i,0,0);
      const d=g.getImageData(0,280,1080,760).data;let n=0;for(let j=0;j<d.length;j+=4)if(Math.abs(d[j]-215)<12&&Math.abs(d[j+1]-255)<12&&Math.abs(d[j+2]-63)<30)n++;return [i.width,i.height,n]}""")
    check(n[:2] == [1080, 1350] and 8000 < n[2] < 26000, f'seus dias: a imagem marca os 2 dias {n}')
    check(p.locator('[data-m182="+"]').is_disabled(), 'seus dias: não passa do mês atual')
    p.click('[data-m182="-"]')
    check('Nenhuma atividade neste mês.' in p.inner_text('#mes182'), 'seus dias: mês parado diz isso')
    p.click('[data-m182="-"]')
    check(p.locator('.g182 button').all_inner_texts() == ['31'] and p.locator('[data-m182="-"]').is_disabled() and p.evaluate("document.activeElement.dataset.m182") == '+', 'seus dias: para no mês da primeira atividade')
    p.click('.g182 button')
    p.click('.d182 .a64-item')
    check('Corrida a' in p.inner_text('#a64dlg'), 'seus dias: a atividade abre')
    p.click('#a64dlg [data-a64=back]')
    check('outubro' in p.inner_text('#mes182').lower() and p.locator('.d182 .a64-item').count() == 1, 'seus dias: ao voltar, continua no mesmo dia')
    p.evaluate(prog)
    check('dezembro' in p.inner_text('#mes182').lower() and not p.locator('.d182').count(), 'seus dias: aberto de novo, começa no mês atual')
    c.close()






def voz_a_cada(b):
    """A voz pode falar só a cada 2, 5 ou 10 km, com o ritmo do trecho inteiro. Sem escolha, fala a cada km."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    c.clock.install(time=MEIO_DIA)  # no fim da tarde, o aviso do pôr do sol entraria na contagem das falas
    c.add_init_script(GPS + "window.__fala=[];window.__vib=0;Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{__vib++},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.VZ202&&window.VOZ117')
    corre = """([sport,passo,n])=>{A64.startRec(sport,'');const r=A64.state(),t=Date.now()-n*1000;r.t0=t;window.__fala=[];window.__vib=0;
      for(let i=0;i<=n;i++)A64.feed([-29.68+i*passo/111320,-53.8,t+i*1000,20,5]);const f=[...__fala],v=__vib;A64.finishRec();document.querySelectorAll('dialog[open]').forEach(d=>d.close());return [f,v]}"""
    sempre, vs = p.evaluate(corre, ['run', 4, 1100])
    check([x.split('.')[0] for x in sempre] == ['1 quilômetro', '2 quilômetros', '3 quilômetros', '4 quilômetros'], f'voz a cada: sem escolha, fala em todo quilômetro {sempre}')
    p.click('#nav90 .rec90')
    p.click('#op121>summary')
    p.select_option('#av91', 'k5')
    check(p.evaluate("state.gd91.av==='k5'&&VZ202.cada()===5"), 'voz a cada: a escolha fica guardada')
    check('só a cada 5 km' in p.inner_text('#oe121') or 'a cada 5 km' in p.inner_text('#oe121'), 'voz a cada: o resumo mostra a escolha')
    p.click('#vz117 summary')
    check('Ritmo dos últimos 5 quilômetros' in p.inner_text('#vx117'), 'voz a cada: o exemplo acompanha a escolha')
    check(p.evaluate("document.querySelector('#a64dlg').scrollWidth<=320"), 'voz a cada: cabe em 320 px')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    pedal, v = p.evaluate(corre, ['ride', 8, 1400])
    check(len(pedal) == 2 and all(re.fullmatch(rf'{n} quilômetros\. Velocidade dos últimos 5 quilômetros, 2[89],\d quilômetros por hora\.', x) for n, x in zip((5, 10), pedal)), f'voz a cada: no pedal, só no 5 e no 10 {pedal}')
    check(v == 2, f'voz a cada: também só vibra nesses quilômetros {v}')
    p.evaluate("mutate(q=>{q.voz117=['dist','tempo']})")
    corrida, _ = p.evaluate(corre, ['run', 4, 1300])
    check(len(corrida) == 1 and re.fullmatch(r'5 quilômetros\. Tempo, .*\.', corrida[0]), f'voz a cada: respeita o que a pessoa quer ouvir {corrida}')
    ruim = p.evaluate("(()=>{const q=structuredClone(state);q.gd91={av:'k3'};try{validate(q);return false}catch{return true}})()")
    check(ruim, 'voz a cada: valor desconhecido é recusado')
    c.close()


def pausa_esquecida(b):
    """Quem pausa e volta a correr sem continuar é avisado, e pode continuar com o trecho que faltou."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    c.add_init_script(GPS + "window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, "document.getElementById('a64dlg')||window.A64")
    # corre 300 s, pausa, fica 60 s parado e volta a correr 'n' s a 'passo' m/s
    corre = """([sport,n,passo,ruim])=>{window.__fala=[];A64.startRec(sport,'');const r=A64.state(),t0=Date.now()-(300+60+n+1000)*1000-(window.__k=(window.__k||0)+1)*36e5;r.t0=t0;let y=0,t=t0;const manda=()=>A64.feed([-29.68+y/111320,-53.8,t,20,ruim&&r.paused?80:5]);
      manda();for(let i=0;i<300;i++){t+=1000;y+=3;manda()}A64.pauseRec(t);const d=r.sum.dist;
      for(let i=0;i<60;i++){t+=1000;manda()}for(let i=0;i<n;i++){t+=1000;y+=passo;manda()}
      window.__t=t;window.__y=y;A64.draw();return {d,pausado:r.paused,fala:__fala.filter(x=>/em pausa/.test(x)).length,aviso:!!document.getElementById('gv203')}}"""
    fim = "()=>{const q=A64.finishRec();if(A64.state())throw Error(q&&q.error);document.querySelectorAll('dialog[open]').forEach(d=>d.close())}"
    r = p.evaluate(corre, ['run', 20, 3, False])
    check(r['pausado'] and not r['fala'] and not r['aviso'], f'pausa esquecida: 60 m ainda não avisa {r}')
    p.evaluate(fim)
    r = p.evaluate(corre, ['run', 200, 3, False])
    check(r['pausado'] and r['fala'] == 1 and r['aviso'], f'pausa esquecida: avisa uma vez e não retoma sozinho {r}')
    check(re.search(r'(59|60)0 m|0,(59|6)', p.inner_text('#gv203')), f"pausa esquecida: mostra quanto ficou de fora {p.inner_text('#gv203')}")
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('#gv203 button')].every(x=>{const q=x.getBoundingClientRect();return q.height>=44&&q.top>=0&&q.bottom<=innerHeight&&x.contains(document.elementFromPoint(q.left+q.width/2,q.top+q.height/2))})})()"), 'pausa esquecida: os botões aparecem inteiros em 320 x 640')
    p.click('[data-g203=volta]')
    v = p.evaluate("()=>{const r=A64.state();return {p:r.paused,d:r.sum.dist,ms:r.pausedMs,g:!!document.getElementById('gv203')}}")
    check(not v['p'] and not v['g'] and 1480 <= v['d'] <= 1520 and 50000 <= v['ms'] <= 75000, f'pausa esquecida: retomar traz o trecho e desconta só o tempo parado {v}')
    v = p.evaluate("()=>{const r=A64.state();for(let i=0;i<30;i++){__t+=1000;__y+=3;A64.feed([-29.68+__y/111320,-53.8,__t,20,5])}return r.sum.dist}")
    check(1570 <= v <= 1610, f'pausa esquecida: a gravação segue normal depois {v}')
    p.evaluate(fim)
    p.evaluate(corre, ['run', 100, 3, False])
    p.click('[data-g203=fica]')
    v = p.evaluate("()=>{const r=A64.state();for(let i=0;i<900;i++){__t+=1000;__y+=3;A64.feed([-29.68+__y/111320,-53.8,__t,20,5])}A64.draw();return {p:r.paused,d:r.sum.dist,n:__fala.filter(x=>/em pausa/.test(x)).length,g:!!document.getElementById('gv203')}}")
    check(v['p'] and 890 <= v['d'] <= 910 and v['n'] == 1 and not v['g'], f'pausa esquecida: Ficar em pausa cala o aviso {v}')
    p.evaluate(fim)
    for caso, nome in ((['run', 200, 12, False], 'de carro'), (['run', 200, 0, False], 'parado'), (['run', 200, 3, True], 'com sinal ruim')):
        r = p.evaluate(corre, caso)
        check(not r['fala'] and not r['aviso'], f'pausa esquecida: {nome}, não avisa {r}')
        p.evaluate(fim)
    c.close()


def por_do_sol(b):
    """Em Gravar, a hora do pôr do sol perto do fim do dia e à noite; gravando, a voz avisa 20 minutos antes."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo')
    c.add_init_script(GPS + "window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.SOL204')
    # São Paulo, 21/12: 5h17 e 18h52. Londres, 21/6: 3h43 e 20h21 em UTC.
    e = p.evaluate("""()=>{const m=(t,x)=>Math.abs(t-Date.parse(x))/6e4,a=SOL204.sol(Date.parse('2026-12-21T15:00Z'),-23.55,-46.63),l=SOL204.sol(Date.parse('2026-06-21T12:00Z'),51.5,-.13);
      return [m(a.nasce,'2026-12-21T08:17Z'),m(a.poe,'2026-12-21T21:52Z'),m(l.nasce,'2026-06-21T03:43Z'),m(l.poe,'2026-06-21T20:21Z')]}""")
    check(max(e) <= 4, f'pôr do sol: confere com os horários conhecidos, em minutos {e}')
    check(p.evaluate("SOL204.sol(Date.parse('2026-06-21T12:00Z'),78,15)===null"), 'pôr do sol: onde o sol não se põe, nada aparece')
    f = p.evaluate("['12:00','17:52','20:00','23:59','03:00','04:47'].map(h=>SOL204.frase(Date.parse('2026-12-21T'+h+'-03:00'),-23.55,-46.63))")
    check(f[0] == '' and re.match(r'O sol se põe às 18:5\d, daqui a (1 h|1 h \d min|5\d min)\.', f[1]) and all('já se pôs' in x for x in f[2:5]) and 'O sol nasce às 05:' in f[5], f'pôr do sol: a frase certa em cada hora {f}')
    p.click('#nav90 .rec90')
    check(not p.locator('#sol204').count(), 'pôr do sol: sem atividade com trajeto, nada aparece')
    p.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # relógio às 18h20 de 21/12, com uma corrida de ontem guardada; a gravação começou às 17h
    r = p.evaluate("""()=>{const D=Date.now,agora=Date.parse('2026-12-21T18:20:00-03:00');Date.now=()=>agora;try{
      const corre=(t0,n,fim)=>{A64.startRec('run','');const r=A64.state();r.t0=t0;for(let i=0;i<=n;i++)A64.feed([-23.55+i*3/111320,-46.63,t0+i*1000,20,5]);if(fim)A64.finishRec();return r};
      corre(agora-864e5,400,true);document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelector('#nav90 .rec90').click();const tela=document.getElementById('sol204')?.textContent;
      const larg=document.getElementById('a64dlg').scrollWidth;document.querySelectorAll('dialog[open]').forEach(d=>d.close());
      __fala=[];corre(agora-48e5,30);const cedo=__fala.filter(x=>/sol/.test(x)).length;Date.now=()=>agora+15*6e4;atlasShell.onGpsTick();atlasShell.onGpsTick();return {tela,larg,cedo,voz:__fala.filter(x=>/sol/.test(x))}}finally{Date.now=D}}""")
    check(re.match(r'O sol se põe às 18:5\d, daqui a 3\d min\.', r['tela'] or '') and r['larg'] <= 320, f'pôr do sol: a hora aparece em Gravar {r}')
    check(not r['cedo'] and len(r['voz']) == 1 and re.match(r'O sol se põe em 1\d minutos\.', r['voz'][0]), f'pôr do sol: gravando, a voz avisa uma vez só {r}')
    c.close()


def pedal_nas_esquinas(b):
    """No pedal, a suavização do GPS não corta as esquinas. Na corrida, a conta continua a mesma."""
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64')
    r = p.evaluate("""()=>{const volta=(sp,v,lado)=>{const L=[],k=111195*Math.cos(23.5*Math.PI/180);let x=0,y=0,d=0;for(let i=0;i<=1500;i++){L.push([-23.5+y/111195,-46.6+x/k,1.8e12+i*1000,700,5]);const h=Math.floor(d/lado)%4*Math.PI/2;x+=Math.cos(h)*v;y+=Math.sin(h)*v;d+=v}
        const viva=[];let a;for(const q of L){viva.push(q);a=A64.aoVivo(viva,sp)}const f=A64.summarize(A64.clean(L,sp),sp);return {erro:Math.round((f.dist/d-1)*1000)/10,igual:a.dist===f.dist&&a.moving===f.moving}};
      return {pedal:volta('ride',7,210),corrida:volta('run',3,210)}}""")
    check(-1.6 <= r['pedal']['erro'] <= .5 and r['pedal']['igual'], f"pedal nas esquinas: com uma esquina a cada 210 m, a distância erra menos de 1,6% {r}")
    check(-1.6 <= r['corrida']['erro'] <= .5 and r['corrida']['igual'], f'pedal nas esquinas: a corrida segue como estava {r}')
    c.close()


def ultimo_trecho(b):
    """As parciais mostram também o pedaço depois do último quilômetro inteiro, no ritmo dele."""
    for larg, cls in ((320, 'atlas-fs2'), (390, '')):
        c = b.new_context(viewport={'width': larg, 'height': 780})
        p = begin(goto(c, SAUDE))
        until(p, 'window.A64')
        mostra = """([dist,moving,splits,x])=>{mutate(s=>{s.act64=A64.base64(s);s.act64.acts=[{id:'u1',sport:x?.sport||'run',name:'T',start:'2026-12-20T08:00:00',src:'manual',gear:'',rpe:0,notes:'',dist,moving,elapsed:moving,gain:0,splits,best:{},...x}]});document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.resetNav();A64.detail('u1');
          const L=[...document.querySelectorAll('.a64-split')];return {t:L.map(e=>e.innerText.replace(/\\s+/g,' ').trim()),aria:L.at(-1)?.getAttribute('aria-label'),reto:new Set(L.map(e=>Math.round(e.children[1].getBoundingClientRect().left))).size===1,sobra:L.some(e=>[...e.children].some(k=>k.scrollWidth>k.clientWidth+1&&k.tagName!=='DIV')),larg:document.getElementById('a64dlg').scrollWidth<=innerWidth}}"""
        p.evaluate("k=>{if(k)document.documentElement.classList.add(k)}", cls)
        r = p.evaluate(mostra, [4190, 1257, [300, 300, 300, 300], None])
        check(len(r['t']) == 5 and r['t'][-1] == '0,19 5:00' and r['aria'].startswith('Últimos 190 metros: 5 minutos'), f'último trecho: os 190 m finais aparecem {r}')
        check(r['reto'] and not r['sobra'] and r['larg'], f'último trecho: barras alinhadas em {larg} px {r}')
        r = p.evaluate(mostra, [4030, 1210, [300, 300, 300, 300], None])
        check(len(r['t']) == 4, f'último trecho: menos de 50 m não aparece {r}')
        r = p.evaluate(mostra, [10500, 1575, [150] * 10, {'sport': 'ride'}])
        check(r['t'][-1] == '0,50 24,0 km/h', f'último trecho: no pedal, em km/h {r}')
        c.close()


def qualidade_do_gps(b):
    """Quem caminha com sinal bom não lê que o GPS foi regular."""
    c, p = gravar(b)
    r = p.evaluate("""()=>[['walk',1.3,5],['run',2.8,5],['run',2.8,16],['run',2.8,26]].map(([sp,v,ac],k)=>{A64.startRec(sp,'');const r=A64.state(),t0=Date.now()-(k+2)*36e5;r.t0=t0;for(let i=0;i<600;i++)A64.feed([-29.68+i*v/111320,-53.8,t0+i*1000,60,ac]);const a=A64.finishRec().a;document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.resetNav();A64.detail(a.id);return [document.querySelector('.a64-gpsq').textContent,a.gpsq.drop]})""")
    check(r[0] == ['Qualidade do GPS: boa · erro médio de 5 m', 0] and r[1] == r[0], f'qualidade do GPS: caminhada com sinal bom é boa {r}')
    check('regular' in r[2][0] and 'fraca' in r[3][0] and 'pode ter saído um pouco diferente' in r[3][0], f'qualidade do GPS: sinal ruim continua avisado {r}')
    c.close()


def ritmo_do_tiro(b):
    """No tiro, a voz compara só o ritmo do próprio tiro: o trote de antes não entra na conta."""
    c = b.new_context()
    c.add_init_script(GPS + "window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.WO69')
    tiros = """v=>{const D=Date.now,t0=D()-(v-200)*36e5;let t=t0;Date.now=()=>t;const out=[];try{
 A64.startRec('run','',{wo:{name:'T',src:'x',i:0,laps:[],steps:[{k:'warm',by:'time',v:120},{k:'work',by:'dist',v:400,p:[235,250]},{k:'rest',by:'time',v:90},{k:'work',by:'dist',v:400,p:[235,250]},{k:'rest',by:'time',v:90},{k:'work',by:'dist',v:400,p:[235,250]}]}});
 const r=A64.state();r.t0=t0;delete r.esp;let y=0,ini=0,et=-1;for(let s=0;s<900&&!r.wo.done;s++){const w=r.wo,k=w.steps[w.i].k;if(w.i!==et){et=w.i;ini=s}y+=k==='work'?1000/v:2.4;t+=1000;const n=__fala.length;A64.feed([-29.68+y/111320,-53.8,t,20,5]);for(const f of __fala.slice(n))if(/Acelere|diminuir/.test(f))out.push([w.i,k,s-ini,f])}
 return {out,etapas:r.wo.laps.length,agora:document.querySelector('.pc70')?.textContent}}finally{A64.finishRec();Date.now=D}}"""
    r = p.evaluate(tiros, 242)
    check(r['etapas'] == 6 and not r['out'], f'ritmo do tiro: quem está no alvo não ouve correção {r}')
    r = p.evaluate(tiros, 290)
    check(any('Acelere' in x[3] and '4 e ' in x[3] for x in r['out']) and not any('diminuir' in x[3] for x in r['out']), f'ritmo do tiro: quem está devagar ouve Acelere {r}')
    r = p.evaluate(tiros, 215)
    check(any('diminuir' in x[3] for x in r['out']) and not any('Acelere' in x[3] for x in r['out']), f'ritmo do tiro: quem está rápido demais ouve para diminuir {r}')
    c.close()


def subida_no_plano(b):
    """A altitude do GPS flutua: no plano, a subida fica perto de zero, e o morro de verdade continua contando. GPX importado não muda."""
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64')
    v = p.evaluate("""()=>{const L=[];for(let i=0;i<=600;i++)L.push([-29.68+i*3/111320,-53.8,1.8e12+i*1000+(i>300?6e5:0),i>300?160:60,5]);L[301][0]+=.01;for(let i=302;i<=600;i++)L[i][0]+=.01;L[301][5]=1;return [A64.buildAct(L,{sport:'run',src:'gps'}).gain,A64.aoVivo(L,'run').gain]}""")
    check(v == [0, 0], f'subida no plano: o morro subido em pausa não conta {v}')
    r = p.evaluate("""()=>{let sem=9;const R=()=>(sem=sem*16807%2147483647)/2147483647,G=()=>Math.sqrt(-2*Math.log(R()+1e-12))*Math.cos(6.283185*R());
      const faz=(alt,src,erro)=>{let x=0;const L=[];for(let i=0;i<=3600;i++){x=x*Math.exp(-1/60)+erro*.18*G();L.push([-29.68+i*3/111320,-53.8,1.8e12+i*1000,alt(i)?alt(i)+x:0,5])}const viva=[];let v;for(const q of L){viva.push(q);v=A64.aoVivo(viva,'run')}return [A64.buildAct(L,{sport:'run',src}).gain,v.gain]};
      return {plano:faz(()=>50,'gps',3),morros:faz(t=>80+15*Math.sin(t*2*Math.PI/600),'gps',3),longa:faz(t=>50+t/12,'gps',3),falha:faz(t=>t%100<5?0:700,'gps',0),gpx:faz(t=>50+3.5*Math.sin(t*2*Math.PI/300),'gpx',0),mesmo:faz(t=>50+3.5*Math.sin(t*2*Math.PI/300),'gps',0)}}""")
    check(r['plano'][0] <= 60, f'subida no plano: uma hora no plano não vira morro {r}')
    check(160 <= r['morros'][0] <= 205 and 285 <= r['longa'][0] <= 320, f'subida no plano: 180 m em morros e 300 m de subida seguida continuam {r}')
    check(r['falha'][0] == 0, f'subida no plano: leitura sem altitude não conta como subida {r}')
    check(all(r[k][0] == r[k][1] for k in ('plano', 'morros', 'longa', 'falha')), f'subida no plano: ao vivo e salva mostram o mesmo {r}')
    check(35 <= r['gpx'][0] <= 84 and r['mesmo'][0] == 0, f'subida no plano: GPX segue na conta de 3 m {r}')
    c.close()


def cores_do_mapa(b):
    """No mapa da atividade, a cor segue o ritmo: igual do começo ao fim no mesmo ritmo, e diferente onde a pessoa acelerou."""
    c = b.new_context()
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64')
    r = p.evaluate("""()=>{let sem=5;const R=()=>(sem=sem*16807%2147483647)/2147483647-.5;const mapa=v=>{const L=[];let y=0;for(let i=0;i<=1800;i++){L.push([-29.68+(y+R()*2)/111320,-53.8+R()*2/96700,1.8e12+i*1000,50,5]);y+=v(i)}
        const a=A64.buildAct(L,{sport:'run',src:'gps'}),d=document.createElement('div');d.innerHTML=A64.routeSvg(a);return [...d.querySelectorAll('line')].map(l=>+l.getAttribute('class').match(/v(\\d)/)[1])};
      const faixa=h=>{const s=h.slice(5,-5).sort((a,b)=>a-b);return s.at(-1)-s[0]},m=(h,a,b)=>{const q=h.slice(Math.floor(h.length*a),Math.floor(h.length*b));return q.reduce((x,y)=>x+y,0)/q.length};
      const igual=mapa(()=>3),muda=mapa(i=>i<900?2.4:3.6);return {igual:faixa(igual),lento:m(muda,.05,.45),rapido:m(muda,.55,.95)}}""")
    check(r['igual'] <= 3, f'cores do mapa: no mesmo ritmo, uma cor só {r}')
    check(r['lento'] < 2 and r['rapido'] > 6, f'cores do mapa: devagar numa ponta da escala e rápido na outra {r}')
    r = p.evaluate("""()=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');document.body.append(s);const L=()=>[...Array(9).keys()].map(i=>{s.innerHTML=`<line class="rt314 v${i}"/>`;const [r,g,b]=getComputedStyle(s.firstChild).stroke.match(/\\d+/g).map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b}),o={};
      for(const [bg,mode] of [['impacto','dark'],['menta','dark'],['impacto','light']]){R89.setLook({bg,mode,cor:'auto'});document.getElementById('ap89').close();const x=L(),k=mode==='dark'?1:-1;o[bg+mode]=x.every((v,i)=>!i||k*(v-x[i-1])>0)}s.remove();return o}""")
    check(all(r.values()), f'cores do mapa: a claridade muda sempre no mesmo sentido, para quem não distingue vermelho de verde {r}')
    c.close()


def pausa_em_outro_lugar(b):
    """O caminho feito com a gravação em pausa não entra na distância, nem ao vivo, nem na atividade salva, nem depois de cortar ou importar."""
    c, p = gravar(b)
    r = p.evaluate("""()=>{A64.startRec('run','');const r=A64.state(),t0=Date.now()-3*36e5;r.t0=t0;let y=0,t=t0;const m=()=>A64.feed([-29.68+y/111320,-53.8,t,20,5]);
      for(let i=0;i<300;i++){t+=1000;y+=3;m()}A64.pauseRec(t);t+=240000;y+=2000;A64.pauseRec(t);for(let i=0;i<1500;i++){t+=1000;y+=3;m()}
      const vivo=r.sum.dist,q=A64.finishRec().a,P=A64.unpackPts(q),c=A64.cum(P),f=A64.unpackPts(JSON.parse(JSON.stringify(q)));
      return {vivo,dist:q.dist,km:q.splits,rec1:q.best['1k'],traj:Math.round(c.at(-1)),br:q.br?.length,volta:Math.round(A64.cum(f).at(-1)),seg:(A64.gpxExport(q).match(/<trkseg>/g)||[]).length,repack:'br' in JSON.parse(JSON.stringify(A64.packPts(P.map(p=>p.slice(0,4)))))}}""")
    check(5380 <= r['vivo'] <= 5410 and r['dist'] == r['vivo'], f"pausa em outro lugar: 2 km de ônibus não entram na corrida {r}")
    check(len(r['km']) == 5 and all(325 <= x <= 342 for x in r['km']) and r['rec1'] >= 325, f'pausa em outro lugar: os quilômetros e o recorde saem certos {r}')
    check(r['br'] == 1 and abs(r['traj'] - r['dist']) < 40 and r['volta'] == r['traj'] and r['seg'] == 2 and not r['repack'], f'pausa em outro lugar: a atividade salva guarda onde foi a pausa {r}')
    v = p.evaluate("""()=>{const a=state.act64.acts[0],P=A64.unpackPts(a),d=document.createElement('div'),maior=()=>Math.max(...[...d.querySelectorAll('line')].map(l=>Math.hypot(l.x2.baseVal.value-l.x1.baseVal.value,l.y2.baseVal.value-l.y1.baseVal.value)));
      d.innerHTML=A64.routeSvg(a);const com=maior(),n=d.querySelectorAll('line').length,{br,...b}=a;d.innerHTML=A64.routeSvg(b);return {com,sem:maior(),n,pts:P.length}}""")
    check(v['n'] == v['pts'] - 2 and v['com'] < 3 < v['sem'], f'pausa em outro lugar: o mapa não liga os dois trechos com uma linha reta {v}')
    ruim = p.evaluate("(()=>{const q=structuredClone(state);q.act64.acts[0].br=[-1];try{validate(q);return false}catch{return true}})()")
    check(ruim, 'pausa em outro lugar: valor inválido é recusado')
    c.close()


def celular_desligou(b):
    """O celular desligou gravando e o app só abriu 2h30 depois: a gravação espera em pausa e oferece concluir na hora em que parou."""
    for fim in ('fim', 'segue'):
        c, p = gravar(b)
        p.click('#nav90 .rec90')
        p.locator('#a64dlg [data-sport="run"]').click()
        p.click('#lj118')
        t0 = int(time.time() * 1000) - 3 * 3600000
        p.evaluate('t=>{A64.state().t0=t}', t0)
        p.evaluate('a=>__push(a)', [[-29.68 + i * 3 / 111320, -53.8, t0 + i * 1000, 80, 5] for i in range(1801)])
        until(p, 'A64.state().pts.length>1800')
        p.evaluate('atlasShell.flush&&atlasShell.flush()')
        p.evaluate('__kill()')
        p.reload()
        until(p, "typeof A64!=='undefined'&&A64.state()?.pts.length>1800")
        until(p, "document.querySelector('#gv195')")
        r = p.evaluate("({pausa:A64.state().paused,t:document.getElementById('a64t').textContent,txt:document.getElementById('gv195').innerText})")
        check(r['pausa'] and r['t'] in ('30:00', '30:01') and 'A gravação parou às' in r['txt'] and 'Continuar daqui' in r['txt'], f'celular desligou: espera em pausa, com o tempo certo {r}')
        p.click(f'[data-g195={fim}]')
        if fim == 'fim':
            r = p.evaluate("(()=>{const a=state.act64.acts[0];return {n:state.act64.acts.length,d:a.dist,e:a.elapsed,rec:!!A64.state()}})()")
            check(r['n'] == 1 and 5380 <= r['d'] <= 5410 and r['e'] == 1800 and not r['rec'], f'celular desligou: conclui na hora em que parou {r}')
        else:
            r = p.evaluate("""()=>{const r=A64.state(),t=Date.now();for(let i=1;i<=60;i++)A64.feed([-29.60+i*3/111320,-53.8,t+i*1000,80,5]);return {p:r.paused,d:r.sum.dist,g:!!document.getElementById('gv195'),ms:Math.round(r.pausedMs/6e4)}}""")
            check(not r['p'] and not r['g'] and 5550 <= r['d'] <= 5590 and r['ms'] == 150, f'celular desligou: continuar não soma o tempo nem o caminho de casa {r}')
        c.close()


def sinal_ruim(b):
    # Ciclo 212: com sinal ruim, a caminhada não ganha metros que ninguém andou
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.A64')
    v = p.evaluate("""()=>{const r=(sp,v,erro,o={})=>{let sem=7;const U=()=>(sem=sem*16807%2147483647)/2147483647,G=()=>Math.sqrt(-2*Math.log(U()+1e-12))*Math.cos(6.283185*U());
        let ax=0,ay=0,x=0,y=0,d=0;const L=[],q=Math.exp(-1/20);for(let i=0;i<=1200;i++){const e=typeof erro==='function'?erro(i):erro,s=e/1.5,k=s*Math.sqrt(1-q*q);ax=q*ax+k*G();ay=q*ay+k*G();
          L.push([-29.68+(y+ay)/111195,-53.8+(x+ax)/96600,1.8e12+i*1000,50,e]);const h=o.volta?Math.floor(d/o.volta)*Math.PI:o.quadra?Math.floor(d/100)%4*Math.PI/2:0;if(o.pare&&i>=600)continue;x+=Math.cos(h)*v;y+=Math.sin(h)*v;d+=v}
        const viva=[];let a;for(const z of L){viva.push(z);a=A64.aoVivo(viva,sp)}const f=A64.summarize(A64.clean(L,sp),sp),semErro=A64.summarize(A64.clean(L.map(z=>[...z.slice(0,4),0]),sp),sp);
        return {pc:Math.round((f.dist/(d||1)-1)*1000)/10,m:Math.round(f.dist-d),antes:Math.round((semErro.dist/(d||1)-1)*1000)/10,igual:a.dist===f.dist&&a.moving===f.moving&&''+a.splits===''+f.splits}};
      return {bom:r('walk',1.4,3),ruim:r('walk',1.4,11),quadra:r('walk',1.4,11,{quadra:1}),trilha:r('hike',1.2,11),corrida:r('run',3,11),muda:r('walk',1.4,i=>i%400<200?4:18),volta:r('run',3,11,{volta:300}),pare:r('walk',1.4,11,{pare:1}),pedal:r('ride',7,11)}}""")
    check(v['bom']['pc'] == v['bom']['antes'], f"sinal ruim: com sinal bom, a conta não muda {v['bom']}")
    check(all(abs(v[k]['pc']) <= 11 and abs(v[k]['pc']) < abs(v[k]['antes']) for k in ('ruim', 'trilha', 'corrida')), f"sinal ruim: a distância não infla {v}")
    check(all(abs(v[k]['pc']) <= 9 for k in ('quadra', 'volta', 'muda')), "sinal ruim: esquinas, meia-volta e sinal que vai e vem continuam certos")
    check(v['pare']['pc'] < v['pare']['antes'] / 2, f"sinal ruim: parado, soma bem menos {v['pare']}")
    check(all(x['igual'] for x in v.values()), "sinal ruim: a gravação mostra o mesmo que a atividade salva")
    check(v['pedal']['pc'] == v['pedal']['antes'], "sinal ruim: o pedal não muda")
    c.close()


def pausa_sozinha(b):
    # Ciclo 213: a pausa automática não interrompe quem caminha devagar nem volta sozinha com a pessoa parada
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.A64')
    v = p.evaluate("""()=>{mutate(q=>{q.rua93={ap:true}});let vez=0;const faz=(sp,v,e)=>{let falsas=0,volta=0,parou=0,dist=0;for(let n=1;n<=6;n++){let sem=n*77;const U=()=>(sem=sem*16807%2147483647)/2147483647,G=()=>Math.sqrt(-2*Math.log(U()+1e-12))*Math.cos(6.283185*U());
        const s=e/1.5,q=Math.exp(-1/20),k=s*Math.sqrt(1-q*q);let ax=G()*s,ay=G()*s,x=0,pz=0;A64.startRec(sp,'');const r=A64.state();delete r.esp;r.t0=Date.now()-12e5-36e5*++vez;let ant=false;
        for(let i=0;i<=1000;i++){ax=q*ax+k*G();ay=q*ay+k*G();A64.feed([-29.68+ay/111195,-53.8+(x+ax)/96600,r.t0+i*1000,50,e]);if(r.paused!==ant){ant=r.paused;if(i<500||i>680){if(ant)falsas++}else if(i<620){if(ant)pz=1;else volta++}}if(i<500||i>=620)x+=v}
        parou+=pz;const f=A64.finishRec();if(!f.a)throw Error(f.error);dist+=(f.a.dist/x-1)*100/6;document.querySelectorAll('dialog[open]').forEach(d=>d.close())}return {falsas,volta,parou,dist:Math.round(dist*10)/10}};
      return {devagar:faz('walk',1.1,4),medio:faz('walk',1.1,8),caminhada:faz('walk',1.4,8),andando:faz('run',1.3,6),corrida:faz('run',2.8,8),pedal:faz('ride',6,8)}}""")
    check(all(x['falsas'] <= 1 for x in v.values()), f"pausa sozinha: quem anda devagar não é interrompido {v}")
    check(all(x['parou'] >= 5 for x in v.values()), "pausa sozinha: quem para de verdade continua sendo pausado")
    check(all(x['volta'] <= 1 for x in v.values()), "pausa sozinha: parado, a gravação não volta sozinha")
    check(all(-2 <= x['dist'] <= 10 for x in v.values()), "pausa sozinha: os metros da volta não se perdem")
    c.close()


def voz_no_alvo(b):
    # Ciclo 214: o tremor do GPS não vira correção de ritmo para quem está no alvo; quem está fora continua ouvindo, uma vez por minuto nas etapas longas
    c=b.new_context();c.add_init_script(GPS+"window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p=begin(goto(c,SAUDE));until(p,'window.WO69')
    r = p.evaluate("""()=>{let vez=0;const D=Date.now,faz=(ritmo,e)=>{let ac=0,di=0;for(let n=1;n<=3;n++){let sem=n*77;const U=()=>(sem=sem*16807%2147483647)/2147483647,G=()=>Math.sqrt(-2*Math.log(U()+1e-12))*Math.cos(6.283185*U());const t0=D()-36e5*(3+2*++vez);let t=t0;Date.now=()=>t;try{
        A64.startRec('run','',{wo:{name:'T',src:'x',i:0,laps:[],steps:[{k:'warm',by:'time',v:60},{k:'run',by:'time',v:1200,p:[325,340]}]}});const r=A64.state();r.t0=t0;delete r.esp;const s=e/1.5,q=Math.exp(-1/25),k=s*Math.sqrt(1-q*q);let ax=G()*s,ay=G()*s,y=0;
        for(let i=0;i<1260&&!r.wo.done;i++){y+=r.wo.i?1000/ritmo:2.4;t+=1000;ax=q*ax+k*G();ay=q*ay+k*G();const m=__fala.length;A64.feed([-29.68+(y+ay)/111195,-53.8+ax/96600,t,20,e]);for(const f of __fala.slice(m)){if(/Acelere/.test(f))ac++;if(/diminuir/.test(f))di++}}
        }finally{const f=A64.finishRec();Date.now=D;if(!f.a)throw Error(f.error)}document.querySelectorAll('dialog[open]').forEach(d=>d.close())}return [ac,di]};
      return {alvo:faz(332,5),devagar:faz(365,5),rapido:faz(300,5)}}""")
    check(sum(r['alvo']) <= 4, f"voz no alvo: em uma hora no ritmo certo, quase nenhuma correção {r}")
    # por etapa de 20 min: até 5 avisos nos 2 primeiros minutos e 18 depois, em 3 treinos
    check(30 <= r['devagar'][0] <= 69 and not r['devagar'][1], "voz no alvo: quem está devagar ouve, sem repetir a toda hora")
    check(30 <= r['rapido'][1] <= 69 and not r['rapido'][0], "voz no alvo: quem está rápido demais ouve, sem repetir a toda hora")
    c.close()


def alterna_caminhada(b):
    # Ciclo 215: gravando como corrida, os trechos de caminhada usam a suavização de quem está a pé
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.A64')
    r = p.evaluate("""()=>{const faz=(vel,e)=>{let S=0,ig=true;for(let n=1;n<=4;n++){let sem=n*77;const U=()=>(sem=sem*16807%2147483647)/2147483647,G=()=>Math.sqrt(-2*Math.log(U()+1e-12))*Math.cos(6.283185*U()),s=e/1.5,q=Math.exp(-1/20),k=s*Math.sqrt(1-q*q);let ax=G()*s,ay=G()*s,x=0,y=0,d=0,a;const L=[],V=[];
        for(let i=0;i<=1200;i++){ax=q*ax+k*G();ay=q*ay+k*G();L.push([-29.68+(y+ay)/111195,-53.8+(x+ax)/96600,1.8e12+i*1000,50,e]);V.push(L[i]);a=A64.aoVivo(V,'run');const v=vel(i),h=Math.floor(d/120)%4*Math.PI/2;x+=v*Math.cos(h);y+=v*Math.sin(h);d+=v}
        const f=A64.summarize(A64.clean(L,'run'),'run');ig=ig&&f.dist===a.dist&&f.moving===a.moving&&''+f.splits===''+a.splits;S+=(f.dist/d-1)*25}return {pc:Math.round(S*10)/10,ig}};
      return {caminhando:faz(()=>1.4,8),alterna:faz(i=>i%150<60?2.5:1.4,8),corrida:faz(()=>3,8)}}""")
    check(abs(r['caminhando']['pc']) <= 5 and abs(r['alterna']['pc']) <= 2, f"corrida e caminhada: a distância não infla nos trechos andando {r}")
    check(abs(r['corrida']['pc']) <= 3, "corrida e caminhada: a corrida não muda")
    check(all(x['ig'] for x in r.values()), "corrida e caminhada: a gravação mostra o mesmo que a atividade salva")
    c.close()


def zona_na_hora(b):
    # Ciclo 216: a voz da frequência cardíaca espera o coração responder à troca de etapa
    c=b.new_context();c.add_init_script(GPS+"window.__fala=[];Object.assign(window.AtlasNative,{speak:t=>__fala.push(t),speakFirst:t=>__fala.push(t),vibrate:()=>{},keepScreenOn:()=>{}});")
    p=begin(goto(c,SAUDE));until(p,'window.PACE73&&window.HR69')
    r = p.evaluate("""()=>{const D=Date.now,H=window.HR69,S0=H.state,M0=H.hrMax,faz=(bpm,z)=>{const t0=D();let t=t0,b=0;Date.now=()=>t;H.state=()=>({cur:{bpm:b,at:t}});H.hrMax=()=>190;const r={paused:false,wo:{i:0,steps:[{k:'warm',z:[0,1]},{k:'work',z},{k:'cool',z:[0,1]}]}},o=[];
        try{for(let i=0;i<600;i++){t+=1000;r.wo.i=i<120?0:i<360?1:2;b=bpm(i);const n=__fala.length;PACE73.hrCheck(r);for(const f of __fala.slice(n))o.push([r.wo.i,i-(r.wo.i===2?360:r.wo.i?120:0),f])}}finally{Date.now=D;H.state=S0;H.hrMax=M0}return o};
      // sobe e desce como um coração de verdade: metade do caminho a cada 20 s
      const cor=alvo=>i=>{const f=(a,b,t)=>Math.round(b+(a-b)*Math.pow(.5,t/20));return i<120?f(80,120,i):i<360?f(120,alvo,i-120):f(alvo,112,i-360)};
      return {certo:faz(cor(160),[3,3]),forte:faz(cor(182),[2,2]),fraco:faz(cor(140),[3,3]),beira:faz(i=>i<120?120:i<360?(i%2?152:151):110,[3,3])}}""")
    check(not r['certo'], f"zona na hora: quem chega à zona certa não ouve correção {r['certo']}")
    check(not r['beira'], f"zona na hora: na beira da zona, a voz não fica corrigindo {r['beira']}")
    F=[x for x in r['forte'] if x[0]==1]
    check(2 <= len(F) <= 4 and all('Diminua' in x[2] and x[1] >= 60 for x in F), f"zona na hora: acima da zona, avisa uma vez por minuto {r['forte']}")
    A=[x for x in r['fraco'] if x[0]==1]
    check(2 <= len(A) <= 4 and all('Pode acelerar' in x[2] and x[1] >= 60 for x in A), f"zona na hora: abaixo da zona, avisa depois de 1 minuto {r['fraco']}")
    c.close()


def sem_sinal(b):
    # Ciclo 218: um minuto sem GPS não deixa o ritmo mais rápido do que foi
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.A64')
    r = p.evaluate("""()=>{const faz=(gap,para,raw)=>{const L=[];let y=0;for(let i=0;i<=1500;i++){const k=i%300,f=i>300&&k>=100&&k<100+gap;if(!(f&&k<100+para))y+=1000/300;if(f){if(raw)L.push([-29.68+(y+30)/111195,-53.8,1.8e12+i*1000,50,60]);continue}L.push([-29.68+y/111195,-53.8,1.8e12+i*1000,50,5])}
        const V=[];let a;for(const q of L){V.push(q);a=A64.aoVivo(V,'run')}const s=A64.summarize(A64.clean(L,'run'),'run');return {mov:s.moving,real:1500-4*para,splits:s.splits,igual:a.moving===s.moving&&''+a.splits===''+s.splits}};
      // sem sinal bem na virada do km: o tempo se divide entre os dois
      const L=[];for(let i=0;i<=700;i++)if(i<=270||i>=330)L.push([-29.68+i*1000/300/111195,-53.8,1.8e12+i*1000,50,5]);
      return {n:[faz(0,0),faz(45,0,1),faz(60,0),faz(120,60),faz(200,150)],virada:A64.summarize(A64.clean(L,'run'),'run').splits}}""")
    check(all(abs(x['mov'] - x['real']) <= 15 for x in r['n']), f"sem sinal: o tempo do trecho entra, e o tempo parado não {r['n']}")
    check(all(abs(k - 300) <= 5 for x in r['n'] for k in x['splits']) and all(abs(k - 300) <= 3 for k in r['virada']), f"sem sinal: cada quilômetro sai no ritmo certo {r['virada']}")
    check(all(x['igual'] for x in r['n']), "sem sinal: a gravação mostra o mesmo que a atividade salva")
    # Ciclo 217: a tela de corte não liga com uma reta os dois lados de uma pausa
    d = p.evaluate("""()=>{const t0=Date.now()-72e5,L=[];for(let i=0;i<=600;i++)L.push([-29.68+(i*3+(i>300?2000:0))/111195,-53.8,t0+i*1000+(i>300?6e5:0),50,5]);L[301][5]=1;const {a}=(()=>{const a=A64.buildAct(L,{sport:'run',src:'gps'});A64.saveAct(a);return {a}})();CUT110.abre(a.id);
      const n=()=>document.getElementById('cl110').getAttribute('d').split('M').length-1;const todo=n(),e=document.getElementById('ct110j');e.value=100;e.dispatchEvent(new Event('input',{bubbles:true}));return [todo,n()]}""")
    check(d == [2, 1], f"corte: sem risco pelo caminho feito em pausa {d}")
    c.close()


def previsao_do_melhor(b):
    # Ciclo 219: a previsão sai do recorde mais forte, e não de um longão leve na mesma distância
    c=b.new_context(viewport={'width':320,'height':640});p=begin(goto(c,SAUDE));until(p,'window.PACE73')
    r = p.evaluate("""()=>{const f=(...L)=>{const S={act64:{acts:L.map(([dist,mov,best],i)=>({id:'a'+i,sport:'run',name:'x',start:shift(today(),-5-i)+'T07:00:00',src:'gps',dist,moving:mov,elapsed:mov,gain:0,splits:[],best,rpe:0,notes:'',gear:''})),gear:[],segs:[],goal:{}}},x=PACE73.predict(S);return x&&Object.fromEntries(Object.entries(x).map(([k,v])=>[k,[v.t,v.from,v.real]]))};
      return {leve:f([5000,1320,{'3k':780,'5k':1320}],[10000,3900,{'3k':1160,'5k':1940,'10k':3900}]),forte:f([10000,2700,{'3k':740,'5k':1290,'10k':2700}]),so3:f([3000,900,{'3k':900}])}}""")
    check(r['leve']['10k'][1] == '5k' and abs(r['leve']['10k'][0] - 2752) <= 2 and not r['leve']['10k'][2], f"previsão: o longão leve não vira a previsão dos 10 km {r['leve']}")
    check(r['leve']['5k'] == [1320, '5k', True] and r['forte']['10k'] == [2700, '10k', True], f"previsão: o recorde forte continua valendo {r['forte']}")
    check(r['leve']['42k'][1] in ('3k', '5k') and r['forte']['42k'][1] == '10k' and r['so3']['42k'][1] == '3k', f"previsão: a maratona segue a mesma regra {r}")
    p.evaluate("""()=>{mutate(s=>{s.act64={acts:[[5000,1320,{'3k':780,'5k':1320}],[10000,3900,{'10k':3900}]].map(([dist,mov,best],i)=>({id:'a'+i,sport:'run',name:'x',start:shift(today(),-5+i)+'T07:00:00',src:'gps',dist,moving:mov,elapsed:mov,gain:0,splits:[],best,rpe:0,notes:'',gear:''})),gear:[],segs:[],goal:{}}});WO69.hub();[...document.querySelectorAll('#a64body button')].find(e=>/Previsões de prova/.test(e.textContent)).click()}""")
    t = p.inner_text('.pr73')
    check(p.evaluate("(()=>{const B=e=>e.getBoundingClientRect(),L=[...document.querySelectorAll('.l334>div')];return L.length===5&&L.every(x=>{const s=B(x.querySelector('span')),b=B(x.querySelector('b'));return b.left>=s.left+20&&b.top<s.bottom&&b.right<=B(x).right+1&&B(x.querySelector('small')).top>=s.bottom-2})})()"), 'previsão: uma distância por linha, com o tempo à direita')
    check('estimado pelos 5 km. Seu recorde: 1h05' in t and p.evaluate("document.querySelector('dialog[open]').scrollWidth<=innerWidth"), f"previsão: mostra o recorde ao lado e cabe em 320 px {t}")
    c.close()


def previsao_igual(b):
    # Ciclo 220: a meta da prova e a tela de previsões dão o mesmo tempo; carro não entra, esteira e registro à mão entram
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.PACE73&&window.RUN81')
    r = p.evaluate("""()=>{const faz=(v,seg)=>{const P=[],t0=Date.now()-5*864e5;let y=0;for(let i=0;i<=seg;i++){P.push([-29.68+y/111195,-53.8,t0+i*1000,50,5]);y+=v(i)}return A64.buildAct(P,{sport:'run',src:'gps'})};
      const ve=(...L)=>{mutate(s=>{s.act64={acts:L,gear:[],segs:[],goal:{}}});const q=PACE73.predict(state);return [5,10].map(k=>[RUN81.predict(k),q?.[k+'k'].t??null])};
      const mao=d=>({id:'m'+d,sport:'run',name:'Esteira',start:shift(today(),-d)+'T07:00:00',src:'manual',dist:6000,moving:2160,elapsed:2160,gain:0,splits:[],best:{},rpe:0,notes:'',gear:''});
      return {meio:ve(faz(i=>i<1200?2.5:i<2516?3.8:2.5,3316)),carro:ve(faz(i=>i<1500?3.33:14,2070)),mao:ve(mao(3)),velha:ve(mao(200))}}""")
    check(r['meio'][0] == r['meio'][0][::-1] and abs(r['meio'][0][0] - 1316) <= 5 and r['meio'][1][0] == r['meio'][1][1], f"previsão igual: o aquecimento não deixa o tempo lento {r['meio']}")
    check(r['carro'] == [[None, None], [None, None]], f"previsão igual: trecho de carro não vira previsão {r['carro']}")
    check(r['mao'][0][0] == r['mao'][0][1] and abs(r['mao'][0][0] - 1780) <= 3, f"previsão igual: esteira e registro à mão valem {r['mao']}")
    check(r['velha'][0][0] is None and r['velha'][0][1], f"previsão igual: na prova, só os últimos 120 dias {r['velha']}")
    c.close()


def carro_nao_treina(b):
    # Ciclo 221: a corrida com trecho de carro não entra na base da maratona, na mais longa do mês, no ritmo de Evolução nem nas previsões
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'!!(window.PACE73&&window.LG110)')
    r = p.evaluate("""()=>{const faz=(v,seg,dias)=>{const P=[],t0=Date.now()-dias*864e5;let y=0;for(let i=0;i<=seg;i++){P.push([-29.68+y/111195,-53.8,t0+i*1000,50,5]);y+=v(i)}return {...A64.buildAct(P,{sport:'run',src:'gps'}),id:'r'+dias}};
      const boas=[3,6,9,12].map(d=>faz(()=>2.8,1800,d)),carro=faz(i=>i<1500?2.8:14,2400,5),longa=faz(()=>2.8,5100,8);
      const ve=(...L)=>{mutate(s=>{s.act64={acts:[...boas,...L].sort((a,b)=>a.start.localeCompare(b.start)),gear:[],segs:[],goal:{}}});return {base:WO69.BASE42(state)?.id||null,teto:Math.round((LG110.teto()?.max||0)/100)/10,p5:PACE73.estima(state,5000,120)}};
      return {km:carro.dist,sem:ve(),com:ve(carro),longa:ve(longa)}}""")
    check(r['km'] > 13500 and r['com'] == r['sem'] and r['sem']['base'] is None, f"carro não treina: a gravação esquecida não muda nada {r}")
    check(r['longa']['base'] == 'r8' and r['longa']['teto'] > 14, f"carro não treina: a corrida longa de verdade continua valendo {r['longa']}")
    c.close()


def gpx_com_pausa(b):
    # Ciclo 222: exportar e importar de volta dá a mesma distância, também com pausa em outro lugar
    c=b.new_context();p=begin(goto(c,SAUDE));until(p,'window.A64')
    r = p.evaluate("""()=>{const L=[],t0=1.8e12;for(let i=0;i<=600;i++)L.push([-29.68+(i*3+(i>300?2000:0))/111195,-53.8,t0+i*1000+(i>300?6e5:0),50,5]);L[301][5]=1;const a=A64.buildAct(L,{sport:'run',src:'gps'}),x=A64.gpxExport(a),q=A64.gpxParse(x),v=A64.buildAct(q.pts,{sport:q.sport,src:'gpx'});
      // pausa e recomeço no mesmo lugar: nada se perde
      const y=x.replace(/<trkseg>/g,'').replace(/<.trkseg>/g,'').replace('<trkpt','<trkseg><trkpt').replace('</trk>','</trkseg></trk>'),um=A64.gpxParse(y).pts.filter(z=>z[5]).length;
      const tipo=t=>A64.gpxParse(x.replace('<type>running</type>','<type>'+t+'</type>')).sport;const M=[];for(let i=0;i<=600;i++)if(i<=300||i>=360)M.push([-29.68+i*3/111195,-53.8,t0+i*1000,50,5]);M[301][5]=1;const tunel=A64.buildAct(A64.gpxParse(A64.gpxExport({...a,...A64.packPts(M)})).pts,{sport:'run',src:'gpx'}).dist;return {antes:a.dist,volta:v.dist,tunel,br:v.br?.length,um,tipos:['1','4','9','10','cycling','running'].map(tipo)}}""")
    check(r['antes'] < 1900 and abs(r['volta'] - r['antes']) <= 15 and r['br'] == 1, f"gpx com pausa: o caminho em pausa não vira corrida {r}")
    check(abs(r['tunel'] - 1800) <= 5, f"gpx com pausa: 1 minuto sem sinal continua valendo {r}")
    check(r['um'] == 0 and r['tipos'] == ['ride', 'hike', 'run', 'walk', 'ride', 'run'], f"gpx com pausa: trajeto único e tipos do Strava {r}")
    c.close()


def etapas_na_volta(b):
    """Ciclo 223: com o app fechado no meio do treino, as etapas andam pela hora de cada ponto, e não pela hora em que ele reabriu."""
    c, p = gravar(b)
    # 2 min, 3 min, 1 km a 3 m/s, 2 min e 10 min
    p.evaluate("""()=>{const e=(k,by,v)=>({k,by,v,n:0,of:0});
      WO69.startWo({name:'Volta',sport:'run',steps:[e('warmup','time',120),e('work','time',180),e('work','dist',1000),e('recover','time',120),e('cooldown','time',600)]},'',{});
      const g=A64.state();g.t0=Date.now();A64.store()}""")
    until(p, '!!A64.state()?.wo')
    # o começo foi há 14 minutos, e o app fechou antes do primeiro aviso de etapa
    p.evaluate("""()=>{const g=A64.state(),t0=Date.now()-840e3;g.t0=t0;g.pts=[];g.sum=null;g.seen=0;g.wo={...g.wo,i:0,laps:[],st:0,sd:0,started:true,done:false};A64.store()}""")
    p.evaluate('a=>{__push(a);__kill()}', pontos(int(time.time() * 1000) - 840000, 420))
    p.evaluate("()=>{const r=JSON.parse(localStorage.getItem('atlas.rec64'));r.pts=[];localStorage.setItem('atlas.rec64',JSON.stringify(r))}")
    p.reload()
    until(p, "typeof A64!=='undefined'&&(A64.state()?.pts.length||0)>400")
    w = p.evaluate("(()=>{const w=A64.state().wo;return {i:w.i,st:w.st,l:w.laps.map(x=>[x.t,x.d])}})()")
    check(w['i'] == 4 and [x[0] for x in w['l'][:2]] == [120, 180], f'volta: o treino reabre na etapa certa {w}')
    check(len(w['l']) == 4 and 310 <= w['l'][2][0] <= 360 and 990 <= w['l'][2][1] <= 1040 and w['l'][3][0] == 120, f'volta: o tiro por distância fica com o tempo em que foi corrido {w}')
    # congelado com a tela apagada: as etapas de tempo que passaram são contadas, e a voz só fala da atual
    r = p.evaluate("""()=>{const g=A64.state(),e=v=>({k:'work',by:'time',v,n:0,of:0}),f=[];window.AtlasNative.speakFirst=t=>f.push(t);window.AtlasNative.speak=t=>f.push(t);
      g.paused=false;g.pausedMs=0;g.t0=Date.now()-400e3;g.wo={name:'x',steps:[e(60),e(120),e(100),e(300)],i:0,laps:[],st:0,sd:0,started:true,done:false,av:1};WO69.advance(g);
      const x=[g.wo.i,g.wo.st,g.wo.laps.length,f.length];f.length=0;WO69.deVolta(g);return [...x,f[0]]}""")
    check(r[:4] == [3, 280, 3, 1], f'volta: etapas vencidas são contadas de uma vez, com um só aviso {r}')
    check('De volta ao treino' in (r[4] or '') and 'faltam 3 minutos' in r[4], f'volta: a voz diz a etapa e quanto falta {r[4]}')
    c.close()


def chegada_na_volta(b):
    """Ciclo 224: quem termina a prova ou a meta com o app fechado fica com o tempo da chegada, e não com o da hora em que reabriu."""
    for campo, cond in (("dia94:{km:1,t:400,k:0}", "r.dia94.end"), ("mt184:{k:'d',v:1000,n:0}", "r.mt184.r")):
        c, p = gravar(b)
        p.evaluate("()=>{A64.startRec('run','');A64.store()}")
        # 14 minutos a 3 m/s: o quilômetro fecha em 5min33, e o app só reabre no fim
        p.evaluate('a=>{__push(a);__kill()}', pontos(int(time.time() * 1000) - 840000, 420))
        p.evaluate("()=>{const r=JSON.parse(localStorage.getItem('atlas.rec64'));Object.assign(r,{pts:[],t0:Date.now()-840e3,%s});localStorage.setItem('atlas.rec64',JSON.stringify(r));A64.store=()=>{}}" % campo)
        p.reload()
        until(p, "typeof A64!=='undefined'&&(A64.state()?.pts.length||0)>400")
        r = p.evaluate("(()=>{const r=A64.state();return %s})()" % cond)
        check(r and 325 <= r <= 350, f'volta: o tempo da chegada é o da rua {campo[:5]} {r}')
        c.close()


def forca_na_volta(b):
    """Ciclo 225: o treino de força em pausa volta de onde parou se o Android fechar o app."""
    c = b.new_context(viewport={'width': 320, 'height': 640})
    p = begin(goto(c, SAUDE))
    until(p, '!!window.F97')
    recarrega = lambda: (p.reload(), until(p, '!!window.F97'), p.wait_for_timeout(600))
    p.evaluate("()=>{F97.start(F97.CI[0]);const r=F97.state();r.t0-=200e3;r.st=r.t0;F97.tick();document.querySelector('#pl97 [data-f97=halt]').click()}")
    foto = "(()=>{const r=F97.state();return r&&[r.i,Math.round((r.pa-r.st)/1000),Math.round((r.pa-r.t0)/1000)]})()"
    a = p.evaluate(foto)
    recarrega()
    n = p.evaluate(foto)
    check(a[0] > 1 and n == a, f'força na volta: reabre em pausa, no mesmo exercício e com o mesmo tempo {a} {n}')
    check('Treino pausado' in p.inner_text('#pl97') and p.evaluate('document.documentElement.scrollWidth<=320'), 'força na volta: a tela oferece continuar ou encerrar')
    p.click('#pl97 [data-f97=resume]')
    check(p.evaluate("!F97.state().paused&&!document.querySelector('#pl97 [data-f97=resume]')"), 'força na volta: continuar segue o treino')
    p.click('#pl97 [data-f97=halt]')
    p.click('#pl97 [data-f97=end]')
    x = p.evaluate("state.act64.acts.map(a=>[a.sport,a.moving])")
    check(len(x) == 1 and x[0][0] == 'workout' and 198 <= x[0][1] <= 215, f'força na volta: salvar conta só o tempo de treino {x}')
    recarrega()
    check(p.evaluate("!F97.state()&&!localStorage.getItem('atlas.f225')"), 'força na volta: depois de salvo, não volta mais')
    for ruim in ("JSON.stringify({id:F97.CI[0].id,i:3,t0:Date.now()-25e6,st:Date.now()-24e6,off:0,pa:Date.now()-23e6})", "'{\"id\":\"nada\",\"i\":9}'", "'x'"):
        p.evaluate("()=>{localStorage.setItem('atlas.f225',%s)}" % ruim)
        recarrega()
        check(p.evaluate("!F97.state()&&!localStorage.getItem('atlas.f225')"), 'força na volta: guardado antigo ou estragado é ignorado')
    c.close()


def ritmo_no_plano(b):
    """Ciclo 227: em corrida com morro, o detalhe diz quanto o ritmo valeria no plano; no plano, com altitude tremida, não inventa nada."""
    c = b.new_context(viewport={'width': 320, 'height': 700})
    p = begin(goto(c, SAUDE))
    until(p, '!!window.PL227')
    v = p.evaluate("""()=>{let k=0;const faz=(alt,sport='run')=>{let sem=11+k,e=0;const U=()=>(sem=sem*16807%2147483647)/2147483647,t0=Date.now()-864e5*(20-k++),P=[];
        for(let i=0;i<=2000;i++){e=e*.98+(U()-.5)*1.4;const d=i*3,h=alt(d);P.push([-29.68+d/111195,-53.8,t0+i*1000,h===0?0:h+e,4])}
        const a=A64.buildAct(P,{sport,src:'gps'});A64.saveAct(a);const r=PL227.plano(a);return {id:a.id,f:PL227.custo(a),v:r&&Math.round(r.v),p:r&&Math.round(r.p)}};
      const ida=d=>100+60*(1-Math.cos(d/6000*2*Math.PI*2))/2;
      return {plano:faz(()=>100),ondas:faz(ida),sobe:faz(d=>100+d*.04),desce:faz(d=>400-d*.03),sem:faz(()=>0),pedal:faz(ida,'ride')}}""")
    check(v['plano']['p'] is None and abs(v['plano']['f'] - 1) < .012, f"no plano: altitude tremida não inventa morro {v['plano']}")
    check(1.2 < v['sobe']['f'] < 1.27, f"no plano: subida de 4% custa o que a conta de energia diz {v['sobe']}")
    check(.88 <= v['desce']['f'] < .96 and v['desce']['p'] > v['desce']['v'], f"no plano: na descida, o ritmo vale menos {v['desce']}")
    check(v['ondas']['p'] and v['ondas']['p'] < v['ondas']['v'], f"no plano: sobe e desce também custa {v['ondas']}")
    check(v['sem']['f'] is None and v['pedal']['f'] is None, 'no plano: sem altitude ou no pedal, nada aparece')
    p.evaluate("i=>A64.detail(i)", v['sobe']['id'])
    until(p, "document.querySelector('#pl227')")
    t = p.inner_text('#pl227')
    check('Com as subidas, este ritmo vale cerca de 4:' in t and p.evaluate("document.querySelectorAll('#pl227').length===1&&document.getElementById('a64dlg').scrollWidth<=innerWidth"), f'no plano: a frase aparece uma vez, sem alargar a tela {t}')
    p.evaluate("i=>A64.detail(i)", v['plano']['id'])
    check(p.locator('#pl227').count() == 0, 'no plano: corrida plana não mostra a frase')
    c.close()


def largada_no_alto(b):
    """Ciclo 233: na espera do GPS, "Começar já" cabe na tela; quem rolou a espera vê a gravação desde o alto."""
    for w, h, grande in ((320, 568, True), (740, 360, False)):
        c = b.new_context(viewport={'width': w, 'height': h})
        c.add_init_script(GPS)
        p = begin(goto(c, SAUDE))
        if grande:
            p.evaluate("document.documentElement.classList.add('atlas-fs2')")
        p.click('#nav90 .rec90')
        p.locator('#a64dlg [data-sport="run"]').click()
        p.wait_for_selector('#lj118')
        fim = p.evaluate("document.getElementById('lj118').getBoundingClientRect().bottom")
        check(fim <= h, f'Largada {w}×{h}: "Começar já" inteiro na tela ({fim})')
        p.evaluate("document.getElementById('a64dlg').scrollTop=60")
        rolou = p.evaluate("document.getElementById('a64dlg').scrollTop")
        p.evaluate("document.getElementById('lj118').click()")
        until(p, "!document.getElementById('lg118')")
        topo = p.evaluate("document.getElementById('a64dlg').scrollTop")
        check(rolou > 0 and topo == 0, f'Largada {w}×{h}: a gravação abre no alto ({rolou}, {topo})')
        c.close()
    c = b.new_context(viewport={'width': 360, 'height': 640})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.wait_for_selector('#ln118')
    p.evaluate("A64.state().esp.ok=Date.now()+9e8")  # a contagem fica parada no 3
    until(p, "document.getElementById('ln118').textContent==='3'")
    for bg, modo in (('impacto', 'dark'), ('impacto', 'light'), ('menta', 'dark')):
        p.evaluate("([bg,mode])=>{R89.setLook({bg,mode,cor:'auto',cen:'limpo'});document.getElementById('ap89').close()}", [bg, modo])
        k = p.evaluate("""()=>{const s=getComputedStyle(document.getElementById('ln118')),l=t=>{const v=t.match(/[\\d.]+/g).slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},a=l(s.color),b=l(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}""")
        check(k >= 4.5, f'Largada em {bg}/{modo}: o 3, 2, 1 se lê sobre o círculo ({k:.1f}:1)')
    c.close()


def textos_legiveis(b):
    """Ciclo 233: "Gravar", "Pausado" e os rótulos dos filtros se leem em qualquer aparência."""
    c = b.new_context(viewport={'width': 390, 'height': 800})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    until(p, 'window.R89')
    p.click('#nav90 .rec90')
    p.locator('#a64dlg [data-sport="run"]').click()
    p.click('#lj118')
    p.evaluate('a=>__push(a)', pontos(int(time.time() * 1000) - 300000, 50))
    p.evaluate('A64.pauseRec()')
    until(p, "document.getElementById('a64gps')?.textContent.startsWith('Pausado')")
    for bg, modo in (('impacto', 'dark'), ('impacto', 'light'), ('menta', 'dark'), ('grafite', 'light')):
        p.evaluate("([bg,mode])=>{R89.setLook({bg,mode,cor:'auto',cen:'limpo'});document.getElementById('ap89').close()}", [bg, modo])
        p.wait_for_timeout(400)
        r = p.evaluate("""()=>{const l=t=>{const v=t.match(/[\\d.]+/g).slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},
          k=(id,f)=>{const e=document.getElementById(id),a=l(getComputedStyle(e).color),b=l(f?getComputedStyle(document.documentElement).getPropertyValue(f).trim().replace(/^#(.)(.)(.)$/,'#$1$1$2$2$3$3').replace(/^#(..)(..)(..)$/,(m,x,y,z)=>[x,y,z].map(h=>parseInt(h,16)).join()):getComputedStyle(e).backgroundColor);return +((Math.max(a,b)+.05)/(Math.min(a,b)+.05)).toFixed(1)};
          return {gravar:k('a64rec'),pausado:k('a64gps'),filtros:k('filterLabel','--mr-bg')}}""")
        check(min(r.values()) >= 4.5, f'Textos em {bg}/{modo}: contraste de pelo menos 4,5 {r}')
    c.close()


def novidades(b):
    """Ciclo 234: o quadro de novidades aparece uma vez depois de atualizar, junta as versões puladas e não aparece para quem acabou de instalar."""
    aberto = "document.querySelector('#a64dlg[open] #nv234')"
    c = b.new_context(viewport={'width': 320, 'height': 640})
    c.add_init_script(GPS)
    p = begin(goto(c, SAUDE))
    until(p, 'window.NOV234')
    p.wait_for_timeout(1800)
    cur = p.evaluate("JSON.parse(document.getElementById('atlas-config').textContent).versionName")
    check(not p.evaluate(f"!!{aberto}") and p.evaluate("localStorage.getItem('atlas.nov234')") == cur, 'novidades: quem acabou de instalar não vê o quadro')
    L = p.evaluate('NOV234.L')
    check(L[0][0] == cur, f'novidades: a versão {cur} tem a sua lista em NOV234.L (web/saude.html); a mais nova é {L[0][0]}')
    check(p.evaluate('NOV234.L.every(([v],i,a)=>!i||NOV234.cmp(a[i-1][0],v)>0)') and all(3 <= len(I) <= 7 and all(len(x) <= 110 for _, x in I) for _, I in L), 'novidades: da mais nova para a mais antiga, com 3 a 7 frases curtas')

    def volta(antes):
        p.evaluate("v=>{localStorage.setItem('atlas.tour170','1');v?localStorage.setItem('atlas.nov234',v):localStorage.removeItem('atlas.nov234')}", antes)
        p.reload()
        until(p, "window.NOV234&&typeof mutate==='function'")
    volta('')
    until(p, aberto)
    p.evaluate("document.documentElement.classList.add('atlas-fs2')")
    r = p.evaluate("()=>{const d=document.getElementById('a64dlg'),k=d.querySelector('[data-n234]').getBoundingClientRect();return {abertas:d.querySelectorAll('#nv234>ul').length,dobradas:d.querySelectorAll('#nv234 details').length,lado:d.scrollWidth<=d.clientWidth,botao:k.bottom<=innerHeight&&k.height>=44}}")
    check(r == {'abertas': 1, 'dobradas': sum(1 for v, _ in L[1:]), 'lado': True, 'botao': True}, f'novidades: a versão atual aberta, as puladas recolhidas e Entendi à vista em 320 px com letra grande {r}')
    p.click('[data-n234]')
    check(not p.evaluate("document.getElementById('a64dlg').open"), 'novidades: fecha com um toque')
    p.reload()
    until(p, "window.NOV234&&typeof mutate==='function'")
    p.wait_for_timeout(1800)
    check(not p.evaluate(f"!!{aberto}"), 'novidades: não aparece de novo')
    volta(L[1][0])
    until(p, aberto)
    check(p.locator('#nv234 details').count() == 0, 'novidades: quem não pulou versão vê só a atual')
    p.click('[data-n234]')
    volta('')
    p.evaluate("A64.startRec('run')")
    p.wait_for_timeout(1800)
    check(not p.evaluate(f"!!{aberto}") and p.evaluate("!localStorage.getItem('atlas.nov234')"), 'novidades: não interrompe uma gravação')
    c.close()
    c = b.new_context(viewport={'width': 390, 'height': 800})
    p = begin(goto(c, SAUDE))
    until(p, 'window.NOV234')
    p.locator('#atlas-menu-btn').click()
    p.locator('.atlas-menu-item', has_text='Novidades da versão').click()
    until(p, aberto)
    check(p.locator('#nv234 details').count() == len(L) - 1, 'novidades: o quadro fica no menu')
    c.close()


def datas(b):
    """Ciclo 380: temas de datas ligam e desligam sozinhos, a prova grande mostra a cidade, e a pessoa pode esconder ou desligar."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, timezone_id='America/Sao_Paulo', service_workers='block')
    c.add_init_script(GPS)
    c.add_init_script("sessionStorage.setItem('datas380','1')")
    p = begin(goto(c, SAUDE))
    until(p, "window.DT380&&window.AV360&&typeof mutate==='function'")
    check(p.locator('#dt380').count() == 0, 'datas: antes de a pessoa escolher a modalidade, o quadro não aparece')
    p.evaluate("()=>mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}})")
    P = p.evaluate("[2024,2025,2026,2027,2028,2030].map(DT380.pascoa)")
    check(P == ['2024-03-31', '2025-04-20', '2026-04-05', '2027-03-28', '2028-04-16', '2030-04-21'], f'datas: Páscoa calculada certa {P}')
    # o que aparece em cada momento, com uma lista de provas fixa
    p.evaluate("""()=>{const R=RUN81,L=[['s','Corrida Internacional de São Silvestre','2026-12-31','São Paulo'],['r','Maratona do Rio','2027-05-27','Rio de Janeiro','2027-05-30'],['m','Meia Maratona Internacional de São Paulo','2027-01-24','São Paulo']];
     window.__temas=undefined;R.races=()=>L.map(([id,nome,data,cidade,fim])=>({id,nome,data,cidade,fim,pais:'BR'}));R.pack=()=>({d:{temas:window.__temas}});
     window.__em=d=>{const a=DT380.agora(new Date(d));return [a.faixa?.tema||'',a.quadro?.tema||'',a.quadro?.cid||'']}}""")
    E = {'2026-12-17T12:00': ['', '', ''], '2026-12-25T23:59': ['natal', 'natal', ''], '2026-12-26T00:00': ['', '', ''], '2026-12-29T09:00': ['', 'prova', 'sp'], '2026-12-30T09:00': ['anonovo', 'anonovo', ''],
         '2026-12-31T08:00': ['anonovo', 'prova', 'sp'], '2026-12-31T14:00': ['anonovo', 'anonovo', ''], '2027-01-02T23:00': ['anonovo', 'anonovo', ''], '2027-01-03T00:00': ['', '', ''], '2027-01-24T07:00': ['', '', ''],
         '2027-02-06T09:00': ['carnaval', 'carnaval', ''], '2027-02-10T09:00': ['carnaval', 'carnaval', ''], '2027-02-11T09:00': ['', '', ''], '2027-05-29T18:00': ['', 'prova', 'rio'], '2027-05-30T15:00': ['', '', ''],
         '2027-06-02T09:00': ['corrida', 'corrida', ''], '2027-10-08T09:00': ['rosa', '', ''], '2027-10-12T09:00': ['crianca', 'crianca', '']}
    r = p.evaluate("E=>Object.fromEntries(Object.keys(E).map(d=>[d,__em(d)]))", E)
    check(r == E, f'datas: cada tema no seu dia, e a prova grande com a cidade { {k: v for k, v in r.items() if v != E[k]} }')
    # temas que chegam com o calendário: acrescentam, tiram, e o que vier errado é ignorado
    r = p.evaluate("""()=>{const o={};__temas=[{id:'sm',tema:'prova',cidade:'sm',de:'2027-05-17',ate:'2027-05-17',titulo:'<b>Parabéns</b>',texto:'Treino pela cidade'},{id:'natal',fora:true},{id:'x',tema:'constructor',de:'2027-05-18',ate:'2027-05-18',titulo:'a',texto:'b'},{id:'y',tema:'natal',de:'2027-05-19',ate:'ontem',titulo:'a',texto:'b'},null,7];
     o.sm=__em('2027-05-17T10:00');o.natal=__em('2026-12-25T10:00');o.x=__em('2027-05-18T10:00');o.y=__em('2027-05-19T10:00');DT380.pinta(new Date('2027-05-17T10:00'));o.h2=document.querySelector('#dt380 h2').textContent;o.b=document.querySelectorAll('#dt380 h2 b').length;__temas={};o.ruim=__em('2026-12-25T10:00');__temas=undefined;return o}""")
    check(r == {'sm': ['prova', 'prova', 'sm'], 'natal': ['', '', ''], 'x': ['', '', ''], 'y': ['', '', ''], 'h2': '<b>Parabéns</b>', 'b': 0, 'ruim': ['natal', 'natal', '']}, f'datas: tema do calendário entra e sai sem versão nova, com texto tratado {r}')
    # todos os quadros cabem em 320 px com letra grande, com o botão de esconder em 44 px
    p.evaluate("document.documentElement.classList.add('atlas-fs2')")
    r = p.evaluate("""()=>['2026-12-25T10:00','2026-12-30T10:00','2026-12-31T17:20','2026-12-31T08:00','2027-01-01T10:00','2027-02-08T10:00','2027-03-08T10:00','2027-03-28T10:00','2027-06-02T10:00','2027-06-20T10:00','2027-09-07T10:00','2027-10-03T10:00','2027-10-12T10:00','2027-11-02T10:00','2027-05-28T10:00'].filter(d=>{DT380.pinta(new Date(d));const s=document.getElementById('dt380'),q=s?.getBoundingClientRect(),t=s?.querySelector('div').getBoundingClientRect(),m=s?.querySelector('.mc380').getBoundingClientRect(),x=s?.querySelector('.x380').getBoundingClientRect(),T=[...s?.querySelectorAll('h2,p,div button')||[]].map(e=>{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect()});
     return !(s&&q.left>=0&&q.right<=innerWidth&&x.width>=44&&x.height>=44&&T.every(g=>g.right<=m.left+4&&g.bottom<=q.bottom&&g.top>=q.top)&&document.documentElement.scrollWidth<=innerWidth)})""")
    check(r == [], f'datas: texto, mascote e botão sem se cobrir em 320 px com letra grande {r}')
    p.evaluate("document.documentElement.classList.remove('atlas-fs2')")
    # contagem do dia 31, avatar de branco e medalha
    p.evaluate("DT380.pinta(new Date('2026-12-31T23:59:30'))")
    check(p.inner_text('#dt380 h2') == 'Falta 1 minuto', 'datas: contagem regressiva até a virada')
    check(p.evaluate("!R89.medals().some(m=>/^v20/.test(m.id))||new Date().getFullYear()>=2027"), 'datas: a medalha do ano só existe a partir de 2027')
    # esconder vale para aquela data; desligar em Aparência tira tudo
    p.clock.set_fixed_time('2026-12-25T10:00:00-03:00')
    p.evaluate('DT380.pinta()')
    p.click('#dt380 .x380')
    check(p.locator('#dt380').count() == 0 and p.locator('#fx380').count() == 1 and p.evaluate("__em('2027-12-25T10:00')[1]") == 'natal', 'datas: esconder tira o quadro deste ano e o do ano seguinte volta')
    p.click('#apb89')
    p.click('#ap89 [data-dt380=off]')
    check(p.locator('#fx380').count() == 0 and p.evaluate("__em('2026-12-31T17:00')") == ['', '', ''] and p.get_attribute('#ap89 [data-dt380=off]', 'aria-pressed') == 'true', 'datas: desligar em Aparência tira o quadro e o enfeite')
    fora = lambda: any(x['name'] == 'atlas.abertura.datas' for o in c.storage_state()['origins'] for x in o['localStorage'])  # fora do cofre, que ainda está fechado na abertura
    check(fora(), 'datas: a abertura também sabe que os temas foram desligados')
    p.click('#ap89 [data-dt380=on]')
    p.click('#ap89 [data-r89=x]')
    check(not fora() and p.locator('#dt380').is_visible() and p.locator('#fx380').is_visible(), 'datas: ligar de novo traz os dois de volta')
    p.click('#nav90 [data-t90=treinos]')
    check(p.locator('#dt380').is_hidden() and p.locator('#fx380').is_visible(), 'datas: o quadro fica só no Início, e o enfeite em todas as abas')
    # 1º de janeiro: antes e depois da primeira atividade
    p.clock.set_fixed_time('2027-01-01T10:00:00-03:00')
    p.click('#nav90 [data-t90=inicio]')
    p.evaluate("DT380.pinta()")
    a = p.evaluate("[document.querySelector('#dt380 h2').textContent,document.querySelector('#dt380 [data-dt380=meta]')?.textContent,R89.medals().find(m=>m.id==='v2027')?.ok]")
    p.evaluate("""()=>{const M=1/111320,t=Date.now()-2e6,L=[];for(let i=0;i<=300;i++)L.push([-29.68+i*8*M,-53.8,t+i*3000,50]);A64.saveAct(A64.buildAct(L,{sport:'run',name:'Primeira',src:'gps'}))}""")
    d = p.evaluate("[R89.medals().find(m=>m.id==='v2027').ok,DT380.traje({cima:'camiseta',ccima:'rosa'}).ccima,DT380.traje({cima:'foto',ccima:'rosa'}).ccima]")
    check(a == ['Feliz 2027!', 'Minha meta para 2027', False] and d == [True, 'branco', 'rosa'], f'datas: Ano Novo com meta, medalha da primeira atividade e avatar de branco {a} {d}')
    c.close()


PARTE, PARTES = map(int, (os.environ.get('ATLAS_PARTE') or '1/1').split('/'))  # ATLAS_PARTE=2/3 roda só o segundo terço, para dividir em processos
def campo_acima_do_teclado(b):
    """Com o teclado aberto a página encolhe: o campo em uso não pode ficar cortado no fim da tela."""
    c = b.new_context(viewport={'width': 412, 'height': 840}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.A64&&window.MR88')
    p.evaluate("()=>{A64.resetNav();document.getElementById('a64more').click()}")
    until(p, "document.getElementById('a64mnome')")
    # o campo começa a 12 px do ponto em que o teclado vai aparecer
    p.evaluate("()=>{const e=document.getElementById('a64mnome');e.scrollIntoView({block:'center'});e.focus({preventScroll:true})}")
    y = p.evaluate("document.getElementById('a64mnome').getBoundingClientRect().top")
    p.set_viewport_size({'width': 412, 'height': int(y) + 12})
    time.sleep(.5)
    m = p.evaluate("(()=>{const r=document.getElementById('a64mnome').getBoundingClientRect();return {topo:r.top,fim:r.bottom,tela:innerHeight}})()")
    check(m['topo'] >= 0 and m['fim'] <= m['tela'], f'teclado: o campo em uso fica inteiro na tela {m}')
    c.close()


def zippi_trajeto(b):
    """Zippi no trajeto (Ciclo 350): percorre o percurso gravado, para no toque, comemora no fim e na medalha, e respeita quem pediu menos movimento."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.ZP350&&window.R89')
    faz = """([id,sport])=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];
      for(let i=0;i<=600;i++)L.push([-29.68+Math.sin(i/600*6.283)*600*M,-53.8+Math.cos(i/600*6.283)*600*M,t+i*(i<300?1500:3000),50]);
      const a=A64.buildAct(L,{sport,name:'Volta '+id,src:'gps'});a.id=id;A64.saveAct(a);document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.detail(id);document.getElementById('pt89')?.remove()}"""
    # relógio na mão do teste: cada passo vale 1/30 s
    relogio = """()=>{const q=[];let n=performance.now();window.requestAnimationFrame=f=>q.push(f);window.__anda=s=>{for(let i=0;i<s*30;i++){n+=1000/30;for(const f of q.splice(0))f(n)}}}"""
    p.evaluate(faz, ['z1', 'run'])
    p.wait_for_timeout(2300)
    p.evaluate(relogio)
    bt = p.locator('[data-zp350]')
    check(bt.inner_text() == 'Ver o Zippi no trajeto' and bt.evaluate('e=>e.offsetHeight') >= 44, 'zippi: a corrida com trajeto oferece ver o Zippi')
    r = p.evaluate("(()=>{const T=ZP350.trilha(state.act64.acts.find(a=>a.id==='z1')),i=T.V.findIndex(v=>v>=T.V.at(-1)/3);return T.D[i]/T.D.at(-1)})()")
    check(.46 < r < .54, f'zippi: avança no ritmo gravado; a metade rápida leva um terço do tempo ({r:.2f})')
    y = bt.bounding_box()['y']
    bt.click()
    p.evaluate('__anda(3)')
    m = p.inner_text('#zn350')
    check(re.fullmatch(r'\d,\d\d km · \d+:\d\d', m) and bt.inner_text() == 'Parar' and abs(bt.bounding_box()['y'] - y) < 8, f'zippi: distância e tempo andam junto, sem empurrar a tela ({m})')
    x = "(()=>{const v=document.querySelector('#a64body svg.a64-route').getBoundingClientRect(),z=document.querySelector('.zb350').getBoundingClientRect();return z.top>=v.top-2&&z.left>=v.left-2&&z.right<=v.right+2&&z.bottom<=v.bottom+6})()"
    check(p.evaluate(x) and p.evaluate("document.getElementById('a64dlg').scrollWidth<=320"), 'zippi: o boneco fica dentro do mapa')
    bt.click()
    p.evaluate('__anda(.1)')
    check(p.locator('.zp350').count() == 0 and p.locator('#zn350').is_hidden() and p.get_attribute('#a64body svg.a64-route', 'viewBox') == '0 0 320 200' and bt.inner_text() == 'Ver o Zippi no trajeto', 'zippi: parar devolve o mapa como estava')
    bt.click()
    p.evaluate('__anda(14)')
    check(p.inner_text('#zn350').startswith('Recorde pessoal!') and bt.inner_text() == 'Ver de novo' and p.locator('.zb350 [data-z=fe]').get_attribute('visibility') == 'inherit', 'zippi: no fim comemora e deixa ver de novo')
    check(not p.evaluate(AUDIT), 'zippi: passa na auditoria de acessibilidade')
    check(p.locator('#cv360').count() == 1, 'zippi: depois de correr, convida a criar o próprio avatar')
    # medalha por cima do trajeto: cada desenho tem o próprio degradê, senão o corpo some
    p.evaluate("R89.party('medal','Teste','Medalha nova')")
    check(p.locator('.zf350 [data-z=fe]').get_attribute('visibility') == 'inherit' and p.evaluate("(()=>{const i=[...document.querySelectorAll('radialGradient')].map(e=>e.id);return i.length>1&&new Set(i).size===i.length})()"), 'zippi: comemora também na medalha')
    p.evaluate("document.getElementById('pt89').remove()")
    p.evaluate(faz, ['z2', 'ride'])
    p.locator('[data-zp350]').click()
    p.evaluate('__anda(2)')
    check(p.locator('.zb350 [data-z=r1]').count() == 1, 'zippi: no pedal, vai de bicicleta')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.saveAct({id:'z3',sport:'run',name:'Esteira',start:today()+'T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:3000,moving:1200,elapsed:1200,gain:0,splits:[],best:{}});A64.detail('z3')}")
    check(p.locator('[data-zp350]').count() == 0, 'zippi: sem trajeto, sem botão')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());R89.setLook('mov','off');document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.detail('z1');R89.party('medal','Teste','Medalha nova')}")
    check(p.locator('[data-zp350]').count() == 0 and p.locator('.zf350').count() == 0, 'zippi: com movimento reduzido, nada se mexe')
    c.close()


def avatar_proprio(b):
    """Avatar de cada pessoa (Ciclo 360): montado no perfil, guardado na cópia, corre o trajeto e comemora no lugar do Zippi."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.AV360&&window.NAV90')
    p.evaluate("""()=>{mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];
      for(let i=0;i<=600;i++)L.push([-29.68+Math.sin(i/600*6.283)*600*M,-53.8+Math.cos(i/600*6.283)*600*M,t+i*2200,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Volta',src:'gps'});a.id='v1';A64.saveAct(a);document.getElementById('pt89')?.remove();NAV90.go('voce');document.querySelector('[data-s101="voce.perfil"]').click()}""")
    check(p.is_visible('#av360c') and 'Criar meu avatar' in p.inner_text('#av360c'), 'avatar: o perfil convida a criar')
    p.click('[data-av360=abre]')
    for aba in p.evaluate("[...document.querySelectorAll('#av360d [data-ab]')].map(e=>e.dataset.ab)"):
        p.click(f'#av360d [data-ab="{aba}"]')
        until(p, "[...document.querySelectorAll('#av360d .o360')].every(b=>b.querySelector('path[d]'))")
        r = p.evaluate("(()=>{const d=document.getElementById('av360d');return [d.scrollWidth<=d.clientWidth,[...d.querySelectorAll('.op360 button,.ps360 button,.ab360 button')].every(b=>b.getBoundingClientRect().height>=44&&b.getBoundingClientRect().width>=44),[...d.querySelectorAll('.o360')].every(b=>b.querySelector('path[d]')&&!/NaN|undefined/.test(b.innerHTML))]})()")
        check(r == [True] * 3 and not p.evaluate(AUDIT), f'avatar: {aba} cabe em 320 px, com alvos de 44 px, desenhos inteiros e acessível {r}')
    p.click('#av360d [data-ab="Acessórios"]')
    p.click('#av360d [data-c=ac][data-v=manguito]')
    p.click('#av360d [data-c=cx][data-k=manguito][data-v=azul]')
    p.click('#av360d [data-es=Luta]')
    p.click('#av360d [data-c=mao][data-v=boxe]')
    p.click('#av360d [data-c=mao][data-v=boxe]')
    p.click('#av360d [data-ab=Roupa]')
    p.click('#av360d [data-c=meia][data-v=comp]')
    p.click('#av360d [data-c=pmeia][data-v=listras]')
    p.click('#av360d [data-c=cmeia][data-v=ciano]')
    p.click('#av360d [data-ab=Óculos]')
    p.click('#av360d [data-c=ocu][data-v=redondo]')
    antes = p.evaluate("[...document.querySelectorAll('#av360d .o360')].map(b=>b.innerHTML.replace(/av\\d+/g,'')).join()")
    p.click('#av360d [data-so]')
    p.click('#av360d [data-un]')
    until(p, "document.querySelector('#av360d [data-c=ocu][data-v=redondo]').getAttribute('aria-pressed')==='true'")
    p.wait_for_timeout(500)
    check(p.evaluate("[...document.querySelectorAll('#av360d .o360')].map(b=>b.innerHTML.replace(/av\\d+/g,'')).join()") == antes, 'avatar: Desfazer traz de volta o que o Sortear mudou')
    p.click('#av360d [data-ok]')
    a = p.evaluate('state.av360')
    check(p.locator('#av360d').is_hidden() and a['ac'] == ['manguito'] and a['cx'] == {'manguito': 'azul'} and a['mao'] == 'nada' and [a['meia'], a['pmeia'], a['cmeia'], a['ocu']] == ['comp', 'listras', 'ciano', 'redondo'], 'avatar: guarda peças, cores e meias; tocar de novo tira a peça')
    check(p.evaluate("document.body.classList.contains('av360')&&[...document.styleSheets].some(s=>[...s.cssRules].some(r=>/av360 :is\\(#hoje90/.test(r.selectorText||'')&&r.style.background.includes('data:image')))"), 'avatar: toma o lugar do Zippi também nas telas paradas')
    check('Editar avatar' in p.inner_text('#av360c'), 'avatar: o perfil passa a mostrar o avatar')
    r = p.evaluate("""()=>{const v=k=>JSON.stringify(AV360.veste(state.av360,k)),o=state.av360,b=JSON.parse(v('Dia de prova')),m=JSON.stringify(state);let e='';
      try{validate({...state,av360:'x'})}catch(x){e=x.message}
      const g=document.createElementNS('http://www.w3.org/2000/svg','g');AV360.boneco(g,{pele:'"><img src=x onerror=1>',cx:{mao:'__proto__'},ac:['constructor'],cabelo:'toString'}).anda(.3,1,true);
      const {av360,...sem}=JSON.parse(m);return [b.pele===o.pele&&b.cabelo===o.cabelo&&b.ocu==='redondo'&&b.cabeca==='viseira',e,!g.querySelector('img')&&!/NaN|undefined/.test(g.innerHTML),mergeBackup(sem,JSON.parse(m)).av360?.ocu]}""")
    check(r == [True, 'Avatar inválido.', True, 'redondo'], f'avatar: conjunto preserva a pessoa; cópia ruim é recusada, valor estranho vira o padrão e a cópia boa volta {r}')
    # camiseta por foto: azul com um escudo amarelo; o recorte é feito na página, sem rede
    foto = base64.b64decode(p.evaluate("(()=>{const c=document.createElement('canvas');c.width=900;c.height=1200;const g=c.getContext('2d');g.fillStyle='#1450b4';g.fillRect(0,0,900,1200);g.fillStyle='#ffd200';g.fillRect(380,500,140,140);return c.toDataURL('image/png').split(',')[1]})()"))
    rede = []
    p.on('request', lambda q: rede.append(q.url) if q.url.startswith('http') else None)
    p.click('[data-av360=abre]')
    p.click('#av360d [data-ab=Roupa]')
    with p.expect_file_chooser() as fc:
        p.click('#av360d [data-ft]')
    fc.value.set_files({'name': 'camiseta.png', 'mimeType': 'image/png', 'buffer': foto})
    p.wait_for_selector('#av360d [data-rc=sim]')
    check(p.evaluate("document.getElementById('av360d').scrollWidth<=document.getElementById('av360d').clientWidth") and not p.evaluate(AUDIT), 'avatar: o molde da camiseta cabe em 320 px e é acessível')
    p.locator('#av360d [data-r=rz]').fill('150')
    p.click('#av360d [data-rc=sim]')
    p.click('#av360d [data-c=fmanga][data-v=sem]')
    p.click('#av360d [data-ok]')
    f = p.evaluate('state.av360')
    n = [int(f['foto']['cor'][i:i + 2], 16) for i in (1, 3, 5)]
    check(f['cima'] == 'foto' and f['fmanga'] == 'sem' and f['foto']['img'].startswith('data:image/jpeg;base64,') and len(f['foto']['img']) <= 32000 and max(abs(x - y) for x, y in zip(n, (20, 80, 180))) < 8 and not rede, f"avatar: a foto vira a camiseta, com a cor dela nas mangas, sem sair do aparelho ({f['foto']['cor']}, {len(f['foto']['img'])} letras)")
    check(p.evaluate("(()=>{const l=x=>AV360.limpa({...state.av360,foto:x}).cima;return l({cor:'#112233',img:'data:image/svg+xml;base64,AAAA'})==='camiseta'&&l({cor:'red',img:state.av360.foto.img})==='camiseta'})()"), 'avatar: foto estranha em uma cópia é ignorada')
    p.evaluate("()=>A64.detail('v1')")
    p.wait_for_timeout(2300)
    p.evaluate("""()=>{const q=[];let n=performance.now();window.requestAnimationFrame=f=>q.push(f);window.__anda=s=>{for(let i=0;i<s*30;i++){n+=1000/30;for(const f of q.splice(0))f(n)}}}""")
    bt = p.locator('[data-zp350]')
    check(bt.inner_text() == 'Ver meu avatar no trajeto', 'avatar: o botão do trajeto fala do avatar')
    bt.click()
    p.evaluate('__anda(3)')
    check(p.evaluate("!!document.querySelector('.zb350 [data-z=c2]')&&document.querySelector('.zb350 [data-z=sw]').getAttribute('visibility')==='hidden'"), 'avatar: ele corre no lugar do Zippi')
    p.evaluate('__anda(4)')
    check(p.evaluate("document.querySelector('.zb350 [data-z=sw]').getAttribute('visibility')") == 'inherit', 'avatar: sua no fim do trajeto')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());R89.party('medal','Teste','Medalha nova')}")
    check(p.locator('.zf350 [data-z=c2]').count() == 1, 'avatar: comemora a medalha')
    p.evaluate("document.getElementById('pt89').remove()")
    cor = "(()=>{const e=getComputedStyle(document.querySelector('#av360d .primary')),l=c=>{const v=c.match(/[\\d.]+/g).slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},a=l(e.color),b=l(e.backgroundColor);return +((Math.max(a,b)+.05)/(Math.min(a,b)+.05)).toFixed(1)})()"
    for bg, modo in (('impacto', 'dark'), ('impacto', 'light'), ('branco', 'light'), ('menta', 'dark')):
        p.evaluate("([bg,mode])=>{R89.setLook({bg,mode,cor:'auto',cen:'limpo'});document.querySelectorAll('dialog[open]').forEach(d=>d.close());AV360.abre()}", [bg, modo])
        n = p.evaluate(cor)
        check(n >= 4.5, f'avatar: botão Salvar legível em {bg}/{modo} ({n})')
    p.evaluate("()=>{R89.setLook({bg:'impacto',mode:'dark',cor:'auto',cen:'limpo'});document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
    p.evaluate("()=>{A64.resetNav();A64.detail('v1')}")
    p.locator('[data-zp350]').click()
    p.evaluate('__anda(14)')
    x = "(()=>{const v=document.querySelector('#a64body svg.a64-route').getBoundingClientRect(),z=document.querySelector('.zb350 [data-z=tu]').getBoundingClientRect();return z.top>=v.top-2&&z.left>=v.left-2&&z.right<=v.right+2})()"
    check(p.evaluate(x) and p.locator('#cv360').count() == 0, 'avatar: cabe no mapa, e quem já tem o seu não recebe convite')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    p.click('[data-av360=zippi]')
    check(p.evaluate('state.av360===undefined') and 'Criar meu avatar' in p.inner_text('#av360c'), 'avatar: dá para voltar ao Zippi')
    c.close()


def avatar_imagem_prova(b):
    """Ciclo 361: o avatar sai na imagem de compartilhar, com opção de tirar, e usa o número da prova salva só na semana dela."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    p = begin(goto(c, SAUDE))
    until(p, 'window.AV360&&window.NAV90&&window.RUN81')
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];
      for(let i=0;i<=600;i++)L.push([-29.68+Math.sin(i/600*6.283)*600*M,-53.8+Math.cos(i/600*6.283)*600*M,t+i*2200,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Volta',src:'gps'});a.id='v1';A64.saveAct(a);
      window.__salva=(n,nome)=>{const d=new Date(today()+'T12:00:00');d.setDate(d.getDate()+n);const p=k=>String(k).padStart(2,'0');mutate(s=>{s.fav81=['z1'];s.my82=[{id:'z1',nome,data:`${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`,dist:[42.2]}]})};
      window.__img=()=>{const i=document.getElementById('a64shi');return i&&i.complete&&i.naturalWidth===1080?i.src:''};A64.detail('v1')}""")
    p.locator('[data-a64=share]').first.click()
    until(p, '__img()')
    sem = p.evaluate('__img()')
    check(p.locator('[data-a64=shav]').count() == 0, 'imagem com avatar: sem avatar criado, a tela não muda')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());mutate(s=>{s.av360=AV360.limpa({pele:'p6',ac:['medalha']})});A64.detail('v1')}")
    p.locator('[data-a64=share]').first.click()
    until(p, '__img()')
    com = p.evaluate('__img()')
    check(com != sem and p.inner_text('[data-a64=shav]') == 'Tirar o avatar', 'imagem com avatar: ele aparece ao lado do trajeto')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.shv button')].filter(x=>x.offsetParent).every(x=>x.getBoundingClientRect().height>=44)})()") and not p.evaluate(AUDIT), 'imagem com avatar: cabe em 320 px, com alvos de 44 px, e é acessível')
    p.evaluate("()=>{window.__env=[];window.AtlasNative={saveImage:(n,m,d)=>__env.push(d)}}")
    p.click('[data-a64=shimg][data-v="1"]')
    until(p, '__env.length')
    check(p.evaluate("'data:image/png;base64,'+__env[0]") == com, 'imagem com avatar: envia a mesma imagem que mostra')
    p.click('[data-a64=shav]')
    until(p, '__img()')
    check(p.evaluate('__img()') == sem and p.inner_text('[data-a64=shav]') == 'Colocar o avatar' and p.evaluate("document.activeElement.dataset.a64") == 'shav', 'imagem com avatar: dá para tirar, e a imagem volta a ser a de antes')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());A64.detail('v1')}")
    p.locator('[data-a64=share]').first.click()
    check(p.inner_text('[data-a64=shav]') == 'Colocar o avatar', 'imagem com avatar: lembra de quem tirou')
    p.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    r = p.evaluate("""()=>[7,6,0,-1].map(n=>{__salva(n,'São Silvestre');return AV360.prova()})""")
    check(r == ['', 'São Silvestre', 'São Silvestre', ''], f'número da prova: só na semana da prova salva, até o dia dela {r}')
    r = p.evaluate("""()=>{const t=(n,av={})=>{const g=document.createElementNS('http://www.w3.org/2000/svg','g');AV360.boneco(g,{ac:['medalha'],...av},false,n).parado(0);return [[...g.querySelectorAll('text')].map(x=>x.textContent).join('|'),!!g.querySelector('img'),/NaN|undefined/.test(g.innerHTML)]};
      return [t('42ª Maratona Internacional de Porto Alegre 2026'),t('<img src=x onerror=1> & Cia'),t('2026'),t('Anticonstitucionalissimamente',{corpo:'esguio'}),t('')]}""")
    check(r[0] == ['Maratona|de Porto|Alegre', False, False] and all(x[1:] == [False, False] and x[0] for x in r[1:4]) and r[4][0] == '', f'número da prova: nome em até três linhas, sem ano nem edição, e nome estranho não quebra {r}')
    p.evaluate("()=>{__salva(3,'São <b>Silvestre');mutate(s=>{s.prof84={mods:[{sp:'run',obj:'cond',lvl:'ama'}]}});NAV90.go('voce');document.querySelector('[data-s101=\"voce.perfil\"]').click()}")
    check('número de peito da prova que você salvou: São <b>Silvestre.' in p.inner_text('#av360c'), 'número da prova: o perfil explica de onde veio')
    c.close()


def modelos_sem_fundo(b):
    """Ciclo 362: modelos sem fundo já na primeira tela de compartilhar, e o botão de copiar a imagem."""
    c = b.new_context(viewport={'width': 320, 'height': 700}, service_workers='block')
    c.add_init_script(GPS + "window.__env=[];Object.assign(window.AtlasNative,{saveImage:(n,m,d,s)=>__env.push(['img',n,m,d,s]),canCopyImage:()=>window.__pode!==false,copyImage:(n,m,d)=>{__env.push(['copia',n,m,d]);return window.__copiou!==false}});")
    p = begin(goto(c, SAUDE))
    p.evaluate("""()=>{const M=1/111320,t=Date.parse(today()+'T06:30:00')-864e5,L=[];
      for(let i=0;i<=600;i++)L.push([-29.68+Math.sin(i/600*6.283)*600*M,-53.8+Math.cos(i/600*6.283)*600*M,t+i*2200,50]);
      const a=A64.buildAct(L,{sport:'run',name:'Volta',src:'gps'});a.id='v1';A64.saveAct(a);
      A64.saveAct({id:'y1',sport:'yoga',name:'Ioga',start:'2026-12-20T07:00:00',src:'manual',gear:'',rpe:0,notes:'',dist:0,moving:2700,elapsed:2700,gain:0,splits:[],best:{}});
      window.__img=()=>{const i=document.getElementById('a64shi');return i&&i.complete&&i.naturalWidth===1080?i.src:''};
      window.__px=()=>{const i=document.getElementById('a64shi'),c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const x=c.getContext('2d');x.drawImage(i,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let vazio=0,claro=0,escuro=0;for(let k=0;k<d.length;k+=4){if(!d[k+3])vazio++;else if(d[k+3]>250){const l=d[k]+d[k+1]+d[k+2];if(l>600)claro++;else if(l<200)escuro++}}return {canto:d[3],vazio:vazio/(d.length/4),claro,escuro}};
      A64.detail('v1')}""")
    p.locator('[data-a64=share]').first.click()
    until(p, '__img()')
    nomes = "[...document.querySelectorAll('[data-a64=shmod]')].map(b=>b.dataset.v)"
    check(p.evaluate(nomes) == ['pronta', 'mapa', 'num', 'linha', 'rota'] and p.evaluate('__px().canto') == 255 and p.locator('[data-a64=shcor]').is_hidden(), 'sem fundo: os modelos aparecem na primeira tela, e a imagem com fundo continua a primeira')
    ant = p.evaluate('__img()')
    for m in ('mapa', 'num', 'linha', 'rota'):
        p.click(f'[data-a64=shmod][data-v={m}]')
        p.wait_for_function('a=>__img()&&__img()!==a', arg=ant)
        ant = p.evaluate('__img()')
        q = p.evaluate('__px()')
        check(q['canto'] == 0 and q['vazio'] > .4 and q['claro'] > 1000 and p.get_attribute(f'[data-v={m}]', 'aria-pressed') == 'true', f'sem fundo: {m} sai transparente, com letra clara {q}')
    p.click('[data-a64=shmod][data-v=num]')
    p.wait_for_function('a=>__img()&&__img()!==a', arg=ant)
    ant = p.evaluate('__img()')
    check('começo e o fim' not in p.inner_text('#sh362n') and 'Sem fundo' in p.inner_text('#sh362n'), 'sem fundo: modelo sem percurso não fala do percurso')
    p.click('[data-a64=shcor]')
    p.wait_for_function('a=>__img()&&__img()!==a', arg=ant)
    q = p.evaluate('__px()')
    check(q['escuro'] > 1000 and q['claro'] == 0 and p.inner_text('[data-a64=shcor]') == 'Usar letra clara', f'sem fundo: letra escura para foto clara {q}')
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('.shv button')].filter(x=>x.offsetParent).every(x=>x.getBoundingClientRect().height>=44)})()") and not p.evaluate(AUDIT), 'sem fundo: cabe em 320 px, com alvos de 44 px, e é acessível')
    tela = p.evaluate('__img()')
    p.click('[data-a64=shcopia]')
    until(p, '__env.length===1')
    r = p.evaluate('__env[0]')
    check(r[0] == 'copia' and r[1].endswith('-sem-fundo.png') and r[2] == 'image/png' and 'data:image/png;base64,' + r[3] == tela, 'copiar: vai a mesma imagem que está na tela')
    check('Imagem copiada' in p.inner_text('#a64dlg'), 'copiar: avisa que copiou')
    p.evaluate('()=>{window.__copiou=false}')
    p.click('[data-a64=shcopia]')
    until(p, "/Não deu para copiar/.test(document.querySelector('#a64dlg').innerText)")
    check(True, 'copiar: se não der, avisa e indica Salvar imagem')
    p.click('[data-a64=shimg][data-v="1"]')
    until(p, '__env.length===3')
    r = p.evaluate('__env[2]')
    check(r[4] is True and 'data:image/png;base64,' + r[3] == tela, 'sem fundo: enviar leva o modelo escolhido')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.__pode=false;A64.detail('y1')}")
    p.locator('[data-a64=share]').first.click()
    until(p, '__img()')
    check(p.evaluate(nomes) == ['pronta', 'num', 'linha'] and p.get_attribute('[data-v=num]', 'aria-pressed') == 'true' and p.evaluate('__px().canto') == 0, 'sem fundo: sem percurso, só os modelos de números, e o último escolhido fica lembrado')
    check(p.locator('[data-a64=shcopia]').count() == 0, 'copiar: o botão some onde o Android não permite')
    p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());localStorage.setItem('atlas.sh362','{\"m\":\"rota\"}')}")
    c.close()


def volta_ao_app(b):
    """Ciclo 370: convite único para o lembrete, aviso com 10 e 21 dias sem abrir e resumo da semana na segunda."""
    c = b.new_context(viewport={'width': 320, 'height': 760}, service_workers='block')
    c.add_init_script(GPS + "window.__rem=null;window.__nega=false;Object.assign(window.AtlasNative,{speak:()=>{},vibrate:()=>{},keepScreenOn:()=>{},setReminders:x=>{__rem=JSON.parse(x)},requestNotificationPermission:()=>setTimeout(()=>atlasShell.onNotifyPermission(!window.__nega),20)})")
    p = begin(goto(c, SAUDE))
    until(p, 'window.SEM370')
    p.clock.set_fixed_time(dt.datetime(2026, 12, 10, 18, 40))  # quinta-feira
    corre = """atras=>{A64.startRec('run','');const r=A64.state(),t=Date.now()-1300000-atras;r.t0=t;r.pausedMs=atras;
      for(let i=0;i<=1200;i++)A64.feed([-29.68+i*3/111320,-53.8,t+i*1000,20,5]);document.querySelector('#a64dlg [data-a64=finish]').click()}"""
    lista = "__rem.map(x=>{const d=new Date(x.at);return [d.getDate(),d.getMonth()+1,x.body]})"
    cfg = "(()=>{const f=document.createElement('iframe');document.body.append(f);const v=f.contentWindow.localStorage.getItem('atlas.reminders.v1.saude');f.remove();return JSON.parse(v)})()"
    p.evaluate(corre, 0)
    until(p, "!A64.state()&&document.querySelector('#lb370')")
    until(p, '__rem')
    check(p.evaluate('__rem.length') == 0 and p.evaluate(cfg) is None, 'volta: sem aceitar o convite, nenhum aviso é agendado')
    check(p.evaluate("[...document.querySelectorAll('.ld370 input')].map(x=>x.checked)") == [False, True, False, False, True, False, True] and p.input_value('#lh370') == '17:30', f"volta: sugere três dias a partir de hoje e meia hora antes {p.input_value('#lh370')}")
    check(p.evaluate("(()=>{const d=document.querySelector('#a64dlg');return d.scrollWidth<=320&&[...d.querySelectorAll('#lb370 button,.ld370 label,#lh370')].every(x=>x.getBoundingClientRect().height>=44)})()"), 'volta: o convite cabe em 320 px, com alvos de 44 px')
    p.evaluate("document.querySelectorAll('.ld370 input:checked').forEach(x=>x.click())")
    p.click('[data-c370=sim]')
    check('ao menos um dia' in p.inner_text('#le370') and p.evaluate(cfg) is None, 'volta: sem nenhum dia, nada é ligado')
    p.evaluate("document.querySelector('.ld370 input[value=\"6\"]').click()")
    p.evaluate('__nega=true')
    p.click('[data-c370=sim]')
    until(p, "/não permitiu/.test(document.querySelector('#lb370').textContent)")
    check(not p.evaluate('atlasShell.lembretes().on') and 'Plano criado' not in p.inner_text('#a64msg'), 'volta: sem permissão, a tela diz que ficou desligado e não fala em plano')
    p.evaluate("document.getElementById('a64dlg').close()")
    p.evaluate(corre, 7200000)
    until(p, "!A64.state()&&document.querySelector('#fm122')")
    check(p.locator('#lb370').count() == 0, 'volta: o convite aparece uma vez só')
    p.evaluate("document.getElementById('a64dlg').close()")
    # aceito: sábado, resumo da semana na segunda (dia não escolhido), e os dois convites para voltar
    p.evaluate("()=>{__nega=false;__rem=null;atlasShell.salvaLembrete('17:30',{days:[6],sem:true,volta:true})}")
    until(p, '__rem')
    r = p.evaluate(lista)
    check([x[:2] for x in r] == [[12, 12], [14, 12], [20, 12], [31, 12]], f'volta: sábado, segunda, e 10 e 21 dias depois, sem mais nada {r}')
    check(r[1][2].startswith('Semana passada: 1 dia ativo, ') and '15 minutos' in r[2][2] and 'perd' not in str(r).lower(), f'volta: textos sem cobrança {r}')
    # segunda escolhida: um aviso só, com as duas coisas; dia de prova: só a prova
    p.evaluate("()=>{__rem=null;atlasShell.salvaLembrete('17:30',{days:[1]})}")
    until(p, '__rem')
    r = p.evaluate(lista)
    check([x[:2] for x in r] == [[14, 12], [20, 12], [31, 12]] and 'Semana passada' in r[0][2] and 'Hora de se movimentar' in r[0][2], f'volta: na segunda sai um aviso só {r}')
    p.evaluate("()=>{atlasDigestExtra.push(d=>['2026-12-14','2026-12-20'].includes(d)?'Dia de prova: X':'');atlasRemindDates.push(()=>['2026-12-20']);__rem=null;atlasShell.salvaLembrete('17:30')}")
    until(p, '__rem')
    r = p.evaluate(lista)
    check(r[0][2] == 'Dia de prova: X' and [x[2] for x in r if x[0] == 20] == ['Dia de prova: X'], f'volta: em dia de prova, só a prova {r}')
    # a tela de lembretes desliga cada um
    p.evaluate('atlasShell.abreLembretes()')
    check(p.is_checked('#atlas-rem-sem') and p.is_checked('#atlas-rem-volta') and p.evaluate('document.documentElement.scrollWidth<=320'), 'volta: a tela de lembretes mostra os dois ligados')
    p.uncheck('#atlas-rem-sem')
    p.uncheck('#atlas-rem-volta')
    p.evaluate('__rem=null')
    p.click('#atlas-overlay .atlas-primary')
    until(p, '__rem')
    r = p.evaluate(lista)
    check(not any('Semana passada' in x[2] or '15 minutos' in x[2] for x in r), f'volta: desmarcados, os dois param {r}')
    p.evaluate("document.getElementById('atlas-overlay').hidden=true;document.body.classList.remove('atlas-locked')")
    # quem ligou pelo plano recebe só os treinos do plano; quem já usava não ganha aviso novo sem pedir
    p.evaluate("()=>{const f=document.createElement('iframe');document.body.append(f);f.contentWindow.localStorage.setItem('atlas.reminders.v1.saude','{\"on\":true,\"time\":\"17:30\",\"days\":[6],\"before\":60}');f.remove();__rem=null;atlasShell.salvaLembrete('17:30')}")
    until(p, '__rem')
    r = p.evaluate(lista)
    check(not any('Semana passada' in x[2] or '15 minutos' in x[2] for x in r), f'volta: quem já usava lembretes não recebe aviso novo sem aceitar {r}')
    # cartão no Início, de segunda a quarta
    p.evaluate("()=>mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]};for(const [i,d] of [['w1','2026-12-02'],['w2','2026-12-08'],['w3','2026-12-09']])s.act64.acts.push({id:i,sport:'run',name:'Treino',start:d+'T18:00:00',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],rpe:0,notes:'',src:'manual'})})")
    check(p.locator('#sem370').count() == 0, 'volta: na quinta não há cartão da semana passada')
    p.clock.set_fixed_time(dt.datetime(2026, 12, 14, 7, 0))
    p.evaluate('render()')
    t = p.inner_text('#sem370')
    check('3 dias ativos' in t and '2 dias a mais' in t and p.evaluate("document.documentElement.scrollWidth<=320"), f'volta: na segunda, o cartão resume a semana {t!r}')
    p.click('#sem370 [data-c370=ok]')
    check(p.locator('#sem370').count() == 0 and p.evaluate("SEM370.aviso('2026-12-14',true)") == '', 'volta: Entendi fecha o cartão e cala o aviso do dia')
    p.clock.set_fixed_time(dt.datetime(2026, 12, 28, 7, 0))
    p.evaluate('render()')
    check(p.locator('#sem370').count() == 0 and p.evaluate("SEM370.aviso('2026-12-28',false)") == '', 'volta: semana vazia não vira cartão nem aviso')
    c.close()


def boneco3d(b):
    """Força em 3D (Ciclo 390): o boneco aparece nos exercícios e no treino; sem WebGL, fica a figura simples."""
    n3 = b.browser_type.launch(executable_path=CHROME, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    try:
        c = n3.new_context(viewport={'width': 320, 'height': 640})
        p = begin(goto(c, SAUDE))
        until(p, "document.getElementById('fc97')")
        check(p.evaluate("Object.keys(F97.EX).every(e=>F97.K3[e]&&F97.K3[e].k.length===2)&&Object.keys(F97.K3).every(e=>F97.EX[e]||F97.GN[e]||F97.K3[e]===F97.K3[F97.acha(e)])"), 'boneco: todo exercício tem as duas posições em 3D')
        # nada atravessa o chão, e mão ou pé apoiado fica no lugar durante o movimento inteiro
        ruim = p.evaluate("""()=>{const o=[],{F3D,K3}=F97;for(const e in K3)for(const q of[0,1])for(let t=0;t<=1.001;t+=.125){const P=F3D.pose(K3[e],t),s=F3D.solve(P,q);
          s.T.slice(0,22).forEach((v,i)=>{if(!v.every(Number.isFinite)||v[1]<0)o.push([e,q,t,'chao',i,v[1]])});if(s.T[5][1]<.06)o.push([e,q,t,'cabeca']);
          for(const [l,k] of[['l',6],['r',14]]){const L=P[l];if(L.w&&Math.hypot(...L.w.map((v,i)=>v-s.T[k+3][i]))>.05)o.push([e,q,t,'mao',l]);if(L.b&&Math.hypot(...L.b.map((v,i)=>v-s.T[k+7][i]))>.05)o.push([e,q,t,'pe',l])}}return o}""")
        check(ruim == [], f'boneco: mãos e pés não escorregam nem atravessam o chão {ruim[:6]}')
        abre = "k=>{const b=document.createElement('button');b.dataset.f97=k[0];b.dataset.id=k[1];document.body.append(b);b.click();b.remove()}"
        p.evaluate(abre, ['ex', 'agacha'])
        p.wait_for_selector('#a64body .cv390')
        cor = "()=>{const {F3D}=F97,s=F97.C3.st(),g=s.X.g,n=s.cv.width*s.cv.height*4,a=new Uint8Array(n);F3D.paint(s.X,s.cv,{e:s.e,t:1,az:s.az,el:s.el,cor:s.cor});g.readPixels(0,0,s.cv.width,s.cv.height,g.RGBA,g.UNSIGNED_BYTE,a);let c=0,m=0;for(let i=0;i<n;i+=4){if(a[i+3]===255)c++;if(a[i]>200&&a[i+1]<150&&a[i+2]<110)m++}return [c/(n/4),m/(n/4)]}"
        v = p.evaluate(cor)
        check(v[0] > .03 and v[1] > .002, f'boneco: desenhado, com o músculo em destaque {v}')
        check(p.evaluate("document.getElementById('a64dlg').scrollWidth<=innerWidth"), 'boneco: a tela do exercício cabe em 320px')
        az = p.evaluate('F97.C3.st().az')
        k = p.locator('.cv390').bounding_box()
        p.mouse.move(k['x'] + 60, k['y'] + 80)
        p.mouse.down()
        p.mouse.move(k['x'] + 160, k['y'] + 80, steps=4)
        p.mouse.up()
        check(abs(p.evaluate('F97.C3.st().az') - az) > .5, 'boneco: gira ao arrastar')
        p.click('[data-c390=costas]')
        until(p, 'Math.cos(F97.C3.st().az)<-.99')
        check(p.get_attribute('[data-c390=costas]', 'aria-pressed') == 'true', 'boneco: mostra as costas')
        p.click('[data-c390=play]')
        t = p.evaluate('F97.C3.st().t')
        p.wait_for_timeout(300)
        check(p.evaluate('F97.C3.st().t') == t and p.inner_text('[data-c390=play]') == 'Mover', 'boneco: pausa')
        p.click('[data-c390=corpo]')
        check(p.evaluate("localStorage.getItem('atlas.f390')") == '1' and p.inner_text('[data-c390=corpo]') == 'Ver homem', 'boneco: a escolha do corpo fica guardada')
        p.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());NAV90.go('treinos');document.querySelector('[data-s101=\"treinos.forca\"]').click();document.getElementById('fc97').scrollIntoView()}")
        until(p, "document.querySelector('#fc97 img.fg97')", 20)
        check(True, 'boneco: a lista usa a imagem do boneco')
        # musculação (Ciclo 480): todo exercício sugerido tem boneco, texto e músculo; nome desconhecido não mostra nada
        falta = p.evaluate("EX150.todos.filter(n=>{const e=F97.acha(n),x=F97.GN[e]||F97.EX[e];return !e||!x.s||!x.cue||!x.no||!F97.K3[e].m.length})")
        check(falta == [], f'boneco: todos os exercícios de musculação têm animação {falta}')
        check(p.evaluate("[F97.acha('supino reto'),F97.acha('Tríceps corda'),F97.acha('agachamento'),F97.acha('Remada cavalinho'),F97.acha('')]") == ['Supino reto com barra', 'Tríceps na corda', 'agacha', '', ''], 'boneco: reconhece apelidos e não adivinha')
        gl = p.evaluate("()=>{const {F3D,K3}=F97,X=F97.C3.st().X,cv=F97.C3.st().cv,o=[];for(const e in K3){F3D.paint(X,cv,{e,t:.5,az:1,el:.2});const r=X.g.getError();if(r)o.push([e,r])}return o}")
        check(gl == [], f'boneco: todos desenham sem erro {gl}')
        p.evaluate("""()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());mutate(s=>{s.sheets33=[{id:'fx',name:'Treino A',items:[{id:'i1',name:'Supino reto com barra',sets:2,reps:10},{id:'i2',name:'Remada cavalinho',sets:2,reps:10}]}]});refresh33();refresh34()}""")
        check(p.evaluate("document.querySelectorAll('#sheetItems33 .vg480').length===1&&document.querySelectorAll('#form34 .vg481').length===1"), 'boneco: a ficha e o treino do dia levam ao exercício')
        p.evaluate("document.querySelector('#form34 .vg481').click()")
        p.wait_for_selector('#a64body .cv390')
        check(p.inner_text('#a64title') == 'Supino reto com barra' and 'Evite' in p.inner_text('#a64body') and p.evaluate("document.getElementById('a64dlg').scrollWidth<=innerWidth"), 'boneco: mostra como fazer o supino')
        p.evaluate(abre, ['lib', ''])
        p.locator('.gm480 summary').first.click()
        until(p, "document.querySelector('.gm480 img.fg97')", 20)
        check(p.evaluate("document.querySelectorAll('.gm480 li').length===EX150.todos.length"), 'boneco: a biblioteca lista a musculação por grupo')
        p.evaluate("()=>{const c=F97.CI.find(c=>c.id==='tronco');F97.start(c)}")
        p.wait_for_selector('#pl97 .cv390')
        check(p.evaluate("(()=>{const r=document.querySelector('#pl97 .cv390').getBoundingClientRect(),b=document.querySelector('#pl97 .bg97').getBoundingClientRect();return r.height>60&&Math.abs(r.height-b.height)<2&&document.getElementById('pl97').scrollWidth<=innerWidth})()"), 'boneco: cabe no treino guiado')
        p.click('#pl97 [data-f97=pause]')
        check(p.evaluate("!F97.C3.st().play&&!!document.querySelector('#pl97 .cv390')"), 'boneco: para junto com o treino')
        p.evaluate("()=>F97.C3.st().X.g.getExtension('WEBGL_lose_context').loseContext()")
        until(p, "document.querySelector('#pl97 .bg97 svg')")
        check(True, 'boneco: se o desenho falhar no meio do treino, volta a figura simples')
        c.close()
        c = n3.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        p = begin(goto(c, SAUDE))
        until(p, "document.getElementById('fc97')")
        p.evaluate(abre, ['ex', 'ponte'])
        p.wait_for_selector('#a64body .cv390')
        check(p.evaluate('!F97.C3.st().play&&F97.C3.st().st') and p.locator('[data-c390=play]').count() == 0, 'boneco: com movimento reduzido, fica parado na posição')
        c.close()
        c = n3.new_context()
        c.add_init_script("const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...a){return k==='webgl'?null:g.call(this,k,...a)}")
        p = begin(goto(c, SAUDE))
        until(p, "document.getElementById('fc97')")
        p.evaluate(abre, ['ex', 'agacha'])
        p.wait_for_timeout(600)
        check(p.locator('#a64body .bg97 svg').count() == 1 and p.locator('.cv390').count() == 0, 'boneco: aparelho sem WebGL fica com a figura simples')
        c.close()
    finally:
        n3.close()


def voz_para(b):
    """Explicação falada (Ciclo 481): tocar de novo recomeça em vez de enfileirar, e sair da tela cala. Aviso de treino não é cortado."""
    c = b.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script(GPS + "window.__f=[];Object.assign(window.AtlasNative,{speak:t=>__f.push(['fila',t]),speakFirst:(t,k)=>__f.push([k?'ja':'so',t]),hush:()=>__f.push(['cala']),vibrate:()=>{},keepScreenOn:()=>{}});")
    p = begin(goto(c, SAUDE))
    until(p, 'window.F97&&window.VOZ117')
    toca = "k=>{const b=document.createElement('button');for(const x in k)b.dataset[x]=k[x];document.body.append(b);b.click();b.remove()}"
    zera = '()=>{window.__f=[]}'
    tipos = "__f.map(x=>x[0]).join()"
    fecha = "()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())"
    for e in p.evaluate('Object.keys(F97.EX)'):
        p.evaluate(toca, {'f97': 'ex', 'id': e})
        p.evaluate(zera)
        p.click('#a64body [data-f97=hear]')
        p.click('#a64body [data-f97=hear]')
        f = p.evaluate('__f')
        check([x[0] for x in f] == ['so', 'cala', 'so'] and len(f[0][1]) <= 300, f'voz para: {e} recomeça sem repetir em fila, e o texto cabe no limite {[x[0] for x in f]}')
        p.evaluate(zera)
        p.click('#a64dlg .a64-x')
        until(p, tipos + "==='cala'")
    p.evaluate(toca, {'f97': 'lib', 'id': ''})
    p.evaluate(toca, {'f97': 'ex', 'id': 'agacha'})
    p.click('#a64body [data-f97=hear]')
    p.evaluate(zera)
    p.click('#a64dlg .a64-back')
    check(p.evaluate(tipos) == 'cala', 'voz para: o botão voltar cala a explicação')
    p.evaluate(toca, {'f97': 'ex', 'id': 'agacha'})
    p.click('#a64body [data-f97=hear]')
    p.evaluate(zera)
    p.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}")
    check(p.evaluate(tipos) == 'cala', 'voz para: sair do app cala a explicação')
    # começar o treino logo depois de ouvir: a primeira fala do treino não é cortada pelo fechamento da tela
    p.click('#a64body [data-f97=hear]')
    p.evaluate(zera)
    p.evaluate("()=>F97.start(F97.CI[0])")
    p.wait_for_timeout(300)
    check(p.evaluate(tipos) == 'cala,so', 'voz para: o treino começa falando')
    p.evaluate(fecha)
    p.wait_for_timeout(100)
    # outras falas pedidas por botão
    p.click('#nav90 .rec90')
    p.click('#op121>summary')
    p.click('#vz117 summary')
    p.evaluate(zera)
    p.click('#vo117')
    p.evaluate(fecha)
    until(p, tipos + "==='so,cala'")
    check(True, 'voz para: o exemplo de aviso também para ao fechar')
    p.evaluate("()=>A64.startRec('run','')")
    p.evaluate(zera)
    p.evaluate("()=>{A64.say('1 quilômetro.');A64.show('Outra','<p>x</p>')}")
    p.evaluate(fecha)
    p.wait_for_timeout(100)
    check(p.evaluate(tipos) == 'fila', 'voz para: trocar de tela não corta o aviso da corrida')
    c.close()


def instagram(b):
    """Ciclo 410: o Instagram da MR tem lugar fixo no Perfil e no menu; o convite do Início espera a primeira atividade e não volta depois de um toque."""
    perfil = "()=>mutate(s=>{s.prof84={at:'2026-12-01',mods:[{sp:'run',obj:Object.keys(MOD84.objs('run'))[0],lvl:'ini'}]}})"
    treino = "()=>mutate(s=>{(s.act64=A64.base64(s)).acts.push({id:'ig1',sport:'run',name:'Treino',start:'2026-12-02T18:00:00',dist:5000,moving:1800,elapsed:1800,gain:0,splits:[],rpe:0,notes:'',src:'manual'})})"
    url = 'https://www.instagram.com/mrgroup.ia'
    for w, fs2, toque in ((390, False, 'nao'), (320, True, 'abre')):
        c = b.new_context(viewport={'width': w, 'height': 844}, service_workers='block')
        c.add_init_script("window.__ab=[];window.open=u=>{__ab.push(u);return null}")
        p = begin(goto(c, SAUDE))
        until(p, 'window.IG410')
        if fs2:
            p.evaluate("document.documentElement.classList.add('atlas-fs2')")
        p.evaluate(perfil)
        check(p.locator('#ig410').count() == 0, f'instagram {w}: sem atividade, nenhum convite')
        p.evaluate(treino)
        p.locator('#ig410').scroll_into_view_if_needed()
        check('@mrgroup.ia' in p.inner_text('#ig410') and p.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#ig410 button')].every(x=>x.getBoundingClientRect().height>=44)") and not p.evaluate(AUDIT), f'instagram {w}: o convite cabe na tela, com alvos de 44 px')
        p.click(f'#ig410 [data-c410={toque}]')
        check(p.locator('#ig410').count() == 0 and p.evaluate('__ab') == ([url] if toque == 'abre' else []), f'instagram {w}: o toque em {toque} tira o convite')
        p.reload()
        until(p, "window.IG410&&document.getElementById('mais122')")
        p.evaluate('render()')
        check(p.locator('#ig410').count() == 0, f'instagram {w}: o convite não volta ao reabrir')
        p.evaluate("()=>{__ab=[];NAV90.go('voce')}")
        p.click('[data-s101="voce.perfil"]')
        p.click('#ig410c button')
        check(p.evaluate('__ab') == [url] and p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not p.evaluate(AUDIT), f'instagram {w}: o Perfil mantém o endereço')
        p.click('[data-s101="voce.evol"]')
        check(not p.is_visible('#ig410c'), f'instagram {w}: aparece só na parte Perfil')
        p.click('#atlas-menu-btn')
        p.get_by_role('button', name='Instagram @mrgroup.ia').click()
        check(p.evaluate('__ab') == [url, url], f'instagram {w}: o menu abre o perfil')
        c.close()


BLOCOS = [abas, galaxy, foco, impressao, escuro, gps_pausa, gps_pausa_automatica, gps_recupera, gps_avisos, abas_gravando, visual, corte, volta, locais, calendario, situacao_inscricao, valores_inscricao, distancia, localizacao, abertura, relogio, forca, volei, tempo, subidas, agua, recupera_prova, atualizacao, instalar, esportes, maratona, percurso, arquivar, aparencia, partes, backup, telas, publico, casa, copia, corrida_longa, hora_volta, treino_link, semana_link, primeiros_minutos, print_tela, um_toque, revisao, passos, na_rua, esteira, voz_escolha, leitor_tela, largada, relatar, conjunto, fim_atividade, compartilhar, promessas, copia_grande, so_esta_vez, comparar, achar, widget, inicio_enxuto, enxuto, provas_enxuta, letra_grande, tela_atividade, editar_progresso, tela_estreita, registrar_mao, conta_ao_vivo, cronometro_visivel, peso_treino, leitura, gravacao_leve, dados_backup, app_vazio, muitos_anos, sem_corrida, assessoria, deitado, janelas_estreitas, treinos_do_esporte, desafios_do_tamanho, ficha_do_zero, treino_conta, seguir_percurso, tenis, prova_muda, guia_a_vista, palavras_inteiras, virada, ideias_concorrentes, hora_errada, outros_esportes, plano_4_perguntas, fim_do_plano, celular_novo, natacao_no_tempo, cargas, meta_de_peso, registrar, subida_acumulada, series_feitas, escolher_exercicio, descanso_da_pessoa, seus_jogos, ficha_estreita, lembrete_util, compartilha_esporte, corrige_treino, medalha_e_campos, treinao_link, etapas_com_sinal, repetir_recente, meus_percursos, colagem, como_foi_a_prova, volta_da_pausa, recorde_de_carga, volta_na_ficha, suas_marcas, som_abertura, tour, ficha_salva, toque_duplo, ficha_link, aviso_ao_atualizar, abre_do_inicio, logo_mr, icones_registros, outro_esporte, sobre_a_prova, treino_na_hora, exercicio_por_tempo, em_andamento, cronometro_esquecido, recorde_sem_carro, erro_de_digitacao, conferir_carga, vira_o_dia, ficha_compacta, evolucao_exercicio, conta_piscinas, ja_treinou, aviso_no_campo, desfazer_exclusao, copia_antiga, campos_no_escuro, folhas_no_tema, barras_no_impacto, seus_dias, imagens_com_a_marca, contra_o_tempo, medalhas_por_familia, progresso_legivel, meta_de_hoje, juntar_atividades, marcar_volta, volta_pelas_telas, festa_sai_no_toque, historico_do_percurso, meta_com_tempo, percurso_se_desenha, gravacao_tudo_cabe, claro_na_marca, gravacao_esquecida, aparencia_padrao_primeiro, primeiro_uso_na_marca, deitado_e_tablet, voz_a_cada, letra_grande_no_topo, pausa_esquecida, por_do_sol, percurso_plano, pedal_nas_esquinas, pausa_em_outro_lugar, celular_desligou, menu_nas_outras_cores, cores_do_mapa, subida_no_plano, telas_vazias, cronometro_com_anel, anel_das_etapas, resumo_sem_trajeto, ultimo_trecho, qualidade_do_gps, pagina_do_link, parciais, ritmo_do_tiro, sinal_ruim, pausa_sozinha, letra_grande_inteira, cartao_da_prova, foto_deitada, aceite_na_marca, voz_no_alvo, alterna_caminhada, zona_na_hora, relogio_e_pausa, sem_sinal, grade_ferramentas, anel_descanso, series_em_linha, previsao_do_melhor, previsao_igual, carro_nao_treina, gpx_com_pausa, calculadora_ritmo, anilhas, etapas_na_volta, chegada_na_volta, desafios_anel, peso_claro, forca_na_volta, ritmo_no_plano, medalhas_meses, registrar_ritmo, desenho_do_treino, provas_curtas, equipamento_claro, desenho_em_todo_lugar, inicio_baixo, plano_inteiro, montar_semana, estrategia_ajuste, resultado_e_peso, primeira_semana, campo_acima_do_teclado, ritmo_pontos, ano_botao, largada_no_alto, textos_legiveis, tempo_horas, botoes_visiveis, treino_ao_vivo, forca_enxuta, forca_guiada_marcas, onde_treinar_visual, zippi_trajeto, meses_na_lista, media_nas_parciais, filtros_das_provas, cabecalho_da_prova, perfil_com_resumo, avatar_proprio, novidades, avatar_imagem_prova, modelos_sem_fundo, datas, volta_ao_app, menu_por_assunto, registro_em_um_toque, semana_em_barras, provas_abertas_a_vista, meus_dados_claro, convite_direto, sem_palavra_partida, previa_dos_treinos, detalhe_mais_claro, medalhas_em_grupos, gravar_esportes_primeiro, esteira_mostra_a_etapa, boneco3d, voz_para, visual_leve, instagram]
with sync_playwright() as pw:
    navegador = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for bloco in BLOCOS[PARTE - 1::PARTES]:
        try:
            bloco(navegador)
        except Exception as e:
            falhas.append(bloco.__name__)
            print('FALHA', bloco.__name__, '-', str(e).splitlines()[0][:400] if str(e) else traceback.format_exc()[-400:])
    navegador.close()
srv.shutdown()
print(f'RESUMO: {ok} verificações aprovadas' + (f'; blocos com falha: {", ".join(falhas)}' if falhas else ''))
sys.exit(1 if falhas else 0)
