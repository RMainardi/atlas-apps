# beta.11 — assinatura eletrônica no aparelho (gestão.ia, pessoal.ia, autônomo.ia) e página de conferência.
import json, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import sem_abertura  # noqa: F401
ROOT=Path(__file__).resolve().parent.parent
CHROME=os.environ.get('ATLAS_CHROMIUM') or None;PORT=8773;B=f'http://127.0.0.1:{PORT}/'
ok=0;errors=[]
def check(c,l):
 global ok
 assert c,l;ok+=1;print('OK',l)
def wait_ready(p):
 for _ in range(80):
  if p.evaluate("!!document.getElementById('atlas-menu-btn')"):break
  time.sleep(.1)
 bt=p.locator('#atlas-overlay button',has_text='Começar')
 if bt.count() and bt.is_visible():bt.click()
def open_app(ctx,file):
 p=ctx.new_page();p.on('pageerror',lambda e:errors.append(file+': '+str(e)));p.set_default_timeout(10000);p.goto(B+'site/web/'+file)
 p.wait_for_selector('#atlas-overlay h1')
 for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
 p.get_by_role('button',name='Concordo e quero continuar').click();wait_ready(p);return p
def wait_js(p,expr,ms=5000):
 for _ in range(ms//100):
  if p.evaluate(expr):return True
  time.sleep(.1)
 raise AssertionError('tempo esgotado: '+expr)
def draw(p):
 c=p.locator('#atlas-overlay canvas.atlas-pad');c.scroll_into_view_if_needed();b=c.bounding_box()
 p.mouse.move(b['x']+20,b['y']+b['height']*0.6);p.mouse.down()
 for k in range(1,12):p.mouse.move(b['x']+20+k*18,b['y']+b['height']*(0.6-0.3*(k%2)))
 p.mouse.up()
import re as _re
from collections import Counter as _C
_names=_re.findall(r'\bfunction ([A-Za-z0-9_$]+)\s*\(',(ROOT/'shell'/'atlas-shell.js').read_text(encoding='utf-8'))
check(not [n for n,c in _C(_names).items() if c>1],'shell sem funções com nome repetido (evita sobrescrever funções antigas)')
srv=subprocess.Popen([sys.executable,'-m','http.server',str(PORT),'-d',str(ROOT)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
  ctx=b.new_context(viewport={'width':390,'height':844},accept_downloads=True)
  p=open_app(ctx,'gestao.html')
  p.evaluate("mutate(s=>{let r={id:'g1',status:'pending'};for(const [k,l,t,a] of C.fields)r[k]=t==='money'?150000:t==='number'?(a||1):t==='date'?today():t==='select'?a[0]:'Conferência do estoque de dezembro';s.rows.push(r)})");p.click('#all')
  p.locator('#rows article',has_text='Conferência do estoque').locator('.atlas-dots').click()
  p.locator('#atlas-acts .atlas-act',has_text='Assinar documento').click()
  check(p.input_value('#atlas-s-tit')=='Conferência do estoque de dezembro' and 'Declaro estar de acordo' in p.input_value('#atlas-s-txt'),'gestão: assinar a partir do registro já preenche título e texto')
  check(p.evaluate("[...document.querySelectorAll('#atlas-s-tipo option')].map(o=>o.textContent)")[0]=='Termo de ciência e aceite','gestão: tipos de documento próprios do app')
  p.click('#atlas-s-go');check('nome completo' in p.inner_text('#atlas-overlay .atlas-msg'),'exige nome completo')
  p.fill('#atlas-s-nome','Maria da Silva Souza');p.click('#atlas-s-go');check('rubrica' in p.inner_text('#atlas-overlay .atlas-msg'),'exige a rubrica desenhada')
  draw(p);p.click('#atlas-s-go');check('aceite' in p.inner_text('#atlas-overlay .atlas-msg'),'exige o aceite do método eletrônico')
  p.check('#atlas-s-ac');p.click('#atlas-s-go');p.wait_for_selector('#atlas-overlay .atlas-code')
  code=p.inner_text('#atlas-overlay .atlas-code').replace('Código ','');check(len(code)==14 and code.count('-')==2,'documento assinado com código de conferência '+code)
  p.locator('#atlas-overlay button',has_text='Conferir agora').click();wait_js(p,"!!document.querySelector('#atlas-overlay .atlas-msg.ok')")
  check('íntegro' in p.inner_text('#atlas-overlay .atlas-msg.ok'),'conferência no próprio app')
  d=p.evaluate("JSON.parse(localStorage.getItem('atlas.assinaturas.v1')).at(-1)")
  check(d['assinante']['nome']=='Maria da Silva Souza' and d['documento']['registro']=='g1' and d['aceiteMetodo'].startswith('Declaro') and d['aparelho']['chavePublica']['crv']=='P-256','arquivo guarda nome, registro, aceite e chave pública')
  check(d['rubrica'].startswith('data:image/png;base64,') and len(d['hash'])==64 and d['assinadoEm'][-6] in '+-','rubrica, SHA-256 e data com fuso horário')
  p.evaluate("()=>{window.print=()=>{window.__pr=document.getElementById('atlas-print').innerText;window.__cls=document.body.className}}")
  p.locator('#atlas-overlay button',has_text='Salvar PDF').click();wait_js(p,'!!window.__pr')
  pr=p.evaluate('window.__pr');check('Maria da Silva Souza' in pr and code in pr and 'verificar.html' in pr and 'gov.br' in pr,'termo para PDF com rubrica, código, link de conferência e aviso')
  cls=p.evaluate('window.__cls');check('atlas-printing' in cls and 'atlas-locked' not in cls,'impressão mostra só o termo, mesmo com a janela aberta')
  check(p.locator('#atlas-overlay a.atlas-govlink').get_attribute('href')=='https://assinador.iti.br/','atalho para assinar também no gov.br')
  with p.expect_download() as dl:p.locator('#atlas-overlay button',has_text='Baixar arquivo').click()
  path=dl.value.path();sig=json.loads(Path(path).read_text());check(sig['codigo']==code,'baixa o arquivo de conferência (.json)')
  p.locator('#atlas-overlay button',has_text='Fechar').click();p.wait_for_timeout(150)
  check(p.locator('#rows article',has_text='Conferência do estoque').locator('.atlas-chip-sig').count()==1,'cartão mostra “✍️ Assinado”')
  p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Documentos assinados').click()
  check(p.locator('#atlas-overlay .atlas-sigitem').count()==1 and code in p.inner_text('#atlas-overlay .atlas-sigitem'),'lista de documentos assinados')
  p.locator('#atlas-overlay button',has_text='Fechar').click()
  p.wait_for_timeout(600);p.reload();wait_ready(p)
  check(p.evaluate("JSON.parse(localStorage.getItem('atlas.assinaturas.v1')||'[]').length")==1,'assinaturas guardadas no cofre cifrado e mantidas ao reabrir')
  # segunda assinatura usa a mesma chave do aparelho
  p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Assinar documento').click();p.fill('#atlas-s-tit','Ata da reunião');p.fill('#atlas-s-txt','Pauta: escala de janeiro.');p.fill('#atlas-s-nome','João Pereira');draw(p);p.check('#atlas-s-ac');p.click('#atlas-s-go');p.wait_for_selector('#atlas-overlay .atlas-code')
  l=p.evaluate("JSON.parse(localStorage.getItem('atlas.assinaturas.v1'))");check(len(l)==2 and l[0]['aparelho']['impressao']==l[1]['aparelho']['impressao'],'mesma chave do aparelho nas assinaturas seguintes')
  # página pública de conferência
  v=ctx.new_page();v.on('pageerror',lambda e:errors.append('verificar: '+str(e)));v.goto(B+'site/verificar.html')
  v.set_input_files('#file',path);v.wait_for_selector('#out .res');check('íntegro' in v.inner_text('#out .res') and 'Maria da Silva Souza' in v.inner_text('#out'),'site: confere o arquivo e mostra quem assinou')
  bad=dict(sig);bad['documento']=dict(sig['documento']);bad['documento']['texto']+=' (alterado)'
  v.locator('details summary').click();v.fill('#paste',json.dumps(bad));v.click('#go');v.wait_for_timeout(300);check('alterado' in v.inner_text('#out .res') and '✗' in v.inner_text('#out .res'),'site: detecta texto alterado')
  bad=dict(sig);bad['assinante']={'nome':'Outra Pessoa'};v.fill('#paste',json.dumps(bad));v.click('#go');v.wait_for_timeout(300);check('✗' in v.inner_text('#out .res'),'site: detecta troca do nome de quem assinou')
  bad=dict(sig);bad['assinadoEm']='2020-01-01T00:00:00-03:00';v.fill('#paste',json.dumps(bad));v.click('#go');v.wait_for_timeout(300);check('✗' in v.inner_text('#out .res'),'site: detecta data alterada')
  bad=dict(sig);bad['rubrica']=sig['rubrica'][:-8]+'AAAAAAA=';v.fill('#paste',json.dumps(bad));v.click('#go');v.wait_for_timeout(300);check('rubrica' in v.inner_text('#out .res'),'site: detecta rubrica trocada')
  bad=dict(sig);s=list(sig['assinatura']);s[10]='A' if s[10]!='A' else 'B';bad['assinatura']=''.join(s);v.fill('#paste',json.dumps(bad));v.click('#go');v.wait_for_timeout(300);check('não confere' in v.inner_text('#out .res'),'site: detecta lacre adulterado')
  v.fill('#paste','{"x":1}');v.click('#go');v.wait_for_timeout(200);check('não é uma assinatura' in v.inner_text('#out .res'),'site: recusa arquivo de outro tipo')
  check(not v.evaluate("performance.getEntriesByType('resource').some(e=>!e.name.startsWith(location.origin))"),'site: conferência sem enviar dados para fora')
  # apagar dados remove assinaturas e chave
  p.on('dialog',lambda d:d.accept('APAGAR'));p.locator('#atlas-overlay button',has_text='Fechar').click();p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Meus dados').click();p.locator('#atlas-overlay .atlas-danger').click();p.wait_for_timeout(1200)
  v.goto(B+'atlas.config.json');check(v.evaluate("new Promise(ok=>{const r=indexedDB.open('atlas-keys',1);r.onsuccess=()=>{const q=r.result.transaction('keys').objectStore('keys').get('sig.gestao');q.onsuccess=()=>ok(q.result===undefined)};r.onerror=()=>ok(true)})"),'apagar dados remove a chave de assinatura do aparelho')
  ctx.close()
  # outros apps
  ctx=b.new_context(viewport={'width':390,'height':844})
  p=open_app(ctx,'autonomo.html');p.click('#atlas-menu-btn');p.locator('#atlas-overlay button',has_text='Assinar documento').click()
  check('Recibo de pagamento' in p.evaluate("[...document.querySelectorAll('#atlas-s-tipo option')].map(o=>o.textContent).join('|')"),'autônomo: recibo e orçamento para o cliente assinar')
  p.select_option('#atlas-s-tipo','Recibo de pagamento');p.fill('#atlas-s-tit','Recibo — manicure');p.fill('#atlas-s-txt','Recebi R$ 60,00 referente a serviço de manicure.');p.fill('#atlas-s-nome','Ana Paula Lima');draw(p);p.check('#atlas-s-ac');p.click('#atlas-s-go');p.wait_for_selector('#atlas-overlay .atlas-code')
  check(True,'autônomo: cliente assina na tela do profissional')
  check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'),'autônomo: tela de assinatura sem rolagem lateral')
  p=open_app(ctx,'pessoal.html');p.click('#atlas-menu-btn');check(p.locator('#atlas-overlay button',has_text='Assinar documento').count()==1,'pessoal: assinatura disponível')
  p=open_app(ctx,'foco.html');p.click('#atlas-menu-btn');check(p.locator('#atlas-overlay button',has_text='Assinar documento').count()==0,'foco: sem assinatura (app pessoal)')
  check(not errors,'sem erros de JavaScript: '+'; '.join(errors))
finally:srv.kill()
print(f'RESUMO: {ok} verificações aprovadas')
