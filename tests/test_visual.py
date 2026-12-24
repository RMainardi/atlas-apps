# beta.8 — visual limpo: ferramentas em grade com folha, lista vazia amigável, filtros compactos, botão flutuante e Hub compacto.
import json, subprocess, time, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent;CFG=json.loads((ROOT/'atlas.config.json').read_text())
import os
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8771;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
def parte(p,aba,sub):
 # RUN by MR: chega ao bloco como uma pessoa faria, pela barra de baixo e pelas partes da tela
 if p.locator('#nav90').count():p.click(f'#nav90 [data-t90={aba}]');p.click(f'.se101 [data-s101="{aba}.{sub}"]')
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
   parte(p,'treinos','ferr');n=p.locator('#atlas-tools .atlas-tbtn:not(.pf84off)').count();vis=p.locator('#atlas-tools .atlas-tbtn:visible').count()
   check(n>=4 and vis==min(6,n),f'{i}: ferramentas em grade, até 6 visíveis ({n} no total)')
   check(p.locator('#atlas-tools>details:visible').count()==0,f'{i}: painéis antigos fora da página principal')
   if n>6:p.click('.atlas-tall');check(p.locator('#atlas-tools .atlas-tbtn:visible').count()==n,f'{i}: ver todas as ferramentas')
   first=p.locator('#atlas-tools .atlas-tbtn').first;name=first.inner_text().strip();first.click()
   check(p.locator('#atlas-sheet').is_visible() and p.inner_text('#atlas-sheet-h')==p.evaluate("document.querySelector('#atlas-sheet-body>details>summary').textContent.trim()"),f'{i}: ferramenta abre em folha ({name})')
   check(p.evaluate("document.querySelector('#atlas-sheet-body>details').open"),f'{i}: conteúdo da ferramenta aberto na folha')
   p.keyboard.press('Escape');check(p.locator('#atlas-sheet').is_hidden() and p.evaluate("!!document.querySelector('#atlas-tools>details')&&!document.querySelector('#atlas-sheet-body>details')"),f'{i}: fechar devolve a ferramenta ao lugar')
   parte(p,'voce','reg');check(p.locator('#atlas-empty').is_visible() and p.locator('#filters').is_hidden(),f'{i}: lista vazia mostra convite e esconde filtros')
   check(p.locator('main>p.notice:visible').count()==0 and 'versão beta' in p.inner_text('body>footer'),f'{i}: aviso movido para o rodapé')
   p.locator('#atlas-empty .atlas-empty-b').click();check(p.evaluate("$('dialog')?.open===true||document.querySelector('dialog[open]')!==null"),f'{i}: botão do convite abre o cadastro')
   p.keyboard.press('Escape')
   p.evaluate("mutate(s=>{let r={id:'vis1',status:'pending'};for(const [k,l,t,a] of C.fields)r[k]=t==='money'?1000:t==='number'?(a||1):t==='date'?today():t==='select'?a[0]:'Teste';if(C.kind==='study'){r.due=today();r.interval=0}s.rows.push(r)})")
   p.wait_for_timeout(100)
   check(p.locator('#atlas-empty').is_hidden() and p.locator('#query').is_visible() and p.locator('#filterCategory').is_hidden(),f'{i}: com registros, busca visível e filtros recolhidos')
   p.click('.atlas-ftoggle');check(p.locator('#filterCategory').is_visible(),f'{i}: botão Filtros mostra as opções')
   p.evaluate('scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(250)
   if i=='saude':check(p.locator('#atlas-fab').is_hidden() and p.locator('#nav90 .rec90').is_visible() and p.locator('#nav90 button:visible').count()==5,f'{i}: a barra de baixo fica fixa ao rolar, no lugar do botão flutuante')
   else:
    check(p.locator('#atlas-fab').is_visible(),f'{i}: botão flutuante aparece ao rolar')
    p.click('#atlas-fab');check(p.evaluate("document.querySelector('dialog[open]')!==null"),f'{i}: botão flutuante abre o cadastro');p.keyboard.press('Escape')
    p.evaluate('scrollTo(0,0)');p.wait_for_timeout(250);check(p.locator('#atlas-fab').is_hidden(),f'{i}: botão flutuante some no topo')
   check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{i}: sem rolagem lateral')
   cards=p.evaluate("[...document.querySelectorAll('#rows>article')].map(a=>a.classList.contains('atlas-rc'))")
   check(cards and all(cards),f'{i}: cartões no novo formato')
   check(p.locator('#rows article .actions button:visible',has_text='Editar').count()==0 and p.locator('#rows article .atlas-dots').count()>=1,f'{i}: ações secundárias no menu ⋯')
   check(not p.evaluate("(()=>{let c=document.getElementById('rows').cloneNode(true);c.querySelectorAll('.atlas-sr,[hidden]').forEach(x=>x.remove());return /\\d{4}-\\d{2}-\\d{2}/.test(c.textContent)})()"),f'{i}: datas amigáveis, sem formato técnico')
   if i=='vida':
    p.on('dialog',lambda d:d.accept());p.click('#all');p.locator('#rows article',has_text='Teste').locator('.atlas-dots').click();p.locator('#atlas-acts .atlas-act',has_text='Excluir').click();p.wait_for_selector('#atlas-snack:not([hidden])')
    check(p.evaluate("!state.rows.some(r=>r.id==='vis1')") and 'Registro excluído' in p.inner_text('#atlas-snack'),'vida: aviso de exclusão com desfazer')
    p.click('#atlas-snack button');check(p.evaluate("state.rows.some(r=>r.id==='vis1')") and p.locator('#atlas-snack').is_hidden(),'vida: desfazer devolve o registro')
   c.close()
  c,p=open_app(b,'foco.html')
  p.evaluate("mutate(s=>{s.rows.push({id:'t1',title:'Pagar boleto',date:shift(today(),-2),priority:'Alta',status:'pending'},{id:'t2',title:'Ligar',date:shift(today(),1),priority:'Normal',status:'pending'})})");p.click('#all')
  a1=p.locator('#rows article',has_text='Pagar boleto');ch=a1.locator('.atlas-chipline').inner_text();check('Atrasada' in ch and 'Alta' in ch,'foco: tarefa atrasada e prioridade em destaque')
  ch=p.locator('#rows article',has_text='Ligar').locator('.atlas-chipline').inner_text();check('Amanhã' in ch and 'Normal' not in ch,'foco: “Amanhã” e sem prioridade normal repetida')
  a1.locator('.atlas-tick').click();check(p.evaluate("state.rows.find(r=>r.id==='t1').status")=='done','foco: concluir com um toque')
  p.locator('#rows article',has_text='Pagar boleto').locator('.atlas-dots').click();check(p.locator('#atlas-acts').is_visible() and p.locator('#atlas-acts .atlas-act',has_text='Duplicar').count()==1,'foco: menu ⋯ com as ações')
  p.locator('#atlas-acts .atlas-act',has_text='Duplicar').click()
  if p.evaluate("$('dialog').open"):p.click('#editor button.primary')
  check(p.evaluate("state.rows.filter(r=>r.title==='Pagar boleto').length")==2 and p.locator('#atlas-acts').is_hidden(),'foco: ação do menu executa e fecha');c.close()
  c,p=open_app(b,'financas.html')
  p.evaluate("mutate(s=>{s.rows.push({id:'m1',title:'Salário',type:'Receita',category:'Outros',date:today(),amount:500000,status:'pending'},{id:'m2',title:'Mercado',type:'Despesa',category:'Alimentação',date:today(),amount:32050,status:'pending'})})")
  check(p.locator('#rows article',has_text='Salário').locator('.atlas-amt.in').inner_text().startswith('+') and p.locator('#rows article',has_text='Mercado').locator('.atlas-amt.out').inner_text().startswith('−'),'finanças: valor em destaque, verde para receita e vermelho para despesa')
  check(all('Sem conta' not in x for x in p.locator('#rows .atlas-chipline').all_inner_texts()),'finanças: sem “Sem conta” repetido');c.close()
  c,p=open_app(b,'pessoal.html');t=p.content();check('simulação' not in t.lower().split('<script')[0] and 'Aprovar simulação' not in t,'pessoal: sem rótulo de simulação');c.close()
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
