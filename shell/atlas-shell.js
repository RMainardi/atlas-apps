/* ATLAS shell 2.0 — criptografia automática, consentimento LGPD, convite e ponte nativa.
   Sem senha para abrir: os dados do app ficam cifrados (AES-GCM 256) com uma chave guardada pelo sistema:
   no Android, protegida pelo Android Keystore; no navegador, chave não exportável no IndexedDB.
   Opcional no Android: exigir digital/PIN do celular para abrir. Sem rede, sem servidor. */
(function(){
'use strict';
const CFG=JSON.parse(document.getElementById('atlas-config').textContent);
const P=CFG.product, real=window.localStorage, enc=new TextEncoder(), dec=new TextDecoder();
const V1='atlas.vault.v1.'+P.id, V2='atlas.vault.v2.'+P.id, FAIL='atlas.vault.fail.'+P.id, CONSENT='atlas.lgpd.consent.'+P.id;
const native=window.AtlasNative||null, KIND=native&&native.vaultKey?'native':'browser';
const mem=new Map();let key=null,dirty=false,saving=null,started=false;
const $=s=>document.querySelector(s), el=(tag,attrs={},...kids)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attrs)){if(k==='text')e.textContent=v;else if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else e.setAttribute(k,v)}for(const k of kids)e.append(k);return e};
const b64=u=>{let s='';const a=new Uint8Array(u);for(let i=0;i<a.length;i+=0x8000)s+=String.fromCharCode.apply(null,a.subarray(i,i+0x8000));return btoa(s)}, unb64=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
document.documentElement.style.setProperty('--atlas-brand',P.color);

/* ---------- chave do aparelho ---------- */
function idb(){return new Promise((ok,no)=>{const r=indexedDB.open('atlas-keys',1);r.onupgradeneeded=()=>r.result.createObjectStore('keys');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function idbGet(k){const db=await idb();return new Promise((ok,no)=>{const r=db.transaction('keys').objectStore('keys').get(k);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function idbPut(k,v){const db=await idb();return new Promise((ok,no)=>{const t=db.transaction('keys','readwrite');t.objectStore('keys').put(v,k);t.oncomplete=()=>ok();t.onerror=()=>no(t.error)})}
async function idbDel(k){const db=await idb();return new Promise(ok=>{const t=db.transaction('keys','readwrite');t.objectStore('keys').delete(k);t.oncomplete=()=>ok();t.onerror=()=>ok()})}
async function deviceKey(create){
 if(KIND==='native'){const raw=native.vaultKey();if(!raw)throw Error('A chave de proteção do Android não está disponível.');return crypto.subtle.importKey('raw',unb64(raw),{name:'AES-GCM'},false,['encrypt','decrypt'])}
 let k=await idbGet(P.id);if(k)return k;if(!create)throw Error('A chave de proteção deste navegador não foi encontrada.');
 k=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);await idbPut(P.id,k);return k}

/* ---------- cofre ---------- */
const AAD2=enc.encode('atlas-vault-v2|'+P.id), AAD1=enc.encode('atlas-vault-v1|'+P.id);
async function seal(obj){const iv=crypto.getRandomValues(new Uint8Array(12));const ct=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:AAD2},key,enc.encode(JSON.stringify(obj)));return {v:2,app:P.id,kind:KIND,iv:b64(iv),ct:b64(ct),saved:new Date().toISOString()}}
async function openV2(rec,k){if(!rec||rec.v!==2||rec.app!==P.id)throw Error('Dados incompatíveis com este aplicativo.');try{return JSON.parse(dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(rec.iv),additionalData:AAD2},k,unb64(rec.ct))))}catch{throw Error('Não foi possível abrir os dados protegidos deste aparelho.')}}
async function openV1(rec,pass){if(!rec||rec.v!==1||rec.app!==P.id)throw Error('Dados incompatíveis com este aplicativo.');const base=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey']);const k=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:unb64(rec.salt),iterations:rec.iter||310000},base,{name:'AES-GCM',length:256},false,['decrypt']);try{return JSON.parse(dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(rec.iv),additionalData:AAD1},k,unb64(rec.ct))))}catch{throw Error('Senha incorreta.')}}
function persist(){if(!P.vault||!key)return Promise.resolve();dirty=true;if(saving)return saving;saving=(async()=>{try{while(dirty){dirty=false;real.setItem(V2,JSON.stringify(await seal(Object.fromEntries(mem))))}banner('');pushReminders()}catch(e){banner('Atenção: não foi possível gravar os dados com segurança ('+(e.message||e)+'). Exporte um backup agora.')}finally{saving=null}})();return saving}
window.atlasShell={flush:()=>persist(),onPause:()=>persist(),onResume:()=>{},onDeviceLock:on=>{toast(on?'Desbloqueio pelo celular ligado.':'Desbloqueio pelo celular desligado.');if($('#atlas-overlay')&&!$('#atlas-overlay').hidden)menu()},version:'2.0'};
document.addEventListener('visibilitychange',()=>{if(document.hidden)persist()});
window.addEventListener('pagehide',()=>persist());

/* ---------- armazenamento em memória exposto ao app ---------- */
const shim={getItem:k=>mem.has(String(k))?mem.get(String(k)):null,setItem:(k,v)=>{mem.set(String(k),String(v));persist()},removeItem:k=>{if(mem.delete(String(k)))persist()},clear:()=>{mem.clear();persist()},key:i=>[...mem.keys()][i]??null,get length(){return mem.size}};

/* ---------- interface ---------- */
function overlay(title,...content){let o=$('#atlas-overlay');if(!o){o=el('div',{id:'atlas-overlay',role:'dialog','aria-modal':'true','aria-labelledby':'atlas-ov-title'});document.body.append(o)}o.replaceChildren(el('div',{class:'atlas-panel'},el('div',{class:'atlas-brand',text:P.name}),el('h1',{id:'atlas-ov-title',text:title}),...content));o.hidden=false;document.body.classList.add('atlas-locked');const f=o.querySelector('input,button');if(f)f.focus({preventScroll:true});return o}
function closeOverlay(){const o=$('#atlas-overlay');if(o)o.hidden=true;document.body.classList.remove('atlas-locked')}
function banner(t){let b=$('#atlas-banner');if(!t){if(b)b.remove();return}if(!b){b=el('div',{id:'atlas-banner',role:'alert'});document.body.prepend(b)}b.textContent=t}
function toast(t){let x=$('#atlas-toast');if(!x){x=el('div',{id:'atlas-toast',role:'status'});document.body.append(x)}x.textContent=t;x.hidden=false;clearTimeout(x._t);x._t=setTimeout(()=>x.hidden=true,3000)}
function field(id,label,type='password',attrs={}){return [el('label',{for:id,text:label}),el('input',Object.assign({id,type,autocomplete:'off'},attrs))]}
function privacyView(back){overlay('Privacidade e termos',el('iframe',{src:'privacidade.html',title:'Política de Privacidade e Termos de Uso',class:'atlas-doc'}),el('button',{type:'button',class:'atlas-primary',text:'Voltar',onclick:back}))}

/* ---------- consentimento LGPD ---------- */
function needsConsent(){try{const c=JSON.parse(real.getItem(CONSENT)||'null');return !c||c.policy!==CFG.policyVersion}catch{return true}}
function consentScreen(next){
 const checks=[['c-policy','Li e aceito a Política de Privacidade e os Termos de Uso.'],['c-age','Tenho 18 anos ou mais.']];
 if(P.sensitive)checks.push(['c-health','Consinto, de forma específica e destacada, com o tratamento dos meus dados de saúde e atividade física exclusivamente neste aparelho, para meu registro pessoal (LGPD, art. 11, I).']);
 if(P.thirdParty)checks.push(['c-third','Ao cadastrar dados de clientes, sou responsável por informá-los e por ter base legal para esse uso, inclusive ao enviar mensagens por WhatsApp.']);
 const box=el('div',{class:'atlas-checks'},...checks.map(([id,t])=>el('div',{class:'atlas-check'},el('input',{type:'checkbox',id}),el('label',{for:id,text:t}))));
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 overlay('Antes de começar',
  el('p',{text:'Seus dados ficam somente neste aparelho e são guardados de forma cifrada, sem precisar de senha. O '+P.name+' não tem servidor, não envia seus dados pela internet, não exibe anúncios e não usa rastreadores.'}),
  el('p',{text:'Controlador: '+CFG.controller+' · Contato: '+CFG.privacyEmail}),
  el('p',{},el('button',{type:'button',class:'atlas-link',text:'Ler a Política de Privacidade e os Termos de Uso',onclick:()=>privacyView(()=>consentScreen(next))})),
  box,err,
  el('button',{class:'atlas-primary',type:'button',text:'Concordo e quero continuar',onclick:()=>{if(checks.some(([id])=>!document.getElementById(id).checked)){err.textContent='Marque todas as confirmações para continuar.';return}real.setItem(CONSENT,JSON.stringify({policy:CFG.policyVersion,date:new Date().toISOString(),items:checks.map(c=>c[0])}));next()}}));
}

/* ---------- abrir dados ---------- */
function ownedKey(k){return P.keys.some(p=>k===p||k.startsWith(p))}
function ownedPlain(){const a=[];for(let i=0;i<real.length;i++){const k=real.key(i);if(k&&ownedKey(k))a.push(k)}return a}
async function openVault(){
 try{
  if(real.getItem(V1)){legacyScreen();return}
  const rec=real.getItem(V2);
  if(rec){key=await deviceKey(false);const data=await openV2(JSON.parse(rec),key);mem.clear();for(const [k,v] of Object.entries(data))mem.set(k,String(v))}
  else{key=await deviceKey(true);const legacy=ownedPlain();for(const k of legacy)mem.set(k,real.getItem(k));await persist();if(!real.getItem(V2))throw Error('Falha ao gravar os dados protegidos.');for(const k of legacy)real.removeItem(k)}
  start();
 }catch(e){errorScreen(e.message||String(e))}
}
function errorScreen(text){overlay('Não foi possível abrir os dados',el('p',{class:'atlas-msg error',role:'alert',text}),el('p',{text:'Isso pode acontecer se os dados do navegador ou do sistema foram limpos parcialmente. Se você tem um backup exportado, pode apagar os dados deste aplicativo, começar de novo e restaurá-lo.'}),el('button',{type:'button',class:'atlas-primary',text:'Tentar novamente',onclick:()=>location.reload()}),el('button',{type:'button',class:'atlas-danger',text:'Apagar dados e recomeçar',onclick:eraseFlow}))}
function failState(){try{return JSON.parse(real.getItem(FAIL)||'{"n":0,"until":0}')}catch{return {n:0,until:0}}}
function legacyScreen(){
 const err=el('p',{class:'atlas-msg error',role:'alert'});
 const go=async()=>{const b=$('#atlas-go'),f=failState();if(Date.now()<f.until){err.textContent='Muitas tentativas. Aguarde '+Math.ceil((f.until-Date.now())/1000)+' s.';return}b.disabled=true;b.textContent='Convertendo…';try{const data=await openV1(JSON.parse(real.getItem(V1)),$('#atlas-pass').value);key=await deviceKey(true);mem.clear();for(const [k,v] of Object.entries(data))mem.set(k,String(v));await persist();if(!real.getItem(V2))throw Error('Falha ao gravar os dados protegidos.');real.removeItem(V1);real.removeItem(FAIL);start();toast('Pronto! A partir de agora o app abre sem senha.')}catch(x){const n=f.n+1;real.setItem(FAIL,JSON.stringify({n,until:n>=5?Date.now()+Math.min(900,30*2**(n-5))*1000:0}));err.textContent=x.message+(n>=5?' Novas tentativas bloqueadas por alguns instantes.':'');b.disabled=false;b.textContent='Continuar';$('#atlas-pass').select()}};
 overlay('Última vez com senha',el('p',{text:'Esta versão não usa mais senha: seus dados passam a ser protegidos automaticamente pelo aparelho. Digite a senha que você criou uma única vez para converter os dados.'}),...field('atlas-pass','Senha atual','password',{maxlength:'128'}),err,el('button',{id:'atlas-go',class:'atlas-primary',type:'button',text:'Continuar',onclick:go}),
  el('details',{class:'atlas-forgot'},el('summary',{text:'Esqueci a senha'}),el('p',{text:'Sem a senha, os dados antigos não podem ser abertos. Você pode apagá-los e começar de novo, depois restaurar um backup exportado anteriormente.'}),el('button',{type:'button',class:'atlas-danger',text:'Apagar dados e recomeçar',onclick:eraseFlow})));
 $('#atlas-pass').addEventListener('keydown',e=>{if(e.key==='Enter')go()});
}
async function eraseFlow(){const t=prompt('Isto apaga TODOS os dados do '+P.name+' neste aparelho e não pode ser desfeito. Para confirmar, digite APAGAR');if(t===null)return;if(t.trim().toUpperCase()!=='APAGAR'){alert('Nada foi apagado.');return}for(const k of [V1,V2,FAIL,CONSENT,WELCOME,REM,PREF,...ownedPlain()])real.removeItem(k);mem.clear();key=null;try{if(canRemind)native.setReminders('[]')}catch{}if(KIND==='browser')await idbDel(P.id);location.reload()}

/* ---------- convite por WhatsApp ---------- */
function inviteText(ids,who){const base=CFG.siteUrl||'',list=CFG.products.filter(p=>ids.includes(p.id));const head=(who?who.trim().slice(0,40)+' te convidou para':'Te convido a')+' experimentar '+(list.length===1?'o '+list[0].name:'os apps do ATLAS')+' — gratuito, sem cadastro e com os dados guardados só no seu celular, de forma protegida.';const lines=list.map(p=>'• '+p.name+': '+p.short+(base?' → '+base+'#'+p.id:''));return [head,'',...lines,'',base?'Baixe aqui (Android): '+base:'Peça o arquivo de instalação a quem te convidou.','Na instalação, o Android pode pedir para permitir apps desta fonte. É uma versão de teste (beta).'].join('\n')}
function share(text,whatsapp){if(native&&native.shareText){native.shareText(text,!!whatsapp);return}if(whatsapp){window.open('https://wa.me/?text='+encodeURIComponent(text),'_blank','noopener');return}if(navigator.share)navigator.share({text}).catch(()=>{});else navigator.clipboard?.writeText(text).then(()=>toast('Mensagem copiada.'))}
function inviteScreen(){
 const box=el('div',{class:'atlas-checks'},...CFG.products.filter(p=>p.id!=='hub').map(p=>el('div',{class:'atlas-check'},el('input',{type:'checkbox',id:'inv-'+p.id,value:p.id,...(p.id===P.id||P.id==='hub'?{checked:''}:{})}),el('label',{for:'inv-'+p.id,text:p.name+' — '+p.short}))));
 const preview=el('textarea',{id:'atlas-inv-text',rows:'9',readonly:''}),ids=()=>[...box.querySelectorAll('input:checked')].map(i=>i.value),upd=()=>{preview.value=inviteText(ids(),$('#atlas-inv-name').value)};box.addEventListener('change',upd);
 overlay('Convidar pelo WhatsApp',el('p',{text:'Escolha os apps e revise a mensagem. Você decide para quem enviar no WhatsApp; nada é enviado automaticamente e seus dados não vão na mensagem.'}),box,...field('atlas-inv-name','Seu nome na mensagem (opcional)','text',{maxlength:'40'}),el('label',{for:'atlas-inv-text',text:'Mensagem'}),preview,
  el('button',{class:'atlas-primary',type:'button',text:'Abrir no WhatsApp',onclick:()=>{if(!ids().length){toast('Escolha ao menos um app.');return}share(preview.value,true)}}),
  el('button',{type:'button',text:'Outras formas de compartilhar',onclick:()=>{if(ids().length)share(preview.value,false)}}),el('button',{type:'button',text:'Fechar',onclick:closeOverlay}));
 $('#atlas-inv-name').addEventListener('input',upd);upd();
}

/* ---------- menu ---------- */
function lockItem(){if(!P.vault||!native||!native.deviceLockAvailable)return [];let on=false,avail=false;try{avail=native.deviceLockAvailable();on=native.deviceLockEnabled()}catch{}
 if(!avail)return [el('p',{class:'atlas-small',text:'Para exigir digital ou PIN ao abrir, ative primeiro o bloqueio de tela do celular.'})];
 return [el('button',{type:'button',class:'atlas-menu-item',id:'atlas-lock-toggle','aria-pressed':String(on),text:on?'Desbloqueio com digital/PIN do celular: ligado':'Exigir digital/PIN do celular ao abrir',onclick:()=>native.setDeviceLock(!on)})]}
function menu(){overlay('Menu',el('button',{type:'button',class:'atlas-menu-item',text:'Convidar pelo WhatsApp',onclick:inviteScreen}),...(canRemind?[el('button',{type:'button',class:'atlas-menu-item',text:'Lembretes',onclick:reminderScreen})]:[]),...((P.tips||[]).length?[el('button',{type:'button',class:'atlas-menu-item',text:'Como usar',onclick:()=>welcome(true)})]:[]),...lockItem(),el('button',{type:'button',class:'atlas-menu-item',text:'Tamanho do texto',onclick:fontScreen}),el('button',{type:'button',class:'atlas-menu-item',text:'Privacidade e termos',onclick:()=>privacyView(menu)}),...(P.vault?[el('button',{type:'button',class:'atlas-menu-item',text:'Meus dados (exportar ou apagar)',onclick:dataScreen})]:[]),el('button',{type:'button',text:'Fechar',onclick:closeOverlay}),el('p',{class:'atlas-small',text:P.name+' · versão '+CFG.versionName+' · teste beta'}))}
function dataScreen(){overlay('Meus dados',el('p',{text:'Seus dados ficam cifrados neste aparelho. Exportar: use a opção de backup do próprio aplicativo (seção “Dados e backup” ou “Exportar”). Prefira o backup protegido por senha e guarde o arquivo em local seguro.'}),el('p',{text:'Apagar: remove todos os dados deste aplicativo neste aparelho, inclusive o consentimento. Desinstalar o app também apaga tudo.'}),el('p',{text:'Dúvidas sobre privacidade: '+CFG.privacyEmail}),el('button',{type:'button',class:'atlas-danger',text:'Apagar todos os dados',onclick:eraseFlow}),el('button',{type:'button',text:'Voltar',onclick:menu}))}
function menuButton(){if($('#atlas-menu-btn'))return;const b=el('button',{id:'atlas-menu-btn',type:'button','aria-label':'Menu ATLAS: convidar, lembretes, privacidade e seus dados',text:'☰',onclick:menu}),h=document.querySelector('body>header');if(h)h.append(b);else document.body.append(b)}

/* ---------- ponte nativa: arquivos e impressão ---------- */
if(native){
 const sendBlob=(href,name)=>fetch(href).then(r=>r.blob()).then(b=>b.arrayBuffer().then(a=>native.saveFile(name||'arquivo',b.type||'application/octet-stream',b64(a)))).catch(e=>toast('Não foi possível salvar: '+e.message));
 const orig=HTMLAnchorElement.prototype.click;
 HTMLAnchorElement.prototype.click=function(){if(this.hasAttribute('download')&&/^(blob|data):/.test(this.href)){sendBlob(this.href,this.getAttribute('download')||this.download);return}return orig.call(this)};
 document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[download]');if(a&&/^(blob|data):/.test(a.href)){e.preventDefault();sendBlob(a.href,a.getAttribute('download'))}},true);
 if(native.print)window.print=()=>native.print();
}

/* ATLAS shell — organização da tela, primeiros passos e lembretes (inserido em atlas-shell.js pelo build). */
/* ---------- organização da tela ---------- */
const RENAME=[[/\s*\((piloto|simulação|várias)\)\s*$/i,''],[/^Visão complementar$/,'Resumo e metas'],[/^Ferramentas de .+$/,'Perguntas e análises'],[/^Previsão de parcelas.*/,'Compras parceladas'],[/^Ficha de musculação$/,'Ficha principal (anterior)'],[/^Treinador — análise livre$/,'Orientação da semana'],[/^Limite de fila simulada$/,'Limite da fila'],[/^Histórico local de decisões simuladas$/,'Histórico de decisões'],[/^Simular política de autorização$/,'Política por área'],[/^Histórico de evidências fictícias$/,'Histórico de evidências'],[/^Conferências por responsável fictício$/,'Conferências por responsável']];
const HIDE=[/^Atualização segura dos pilotos$/,/^Verificar integridade de aplicativo$/,/^Versões e downloads$/,/^Histórico do Hub$/,/^Versões homologadas$/,/^Histórico de alterações$/,/^Histórico integral/];
function summaryText(d){const s=d.querySelector(':scope>summary');return s?s.textContent.trim():''}
function tidy(){
 for(const d of document.querySelectorAll('details')){const t=summaryText(d);if(HIDE.some(r=>r.test(t))){d.hidden=true;d.classList.add('atlas-hidden');continue}let n=t;for(const [r,v] of RENAME)n=n.replace(r,v);if(n!==t){const s=d.querySelector(':scope>summary');if(s.childElementCount===0)s.textContent=n}}
 if(P.id==='hub'){document.querySelectorAll('section[aria-labelledby="release18"],#hubDownloads').forEach(s=>s.hidden=true);document.getElementById('hubSelect')?.parentElement?.classList.add('atlas-hidden');document.querySelectorAll('article>label:first-child').forEach(l=>{if(/Selecionar para baixar/.test(l.textContent))l.classList.add('atlas-hidden')});document.querySelectorAll('article p.notice').forEach(n=>{if(/não homologado/.test(n.textContent))n.classList.add('atlas-hidden')});document.body.classList.add('atlas-hub');return}
 const isBackup=d=>!!d.querySelector('#backup,#atlas4Export')||/^Dados e backup$|^Relatórios e backup/.test(summaryText(d));
 const panels=[...document.querySelectorAll('details.card')].filter(d=>!d.hidden&&!isBackup(d)&&!d.closest('#filters')&&!d.closest('#atlas-overlay')&&!d.closest('#dash55'));
 if(!panels.length)return;
 const prio=P.priority||[],rank=d=>{const t=summaryText(d),i=prio.findIndex(x=>t.startsWith(x));return i<0?prio.length:i};
 const sec=el('section',{id:'atlas-tools','aria-labelledby':'atlas-tools-h'},el('h2',{id:'atlas-tools-h',text:'Recursos'}));
 panels.map((d,i)=>[d,rank(d),i]).sort((a,b)=>a[1]-b[1]||a[2]-b[2]).forEach(([d])=>{d.open=false;sec.append(d)});
 const app=document.getElementById('app'),rows=document.getElementById('rows');
 if(rows&&rows.parentNode){rows.after(sec)}else if(app){app.after(sec)}else document.querySelector('main')?.append(sec);
}
/* ---------- primeiros passos ---------- */
const WELCOME='atlas.welcome.v1.'+P.id;
function welcome(force){if(!force&&real.getItem(WELCOME))return;const tips=P.tips||[];if(!tips.length)return;
 overlay('Como começar',el('p',{text:P.short+'.'}),el('ol',{class:'atlas-tips'},...tips.map(t=>el('li',{text:t}))),el('p',{class:'atlas-small',text:'O botão ☰ no canto da tela reúne convites, lembretes, privacidade e seus dados.'}),el('button',{type:'button',class:'atlas-primary',text:'Começar',onclick:()=>{real.setItem(WELCOME,'1');closeOverlay()}}))}
/* ---------- lembretes ---------- */
const REM='atlas.reminders.v1.'+P.id, canRemind=!!(native&&native.setReminders)&&P.id!=='hub';
function remCfg(){try{return Object.assign({on:false,time:'08:00',days:[1,3,5],before:60},JSON.parse(real.getItem(REM)||'{}'))}catch{return {on:false,time:'08:00',days:[1,3,5],before:60}}}
const plural=(n,s,p)=>n+' '+(n===1?s:p);
function dayDigest(d,isToday){const S=typeof state!=='undefined'?state:null;if(!S)return '';const rows=Array.isArray(S.rows)?S.rows:[],pend=rows.filter(r=>r.status==='pending');
 switch(P.id){
  case 'foco':{const n=pend.filter(r=>isToday?r.date<=d:r.date===d).length;return n?plural(n,'tarefa para hoje','tarefas para hoje'):''}
  case 'estudo':{const n=rows.filter(r=>isToday?r.due<=d:r.due===d).length;return n?plural(n,'cartão para revisar','cartões para revisar'):''}
  case 'vida':{const n=pend.filter(r=>r.date===d).length;return n?plural(n,'atividade planejada para hoje','atividades planejadas para hoje'):''}
  case 'financas':{const n=rows.filter(r=>r.type==='Despesa'&&r.date===d).length;return n?plural(n,'despesa prevista para hoje','despesas previstas para hoje'):''}
  case 'casa':{const lim=shiftDay(d,3),v=rows.filter(r=>r.expiry13&&r.expiry13>=d&&r.expiry13<=lim).length,t=pend.filter(r=>r.date===d).length;return [t?plural(t,'item para hoje','itens para hoje'):'',v?plural(v,'item vencendo em até 3 dias','itens vencendo em até 3 dias'):''].filter(Boolean).join(' · ')}
  case 'gestao':{const n=pend.filter(r=>isToday?r.date<=d:r.date===d).length;return n?plural(n,'pendência no prazo de hoje','pendências no prazo de hoje'):''}
  case 'pessoal':{const n=isToday?pend.length:0;return n?plural(n,'solicitação aguardando revisão','solicitações aguardando revisão'):''}
  case 'autonomo':{const n=(S.appointments||[]).filter(a=>a.date===d&&['agendado','confirmado'].includes(a.status)).length;return n?plural(n,'atendimento hoje','atendimentos hoje'):''}
  case 'saude':return 'Hora de se movimentar. Registre sua atividade quando terminar.';
 }return ''}
function shiftDay(d,n){const t=new Date(d+'T12:00:00');t.setDate(t.getDate()+n);return t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0')}
function localIso(t){return t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0')}
function schedule(now=new Date()){const c=remCfg();if(!c.on)return [];const out=[],today0=localIso(now),[hh,mm]=c.time.split(':').map(Number);
 for(let i=0;i<7;i++){const d=shiftDay(today0,i),at=new Date(d+'T00:00:00');at.setHours(hh,mm,0,0);if(at<=now)continue;if(P.id==='saude'&&!c.days.includes(at.getDay()))continue;const body=dayDigest(d,i===0);if(body)out.push({at:at.getTime(),title:P.name,body})}
 if(P.id==='autonomo'&&typeof state!=='undefined'){for(const a of state.appointments||[]){if(!['agendado','confirmado'].includes(a.status))continue;const at=new Date(a.date+'T'+a.time+':00');at.setMinutes(at.getMinutes()-c.before);if(at>now&&at-now<7*864e5)out.push({at:at.getTime(),title:P.name,body:'Você tem um atendimento às '+a.time+'.'})}}
 return out.sort((a,b)=>a.at-b.at).slice(0,60)}
let remTimer=null;function pushReminders(){if(!canRemind)return;clearTimeout(remTimer);remTimer=setTimeout(()=>{try{native.setReminders(JSON.stringify(schedule()))}catch{}},1500)}
window.atlasShell.onNotifyPermission=ok=>{const m=$('#atlas-rem-msg');if(m)m.textContent=ok?'Lembretes ativados.':'O Android não permitiu notificações. Ative em Configurações › Apps › '+P.name+' › Notificações.';if(!ok){const c=remCfg();c.on=false;real.setItem(REM,JSON.stringify(c))}pushReminders()};
function reminderScreen(){const c=remCfg(),DAYS=['Dom','Seg','Ter','Qua','Qui','Sex','Sáb'];
 const daysBox=P.id==='saude'?[el('p',{text:'Dias do lembrete'}),el('div',{class:'atlas-days'},...DAYS.map((n,i)=>el('label',{class:'atlas-day'},el('input',{type:'checkbox',value:String(i),...(c.days.includes(i)?{checked:''}:{})}),n)))]:[];
 const before=P.id==='autonomo'?field('atlas-rem-before','Avisar antes de cada atendimento (minutos)','number',{min:'5',max:'720',value:String(c.before)}):[];
 overlay('Lembretes',el('p',{text:'Um aviso no celular no horário escolhido, só nos dias com algo pendente. A notificação não mostra nomes nem valores.'}),
  el('div',{class:'atlas-check'},el('input',{type:'checkbox',id:'atlas-rem-on',...(c.on?{checked:''}:{})}),el('label',{for:'atlas-rem-on',text:'Ativar lembretes deste app'})),
  ...field('atlas-rem-time','Horário','time',{value:c.time}),...daysBox,...before,el('p',{id:'atlas-rem-msg',class:'atlas-msg info',role:'status'}),
  el('button',{type:'button',class:'atlas-primary',text:'Salvar',onclick:()=>{const n={on:$('#atlas-rem-on').checked,time:$('#atlas-rem-time').value||'08:00',days:P.id==='saude'?[...document.querySelectorAll('.atlas-day input:checked')].map(i=>+i.value):c.days,before:P.id==='autonomo'?Math.min(720,Math.max(5,parseInt($('#atlas-rem-before').value,10)||60)):c.before};
   if(!/^\d{2}:\d{2}$/.test(n.time)){$('#atlas-rem-msg').textContent='Horário inválido.';return}if(P.id==='saude'&&n.on&&!n.days.length){$('#atlas-rem-msg').textContent='Escolha ao menos um dia.';return}
   real.setItem(REM,JSON.stringify(n));if(n.on&&native.requestNotificationPermission)native.requestNotificationPermission();else{$('#atlas-rem-msg').textContent=n.on?'Lembretes ativados.':'Lembretes desativados.'}pushReminders();toast('Lembretes salvos.')}}),
  el('button',{type:'button',text:'Voltar',onclick:menu}))}

/* ---------- inicialização ---------- */
/* ---------- visual limpo (beta.8): ferramentas em grade, lista vazia amigável, filtros compactos, botão flutuante ---------- */
const ICONS=[[/backup/i,'💾'],[/importar/i,'📥'],[/exportar|csv/i,'📤'],[/diário/i,'📔'],[/hábito|constância|equilíbrio/i,'🌱'],[/pomodoro|cronômetro|descanso|foco/i,'⏱️'],[/recorde/i,'🏆'],[/treino|ficha|séries|esport|modalidade|esforço|distância/i,'💪'],[/ritmo|velocidade/i,'🏃'],[/simulado|cartão|lacuna|sessão|revisão espaçada/i,'🧠'],[/cardápio/i,'🍽️'],[/\bpets?\b/i,'🐾'],[/veículo/i,'🚗'],[/doméstic/i,'🧹'],[/compra|mercado|preço/i,'🛒'],[/assinatura|conta|transfer|parcel|orçamento|despesa|limite|cálculo/i,'💳'],[/cliente/i,'👥'],[/agenda|calendário|semana|planej|dias da semana|repetir|recorrent/i,'📅'],[/pergunta|análise|diagnóstico|detectar/i,'🔎'],[/evolução|indicador|progresso|resultado|relatório|gráfico/i,'📈'],[/resumo|meta|marco/i,'🎯'],[/revis/i,'📝'],[/histórico|trilha|evidência|decis/i,'🗂️'],[/política|modelo|escopo|prazo|checklist|validade|limite da fila|matriz|projeto/i,'📋']];
const iconFor=t=>(ICONS.find(([r])=>r.test(t))||[0,'✦'])[1];
let sheetHome=null;
function sheet(){let s=$('#atlas-sheet');if(s)return s;s=el('div',{id:'atlas-sheet',role:'dialog','aria-modal':'true','aria-labelledby':'atlas-sheet-h',hidden:''},el('div',{class:'atlas-sheet-card'},el('div',{class:'atlas-sheet-top'},el('h2',{id:'atlas-sheet-h'}),el('button',{type:'button',class:'atlas-sheet-x','aria-label':'Fechar',text:'✕',onclick:closeTool})),el('div',{id:'atlas-sheet-body'})));s.addEventListener('click',e=>{if(e.target===s)closeTool()});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!s.hidden)closeTool()});document.body.append(s);return s}
function openTool(d){closeTool();const s=sheet();sheetHome=document.createComment('atlas-tool');d.before(sheetHome);$('#atlas-sheet-h').textContent=summaryText(d);$('#atlas-sheet-body').append(d);d.classList.add('atlas-insheet');d.open=true;s.hidden=false;document.body.classList.add('atlas-sheet-on');s.querySelector('.atlas-sheet-card').scrollTop=0;setTimeout(()=>s.querySelector('.atlas-sheet-x').focus(),0)}
function closeTool(){const s=$('#atlas-sheet');if(!s||s.hidden)return;const d=$('#atlas-sheet-body>details');if(d&&sheetHome){d.open=false;d.classList.remove('atlas-insheet');sheetHome.replaceWith(d)}sheetHome=null;s.hidden=true;document.body.classList.remove('atlas-sheet-on')}
function toolGrid(sec){const ds=[...sec.querySelectorAll(':scope>details')];if(!ds.length)return;const g=el('div',{class:'atlas-tgrid'});ds.forEach((d,i)=>{const t=summaryText(d),b=el('button',{type:'button',class:'atlas-tbtn'+(i>=6?' atlas-tmore':'')},el('span',{class:'atlas-tico','aria-hidden':'true',text:iconFor(t)}),el('span',{class:'atlas-tname',text:t}));b.addEventListener('click',()=>openTool(d));g.append(b)});sec.querySelector('h2').textContent='Ferramentas';sec.querySelector('h2').after(g);if(ds.length>6){const m=el('button',{type:'button',class:'atlas-tall','aria-expanded':'false',text:'Ver todas ('+ds.length+')'});m.addEventListener('click',()=>{const on=g.classList.toggle('atlas-tshow');m.setAttribute('aria-expanded',String(on));m.textContent=on?'Mostrar menos':'Ver todas ('+ds.length+')'});g.after(m)}sec.classList.add('atlas-tready')}
function rowsCount(){try{return typeof state!=='undefined'&&state&&Array.isArray(state.rows)?state.rows.length:null}catch{return null}}
function emptyState(){const rows=document.getElementById('rows'),f=document.getElementById('filters'),c=document.getElementById('create');if(!rows||!f||!c)return;
 const lbl=f.querySelector('label[for="query"]'),q=document.getElementById('query');if(q&&lbl){q.setAttribute('aria-label',lbl.textContent);lbl.classList.add('atlas-sr')}
 if(q&&!f.querySelector('.atlas-ftoggle')){const tg=el('button',{type:'button',class:'atlas-ftoggle','aria-expanded':'false','aria-label':'Mais filtros',text:'Filtros'});tg.addEventListener('click',()=>{const on=f.classList.toggle('atlas-fopen');tg.setAttribute('aria-expanded',String(on))});const w=el('div',{class:'atlas-fsearch'});q.before(w);w.append(q,tg);f.classList.add('atlas-fcompact')}
 const card=el('div',{id:'atlas-empty',class:'atlas-empty',hidden:''},el('div',{class:'atlas-empty-ico','aria-hidden':'true',text:'✨'}),el('p',{class:'atlas-empty-t',text:'Tudo pronto para começar'}),el('p',{class:'atlas-empty-s',text:'Seu primeiro registro aparece aqui.'}),el('button',{type:'button',class:'atlas-empty-b',text:c.textContent.trim(),onclick:()=>c.click()}));rows.after(card);
 const sync=()=>{const n=rowsCount();const empty=n===0;document.body.classList.toggle('atlas-isempty',empty);card.hidden=!empty};new MutationObserver(sync).observe(rows,{childList:true});sync();
 if('IntersectionObserver' in window){const fab=el('button',{type:'button',id:'atlas-fab','aria-label':c.textContent.trim(),text:'+',hidden:'',onclick:()=>c.click()});document.body.append(fab);new IntersectionObserver(es=>{for(const e of es)fab.hidden=e.isIntersecting||e.boundingClientRect.top>0}).observe(c)}}
function quietNotice(){document.querySelectorAll('.eyebrow').forEach(e=>{for(const x of e.childNodes)if(x.nodeType===3)x.textContent=x.textContent.replace(/ · 0\.9\b/,'')});const n=document.querySelector('main>p.notice:not([id])');if(!n||P.id==='hub'&&!n.textContent)return;const t=n.textContent.replace(/^Versão beta\.\s*/,'').trim(),f=document.querySelector('body>footer');if(f&&t)f.textContent='ATLAS · versão beta · '+t;n.classList.add('atlas-hidden')}
function hubCards(){document.querySelectorAll('main article.card').forEach(a=>{const h=a.querySelector('h2');if(!h||a.querySelector('.atlas-hico'))return;const open=[...a.querySelectorAll('.actions a')].find(x=>!x.hasAttribute('download'));a.querySelectorAll('small,.actions a[download],details').forEach(x=>x.classList.add('atlas-hidden'));a.querySelectorAll(':scope>p:not(.notice)').forEach(p=>p.textContent=p.textContent.replace(/\s*—\s*versão [\d.]+/,''));const col=h.style.color||'var(--atlas-brand)',ic=el('span',{class:'atlas-hico','aria-hidden':'true',text:h.textContent.trim().charAt(0).toUpperCase()});ic.style.background=col;a.prepend(ic);a.classList.add('atlas-happ');if(open){open.classList.add('atlas-hopen');open.setAttribute('aria-label','Abrir '+h.textContent.trim())}
  const fav=a.querySelector('.actions button');if(fav){const fix=()=>{const on=fav.getAttribute('aria-pressed')==='true',want=on?'★':'☆';if(fav.textContent!==want){fav.textContent=want;fav.setAttribute('aria-label',(on?'Remover dos':'Adicionar aos')+' favoritos: '+h.textContent.trim())}};new MutationObserver(fix).observe(fav,{childList:true,characterData:true,subtree:true,attributes:true});fix();fav.classList.add('atlas-hfav')}})}
function undoSnack(){const u=document.getElementById('undo');if(!u)return;new MutationObserver(()=>{if(u.disabled){const sn=$('#atlas-snack');if(sn&&/excluído/.test(sn.textContent))sn.hidden=true;return}snack('Registro excluído.','Desfazer',()=>u.click())}).observe(u,{attributes:true,attributeFilter:['disabled']})}
/* ---------- cartões limpos (beta.9): concluir com um toque, data amigável, valor em destaque, ações em "⋯" ---------- */
const MES=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
function isoLocal(d){return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
function niceDate(v,now=new Date()){const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(v);if(!m)return null;const t=isoLocal(now),diff=Math.round((new Date(v+'T12:00:00')-new Date(t+'T12:00:00'))/864e5);if(diff===0)return 'Hoje';if(diff===1)return 'Amanhã';if(diff===-1)return 'Ontem';return +m[3]+' '+MES[+m[2]-1]+(m[1]!==t.slice(0,4)?' '+m[1]:'')}
const DROP=/^(Sem conta|Normal|Nenhum|Nenhuma|—|-)$/i;
function cleanCard(a){if(a.classList.contains('atlas-rc'))return;const acts=a.querySelector(':scope>.actions'),head=a.querySelector(':scope>.row'),info=a.querySelector(':scope>small');if(!acts||!head)return;a.classList.add('atlas-rc');
 const title=head.querySelector('strong'),st=head.querySelector('small'),done=/^Conclu|^Aprovad/.test(st?.textContent||''),tg=acts.querySelector('[data-a="toggle"]');
 if(done)a.classList.add('atlas-done');if(st){const rv=/^Revisão: (\d{4}-\d{2}-\d{2})$/.exec(st.textContent.trim());if(rv){const nd=niceDate(rv[1]);st.textContent='Revisar: '+(rv[1]<isoLocal(new Date())?'atrasado':nd);st.classList.add('atlas-due')}}if(st&&/^(Pendente|Concluído)$/.test(st.textContent.trim()))st.classList.add('atlas-sr');
 if(tg&&!acts.querySelector('[data-a="reject"]')){tg.classList.add('atlas-tick');tg.setAttribute('aria-label',tg.textContent.trim()+': '+(title?title.textContent:''));tg.textContent=done?'✓':'';head.prepend(tg)}
 if(info){const parts=info.textContent.split(' · ').map(s=>s.trim()).filter(Boolean),chips=[];let money=null,type='',late=false;const today=isoLocal(new Date());
  for(const s of parts){const i=s.indexOf(': '),k=i>0?s.slice(0,i):'',v=i>0?s.slice(i+2):s;if(/^Tipo$/.test(k)){type=v;continue}if(/^R\$/.test(v)&&/Valor|R\$/.test(k)){money=v;continue}if(DROP.test(v)||!v)continue;const nd=niceDate(v);if(nd){if(!done&&tg&&v<today)late=true;chips.push([nd,late&&v<today?'late':'date']);continue}if(/^Quantidade$/.test(k)){if(+v>1)chips.push(['×'+v,'']);continue}if(/^Prioridade$/.test(k)){chips.push([v,v==='Alta'?'hot':'']);continue}chips.push([v.length>40?v.slice(0,38)+'…':v,''])}
  const line=el('div',{class:'atlas-chipline'});for(const [txt,c] of chips)line.append(el('span',{class:'atlas-chip'+(c?' atlas-chip-'+c:''),text:c==='late'?'Atrasada · '+txt:txt}));info.classList.add('atlas-sr');info.after(line);
  if(money){const m=el('b',{class:'atlas-amt'+(type==='Receita'?' in':type==='Despesa'?' out':''),text:(type==='Receita'?'+ ':type==='Despesa'?'− ':'')+money});head.append(m)}}
 const keep=[...acts.querySelectorAll('[data-a="reveal"],[data-a="again"],[data-a="known"],[data-a="reject"],[data-a="toggle"]')],more=[...acts.querySelectorAll('button')].filter(b=>!keep.includes(b));
 if(more.length){const box=el('div',{class:'atlas-moreacts',hidden:''});more.forEach(b=>box.append(b));acts.append(box);const dots=el('button',{type:'button',class:'atlas-dots','aria-label':'Mais ações: '+(title?title.textContent:''),text:'⋯'});dots.addEventListener('click',e=>{e.stopPropagation();actionSheet(title?title.textContent:'Ações',more)});head.append(dots)}
 if(!keep.length||keep.every(b=>b.classList.contains('atlas-tick')))acts.classList.add('atlas-actsempty')}
function actionSheet(name,btns){let s=$('#atlas-acts');if(!s){s=el('div',{id:'atlas-acts',role:'dialog','aria-modal':'true','aria-label':'Ações',hidden:''},el('div',{class:'atlas-acts-card'}));s.addEventListener('click',e=>{if(e.target===s)s.hidden=true});document.addEventListener('keydown',e=>{if(e.key==='Escape')s.hidden=true});document.body.append(s)}
 const c=s.querySelector('.atlas-acts-card');c.replaceChildren(el('p',{class:'atlas-acts-t',text:name}));for(const b of btns){const lbl=b.textContent.trim(),x=el('button',{type:'button',class:'atlas-act'+(/Excluir|Remover/.test(lbl)?' danger':''),text:lbl});x.addEventListener('click',()=>{s.hidden=true;b.click()});c.append(x)}c.append(el('button',{type:'button',class:'atlas-act cancel',text:'Cancelar',onclick:()=>s.hidden=true}));s.hidden=false;c.querySelector('.atlas-act')?.focus()}
function cleanCards(){const rows=document.getElementById('rows');if(!rows||!document.getElementById('create'))return;let busy=false;const mo=new MutationObserver(()=>run());
 const run=()=>{if(busy)return;busy=true;mo.disconnect();try{rows.querySelectorAll(':scope>article.card').forEach(a=>{try{cleanCard(a)}catch(e){console.error('card',e)}});try{groupRows(rows)}catch(e){console.error('group',e)}try{limitRows(rows)}catch(e){console.error('limit',e)}try{markSearch(rows)}catch(e){console.error('mark',e)}}finally{mo.observe(rows,{childList:true});busy=false}};run();try{swipe(rows)}catch(e){console.error('swipe',e)}}
/* ---------- beta.10: dez rodadas ---------- */
const PREF='atlas.prefs.v1.'+P.id;
function pref(){try{return JSON.parse(real.getItem(PREF)||'{}')||{}}catch{return {}}}
function setPref(k,v){const o=pref();o[k]=v;try{real.setItem(PREF,JSON.stringify(o))}catch{}}
function rowOf(a){const id=a.querySelector('[data-id]')?.dataset.id;try{return id&&typeof state!=='undefined'?state.rows.find(r=>r.id===id):null}catch{return null}}
/* R1: lista agrupada por período */
function groupKey(r,task,today){const d=r.date;if(!/^\d{4}-\d{2}-\d{2}$/.test(d||''))return [9,'Sem data'];if(task){if(r.status!=='pending')return [8,'Concluídos'];if(d<today)return [0,'Atrasados'];if(d===today)return [1,'Hoje'];const diff=Math.round((new Date(d+'T12:00:00')-new Date(today+'T12:00:00'))/864e5);if(diff===1)return [2,'Amanhã'];if(diff<=7)return [3,'Próximos 7 dias'];return [4,'Mais adiante']}
 const diff=Math.round((new Date(today+'T12:00:00')-new Date(d+'T12:00:00'))/864e5);if(diff<0)return [0,'Próximos'];if(diff===0)return [1,'Hoje'];if(diff===1)return [2,'Ontem'];if(diff<=7)return [3,'Últimos 7 dias'];if(d.slice(0,7)===today.slice(0,7))return [4,'Este mês'];return [5,'Anteriores']}
function groupRows(rows){rows.querySelectorAll(':scope>.atlas-group').forEach(h=>h.remove());const cards=[...rows.querySelectorAll(':scope>article.atlas-rc')];if(cards.length<4)return;let kind='';try{kind=C.kind}catch{}if(kind==='study')return;const today=isoLocal(new Date()),task=cards.some(a=>a.querySelector('.atlas-tick'));
 const info=cards.map((a,i)=>{const r=rowOf(a);return {a,i,g:r?groupKey(r,task,today):[9,'Sem data']}});if(new Set(info.map(x=>x.g[1])).size<2)return;
 info.sort((x,y)=>x.g[0]-y.g[0]||x.i-y.i);let last='';for(const x of info){if(x.g[1]!==last){last=x.g[1];const n=info.filter(y=>y.g[1]===last).length;rows.append(el('h3',{class:'atlas-group'+(x.g[1]==='Atrasados'?' late':''),text:last+' · '+n}))}rows.append(x.a);if(['Hoje','Amanhã','Ontem'].includes(x.g[1]))x.a.querySelectorAll('.atlas-chip-date').forEach(c=>{if(c.textContent===x.g[1])c.classList.add('atlas-cut')})}}
/* R5: lista longa em partes */
let shown=40;
function limitRows(rows){const cards=[...rows.querySelectorAll(':scope>article.card')];let more=document.getElementById('atlas-more');cards.forEach((a,i)=>a.classList.toggle('atlas-cut',i>=shown));rows.querySelectorAll(':scope>.atlas-group').forEach(h=>{let n=h.nextElementSibling;while(n&&n.classList.contains('atlas-cut'))n=n.nextElementSibling;h.classList.toggle('atlas-cut',!n||n.classList.contains('atlas-group'))});
 const rest=cards.length-shown;if(rest>0){if(!more){more=el('button',{type:'button',id:'atlas-more'});more.addEventListener('click',()=>{shown+=40;limitRows(rows)});rows.after(more)}more.textContent='Mostrar mais ('+rest+')';more.hidden=false}else if(more)more.hidden=true}
/* R4: busca com realce, contagem e limpar */
function markSearch(rows){const q=document.getElementById('query'),v=(q?.value||'').trim();const cnt=document.getElementById('atlas-qcount');rows.querySelectorAll('mark.atlas-mark').forEach(m=>m.replaceWith(document.createTextNode(m.textContent)));rows.normalize();if(cnt)cnt.textContent=v?plural(rows.querySelectorAll(':scope>article.card').length,'resultado','resultados'):'';if(v.length<2)return;const needle=v.toLowerCase();
 rows.querySelectorAll(':scope>article.card>.row>strong').forEach(s=>{for(const n of [...s.childNodes]){if(n.nodeType!==3)continue;const i=n.textContent.toLowerCase().indexOf(needle);if(i<0)continue;const r=n.splitText(i);r.splitText(v.length);const m=el('mark',{class:'atlas-mark',text:r.textContent});r.replaceWith(m)}})}
function searchExtras(){const lim=document.getElementById('limit3');if(lim){lim.value='all';lim.classList.add('atlas-cut');document.querySelector('label[for="limit3"]')?.classList.add('atlas-cut');lim.dispatchEvent(new Event('change',{bubbles:true}))}const q=document.getElementById('query'),w=q?.closest('.atlas-fsearch');if(!q||!w||w.querySelector('.atlas-qx'))return;const x=el('button',{type:'button',class:'atlas-qx','aria-label':'Limpar busca',text:'×',hidden:''});x.addEventListener('click',()=>{q.value='';q.dispatchEvent(new Event('input',{bubbles:true}));q.dispatchEvent(new Event('change',{bubbles:true}));x.hidden=true;q.focus()});q.addEventListener('input',()=>{x.hidden=!q.value});q.after(x);w.after(el('p',{id:'atlas-qcount',class:'atlas-qcount','aria-live':'polite'}));
 for(const id of ['today','all'])document.getElementById(id)?.addEventListener('click',()=>{shown=40})}
/* R2 e R3: deslizar e retorno ao concluir */
function vib(ms){try{if(navigator.vibrate)navigator.vibrate(ms)}catch{}}
function swipe(rows){let s=null;rows.addEventListener('pointerdown',e=>{const a=e.target.closest('article.atlas-rc');if(!a||e.pointerType==='mouse'||e.target.closest('button,a,input,select,textarea,summary'))return;s={a,x:e.clientX,y:e.clientY,dx:0,on:false}},{passive:true});
 rows.addEventListener('pointermove',e=>{if(!s)return;const dx=e.clientX-s.x,dy=e.clientY-s.y;if(!s.on){if(Math.abs(dy)>12){s=null;return}if(Math.abs(dx)>14){s.on=true;s.a.classList.add('atlas-swiping')}}if(s.on){s.dx=Math.max(-120,Math.min(120,dx));s.a.style.transform='translateX('+s.dx+'px)';s.a.dataset.swipe=s.dx>0?'right':'left'}},{passive:true});
 const end=()=>{if(!s)return;const {a,dx,on}=s;s=null;a.classList.remove('atlas-swiping');a.style.transform='';delete a.dataset.swipe;if(!on)return;if(dx>80){const t=a.querySelector('.atlas-tick');if(t){vib(12);t.click()}}else if(dx<-80){const d=a.querySelector('.atlas-dots');if(d){vib(8);d.click()}}};rows.addEventListener('pointerup',end);rows.addEventListener('pointercancel',end)}
function snack(text,label,fn){let sn=$('#atlas-snack');if(!sn){sn=el('div',{id:'atlas-snack',role:'status'},el('span'),el('button',{type:'button'}));document.body.append(sn)}sn.querySelector('span').textContent=text;const b=sn.querySelector('button');b.textContent=label||'';b.hidden=!label;b.onclick=()=>{sn.hidden=true;fn&&fn()};sn.hidden=false;clearTimeout(sn._t);sn._t=setTimeout(()=>sn.hidden=true,6000)}
function tickFeedback(){document.addEventListener('click',e=>{const t=e.target.closest('#rows .atlas-tick');if(!t)return;const id=t.dataset.id,wasDone=t.closest('article')?.classList.contains('atlas-done');vib(12);setTimeout(()=>{if(wasDone)return;snack('Concluído.','Desfazer',()=>{document.querySelector('#rows [data-a="toggle"][data-id="'+CSS.escape(id)+'"]')?.click()});const n=document.querySelector('#rows [data-a="toggle"][data-id="'+CSS.escape(id)+'"]');n?.closest('article')?.classList.add('atlas-pop')},0)},true)}
/* R6: tamanho do texto */
function applyFont(){const f=+pref().font||0;document.documentElement.classList.remove('atlas-fs1','atlas-fs2');if(f)document.documentElement.classList.add('atlas-fs'+f)}
function fontScreen(){const cur=+pref().font||0;overlay('Tamanho do texto',el('p',{class:'atlas-small',text:'Vale só para este aplicativo, neste aparelho.'}),...['Normal','Grande','Maior'].map((n,i)=>el('button',{type:'button',class:'atlas-menu-item'+(i===cur?' atlas-on':''),'aria-pressed':String(i===cur),text:(i===cur?'✓ ':'')+n,onclick:()=>{setPref('font',i);applyFont();fontScreen()}})),el('button',{type:'button',text:'Voltar',onclick:menu}))}
/* R7: lembrete de cópia de segurança */
function backupNudge(){const b=document.getElementById('backup'),b2=document.getElementById('atlas4Export');[b,b2].forEach(x=>x?.addEventListener('click',()=>{setPref('backup',isoLocal(new Date()));document.getElementById('atlas-bk')?.remove()}));const check=()=>{if(document.getElementById('atlas-bk'))return;const n=rowsCount();if(!b||n===null||n<10)return;const pr=pref(),today=isoLocal(new Date()),days=d=>d?Math.round((new Date(today)-new Date(d))/864e5):9999;if(days(pr.backup)<30||days(pr.bkLater)<7)return;
 const box=el('div',{id:'atlas-bk',class:'atlas-bk',role:'note'},el('span',{class:'atlas-bk-i','aria-hidden':'true',text:'🛡️'}),el('div',{},el('b',{text:pr.backup?'Faz tempo desde a última cópia':'Faça uma cópia de segurança'}),el('p',{text:'Seus '+n+' registros ficam só neste aparelho. Guarde uma cópia protegida por senha.'}),el('div',{class:'atlas-bk-a'},el('button',{type:'button',class:'atlas-bk-go',text:'Fazer agora',onclick:()=>{box.remove();const d=b.closest('details');if(d&&d.parentElement?.id==='atlas-tools')openTool(d);else if(d){d.open=true;d.scrollIntoView({behavior:'smooth',block:'start'})}}}),el('button',{type:'button',class:'atlas-bk-no',text:'Depois',onclick:()=>{setPref('bkLater',today);box.remove()}}))));const anchor=document.getElementById('summary')||document.querySelector('main>*');anchor?.after(box)};check();const r=document.getElementById('rows');if(r)new MutationObserver(check).observe(r,{childList:true})}
/* R8: saudação com resumo do dia */
function greeting(){const s=document.getElementById('summary');if(!s||document.getElementById('atlas-greet'))return;const h=new Date().getHours(),g=h<5?'Boa noite':h<12?'Bom dia':h<18?'Boa tarde':'Boa noite';const el2=el('p',{id:'atlas-greet',class:'atlas-greet'});s.before(el2);const upd=()=>{let d='';try{d=dayDigest(isoLocal(new Date()),true)}catch{}let late=0;try{const t=isoLocal(new Date());if(['foco','gestao','pessoal'].includes(P.id)){const pend=(state.rows||[]).filter(r=>r.status==='pending'&&r.date);late=pend.filter(r=>r.date<t).length;const hj=pend.filter(r=>r.date===t).length;d=hj?plural(hj,'para hoje','para hoje'):(late?'':'Nada pendente para hoje.')}}catch{}const parts=[d&&d.charAt(0).toUpperCase()+d.slice(1),late&&plural(late,'atrasada','atrasadas')].filter(Boolean);el2.replaceChildren(el('b',{text:g+'!'}),document.createTextNode(' '+(parts.join(' · ')||'Nada pendente para hoje.')))};upd();const r=document.getElementById('rows');if(r)new MutationObserver(upd).observe(r,{childList:true})}
/* R10: Hub com recentes */
const RECENT='atlas.hub.recent.v1';
function hubRecent(){const list=()=>{try{return JSON.parse(real.getItem(RECENT)||'[]')}catch{return []}};document.querySelectorAll('main article.atlas-happ .atlas-hopen').forEach(a=>a.addEventListener('click',()=>{const name=a.closest('article').querySelector('h2').textContent.trim();const l=[name,...list().filter(x=>x!==name)].slice(0,3);try{real.setItem(RECENT,JSON.stringify(l))}catch{}}));
 const l=list();if(!l.length)return;const cards=[...document.querySelectorAll('main article.atlas-happ')];const row=el('div',{class:'atlas-recent','aria-label':'Abertos recentemente'},el('span',{class:'atlas-recent-t',text:'Continuar'}));for(const name of l){const c=cards.find(x=>x.querySelector('h2').textContent.trim()===name),a=c?.querySelector('.atlas-hopen');if(!a)continue;const ch=el('a',{class:'atlas-recent-c',href:a.getAttribute('href'),text:name});ch.style.setProperty('--c',c.querySelector('.atlas-hico').style.background);row.append(ch)}if(row.children.length>1){const first=document.querySelector('main article.atlas-happ');first?.parentElement?.insertBefore(row,first.parentElement===document.querySelector('main')?first:first.parentElement.firstChild)}}
function rounds10(){applyFont();if(P.id==='hub'){try{hubRecent()}catch(e){console.error('recent',e)}return}try{searchExtras()}catch(e){console.error('search',e)}try{tickFeedback()}catch(e){console.error('tick',e)}try{greeting()}catch(e){console.error('greet',e)}try{backupNudge()}catch(e){console.error('bk',e)}}
function polish(){try{quietNotice()}catch(e){console.error('notice',e)}if(P.id==='hub'){try{hubCards()}catch(e){console.error('hub',e)}return}try{const s=document.getElementById('atlas-tools');if(s)toolGrid(s)}catch(e){console.error('grid',e)}try{emptyState()}catch(e){console.error('empty',e)}try{undoSnack()}catch(e){console.error('undo',e)}try{cleanCards()}catch(e){console.error('cards',e)}}
function runApp(){document.querySelectorAll('script[type="text/atlas-app"]').forEach(old=>{const s=document.createElement('script');s.textContent=old.textContent;old.replaceWith(s)})}
function start(){if(started)return;started=true;closeOverlay();runApp();try{tidy()}catch(e){console.error('tidy',e)}polish();menuButton();rounds10();welcome(false);pushReminders()}
function boot(){
 if(!window.isSecureContext||!crypto.subtle||(P.vault&&KIND==='browser'&&!window.indexedDB)){overlay('Ambiente não seguro',el('p',{class:'atlas-msg error',role:'alert',text:'Este aplicativo precisa ser aberto pelo app instalado ou por um endereço https. Os dados não foram abertos.'}));return}
 if(!P.vault){start();return}
 Object.defineProperty(window,'localStorage',{value:shim,configurable:true});
 if(needsConsent())consentScreen(openVault);else openVault();
}
document.body.classList.add('atlas-locked');boot();
})();
