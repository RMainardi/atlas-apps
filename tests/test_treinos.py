# beta.17 — RUN by MR no app instalado: treino com voz nativa, avanço pelo GPS nativo e cinta cardíaca (pontes simuladas).
import os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8775;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
def wait_js(p,expr,ms=8000):
 for _ in range(ms//100):
  if p.evaluate(expr):return True
  time.sleep(.1)
 raise AssertionError('tempo esgotado: '+expr)
MOCK="""(()=>{window.__said=[];window.__vib=[];window.__calls=[];let pts=[],run=false;
window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},saveFile:()=>{},shareText:()=>{},print:()=>{},
 speak:t=>__said.push(t),vibrate:p=>__vib.push(p),
 gpsPermission:()=>'granted',gpsRequest:()=>{},gpsStart:()=>{run=true;return true},gpsStop:()=>{run=false},gpsRunning:()=>run,gpsPoints:f=>JSON.stringify(pts.slice(f)),gpsClear:()=>{pts=[];run=false},
 hrPermission:()=>'granted',hrRequest:()=>{},hrState:()=>JSON.stringify({state:'idle',on:true}),hrScan:()=>{__calls.push('scan');setTimeout(()=>atlasShell.onHrDevice({id:'00:11:22:33:44:55',name:'TICKR'}),20);return true},hrStopScan:()=>{},
 hrConnect:id=>{__calls.push('connect');setTimeout(()=>atlasShell.onHrState('connected'),20);return true},hrDisconnect:()=>__calls.push('disc')};
 window.__fix=(n)=>{const last=pts[pts.length-1]||[-29.68,-53.80,Date.now()-1000];for(let i=0;i<n;i++){const q=pts[pts.length-1]||last;pts.push([q[0]+8/111320,q[1],q[2]+2000,60,4])}atlasShell.onGpsFix&&atlasShell.onGpsFix()};})();"""
def parte(p,aba,sub):
 # RUN by MR: chega ao bloco como uma pessoa faria, pela barra de baixo e pelas partes da tela
 if p.locator('#nav90').count():p.click(f'#nav90 [data-t90={aba}]');p.click(f'.se101 [data-s101="{aba}.{sub}"]')
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  c=b.new_context(viewport={'width':390,'height':844});c.add_init_script(MOCK)
  p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/saude.html')
  p.wait_for_selector('#atlas-overlay h1')
  check('Frequência cardíaca (RUN by MR)' in p.inner_text('#atlas-overlay') or 'Frequência cardíaca (RUN by MR)' in Path(ROOT/'site'/'privacidade.html').read_text(),'política de privacidade explica a cinta cardíaca')
  for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
  p.get_by_role('button',name='Concordo e quero continuar').click()
  for _ in range(60):
   bt=p.locator('#atlas-overlay button',has_text='Começar')
   if bt.count() and bt.is_visible():bt.click();break
   if p.evaluate("!!document.getElementById('a69strip')"):break
   time.sleep(.1)
  parte(p,'treinos','treinar');check(p.locator('#a69strip').is_visible(),'atalho Treinos e planos no app instalado')
  # cinta
  p.click('#nav90 .rec90');p.click('[data-a70="open"]');p.click('[data-a70="scan"]');wait_js(p,"!!document.querySelector('#hrl69 [data-a70=pair]')")
  p.click('#hrl69 [data-a70="pair"]');wait_js(p,"document.getElementById('hrs69').textContent.includes('Conectada')");check(True,'cinta pareada pela ponte nativa')
  p.evaluate("document.getElementById('a64dlg').close()")
  # treino 4x400
  p.click('#a69strip button');p.locator('[data-a69="view"][data-id="t400"]').click();p.click('[data-a69="gow"]')
  wait_js(p,"__said.some(t=>t.startsWith('Vamos começar. Aquecimento: 10 minutos'))");check(True,'voz pelo sintetizador nativo do Android')
  check(p.evaluate("__calls.includes('connect')"),'cinta reconecta ao começar')
  p.evaluate("A64.state().wo.st-=600;A64.state().wo.i=0");p.evaluate("__fix(3)");wait_js(p,"__said.some(t=>t.startsWith('Tiro 1 de 4'))");check(True,'etapa avança a cada leitura do GPS nativo (tela desligada)')
  p.evaluate("for(let i=0;i<10;i++)atlasShell.onHr(150+i)")
  p.evaluate("__fix(55)");wait_js(p,"__said.some(t=>t.startsWith('Recuperação'))");check(True,'tiro de 400 m encerrado pela distância')
  check(p.evaluate("__vib.length>=2"),'vibração pela ponte nativa')
  check('❤' in p.inner_text('#a69hr'),'frequência ao vivo na gravação')
  p.click('#a64dlg .a64-finish',delay=1000);wait_js(p,"!!document.querySelector('#a64xtra h3')")
  a=p.evaluate("state.act64.acts.at(-1)");check(a['wo']['name']=='Tiros 4 × 400 m' and a['wo']['laps'][1]['k']=='work','treino salvo na atividade')
  check(p.evaluate("__calls.includes('disc')") and p.evaluate("atlasShell.onGpsFix")==None,'ao concluir: desconecta a cinta e para de ouvir o GPS')
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
  b.close()
finally: srv.terminate()
print(f'RESUMO: {ok} verificações aprovadas')
