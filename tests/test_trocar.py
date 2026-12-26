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
  # Ciclo 411 — do app antigo para o app novo, com outra chave e outro cofre: a cópia leva a base inteira e os ajustes.
  CHEIO="""()=>{const D=n=>shift(today(),-n),seg=(()=>{const d=new Date(today()+'T12:00:00');d.setDate(d.getDate()-(d.getDay()+6)%7);return d.toLocaleDateString('sv')})(),S={version:1,kind:'health',prefs:{goal:200},
   rows:[{id:'r1',title:'Pedal',type:'Ciclismo',minutes:40,date:D(9),status:'pending',effort20:6,meters5:12000}],workout8:[{name:'Remada',sets:3,reps:10}],
   act64:{acts:[{id:'a1',sport:'run',name:'Corrida no parque',start:D(5)+'T07:00:00',src:'gps',dist:5000,moving:1500,elapsed:1600,gain:20,splits:[300,300,300,300,300],best:{'1000':290},rpe:6,notes:'leve',gear:'g1',ll:'_p~iF~ps|U_ulLnnqC',cad:172,hr:{avg:150,max:175,z:[0,1,2,3,4],n:10,fcmax:190},wo:{name:'Tiros',done:true,laps:[{k:'run',by:'dist',v:1000,t:290,d:1000}]}}],
     gear:[{id:'g1',name:'Tênis',sport:'run',limit:700,retired:false,ini:100,desde:D(60)}],segs:[{id:'s1',name:'Subida',sport:'run',a:[-30,-51],b:[-30.01,-51],len:900}],goal:{run:25,ride:0,walk:0,hike:0},prefs:{voice:false}},
   sheets33:[{id:'f1',name:'Treino A',items:[{id:'i1',name:'Supino',sets:3,reps:10}]}],log34:[{id:'l1',date:D(3),sheet:'Treino A',note:'bom',items:[{name:'Supino',sets:[{reps:10,kg10:500},{reps:8,kg10:550}]}]}],
   goals37:{plans:[{from:seg,minutes:180,sessions:4}],rest:[]},hr69:{max:190,age:null,dev:null},body71:{prof:{h:178,sex:null,by:1980},goal:78000,list:[{id:'p1',at:D(4)+'T08:00',g:80500,src:'manual'}],scale:null},
   ev73:{auto:true,hrEasy:true},chal78:[{id:'c1',month:today().slice(0,7),kind:'dist',sport:'run',goal:50000}],aph81:[{id:'h1',act:'a1',d:D(5),data:'data:image/jpeg;base64,/9j/4AAQSkZJRg=='}],
   my82:[{id:'m1',nome:'Minha prova',data:shift(today(),40),dist:[10],meta:{km:10,t:3000}}],fav81:['prova-x'],prof84:{at:D(90),mods:[{sp:'run',obj:'prova',lvl:'ama',mv:30,mu:'km',mp:'w'}]},arq84:['ride'],wx87:{on:true,d:{}},eng89:{m:[],d:{}},
   gd91:{av:'5'},rua93:{ap:true},dia94:{m1:{hora:'07:00'}},ag108:{a:'20',g:'45'},voz117:['tempo','medio'],desc151:90,pisc168:50,wo69:{custom:[],plan:null},av360:{pele:'p5',foto:{img:'x'}},tu470:{cod:'ABCDEFGHJKLMNPQRSTUV',s:{a:'sessao',r:'r',t:1}},
   tr149:{k:'f1',d:today(),i:1,n:'pela metade',l:[['Supino',0,'10','50',true]]}};validate(S);save(S);
   localStorage.setItem('atlas.mr.aparencia','teste');localStorage.setItem('atlas.shav','0');localStorage.setItem('atlas.tmr84','x');localStorage.setItem('atlas.corridas81','x');
   return Object.keys(state).sort().join()}"""
  def abre(chave):
   c=b.new_context(viewport={'width':390,'height':844},accept_downloads=True);c.add_init_script("window.AtlasNative={vaultKey:()=>'"+chave+"',deviceLockAvailable:()=>false,deviceLockEnabled:()=>false,setReminders:()=>{},requestNotificationPermission:()=>{},saveFile:(n,m,d)=>{window.__arq=[n,d]}}");p=c.new_page();p.set_default_timeout(8000);p.on('pageerror',lambda e:errs.append(str(e)+(e.stack or '')[:400]));p.on('dialog',lambda d:d.accept())
   p.goto(B+'saude.html');p.wait_for_selector('#atlas-overlay h1')
   for cb in p.locator('#atlas-overlay input[type=checkbox]:visible').all():cb.check()
   p.get_by_role('button',name='Concordo e quero continuar').click();p.wait_for_function("()=>typeof mutate==='function'&&!!window.MV411");return c,p
  def traz(p,arq,senha):
   p.evaluate("()=>atlas4Show('import')");p.set_input_files('#atlas4File',arq);p.fill('#atlas4Pass',senha);p.click('#atlas4Go')
  def sim(v,rotulo):
   global ok
   assert v,rotulo
   ok+=1;print('OK',rotulo)
  import base64,json,tempfile
  # a base guardada, sem depender da ordem das chaves; a sessão da Turma e o clima ligado são do aparelho
  base="()=>{const o=x=>Array.isArray(x)?x.map(o):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,o(x[k])])):x,s=structuredClone(state);if(s.tu470)delete s.tu470.s;if(s.wx87)delete s.wx87.on;return JSON.stringify(o(s))}"
  antigo,p=abre('AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8=');chaves=p.evaluate(CHEIO);p.evaluate("()=>{atlasShell.salvaLembrete('06:45',{days:[1,3]})}");antes=p.evaluate(base)
  # toda chave de dados que o app valida precisa estar neste exemplo: uma nova sem exemplo derruba o teste
  fonte=open(os.path.join(os.path.dirname(__file__),'../web/saude.html'),encoding='utf-8').read()
  import re
  usadas={k for l in fonte.splitlines() if 'mergeBackup=function' in l for k in re.findall(r"\b(?:r|o|out|inc|incoming|i|b|base|a)\.([a-z]+\d+)\b",l)}|set(re.findall(r"\b[a-z]\??\.([a-z]+\d+)\s*[!=]==\s*undefined",fonte))
  sobra=usadas-set(chaves.split(','))-{'bat81','per157','tre156','effort20','meters5','m0'};sim(len(usadas)>20 and not sobra,'exemplo cobre os dados do app '+','.join(sorted(sobra)))
  p.evaluate("()=>atlas4Show('export')");p.fill('#atlas4Pass','senha de teste 1');p.fill('#atlas4Confirm','senha de teste 1')
  p.click('#atlas4Go');nome,dado=p.wait_for_function('()=>window.__arq').json_value();arq=os.path.join(tempfile.mkdtemp(),nome);open(arq,'wb').write(base64.b64decode(dado));sim('Corrida no parque' not in open(arq).read(),'a cópia sai cifrada')
  novo,q=abre('HxwdHhsaGRgXFhUUExIREA8ODQwLCgkIBwYFBAMCAQA=');q.evaluate("()=>localStorage.setItem('atlas.mr.aparencia','outra')")
  with q.expect_navigation():traz(q,arq,'senha de teste 1')
  q.wait_for_function("()=>typeof mutate==='function'&&!!window.MV411&&(state.act64?.acts||[]).length===1");q.wait_for_selector('#atlas-toast:has-text("Pronto")');depois=q.evaluate(base)
  sim(json.loads(depois)==json.loads(antes),'app novo: todos os dados iguais aos do antigo, inclusive foto, trajeto e treino pela metade')
  sim(q.evaluate("[localStorage.getItem('atlas.mr.aparencia'),localStorage.getItem('atlas.shav'),localStorage.getItem('atlas.tmr84'),state.tu470.s===undefined,state.wx87.on]")==['teste','0',None,True,False],'app novo: ajustes vieram; cronômetro, sessão da Turma e localização ficam no aparelho')
  sim(q.evaluate("(({on,time})=>[on,time])(atlasShell.lembretes())")==[True,'06:45'],'app novo: lembretes vieram')
  sim(p.evaluate(base)==antes,'app antigo continua como estava')
  # repetir não muda nada; com registros no aparelho, a cópia só acrescenta
  traz(q,arq,'senha de teste 1');q.wait_for_function("()=>document.getElementById('atlas4Message').textContent.includes('Nenhum dado novo')");sim(q.evaluate(base)==depois,'repetir a cópia não duplica');q.click('#atlas4Cancel')
  sim(q.evaluate("async()=>{const x={version:1,kind:'health',rows:[],z:'a'.repeat(12e6)},s=await atlas4Seal(x,'senha de teste 1');return (await atlas4Open(s,'senha de teste 1')).z.length}")==12000000,'cópia acima de 10 MB abre de volta')
  sim(q.evaluate("()=>{const s=structuredClone(state);s.aj411={app:{'atlas.shav':'1'}};const a=MV411.tira(s);return !('aj411' in s)&&a.app['atlas.shav']==='1'&&MV411.tira({rows:[]})===null}"),'cópia de versão antiga, sem ajustes, continua aceita')
  antigo.close();novo.close()
  assert not errs,errs;b.close()
finally: srv.terminate()
print(f'RESUMO: {ok} verificações aprovadas')
