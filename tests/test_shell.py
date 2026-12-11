# Testes da camada ATLAS 2.0 (criptografia sem senha, LGPD, convite, migrações) em origem local real, Chromium.
# Executar após: python3 tools/build_web.py --repo dono/repositorio
import functools,http.server,threading,json,re,os,time
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
CFG=json.loads((ROOT/'atlas.config.json').read_text())
INFO=json.loads((ROOT/'build-web/build-info.json').read_text())
CHROME=os.environ.get('ATLAS_CHROMIUM') or None
class Q(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(ROOT)));threading.Thread(target=srv.serve_forever,daemon=True).start()
B=f'http://127.0.0.1:{srv.server_address[1]}/'
SECRET='SEGREDO-XYZ-53';OLDPASS='Senha-Antiga-2026'
errors=[];ok=0
def check(cond,label):
 global ok
 assert cond,label;ok+=1;print('OK',label)
def wait_js(p,expr,timeout=15):
 end=time.time()+timeout
 while time.time()<end:
  try:
   if p.evaluate("()=>{try{return !!("+expr+")}catch(e){return false}}"):return
  except Exception:pass
  time.sleep(0.1)
 raise AssertionError('tempo esgotado: '+expr)
def ctx_new(b,native=False):
 c=b.new_context(viewport={'width':390,'height':844});c.route('**/probe.html',lambda r:r.fulfill(body='<html><body></body></html>',content_type='text/html'))
 if native:c.add_init_script("""window.__calls=[];window.AtlasNative={vaultKey:()=>'AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=',deviceLockAvailable:()=>true,deviceLockEnabled:()=>window.__lock===true,
  setDeviceLock:on=>{window.__calls.push(['lock',on]);window.__lock=on;setTimeout(()=>atlasShell.onDeviceLock(on),0)},saveFile:(n,m,d)=>window.__calls.push(['save',n,m,atob(d).slice(0,200)]),shareText:(t,w)=>window.__calls.push(['share',t,w]),print:()=>window.__calls.push(['print'])};""")
 return c
def page(c,path):
 p=c.new_page();p.on('pageerror',lambda e:errors.append(path+': '+str(e)));p.on('dialog',lambda d:d.accept('APAGAR') if d.type=='prompt' else d.accept());p.set_default_timeout(15000);p.goto(B+path);return p
def raw(c):
 p=c.new_page();p.goto(B+'probe.html');d=p.evaluate('JSON.stringify(Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])))');p.close();return json.loads(d)
def consent(p):
 p.wait_for_selector('#atlas-overlay h1');p.get_by_role('button',name='Concordo e quero continuar').click()
 assert 'Marque todas' in p.inner_text('#atlas-overlay')
 for cb in p.locator('#atlas-overlay input[type=checkbox]').all():cb.check()
 p.get_by_role('button',name='Concordo e quero continuar').click()
MARK={'autonomo':f"mutate(s=>{{s.profile.name='{SECRET}'}})"};GET={'autonomo':'state.profile.name'}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
 for prod in [p for p in CFG['products'] if p['vault']]:
  c=ctx_new(b);path='site/web/'+prod['file'];p=page(c,path)
  check(p.evaluate("typeof mutate==='undefined'"),f"{prod['id']}: app não executa antes do consentimento")
  consent(p);wait_js(p,"typeof mutate==='function'")
  check(p.locator('#atlas-pass').count()==0 and p.locator('#atlas-menu-btn').is_visible(),f"{prod['id']}: abre direto após o consentimento, sem senha")
  if prod.get('sensitive'):check('c-health' in raw(c)['atlas.lgpd.consent.'+prod['id']],'saúde: consentimento específico de dados sensíveis registrado')
  p.evaluate(MARK.get(prod['id'],f"mutate(s=>{{s.marker53='{SECRET}'}})"));p.evaluate('atlasShell.flush()')
  r=raw(c);vk='atlas.vault.v2.'+prod['id']
  check(vk in r and SECRET not in json.dumps(r) and not any(any(k.startswith(x) for x in prod['keys']) for k in r),f"{prod['id']}: armazenamento só contém dados cifrados")
  check(json.loads(r[vk])['kind']=='browser' and len(json.loads(r[vk])['iv'])==16,f"{prod['id']}: cofre v2 com chave do navegador e IV de 96 bits")
  p.reload();wait_js(p,"typeof mutate==='function'")
  check(p.evaluate(GET.get(prod['id'],'state.marker53'))==SECRET and p.locator('#atlas-pass').count()==0,f"{prod['id']}: reabre direto com os dados, sem pedir senha nem consentimento de novo")
  check(p.evaluate('document.documentElement.scrollWidth<=innerWidth'),f"{prod['id']}: largura 390 sem rolagem lateral")
  c.close()
 # finanças: rede bloqueada, backup, chave ausente, apagar dados
 c=ctx_new(b);p=page(c,'site/web/financas.html');consent(p);wait_js(p,"typeof mutate==='function'")
 r=p.evaluate("fetch('https://example.com/coleta?x=1').then(()=>'enviou',e=>'bloqueado')");check(r=='bloqueado','CSP impede envio de dados para a internet')
 p.locator('summary',has_text='Dados e backup').click()
 with p.expect_download() as dl:p.click('#backup')
 check(dl.value.suggested_filename.endswith('.json'),'exportação de backup continua funcionando')
 p.evaluate("mutate(s=>{s.marker53='x'})");p.evaluate('atlasShell.flush()')
 p.evaluate("new Promise(r=>{const q=indexedDB.open('atlas-keys',1);q.onsuccess=()=>{const t=q.result.transaction('keys','readwrite');t.objectStore('keys').delete('financas');t.oncomplete=r}})")
 p.reload();p.wait_for_selector('text=Não foi possível abrir os dados');check(p.evaluate("typeof mutate==='undefined'"),'chave ausente: dados não são abertos e o app oferece recomeçar')
 p.get_by_role('button',name='Apagar dados e recomeçar').click();p.wait_for_selector('text=Antes de começar')
 check(not any('financas' in k or k.startswith('atlas.piloto.01.money') for k in raw(c)),'apagar dados remove cofre e consentimento');c.close()
 # migração de dados sem cofre (versão anterior aos APKs)
 c=ctx_new(b);p=page(c,'web/financas.html');p.evaluate(f"mutate(s=>s.rows.push({{id:'m1',title:'{SECRET}',type:'Despesa',category:'Outros',date:'2026-01-02',amount:1000,status:'pending'}}))");plain=p.evaluate('localStorage.getItem(KEY)');p.close()
 p=page(c,'site/web/financas.html');consent(p);wait_js(p,"typeof mutate==='function'")
 check(p.evaluate(f"state.rows.some(r=>r.title==='{SECRET}')") and SECRET not in json.dumps(raw(c)),'migração de dados sem cofre: preservados e cifrados');c.close()
 # migração da beta.1 (cofre com senha)
 c=ctx_new(b);pr=c.new_page();pr.goto(B+'probe.html')
 pr.evaluate("""async ([pass,data])=>{const e=new TextEncoder(),b=u=>btoa(String.fromCharCode(...new Uint8Array(u)));const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
  const base=await crypto.subtle.importKey('raw',e.encode(pass),'PBKDF2',false,['deriveKey']);const k=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt,iterations:310000},base,{name:'AES-GCM',length:256},false,['encrypt']);
  const ct=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:e.encode('atlas-vault-v1|financas')},k,e.encode(JSON.stringify({'atlas.piloto.01.money':data})));
  localStorage.setItem('atlas.vault.v1.financas',JSON.stringify({v:1,app:'financas',kdf:'PBKDF2-SHA256',iter:310000,salt:b(salt),iv:b(iv),ct:b(ct),saved:new Date().toISOString()}))}""",[OLDPASS,plain]);pr.close()
 p=page(c,'site/web/financas.html');consent(p);p.wait_for_selector('#atlas-pass');check('Última vez com senha' in p.inner_text('#atlas-overlay'),'beta.1: pede a senha antiga uma única vez')
 p.fill('#atlas-pass','errada-123');p.click('#atlas-go');wait_js(p,"document.querySelector('#atlas-overlay .atlas-msg.error').textContent.includes('incorreta')");check(p.evaluate("typeof mutate==='undefined'"),'beta.1: senha errada não abre os dados')
 p.fill('#atlas-pass',OLDPASS);p.click('#atlas-go');wait_js(p,"typeof mutate==='function'")
 r=raw(c);check(p.evaluate(f"state.rows.some(r=>r.title==='{SECRET}')") and 'atlas.vault.v1.financas' not in r and 'atlas.vault.v2.financas' in r and SECRET not in json.dumps(r),'beta.1: dados convertidos para o novo cofre e cofre antigo removido')
 p.reload();wait_js(p,"typeof mutate==='function'");check(p.locator('#atlas-pass').count()==0,'beta.1: após a conversão, abre sem senha');c.close()
 # ponte nativa simulada (Android): chave do Keystore, desbloqueio pelo celular, salvar arquivo
 c=ctx_new(b,native=True);p=page(c,'site/web/saude.html');consent(p);wait_js(p,"typeof mutate==='function'")
 check(json.loads(raw(c)['atlas.vault.v2.saude'])['kind']=='native','Android: dados cifrados com a chave fornecida pelo Keystore')
 p.click('#atlas-menu-btn');p.get_by_role('button',name='Exigir digital/PIN do celular ao abrir').click();wait_js(p,"window.__calls.some(c=>c[0]==='lock'&&c[1]===true)")
 p.wait_for_selector('text=Desbloqueio com digital/PIN do celular: ligado');check(True,'Android: menu liga o desbloqueio pela digital/PIN e mostra o estado')
 p.get_by_role('button',name='Fechar').click()
 p.evaluate("(()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['{\"teste\":1}'],{type:'application/json'}));a.download='saude-backup.json';a.click()})()");wait_js(p,"window.__calls.some(c=>c[0]==='save')")
 s=p.evaluate("window.__calls.find(c=>c[0]==='save')");check(s[1]=='saude-backup.json' and s[3]=='{"teste":1}','Android: exportação entregue ao seletor de arquivos nativo');c.close()
 # Hub e convite
 c=ctx_new(b);p=page(c,'site/web/index.html');p.wait_for_selector('#atlas-menu-btn');check(p.locator('#atlas-overlay').count()==0 or p.locator('#atlas-overlay').is_hidden(),'Hub abre sem etapas extras')
 p.click('#atlas-menu-btn');p.get_by_role('button',name='Convidar pelo WhatsApp').click();p.fill('#atlas-inv-name','Régis')
 t=p.input_value('#atlas-inv-text');check('Régis te convidou' in t and INFO['siteUrl']+'#financas' in t and 'Baixe aqui (Android)' in t and 'senha' not in t,'mensagem de convite com nome, apps e link de download')
 p.uncheck('#inv-casa');check('casa.ia' not in p.input_value('#atlas-inv-text'),'seleção de apps altera a mensagem')
 c.route('https://wa.me/**',lambda r:r.fulfill(body='ok',content_type='text/plain'))
 with c.expect_page() as np:p.get_by_role('button',name='Abrir no WhatsApp').click()
 np.value.wait_for_load_state();u=np.value.url;check(u.startswith('https://wa.me/?text=') and 'Régis te convidou' in unquote(u),'abre o WhatsApp com a mensagem para revisar e enviar')
 p.get_by_role('button',name='Fechar').click();p.click('#atlas-menu-btn');p.get_by_role('button',name='Privacidade e termos').click();body=p.frame_locator('iframe.atlas-doc').locator('body').inner_text()
 check('atlas.ecossistema@gmail.com' in body and 'Android Keystore' in body and 'criada por você' not in body,'política atualizada (sem senha, Keystore) dentro do app');c.close()
 # página de download
 c=ctx_new(b);p=page(c,'site/index.html');hrefs=p.eval_on_selector_all('a[download]','a=>a.map(x=>x.href)')
 check(len(hrefs)==10 and all(re.fullmatch(re.escape(INFO['apkBase'])+r'atlas-[a-z]+\.apk',h) for h in hrefs),'site: 10 links de APK no padrão da release')
 txt=p.inner_text('body');check('Convidar pelo WhatsApp' in txt and 'crie sua senha' not in txt and 'Não é preciso criar conta nem senha' in txt,'site: instruções atualizadas, sem senha');c.close()
 b.close()
srv.shutdown()
assert not errors,errors
print(f'RESUMO: {ok} verificações aprovadas, sem erros JS')
