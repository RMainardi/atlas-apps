# beta.19 — RUN by MR no app instalado: balança Bluetooth com ponte nativa simulada, acessibilidade e privacidade.
import os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8776;B=f'http://127.0.0.1:{PORT}/'
AUD=(ROOT/'tests'/'a11y_audit.js').read_text()
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
MOCK="""(()=>{window.__scan=[];window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},saveFile:()=>{},shareText:()=>{},print:()=>{},
 speak:()=>{},vibrate:()=>{},hrPermission:()=>'granted',hrState:()=>'{"on":true}',scaleScan:a=>{__scan.push(a);return true},scaleStop:()=>{},scaleExplore:()=>true,scaleDisconnect:()=>{}};
 window.__adv=(g,t)=>{const v=Math.round(g/10);atlasShell.onScaleAdv({id:'A1:B2:C3:D4:E5:F6',name:'Chipsea-BLE',rssi:-50,t,m:[[49344,[v>>8,v&255,0,1].map(x=>x.toString(16).padStart(2,'0')).join('')]],s:[]})};})();"""
def parte(p,aba,sub):
 # RUN by MR: chega ao bloco como uma pessoa faria, pela barra de baixo e pelas partes da tela
 if p.locator('#nav90').count():p.click(f'#nav90 [data-t90={aba}]');p.click(f'.se101 [data-s101="{aba}.{sub}"]')
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
def jc(p,s):p.evaluate("s=>document.querySelector(s).click()",s)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  for dark in [False,True]:
   c=b.new_context(viewport={'width':390,'height':844},color_scheme='dark' if dark else 'light');c.add_init_script(MOCK)
   p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/saude.html');p.wait_for_selector('#atlas-overlay h1')
   if not dark:check('Peso e balança Bluetooth' in (ROOT/'site'/'privacidade.html').read_text(encoding='utf-8'),'política de privacidade explica peso e balança')
   for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
   p.get_by_role('button',name='Concordo e quero continuar').click()
   for _ in range(60):
    bt=p.locator('#atlas-overlay button',has_text='Começar')
    if bt.count() and bt.is_visible():bt.click();break
    if p.evaluate("!!document.getElementById('body71')"):break
    time.sleep(.1)
   time.sleep(.4);parte(p,'voce','evol');check(p.locator('#body71').is_visible(),'painel de peso visível no app instalado'+(' (escuro)' if dark else ''))
   r=[x for x in p.evaluate(AUD) if 'b71' in str(x) or 'body71' in str(x) or 'Peso' in str(x)];check(not r,'painel de peso acessível: '+str(r))
   jc(p,'[data-b71="weigh"]');time.sleep(.3)
   for i,g in enumerate([0,50000,70000,72350,72350]):p.evaluate(f"__adv({g},Date.now()+{i*500})")
   p.fill('#kg71','72.35');jc(p,'[data-b71="learn"]');time.sleep(.2);check('Encontrei' in p.inner_text('#lr71'),'balança reconhecida pela ponte nativa')
   r=p.evaluate(AUD);check(not r,'tela de configuração acessível: '+str(r[:3]))
   jc(p,'[data-b71="savescale"]');time.sleep(.2);p.evaluate("document.getElementById('a64dlg').close()");time.sleep(.3)
   check('72,35' in p.inner_text('#body71'),'peso aparece no painel')
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
  b.close()
finally: srv.terminate()
print(f'RESUMO: {ok} verificações aprovadas')
