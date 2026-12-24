# beta.12 — RUN by MR: gravação por GPS com o serviço nativo do Android (simulado): permissão, tela desligada e recuperação.
import json, math, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8774;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
def wait_js(p,expr,ms=8000):
 for _ in range(ms//100):
  if p.evaluate(expr):return True
  time.sleep(.1)
 raise AssertionError('tempo esgotado: '+expr)
# serviço nativo simulado: guarda os pontos "no aparelho" (localStorage de teste) mesmo se a página fechar
MOCK="""(()=>{const LS=window.localStorage,K='__gps_svc';const S=()=>JSON.parse(LS.getItem(K)||'{"perm":"ask","run":false,"pts":[]}');const W=s=>LS.setItem(K,JSON.stringify(s));window.__svcState=S;
window.__calls=[];window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},saveFile:(n,m,d)=>window.__calls.push(['save',n,m]),shareText:(t,w)=>window.__calls.push(['share',t,w]),print:()=>{},
 gpsPermission:()=>S().perm,gpsRequest:()=>{window.__calls.push(['gpsRequest']);setTimeout(()=>{const s=S();s.perm=window.__deny?'ask':'granted';W(s);atlasShell.onGpsPermission(!window.__deny)},50)},
 gpsStart:t=>{const s=S();if(s.perm!=='granted')return false;s.run=true;W(s);window.__calls.push(['gpsStart',t]);return true},gpsStop:()=>{const s=S();s.run=false;W(s);window.__calls.push(['gpsStop'])},
 gpsRunning:()=>{const s=S();return s.run||s.pts.length>0},gpsPoints:f=>JSON.stringify(S().pts.slice(f)),gpsClear:()=>{W({...S(),run:false,pts:[]});window.__calls.push(['gpsClear'])}};
 window.__svcPush=arr=>{const s=S();s.pts.push(...arr);W(s)};})();"""
def route(t0,n,pace=360,lat0=-29.6842,lon0=-53.8069):
 v=1000/pace;out=[]
 for i in range(n):
  d=v*2*i;out.append([lat0+d/111320,lon0,t0+i*2000,80,4])
 return out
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
  for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
  p.get_by_role('button',name='Concordo e quero continuar').click()
  for _ in range(60):
   bt=p.locator('#atlas-overlay button',has_text='Começar')
   if bt.count() and bt.is_visible():bt.click();break
   if p.evaluate("!!document.getElementById('act64')"):break
   time.sleep(.1)
  parte(p,'inicio','ativ');check(p.locator('#act64').is_visible(),'RUN by MR: painel Atividades no app instalado')
  check('Localização (RUN by MR)' in Path(ROOT/'site'/'privacidade.html').read_text(),'política de privacidade explica o uso do GPS')
  p.click('#nav90 .rec90');p.locator('#a64dlg [data-sport="run"]').click();p.click('#lj118')
  wait_js(p,"window.__calls.some(c=>c[0]==='gpsStart')")
  calls=[c[0] for c in p.evaluate('window.__calls')]
  check(calls.index('gpsRequest')<calls.index('gpsStart'),'pede a permissão de localização antes de gravar')
  check('gpsClear' in calls[:calls.index('gpsStart')],'limpa trajeto antigo antes de começar')
  t0=int(time.time()*1000)-600000
  R=route(t0,300)
  p.evaluate("a=>window.__svcPush(a)",R[:120]);wait_js(p,"A64.state()&&A64.state().pts.length>=120")
  check(p.inner_text('#a64d')!='0,00','pontos do serviço nativo aparecem na tela')
  # "tela desligada": o serviço continua gravando sem a página buscar pontos
  p.evaluate("a=>window.__svcPush(a)",R[120:240])
  p.close()   # sistema fechou o app no meio da corrida
  p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/saude.html')
  for _ in range(80):
   if p.evaluate("typeof A64!=='undefined'&&!!A64.state()&&A64.state().pts.length>=240"):break
   time.sleep(.1)
  check(p.evaluate("A64.state()&&A64.state().pts.length")>=240,'ao reabrir, recupera todo o trajeto gravado com o app fechado')
  check(p.inner_text('#a64rec').startswith('● Gravando'),'painel mostra que a gravação continua')
  p.evaluate("a=>window.__svcPush(a)",R[240:])
  p.click('#nav90 .rec90');wait_js(p,"A64.state().pts.length>=300")
  p.locator('#a64dlg [data-a64="finish"]').click(delay=1000)
  a=p.evaluate("state.act64.acts.at(-1)")
  check(abs(a['dist']-(300-1)*2*1000/360)<40,f"distância final correta com app fechado no meio: {a['dist']} m")
  calls=[c[0] for c in p.evaluate('window.__calls')]
  check('gpsStop' in calls and 'gpsClear' in calls,'concluir para o serviço e apaga o arquivo temporário')
  check(p.evaluate("window.__svcState().pts.length")==0,'nenhum ponto fica fora da base protegida após concluir')
  # permissão negada
  c2=b.new_context(viewport={'width':390,'height':844});c2.add_init_script(MOCK+"window.__deny=true;")
  q=c2.new_page();q.on('pageerror',lambda e:errors.append(str(e)));q.goto(B+'site/web/saude.html');q.wait_for_selector('#atlas-overlay h1')
  for cb in q.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
  q.get_by_role('button',name='Concordo e quero continuar').click()
  for _ in range(60):
   bt=q.locator('#atlas-overlay button',has_text='Começar')
   if bt.count() and bt.is_visible():bt.click();break
   if q.evaluate("!!document.getElementById('act64')"):break
   time.sleep(.1)
  q.click('#nav90 .rec90');q.locator('#a64dlg [data-sport="ride"]').click();wait_js(q,"(document.getElementById('a64gps')||{}).textContent.includes('Sem permissão')")
  check('Configurações' in q.inner_text('#a64gps'),'sem permissão: explica onde ativar a localização')
  check(not any(c[0]=='gpsStart' for c in q.evaluate('window.__calls')),'sem permissão não inicia o serviço')
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
finally:srv.kill()
print(f'RESUMO: {ok} verificações aprovadas')
