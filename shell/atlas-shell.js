/* ATLAS shell 1.0 — cofre criptografado, consentimento LGPD, convite e ponte nativa.
   Os dados do app ficam em memória enquanto aberto; no armazenamento só existe o cofre cifrado
   (AES-GCM 256, chave derivada da senha com PBKDF2-SHA-256). Sem rede, sem servidor. */
(function(){
'use strict';
const CFG=JSON.parse(document.getElementById('atlas-config').textContent);
const P=CFG.product, real=window.localStorage, enc=new TextEncoder(), dec=new TextDecoder();
const VAULT='atlas.vault.v1.'+P.id, FAIL='atlas.vault.fail.'+P.id, CONSENT='atlas.lgpd.consent.'+P.id;
const ITER=310000, LOCK_AFTER_MS=3*60*1000, native=window.AtlasNative||null;
const mem=new Map();let key=null,salt=null,dirty=false,saving=null,hiddenAt=0,unlocked=false;
const $=s=>document.querySelector(s), el=(tag,attrs={},...kids)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attrs)){if(k==='text')e.textContent=v;else if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else e.setAttribute(k,v)}for(const k of kids)e.append(k);return e};
const b64=u=>{let s='';const a=new Uint8Array(u);for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}, unb64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
document.documentElement.style.setProperty('--atlas-brand',P.color);

/* ---------- criptografia ---------- */
async function derive(pass,saltBytes){const base=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey']);return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:saltBytes,iterations:ITER},base,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])}
const AAD=enc.encode('atlas-vault-v1|'+P.id);
async function seal(obj){const iv=crypto.getRandomValues(new Uint8Array(12));const ct=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:AAD},key,enc.encode(JSON.stringify(obj)));return {v:1,app:P.id,kdf:'PBKDF2-SHA256',iter:ITER,salt:b64(salt),iv:b64(iv),ct:b64(ct),saved:new Date().toISOString()}}
async function open(rec,pass){if(!rec||rec.v!==1||rec.app!==P.id)throw Error('Cofre incompatível com este aplicativo.');const s=unb64(rec.salt),k=await derive(pass,s);let pt;try{pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(rec.iv),additionalData:AAD},k,unb64(rec.ct))}catch{throw Error('Senha incorreta.')}return {k,s,data:JSON.parse(dec.decode(pt))}}
function persist(){if(!P.vault||!key)return Promise.resolve();dirty=true;if(saving)return saving;saving=(async()=>{try{while(dirty){dirty=false;const rec=await seal(Object.fromEntries(mem));real.setItem(VAULT,JSON.stringify(rec))}banner('')}catch(e){banner('Atenção: não foi possível gravar os dados com segurança ('+(e.message||e)+'). Exporte um backup agora.')}finally{saving=null}})();return saving}
window.atlasShell={flush:()=>saving||Promise.resolve(),onPause:()=>{hiddenAt=Date.now();persist()},onResume:checkAutoLock,version:'1.0'};

/* ---------- armazenamento em memória exposto ao app ---------- */
const shim={getItem:k=>mem.has(String(k))?mem.get(String(k)):null,setItem:(k,v)=>{mem.set(String(k),String(v));persist()},removeItem:k=>{if(mem.delete(String(k)))persist()},clear:()=>{mem.clear();persist()},key:i=>[...mem.keys()][i]??null,get length(){return mem.size}};

/* ---------- interface do shell ---------- */
function overlay(title,...content){let o=$('#atlas-overlay');if(!o){o=el('div',{id:'atlas-overlay',role:'dialog','aria-modal':'true','aria-labelledby':'atlas-ov-title'});document.body.append(o)}o.replaceChildren(el('div',{class:'atlas-panel'},el('div',{class:'atlas-brand',text:P.name}),el('h1',{id:'atlas-ov-title',text:title}),...content));o.hidden=false;document.body.classList.add('atlas-locked');const f=o.querySelector('input,button');if(f)f.focus({preventScroll:true});return o}
function closeOverlay(){const o=$('#atlas-overlay');if(o)o.hidden=true;document.body.classList.remove('atlas-locked')}
function msg(text,kind='error'){return el('p',{class:'atlas-msg '+kind,role:kind==='error'?'alert':'status',text})}
function banner(t){let b=$('#atlas-banner');if(!t){if(b)b.remove();return}if(!b){b=el('div',{id:'atlas-banner',role:'alert'});document.body.prepend(b)}b.textContent=t}
function field(id,label,type='password',attrs={}){return [el('label',{for:id,text:label}),el('input',Object.assign({id,type,autocomplete:type==='password'?'off':'on'},attrs))]}
const WEAK=['12345678','123456789','1234567890','87654321','11111111','00000000','senha123','password','abcdefgh','qwertyui','atlas123'];
function checkNew(p,c){if(p.length<8)throw Error('Use pelo menos 8 caracteres.');if(WEAK.includes(p.toLowerCase())||/^(.)\1+$/.test(p))throw Error('Senha muito previsível. Escolha outra.');if(p!==c)throw Error('As senhas não coincidem.')}

/* ---------- consentimento LGPD ---------- */
function needsConsent(){try{const c=JSON.parse(real.getItem(CONSENT)||'null');return !c||c.policy!==CFG.policyVersion}catch{return true}}
function consentScreen(next){
 const checks=[['c-policy','Li e aceito a Política de Privacidade e os Termos de Uso.'],['c-age','Tenho 18 anos ou mais.']];
 if(P.sensitive)checks.push(['c-health','Consinto, de forma específica e destacada, com o tratamento dos meus dados de saúde e atividade física exclusivamente neste aparelho, para meu registro pessoal (LGPD, art. 11, I).']);
 if(P.thirdParty)checks.push(['c-third','Ao cadastrar dados de clientes, sou responsável por informá-los e por ter base legal para esse uso, inclusive ao enviar mensagens por WhatsApp.']);
 const box=el('div',{class:'atlas-checks'},...checks.map(([id,t])=>el('div',{class:'atlas-check'},el('input',{type:'checkbox',id}),el('label',{for:id,text:t}))));
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 overlay('Antes de começar',
  el('p',{text:'Seus dados ficam somente neste aparelho, protegidos por uma senha que só você conhece. O '+P.name+' não tem servidor, não envia seus dados pela internet, não exibe anúncios e não usa rastreadores.'}),
  el('p',{text:'Controlador: '+CFG.controller+' · Contato: '+CFG.privacyEmail}),
  el('p',{},el('button',{type:'button',class:'atlas-link',text:'Ler a Política de Privacidade e os Termos de Uso',onclick:()=>privacyView(()=>consentScreen(next))})),
  box,err,
  el('button',{class:'atlas-primary',type:'button',text:'Concordo e quero continuar',onclick:()=>{if(checks.some(([id])=>!document.getElementById(id).checked)){err.textContent='Marque todas as confirmações para continuar.';return}real.setItem(CONSENT,JSON.stringify({policy:CFG.policyVersion,date:new Date().toISOString(),items:checks.map(c=>c[0])}));next()}}));
}

/* ---------- criar, abrir e trocar senha ---------- */
function ownedKey(k){return P.keys.some(p=>k===p||k.startsWith(p))}
function createScreen(){
 const legacy=[];for(let i=0;i<real.length;i++){const k=real.key(i);if(k&&ownedKey(k))legacy.push(k)}
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 overlay('Crie sua senha',
  el('p',{text:'Ela protege os dados deste aplicativo neste aparelho. Não existe recuperação: se esquecer a senha, os dados não poderão ser abertos. Guarde-a em local seguro e exporte backups com frequência.'}),
  ...(legacy.length?[el('p',{class:'atlas-msg info',text:'Encontramos dados anteriores deste aplicativo. Eles serão protegidos com a nova senha.'})]:[]),
  ...field('atlas-new','Nova senha (mínimo 8 caracteres)','password',{minlength:'8',maxlength:'128'}),...field('atlas-new2','Repita a senha','password',{maxlength:'128'}),err,
  el('button',{class:'atlas-primary',type:'button',text:'Criar senha e entrar',onclick:async e=>{const b=e.currentTarget;try{const p=$('#atlas-new').value;checkNew(p,$('#atlas-new2').value);b.disabled=true;b.textContent='Protegendo…';salt=crypto.getRandomValues(new Uint8Array(16));key=await derive(p,salt);for(const k of legacy)mem.set(k,real.getItem(k));await persist();if(!real.getItem(VAULT))throw Error('Falha ao gravar o cofre.');for(const k of legacy)real.removeItem(k);start()}catch(x){err.textContent=x.message;b.disabled=false;b.textContent='Criar senha e entrar'}}}));
}
function failState(){try{return JSON.parse(real.getItem(FAIL)||'{"n":0,"until":0}')}catch{return {n:0,until:0}}}
function unlockScreen(){
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 const go=async e=>{const b=$('#atlas-go');const f=failState();if(Date.now()<f.until){err.textContent='Muitas tentativas. Aguarde '+Math.ceil((f.until-Date.now())/1000)+' s.';return}b.disabled=true;b.textContent='Abrindo…';try{const r=await open(JSON.parse(real.getItem(VAULT)),$('#atlas-pass').value);key=r.k;salt=r.s;mem.clear();for(const [k,v] of Object.entries(r.data))mem.set(k,String(v));real.removeItem(FAIL);start()}catch(x){const n=f.n+1;real.setItem(FAIL,JSON.stringify({n,until:n>=5?Date.now()+Math.min(900,30*2**(n-5))*1000:0}));err.textContent=x.message+(n>=5?' Novas tentativas bloqueadas por alguns instantes.':'');b.disabled=false;b.textContent='Entrar';$('#atlas-pass').select()}};
 overlay('Digite sua senha',...field('atlas-pass','Senha','password',{maxlength:'128'}),err,el('button',{id:'atlas-go',class:'atlas-primary',type:'button',text:'Entrar',onclick:go}),
  el('details',{class:'atlas-forgot'},el('summary',{text:'Esqueci a senha'}),el('p',{text:'Por segurança, não há como recuperar a senha. Você pode apagar os dados deste aplicativo e começar de novo, depois restaurar um backup exportado anteriormente.'}),el('button',{type:'button',class:'atlas-danger',text:'Apagar dados e recomeçar',onclick:eraseFlow})));
 $('#atlas-pass').addEventListener('keydown',e=>{if(e.key==='Enter')go()});
}
function changePassScreen(){
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 overlay('Alterar senha',...field('atlas-old','Senha atual'),...field('atlas-new','Nova senha (mínimo 8 caracteres)','password',{maxlength:'128'}),...field('atlas-new2','Repita a nova senha','password',{maxlength:'128'}),err,
  el('button',{class:'atlas-primary',type:'button',text:'Salvar nova senha',onclick:async e=>{const b=e.currentTarget;try{const p=$('#atlas-new').value;checkNew(p,$('#atlas-new2').value);b.disabled=true;await saving;await open(JSON.parse(real.getItem(VAULT)),$('#atlas-old').value);const s=crypto.getRandomValues(new Uint8Array(16)),k=await derive(p,s);salt=s;key=k;await persist();closeOverlay();toast('Senha alterada.')}catch(x){err.textContent=x.message;b.disabled=false}}}),
  el('button',{type:'button',text:'Cancelar',onclick:closeOverlay}));
}
function eraseFlow(){const t=prompt('Isto apaga TODOS os dados do '+P.name+' neste aparelho e não pode ser desfeito. Para confirmar, digite APAGAR');if(t===null)return;if(t.trim().toUpperCase()!=='APAGAR'){alert('Nada foi apagado.');return}for(const k of [VAULT,FAIL,CONSENT])real.removeItem(k);const own=[];for(let i=0;i<real.length;i++){const k=real.key(i);if(k&&ownedKey(k))own.push(k)}own.forEach(k=>real.removeItem(k));mem.clear();key=null;location.reload()}
function lockNow(){(saving||Promise.resolve()).then(()=>location.reload())}
function checkAutoLock(){if(P.vault&&unlocked&&hiddenAt&&Date.now()-hiddenAt>LOCK_AFTER_MS)lockNow();hiddenAt=0}
document.addEventListener('visibilitychange',()=>{if(document.hidden){hiddenAt=Date.now();persist()}else checkAutoLock()});
window.addEventListener('storage',e=>{if(e.key===VAULT&&unlocked)lockNow()});

/* ---------- convite por WhatsApp ---------- */
function siteUrl(){return CFG.siteUrl||''}
function inviteText(ids,who){const base=siteUrl(),list=CFG.products.filter(p=>ids.includes(p.id));const head=(who?who.trim().slice(0,40)+' te convidou para':'Te convido a')+' experimentar '+(list.length===1?'o '+list[0].name:'os apps do ATLAS')+' — gratuito e com os dados guardados só no seu celular, protegidos por senha.';const lines=list.map(p=>'• '+p.name+': '+p.short+(base?' → '+base+'#'+p.id:''));return [head,'',...lines,'',base?'Baixe aqui (Android): '+base:'Peça o arquivo de instalação a quem te convidou.','Na instalação, o Android pode pedir para permitir apps desta fonte. É uma versão de teste (beta).'].join('\n')}
function share(text,whatsapp){if(native&&native.shareText){native.shareText(text,!!whatsapp);return}if(whatsapp){window.open('https://wa.me/?text='+encodeURIComponent(text),'_blank','noopener');return}if(navigator.share)navigator.share({text}).catch(()=>{});else navigator.clipboard?.writeText(text).then(()=>toast('Mensagem copiada.'))}
function inviteScreen(){
 const box=el('div',{class:'atlas-checks'},...CFG.products.filter(p=>p.id!=='hub').map(p=>el('div',{class:'atlas-check'},el('input',{type:'checkbox',id:'inv-'+p.id,value:p.id,...(p.id===P.id||P.id==='hub'?{checked:''}:{})}),el('label',{for:'inv-'+p.id,text:p.name+' — '+p.short}))));
 const preview=el('textarea',{id:'atlas-inv-text',rows:'9',readonly:''});const ids=()=>[...box.querySelectorAll('input:checked')].map(i=>i.value);
 const upd=()=>{preview.value=inviteText(ids(),$('#atlas-inv-name').value)};box.addEventListener('change',upd);
 overlay('Convidar pelo WhatsApp',el('p',{text:'Escolha os apps e revise a mensagem. Você decide para quem enviar no WhatsApp; nada é enviado automaticamente e seus dados não vão na mensagem.'}),box,...field('atlas-inv-name','Seu nome na mensagem (opcional)','text',{maxlength:'40'}),el('label',{for:'atlas-inv-text',text:'Mensagem'}),preview,
  el('button',{class:'atlas-primary',type:'button',text:'Abrir no WhatsApp',onclick:()=>{if(!ids().length){toast('Escolha ao menos um app.');return}share(preview.value,true)}}),
  el('button',{type:'button',text:'Outras formas de compartilhar',onclick:()=>{if(ids().length)share(preview.value,false)}}),el('button',{type:'button',text:'Fechar',onclick:closeOverlay}));
 $('#atlas-inv-name').addEventListener('input',upd);upd();
}

/* ---------- menu ---------- */
function toast(t){let x=$('#atlas-toast');if(!x){x=el('div',{id:'atlas-toast',role:'status'});document.body.append(x)}x.textContent=t;x.hidden=false;clearTimeout(x._t);x._t=setTimeout(()=>x.hidden=true,3000)}
function menu(){
 const items=[['Convidar pelo WhatsApp',inviteScreen],...(P.vault?[['Bloquear agora',lockNow],['Alterar senha',changePassScreen]]:[]),['Privacidade e termos',()=>privacyView(menu)],...(P.vault?[['Meus dados (exportar ou apagar)',dataScreen]]:[])];
 overlay('Menu',...items.map(([t,f])=>el('button',{type:'button',class:'atlas-menu-item',text:t,onclick:f})),el('button',{type:'button',text:'Fechar',onclick:closeOverlay}),el('p',{class:'atlas-small',text:P.name+' · versão '+CFG.versionName+' · teste beta'}));
}
function privacyView(back){overlay('Privacidade e termos',el('iframe',{src:'privacidade.html',title:'Política de Privacidade e Termos de Uso',class:'atlas-doc'}),el('button',{type:'button',class:'atlas-primary',text:'Voltar',onclick:back}))}
function dataScreen(){overlay('Meus dados',el('p',{text:'Exportar: use a opção de backup do próprio aplicativo (seção “Dados e backup” ou “Exportar”). Prefira o backup protegido por senha. O arquivo fica com você.'}),el('p',{text:'Apagar: remove todos os dados deste aplicativo neste aparelho, inclusive a senha e o consentimento. Desinstalar o app também apaga tudo.'}),el('p',{text:'Dúvidas sobre privacidade: '+CFG.privacyEmail}),el('button',{type:'button',class:'atlas-danger',text:'Apagar todos os dados',onclick:eraseFlow}),el('button',{type:'button',text:'Voltar',onclick:menu}))}
function menuButton(){if($('#atlas-menu-btn'))return;document.body.append(el('button',{id:'atlas-menu-btn',type:'button','aria-label':'Menu ATLAS: convidar, privacidade e segurança',text:'☰',onclick:menu}))}

/* ---------- ponte nativa: arquivos e impressão ---------- */
if(native){
 const sendBlob=(href,name)=>fetch(href).then(r=>r.blob()).then(b=>b.arrayBuffer().then(a=>native.saveFile(name||'arquivo',b.type||'application/octet-stream',b64(a)))).catch(e=>toast('Não foi possível salvar: '+e.message));
 const orig=HTMLAnchorElement.prototype.click;
 HTMLAnchorElement.prototype.click=function(){if(this.hasAttribute('download')&&/^(blob|data):/.test(this.href)){sendBlob(this.href,this.getAttribute('download')||this.download);return}return orig.call(this)};
 document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[download]');if(a&&/^(blob|data):/.test(a.href)){e.preventDefault();sendBlob(a.href,a.getAttribute('download'))}},true);
 if(native.print)window.print=()=>native.print();
}

/* ---------- inicialização ---------- */
function runApp(){document.querySelectorAll('script[type="text/atlas-app"]').forEach(old=>{const s=document.createElement('script');s.textContent=old.textContent;old.replaceWith(s)})}
function start(){unlocked=true;closeOverlay();runApp();menuButton()}
function boot(){
 if(!window.isSecureContext||!crypto.subtle){overlay('Ambiente não seguro',msg('Este aplicativo precisa ser aberto pelo app instalado ou por um endereço https. Os dados não foram abertos.'));return}
 if(P.vault)Object.defineProperty(window,'localStorage',{value:shim,configurable:true});
 const after=()=>{if(!P.vault){start();return}real.getItem(VAULT)?unlockScreen():createScreen()};
 if(P.vault&&needsConsent())consentScreen(after);else after();
}
document.body.classList.add('atlas-locked');boot();
})();
