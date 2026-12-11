# Testes da camada ATLAS (cofre, LGPD, convite) em origem local real http://127.0.0.1, Chromium.
# Executar após: python3 tools/build_web.py --repo exemplo/atlas-apps
import functools,http.server,threading,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
CFG=json.loads((ROOT/'atlas.config.json').read_text())
INFO=json.loads((ROOT/'build-web/build-info.json').read_text())
import os
CHROME=os.environ.get('ATLAS_CHROMIUM') or None
class Q(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(ROOT)));threading.Thread(target=srv.serve_forever,daemon=True).start()
B=f'http://127.0.0.1:{srv.server_address[1]}/'
PASS='Cofre-Teste-2026';SECRET='SEGREDO-XYZ-53'
errors=[];ok=0
def check(cond,label):
 global ok
 assert cond,label;ok+=1;print('OK',label)
def ctx_new(b):
 c=b.new_context(viewport={'width':390,'height':844});c.route('**/probe.html',lambda r:r.fulfill(body='<html><body></body></html>',content_type='text/html'));return c
def page(c,path):
 p=c.new_page();p.on('pageerror',lambda e:errors.append(path+': '+str(e)));p.set_default_timeout(15000);p.goto(B+path);return p
def raw(c):
 p=c.new_page();p.goto(B+'probe.html');d=p.evaluate('JSON.stringify(Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])))');p.close();return json.loads(d)
def wait_js(p,expr,timeout=15):
 import time;end=time.time()+timeout
 while time.time()<end:
  try:
   if p.evaluate("()=>{try{return !!("+expr+")}catch(e){return false}}"):return
  except Exception:pass
  time.sleep(0.1)
 raise AssertionError('tempo esgotado: '+expr)
def consent(p):
 p.wait_for_selector('#atlas-overlay h1');p.get_by_role('button',name='Concordo e quero continuar').click()
 assert 'Marque todas' in p.inner_text('#atlas-overlay')
 for cb in p.locator('#atlas-overlay input[type=checkbox]').all():cb.check()
 p.get_by_role('button',name='Concordo e quero continuar').click()
def create(p,pw=PASS):
 p.fill('#atlas-new',pw);p.fill('#atlas-new2',pw);p.get_by_role('button',name='Criar senha e entrar').click()
def unlock(p,pw=PASS):
 p.wait_for_selector('#atlas-pass');p.fill('#atlas-pass',pw);p.click('#atlas-go')
MARK={'autonomo':f"mutate(s=>{{s.profile.name='{SECRET}'}})"}
GET={'autonomo':'state.profile.name'}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
 for prod in [p for p in CFG['products'] if p['vault']]:
  c=ctx_new(b);path='site/web/'+prod['file'];p=page(c,path)
  check(p.evaluate("typeof mutate==='undefined'"),f"{prod['id']}: app não executa antes do consentimento e da senha")
  consent(p)
  if prod.get('sensitive'):check(raw(c).get('atlas.lgpd.consent.'+prod['id']) and 'c-health' in raw(c)['atlas.lgpd.consent.'+prod['id']],'saúde: consentimento específico de dados sensíveis registrado')
  p.fill('#atlas-new','12345678');p.fill('#atlas-new2','12345678');p.get_by_role('button',name='Criar senha e entrar').click();check('previsível' in p.inner_text('#atlas-overlay'),f"{prod['id']}: senha fraca recusada")
  create(p);wait_js(p,"typeof mutate==='function'")
  check(p.locator('#atlas-overlay').is_hidden() and p.locator('#atlas-menu-btn').is_visible(),f"{prod['id']}: app aberto após criar senha, menu visível")
  p.evaluate(MARK.get(prod['id'],f"mutate(s=>{{s.marker53='{SECRET}'}})"));p.evaluate('atlasShell.flush()')
  r=raw(c);vk='atlas.vault.v1.'+prod['id']
  check(vk in r and SECRET not in json.dumps(r) and not any(any(k.startswith(x) for x in prod['keys']) for k in r),f"{prod['id']}: armazenamento só contém o cofre cifrado, sem texto legível")
  check(json.loads(r[vk])['iter']==310000 and len(json.loads(r[vk])['iv'])==16,f"{prod['id']}: formato do cofre (PBKDF2 310 mil, IV 96 bits)")
  p.reload();unlock(p,'senha-errada-1');wait_js(p,"document.querySelector('#atlas-overlay .atlas-msg.error').textContent.includes('incorreta')")
  check(p.evaluate("typeof mutate==='undefined'"),f"{prod['id']}: senha errada não abre os dados")
  p.fill('#atlas-pass',PASS);p.click('#atlas-go');wait_js(p,"typeof mutate==='function'")
  check(p.evaluate(GET.get(prod['id'],'state.marker53'))==SECRET,f"{prod['id']}: dados recuperados após reabrir com a senha certa")
  check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f"{prod['id']}: largura 390 sem rolagem lateral")
  c.close()
 # finanças: rede bloqueada, backup, troca de senha, tentativas, auto-bloqueio, apagar
 c=ctx_new(b);p=page(c,'site/web/financas.html');consent(p);create(p);wait_js(p,"typeof mutate==='function'")
 r=p.evaluate("fetch('https://example.com/coleta?x=1').then(()=>'enviou',e=>'bloqueado')");check(r=='bloqueado','CSP impede envio de dados para a internet')
 p.locator('summary',has_text='Dados e backup').click()
 with p.expect_download() as dl:p.click('#backup')
 check(dl.value.suggested_filename.endswith('.json'),'exportação de backup continua funcionando')
 p.click('#atlas-menu-btn');p.get_by_role('button',name='Alterar senha').click();p.fill('#atlas-old',PASS);p.fill('#atlas-new','Nova-Senha-2026');p.fill('#atlas-new2','Nova-Senha-2026');p.get_by_role('button',name='Salvar nova senha').click();p.wait_for_selector('#atlas-overlay',state='hidden');p.evaluate('atlasShell.flush()')
 p.reload();unlock(p,PASS);wait_js(p,"document.querySelector('#atlas-overlay .atlas-msg.error')?.textContent.includes('incorreta')");p.fill('#atlas-pass','Nova-Senha-2026');p.click('#atlas-go');wait_js(p,"typeof mutate==='function'");check(True,'troca de senha: antiga recusada, nova aceita')
 p.evaluate("atlasShell.onPause();const n=Date.now;Date.now=()=>n()+4*60*1000");p.evaluate('atlasShell.onResume()');p.wait_for_selector('#atlas-pass');check(True,'bloqueio automático após 3 min em segundo plano')
 for i in range(5):p.fill('#atlas-pass',f'errada-{i}');p.click('#atlas-go');wait_js(p,f"!document.querySelector('#atlas-go').disabled")
 p.fill('#atlas-pass','Nova-Senha-2026');p.click('#atlas-go');p.wait_for_timeout(300);check('Aguarde' in p.inner_text('#atlas-overlay') and p.evaluate("typeof mutate==='undefined'"),'5 tentativas erradas bloqueiam novas tentativas temporariamente')
 p.on('dialog',lambda d:d.accept('APAGAR') if d.type=='prompt' else d.accept());p.locator('summary',has_text='Esqueci a senha').click();p.get_by_role('button',name='Apagar dados e recomeçar').click();p.wait_for_selector('text=Antes de começar')
 check(not any(k.startswith('atlas.') and 'financas' in k or k.startswith('atlas.piloto.01.money') for k in raw(c)),'apagar dados remove cofre, consentimento e tentativas')
 c.close()
 # migração de dados anteriores (versão sem cofre, mesma origem)
 c=ctx_new(b);p=page(c,'web/financas.html');p.evaluate(f"mutate(s=>s.rows.push({{id:'m1',title:'{SECRET}',type:'Despesa',category:'Outros',date:'2026-01-02',amount:1000,status:'pending'}}))");p.close()
 check(SECRET in json.dumps(raw(c)),'pré-condição: dado antigo em texto legível')
 p=page(c,'site/web/financas.html');consent(p);check('dados anteriores' in p.inner_text('#atlas-overlay'),'aviso de migração exibido');create(p);wait_js(p,"typeof mutate==='function'")
 check(p.evaluate(f"state.rows.some(r=>r.title==='{SECRET}')") and SECRET not in json.dumps(raw(c)),'migração: dado preservado e texto legível removido');c.close()
 # Hub: sem senha, convite pelo WhatsApp
 c=ctx_new(b);p=page(c,'site/web/index.html');p.wait_for_selector('#atlas-menu-btn');check(p.locator('#atlas-overlay').count()==0 or p.locator('#atlas-overlay').is_hidden(),'Hub abre sem senha (não guarda dados pessoais)')
 p.click('#atlas-menu-btn');p.get_by_role('button',name='Convidar pelo WhatsApp').click();p.fill('#atlas-inv-name','Régis')
 t=p.input_value('#atlas-inv-text');check('Régis te convidou' in t and INFO['siteUrl']+'#financas' in t and 'Baixe aqui (Android)' in t,'mensagem de convite com nome, apps e link de download')
 p.uncheck('#inv-casa');check('casa.ia' not in p.input_value('#atlas-inv-text'),'seleção de apps altera a mensagem')
 c.route('https://wa.me/**',lambda r:r.fulfill(body='ok',content_type='text/plain'))
 with c.expect_page() as np:p.get_by_role('button',name='Abrir no WhatsApp').click()
 np.value.wait_for_load_state();u=np.value.url;from urllib.parse import unquote;check(u.startswith('https://wa.me/?text=') and 'Régis te convidou' in unquote(u),'abre o WhatsApp com a mensagem para o usuário revisar e enviar')
 p.get_by_role('button',name='Fechar').click();p.click('#atlas-menu-btn');p.get_by_role('button',name='Privacidade e termos').click();fr=p.frame_locator('iframe.atlas-doc');check('atlas.ecossistema@gmail.com' in fr.locator('body').inner_text() and 'Atlas.ia' in fr.locator('body').inner_text(),'política com controlador e contato dentro do app')
 c.close()
 # página de download
 c=ctx_new(b);p=page(c,'site/index.html');hrefs=p.eval_on_selector_all('a[download]','a=>a.map(x=>x.href)')
 check(len(hrefs)==10 and all(re.fullmatch(re.escape(INFO['apkBase'])+r'atlas-[a-z]+\.apk',h) for h in hrefs),'site: 10 links de APK no padrão da release')
 check('Convidar pelo WhatsApp' in p.inner_text('body') and 'instale apps desconhecidos'.split()[0] in p.inner_text('body'),'site: convite e instruções de instalação');c.close()
 b.close()
srv.shutdown()
assert not errors,errors
print(f'RESUMO: {ok} verificações aprovadas, sem erros JS')
