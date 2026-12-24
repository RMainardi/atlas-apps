# beta.14 — revisão de acessibilidade (frentes 019 e 004): rótulos, nomes de botões, alvos de toque, contraste (claro e escuro)
# com a tela vazia, com dados, na folha de ferramentas, no formulário e no menu de ações; navegação por teclado no Hub e nas folhas.
import json,os,subprocess,sys,time,collections
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent;CFG=json.loads((ROOT/'atlas.config.json').read_text());AUD=(ROOT/'tests/a11y_audit.js').read_text()
CHROME=os.environ.get('ATLAS_CHROMIUM') or None
ok=0;problems=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
def parte(p,aba,sub):
 # RUN by MR: chega ao bloco como uma pessoa faria, pela barra de baixo e pelas partes da tela
 if p.locator('#nav90').count():p.click(f'#nav90 [data-t90={aba}]');p.click(f'.se101 [data-s101="{aba}.{sub}"]')
srv=subprocess.Popen([sys.executable,'-m','http.server','8775','-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  for dark in (False,True):
   for prod in CFG['products']:
    c=b.new_context(viewport={'width':390,'height':844},color_scheme='dark' if dark else 'light');p=c.new_page();p.goto('http://127.0.0.1:8775/site/web/'+prod['file'])
    if prod['id']!='hub':
     p.wait_for_selector('#atlas-overlay h1')
     for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
     p.get_by_role('button',name='Concordo e quero continuar').click()
    for _ in range(50):
     if p.evaluate("!!document.getElementById('atlas-menu-btn')"):break
     time.sleep(.1)
    bt=p.locator('#atlas-overlay button',has_text='Começar')
    if bt.count() and bt.is_visible():bt.click()
    time.sleep(.3)
    r=p.evaluate(AUD)
    if prod['id'] not in ('hub','autonomo'):
     if prod['id']=='saude':
      for k in ['inicio.ativ','treinos.treinar','treinos.forca','treinos.desafios','voce.perfil','voce.evol']:parte(p,*k.split('.'));time.sleep(.5);r+=[[q,f'[{k}] '+v] for q,v in p.evaluate(AUD)]
     parte(p,'voce','reg');p.evaluate("mutate(s=>{const d=[-2,0,1,5];for(let i=0;i<4;i++){let r={id:'a'+i,status:i==3?'done':'pending'};for(const [k,l,t,a] of C.fields)r[k]=t==='money'?1990*(i+1):t==='number'?(a||1):t==='date'?shift(today(),d[i]):t==='select'?a[i%a.length]:'Registro '+i;if(C.kind==='study'){r.due=today();r.interval=0}s.rows.push(r)}})");p.click('#all');time.sleep(.2)
     r+=[[k,'[com dados] '+v] for k,v in p.evaluate(AUD)]
     parte(p,'treinos','ferr');p.locator('#atlas-tools .atlas-tbtn').first.click();time.sleep(.2);r+=[[k,'[folha] '+v] for k,v in p.evaluate(AUD)];p.keyboard.press('Escape')
     parte(p,'voce','reg');p.locator('#create:visible,#atlas-empty .atlas-empty-b:visible').first.click();time.sleep(.2);r+=[[k,'[formulário] '+v] for k,v in p.evaluate(AUD)];p.keyboard.press('Escape')
     p.locator('#rows .atlas-dots').first.click();time.sleep(.4);r+=[[k,'[ações] '+v] for k,v in p.evaluate(AUD)];p.keyboard.press('Escape')
    r=list(dict.fromkeys(tuple(x) for x in r));cnt=collections.Counter(x[0] for x in r)
    check(not r,('escuro ' if dark else 'claro ')+prod['id']+': sem problemas de acessibilidade '+json.dumps(r[:5],ensure_ascii=False))
    c.close()
  # teclado: Hub
  c=b.new_context(viewport={'width':390,'height':844});p=c.new_page();p.goto('http://127.0.0.1:8775/site/web/index.html');time.sleep(.6)
  bt=p.locator('#atlas-overlay button',has_text='Começar')
  if bt.count() and bt.is_visible():bt.click()
  found=False
  for i in range(60):
   p.keyboard.press('Tab');f=p.evaluate("document.activeElement.className+'|'+(document.activeElement.getAttribute('aria-label')||'')")
   if 'atlas-hopen' in f and 'finanças' in f:found=True;break
  check(found,'Hub: Tab chega ao cartão de cada app com nome acessível (ex.: “Abrir finanças.ia”)')
  check(p.evaluate("getComputedStyle(document.activeElement.closest('article')).outlineStyle")!='none','Hub: cartão em foco ganha contorno visível')
  with p.expect_navigation():p.keyboard.press('Enter')
  check(p.url.endswith('financas.html'),'Hub: Enter abre o app')
  c.close()
  # teclado: folha de ferramentas devolve o foco
  c=b.new_context(viewport={'width':390,'height':844});p=c.new_page();p.goto('http://127.0.0.1:8775/site/web/foco.html');p.wait_for_selector('#atlas-overlay h1')
  for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
  p.get_by_role('button',name='Concordo e quero continuar').click();time.sleep(1)
  bt=p.locator('#atlas-overlay button',has_text='Começar')
  if bt.count() and bt.is_visible():bt.click()
  t=p.locator('#atlas-tools .atlas-tbtn').first;t.focus();p.keyboard.press('Enter');time.sleep(.2)
  check(p.evaluate("document.activeElement.classList.contains('atlas-sheet-x')"),'folha: foco vai para o botão Fechar ao abrir')
  p.keyboard.press('Escape');time.sleep(.1)
  check(p.evaluate("document.activeElement.classList.contains('atlas-tbtn')"),'folha: Esc fecha e devolve o foco à ferramenta')
  check(p.evaluate("document.documentElement.lang")=='pt-BR','idioma da página declarado (pt-BR) para leitores de tela')
  c.close()
finally:srv.kill()
print(f'RESUMO: {ok} verificações aprovadas')
