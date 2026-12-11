# beta.8 — visual limpo: ferramentas em grade com folha, lista vazia amigável, filtros compactos, botão flutuante e Hub compacto.
import json, subprocess, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent;CFG=json.loads((ROOT/'atlas.config.json').read_text())
import os
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8771;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
def open_app(b,file):
 c=b.new_context(viewport={'width':390,'height':844});p=c.new_page();p.on('pageerror',lambda e:errors.append(file+': '+str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/'+file)
 if file!='index.html':
  p.wait_for_selector('#atlas-overlay h1')
  for cb in p.locator('#atlas-overlay input[type=checkbox]').all():cb.check()
  p.get_by_role('button',name='Concordo e quero continuar').click()
 for _ in range(50):
  if p.evaluate("typeof polish==='undefined'&&!!document.getElementById('atlas-menu-btn')"):break
  time.sleep(.1)
 bt=p.locator('#atlas-overlay button',has_text='Começar')
 if bt.count() and bt.is_visible():bt.click()
 return c,p
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  for prod in [x for x in CFG['products'] if x['id'] not in ('hub','autonomo')]:
   c,p=open_app(b,prod['file']);i=prod['id']
   n=p.locator('#atlas-tools .atlas-tbtn').count();vis=p.locator('#atlas-tools .atlas-tbtn:visible').count()
   check(n>=4 and vis==min(6,n),f'{i}: ferramentas em grade, até 6 visíveis ({n} no total)')
   check(p.locator('#atlas-tools>details:visible').count()==0,f'{i}: painéis antigos fora da página principal')
   if n>6:p.click('.atlas-tall');check(p.locator('#atlas-tools .atlas-tbtn:visible').count()==n,f'{i}: ver todas as ferramentas')
   first=p.locator('#atlas-tools .atlas-tbtn').first;name=first.inner_text().strip();first.click()
   check(p.locator('#atlas-sheet').is_visible() and p.inner_text('#atlas-sheet-h')==p.evaluate("document.querySelector('#atlas-sheet-body>details>summary').textContent.trim()"),f'{i}: ferramenta abre em folha ({name})')
   check(p.evaluate("document.querySelector('#atlas-sheet-body>details').open"),f'{i}: conteúdo da ferramenta aberto na folha')
   p.keyboard.press('Escape');check(p.locator('#atlas-sheet').is_hidden() and p.evaluate("!!document.querySelector('#atlas-tools>details')&&!document.querySelector('#atlas-sheet-body>details')"),f'{i}: fechar devolve a ferramenta ao lugar')
   check(p.locator('#atlas-empty').is_visible() and p.locator('#filters').is_hidden(),f'{i}: lista vazia mostra convite e esconde filtros')
   check(p.locator('main>p.notice:visible').count()==0 and 'versão beta' in p.inner_text('body>footer'),f'{i}: aviso movido para o rodapé')
   p.locator('#atlas-empty .atlas-empty-b').click();check(p.evaluate("$('dialog')?.open===true||document.querySelector('dialog[open]')!==null"),f'{i}: botão do convite abre o cadastro')
   p.keyboard.press('Escape')
   p.evaluate("mutate(s=>{let r={id:'vis1',status:'pending'};for(const [k,l,t,a] of C.fields)r[k]=t==='money'?1000:t==='number'?(a||1):t==='date'?today():t==='select'?a[0]:'Teste';if(C.kind==='study'){r.due=today();r.interval=0}s.rows.push(r)})")
   p.wait_for_timeout(100)
   check(p.locator('#atlas-empty').is_hidden() and p.locator('#query').is_visible() and p.locator('#filterCategory').is_hidden(),f'{i}: com registros, busca visível e filtros recolhidos')
   p.click('.atlas-ftoggle');check(p.locator('#filterCategory').is_visible(),f'{i}: botão Filtros mostra as opções')
   p.evaluate('scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(250)
   check(p.locator('#atlas-fab').is_visible(),f'{i}: botão flutuante aparece ao rolar')
   p.click('#atlas-fab');check(p.evaluate("document.querySelector('dialog[open]')!==null"),f'{i}: botão flutuante abre o cadastro');p.keyboard.press('Escape')
   p.evaluate('scrollTo(0,0)');p.wait_for_timeout(250);check(p.locator('#atlas-fab').is_hidden(),f'{i}: botão flutuante some no topo')
   check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{i}: sem rolagem lateral')
   if i=='vida':
    p.on('dialog',lambda d:d.accept());p.click('#all');p.locator('[data-a="remove"][data-id="vis1"]').click();p.wait_for_selector('#atlas-snack:not([hidden])')
    check(p.evaluate("!state.rows.some(r=>r.id==='vis1')") and 'Registro excluído' in p.inner_text('#atlas-snack'),'vida: aviso de exclusão com desfazer')
    p.click('#atlas-snack button');check(p.evaluate("state.rows.some(r=>r.id==='vis1')") and p.locator('#atlas-snack').is_hidden(),'vida: desfazer devolve o registro')
   c.close()
  c,p=open_app(b,'autonomo.html')
  check('0.9' not in p.inner_text('header'),'autônomo: cabeçalho sem número de versão de piloto')
  check(p.evaluate("document.getElementById('atlas-menu-btn').closest('header')!==null"),'autônomo: menu no cabeçalho, sem cobrir botões')
  check(p.locator('#atlas-tools .atlas-tbtn').count()>=4,'autônomo: ferramentas em grade');c.close()
  c,p=open_app(b,'index.html')
  check(p.locator('article.atlas-happ').count()==9,'Hub: 9 aplicativos em lista compacta')
  t=p.inner_text('main');check('Piloto' not in t and 'Simulação local' not in t and 'versão 0.9' not in t and 'Baixar HTML' not in t,'Hub: sem rótulos de piloto')
  p.locator('article.atlas-happ',has_text='vida.ia').locator('.atlas-hfav').click();check(p.locator('article.atlas-happ',has_text='vida.ia').locator('.atlas-hfav').inner_text()=='★','Hub: favoritar com estrela')
  with c.expect_page() if False else p.expect_navigation():p.locator('article.atlas-happ',has_text='finanças.ia').click(position={'x':120,'y':20})
  check(p.url.endswith('financas.html'),'Hub: tocar no cartão abre o app');c.close()
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
finally:srv.kill()
print(f'RESUMO: {ok} verificações aprovadas')
