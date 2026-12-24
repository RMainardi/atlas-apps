# beta.10 — dez rodadas em todos os apps: lista por período, deslizar, desfazer ao concluir, busca com realce,
# lista longa em partes, tamanho do texto, lembrete de cópia, saudação, modo escuro e Hub com recentes.
import json, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent;CFG=json.loads((ROOT/'atlas.config.json').read_text())
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8772;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
SEED="""(n=>mutate(s=>{const off=[-2,0,0,1,3,5,9,-1,2,0,20,0];for(let i=0;i<n;i++){let r={id:'s'+i,status:i%12==11?'done':'pending'};for(const [k,l,t,a] of C.fields)r[k]=t==='money'?1000*(i+1):t==='number'?(a||1):t==='date'?shift(today(),off[i%12]):t==='select'?a[i%a.length]:'Item '+(i<10?'0':'')+i+' conta';if(C.kind==='study'){r.due=today();r.interval=0}s.rows.push(r)}}))"""
def wait_ready(p):
 for _ in range(80):
  if p.evaluate("!!document.getElementById('atlas-menu-btn')"):break
  time.sleep(.1)
 bt=p.locator('#atlas-overlay button',has_text='Começar')
 if bt.count() and bt.is_visible():bt.click()
def open_app(b,file,dark=False):
 c=b.new_context(viewport={'width':390,'height':844},color_scheme='dark' if dark else 'light');p=c.new_page();p.on('pageerror',lambda e:errors.append(file+': '+str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/'+file)
 if file!='index.html':
  p.wait_for_selector('#atlas-overlay h1')
  for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
  p.get_by_role('button',name='Concordo e quero continuar').click()
 wait_ready(p);return c,p
def reload(p):
 p.evaluate('atlasShell.flush&&atlasShell.flush()');time.sleep(.4);p.reload();wait_ready(p)
def parte(p,aba,sub):
 # RUN by MR: chega ao bloco como uma pessoa faria, pela barra de baixo e pelas partes da tela
 if p.locator('#nav90').count():p.click(f'#nav90 [data-t90={aba}]');p.click(f'.se101 [data-s101="{aba}.{sub}"]')
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  apps=[x for x in CFG['products'] if x['id'] not in ('hub','autonomo')]
  for prod in apps:
   i=prod['id'];c,p=open_app(b,prod['file'])
   check(p.locator('#atlas-greet').is_visible() and p.inner_text('#atlas-greet').split('!')[0] in ('Bom dia','Boa tarde','Boa noite'),f'{i}: R8 saudação com resumo do dia')
   parte(p,'voce','reg');p.evaluate(SEED+'(12)');p.click('#all');p.wait_for_timeout(100)
   kind=p.evaluate('C.kind')
   if kind!='study' and p.evaluate("C.fields.some(f=>f[2]==='date')"):
    hs=p.locator('#rows>.atlas-group').all_inner_texts();check(len(hs)>=2 and all('·' in h for h in hs),f'{i}: R1 lista agrupada por período ({", ".join(h.split(" ·")[0] for h in hs[:4])})')
   if i=='saude':check(p.locator('#atlas-bk').is_hidden(),f'{i}: R7 o lembrete de cópia não ocupa a parte Registros')  # ele fica em Hoje e em Perfil
   parte(p,'voce','perfil')
   check(p.locator('#atlas-bk').is_visible(),f'{i}: R7 lembrete de cópia de segurança com 12 registros')
   p.locator('#atlas-bk .atlas-bk-no').click();check(p.locator('#atlas-bk').count()==0,f'{i}: R7 “Depois” esconde o lembrete')
   reload(p);check(p.locator('#atlas-bk').count()==0,f'{i}: R7 lembrete adiado continua escondido')
   parte(p,'voce','reg');p.click('#all')
   # R4 busca
   p.fill('#query','Item 03');p.wait_for_timeout(150)
   check(p.locator('#rows mark.atlas-mark').count()>=1 and 'resultado' in p.inner_text('#atlas-qcount'),f'{i}: R4 busca realça o termo e mostra a contagem')
   p.click('.atlas-qx');p.wait_for_timeout(100);check(p.input_value('#query')=='' and p.locator('#rows mark.atlas-mark').count()==0,f'{i}: R4 limpar busca')
   # R3 concluir com desfazer
   tick=p.locator('#rows article:not(.atlas-done) .atlas-tick').first
   if tick.count():
    rid=tick.get_attribute('data-id');tick.click();p.wait_for_selector('#atlas-snack:not([hidden])')
    check('Concluído' in p.inner_text('#atlas-snack') and p.evaluate(f"state.rows.find(r=>r.id==='{rid}').status")!='pending',f'{i}: R3 concluir mostra aviso')
    p.click('#atlas-snack button');check(p.evaluate(f"state.rows.find(r=>r.id==='{rid}').status")=='pending',f'{i}: R3 desfazer conclusão')
    # R2 deslizar para a direita conclui
    a=p.locator('#rows article:not(.atlas-done)').first;rid=a.locator('.atlas-tick').get_attribute('data-id');a.scroll_into_view_if_needed();box=a.bounding_box()
    p.evaluate("""([x,y])=>{const t=document.elementFromPoint(x,y),o={bubbles:true,pointerType:'touch',isPrimary:true,pointerId:7};t.dispatchEvent(new PointerEvent('pointerdown',{...o,clientX:x,clientY:y}));for(let k=1;k<=10;k++)t.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:x+k*14,clientY:y}));t.dispatchEvent(new PointerEvent('pointerup',{...o,clientX:x+140,clientY:y}))}""",[box['x']+box['width']*0.6,box['y']+18])
    check(p.evaluate(f"state.rows.find(r=>r.id==='{rid}').status")!='pending',f'{i}: R2 deslizar para a direita conclui')
   a=p.locator('#rows article.atlas-rc').first;a.scroll_into_view_if_needed();box=a.bounding_box()
   p.evaluate("""([x,y])=>{const t=document.elementFromPoint(x,y),o={bubbles:true,pointerType:'touch',isPrimary:true,pointerId:8};t.dispatchEvent(new PointerEvent('pointerdown',{...o,clientX:x,clientY:y}));for(let k=1;k<=10;k++)t.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:x-k*14,clientY:y}));t.dispatchEvent(new PointerEvent('pointerup',{...o,clientX:x-140,clientY:y}))}""",[box['x']+box['width']*0.5,box['y']+18])
   check(p.locator('#atlas-acts').is_visible(),f'{i}: R2 deslizar para a esquerda abre as ações');p.keyboard.press('Escape')
   # R5 lista longa
   p.evaluate("mutate(s=>{s.rows=[]})");p.evaluate(SEED+'(55)');p.click('#all');p.wait_for_timeout(150)
   vis=p.locator('#rows>article.card:visible').count();check(vis==40 and '15' in p.inner_text('#atlas-more'),f'{i}: R5 mostra 40 registros e “Mostrar mais (15)”')
   p.click('#atlas-more');check(p.locator('#rows>article.card:visible').count()==55 and p.locator('#atlas-more').is_hidden(),f'{i}: R5 mostrar mais exibe o restante')
   # R6 tamanho do texto
   p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Tamanho do texto').click();p.locator('#atlas-overlay button',has_text='Grande').click()
   check(p.evaluate("document.documentElement.classList.contains('atlas-fs1')"),f'{i}: R6 texto grande aplicado')
   p.locator('#atlas-overlay button',has_text='Voltar').click();p.locator('#atlas-overlay button',has_text='Fechar').click()
   reload(p);check(p.evaluate("document.documentElement.classList.contains('atlas-fs1')") and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),f'{i}: R6 tamanho salvo e sem rolagem lateral')
   c.close()
  # R7: backup registra a data
  c,p=open_app(b,'foco.html');p.evaluate(SEED+'(12)');reload(p);check(p.locator('#atlas-bk').is_visible(),'foco: R7 lembrete aparece de novo em outro aparelho/sessão')
  p.on('download',lambda d:None);p.evaluate("document.getElementById('backup').click()");p.wait_for_timeout(200)
  check(p.locator('#atlas-bk').count()==0,'foco: R7 exportar esconde o lembrete');reload(p);check(p.locator('#atlas-bk').count()==0,'foco: R7 data da cópia lembrada após reabrir')
  p.on('dialog',lambda d:d.accept('APAGAR'));p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Meus dados').click();p.locator('#atlas-overlay .atlas-danger').click();p.wait_for_timeout(1200)
  p.wait_for_selector('#atlas-overlay h1');p.goto(B+'atlas.config.json');check(p.evaluate("localStorage.getItem('atlas.prefs.v1.foco')") is None and p.evaluate("Object.keys(localStorage).some(k=>k.endsWith('.foco'))")==False,'foco: apagar dados também remove as preferências');c.close()
  # R9 modo escuro
  for prod in CFG['products']:
   c,p=open_app(b,prod['file'],True)
   if prod['id'] not in ('hub','autonomo'):parte(p,'voce','reg');p.evaluate(SEED+'(6)');p.click('#all')
   bg=p.evaluate("(()=>{const e=document.querySelector('.atlas-tbtn,.atlas-happ');return e?getComputedStyle(e).backgroundColor:''})()")
   check(p.evaluate('document.documentElement.scrollWidth<=innerWidth') and bg not in ('rgb(255, 255, 255)',),f"{prod['id']}: R9 modo escuro sem elementos brancos estourados")
   c.close()
  # R10 Hub com recentes e acessibilidade
  c,p=open_app(b,'index.html')
  with p.expect_navigation():p.locator('article.atlas-happ',has_text='RUN by MR').locator('.atlas-hopen').click()
  p.goto(B+'site/web/index.html');wait_ready(p)
  with p.expect_navigation():p.locator('article.atlas-happ',has_text='foco.ia').locator('.atlas-hopen').click()
  p.goto(B+'site/web/index.html');wait_ready(p)
  ch=p.locator('.atlas-recent .atlas-recent-c').all_inner_texts();check(ch[:2]==['foco.ia','RUN by MR'],'Hub: R10 “Continuar” com os apps abertos por último')
  check(p.locator('.atlas-recent-c').first.get_attribute('href').endswith('foco.html'),'Hub: R10 atalho leva ao app')
  css=(ROOT/'shell'/'atlas-shell.css').read_text();check('prefers-reduced-motion' in css and ':focus-visible' in css,'R10 movimento reduzido e foco visível pelo teclado')
  c.close()
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
finally:srv.kill()
print(f'RESUMO: {ok} verificações aprovadas')
