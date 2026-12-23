# C78 — guia “Trocar de celular”: aparece no menu e aciona o backup protegido do app.
import os,subprocess,sys,time
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
CH=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8777;ok=0;B=f'http://127.0.0.1:{PORT}/site/web/'
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',os.path.join(os.path.dirname(__file__),'..')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CH,args=['--no-sandbox']);errs=[]
  for app in ['saude','financas','gestao']:
   c=b.new_context(viewport={'width':390,'height':844});c.add_init_script("window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{}}");p=c.new_page();p.on('pageerror',lambda e:errs.append(str(e)))
   p.goto(B+app+'.html');p.wait_for_selector('#atlas-overlay h1')
   for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
   p.get_by_role('button',name='Concordo e quero continuar').click();time.sleep(1)
   bt=p.locator('#atlas-overlay button',has_text='Começar')
   if bt.count() and bt.is_visible():bt.click()
   time.sleep(.5);p.click('#atlas-menu-btn');p.get_by_role('button',name='Trocar de celular').click()
   t=p.inner_text('#atlas-overlay');ok1='Criar backup protegido' in t and 'celular novo' in t
   p.evaluate("window.__clk=0;document.getElementById('atlas4Export').addEventListener('click',()=>{window.__clk++},true)")
   p.once('dialog',lambda d:d.dismiss())
   p.get_by_role('button',name='Criar backup protegido').click();time.sleep(.5)
   assert ok1 and p.evaluate('__clk')==1,app;ok+=2;print('OK',app,'guia e backup protegido')
   c.close()
  assert not errs,errs;b.close()
finally: srv.terminate()
print(f'RESUMO: {ok} verificações aprovadas')
