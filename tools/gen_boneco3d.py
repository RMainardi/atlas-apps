# Gera a malha do boneco dos exercícios de força (Ciclo 390), a const D3 do web/saude.html.
# Origem: malha, formas e pesos do MakeHuman/MPFB2, em CC0 1.0 (docs/licencas/MakeHuman-CC0.txt), copiados do pacote anny 0.6.2 (PyPI).
# Uso: pip install numpy scipy fast-simplification; pip download --no-deps anny==0.6.2; descompactar e rodar
#   python3 tools/gen_boneco3d.py PASTA/anny/data/mpfb2 > d3.json
import json,gzip,sys,base64,struct
import numpy as np, fast_simplification
from scipy.spatial import cKDTree
D=sys.argv[1].rstrip('/')+'/'
V=[];F=[];g=''
for l in open(D+'3dobjs/base.obj'):
    if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('g '):g=l.split()[1]
    elif l.startswith('f ') and g in('body','helper-l-eye','helper-r-eye'):
        q=[int(x.split('/')[0])-1 for x in l.split()[1:]];F.append(q[:3]); 
        if len(q)==4:F.append([q[0],q[2],q[3]])
V=np.array(V);F=np.array(F)
def tgt(n,w):
    o=np.zeros_like(V)
    for l in gzip.open(D+'targets/macrodetails/'+n+'.target.gz','rt'):
        p=l.split()
        if len(p)==4 and p[0]!='#':o[int(p[0])]=[float(x) for x in p[1:]]
    return o*w
def body(s):
    r=V.copy()
    for e in('african','asian','caucasian'):r+=tgt(f'{e}-{s}-young',1/3)
    m=.6 if s=='male' else .5
    r+=tgt(f'universal-{s}-young-averagemuscle-averageweight',1-m)+tgt(f'universal-{s}-young-maxmuscle-averageweight',m)
    return r
rig=json.load(open(D+'rigs/standard/rig.game_engine.json'));rig=rig.get('bones',rig)
W=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
# grupos "joint-*" do obj dão a posição das juntas
J={};g=''
for l in open(D+'3dobjs/base.obj'):
    if l.startswith('g '):g=l.split()[1]
    elif l.startswith('f ') and g.startswith('joint'):J.setdefault(g,set()).update(int(x.split('/')[0])-1 for x in l.split()[1:])
def jp(P,j):
    if j['strategy']=='CUBE':ix=list(J[j['cube_name']])
    elif j['strategy']=='VERTEX':ix=[j['vertex_index']]
    else:ix=j['vertex_indices']
    return P[ix].mean(0)
B=['pelvis','spine_01','spine_02','spine_03','neck_01','head']+[b+s for s in('_l','_r') for b in('clavicle','upperarm','lowerarm','hand','thigh','calf','foot','ball')]
par=lambda b:rig[b]['parent']
def fold(b):
    while b not in B:
        if b=='Root' or not b:return 'pelvis'
        b=par(b)
    return b
M=np.zeros((len(V),len(B)+2))
for b,l in W.items():
    for i,w in l:M[i,B.index(fold(b))]+=w
P={};OF={}
for s in('male','female'):
    p=body(s);js=np.array([jp(p,rig[b]['head']) for b in B]);tip=np.array([jp(p,rig[b]['tail']) for b in B])
    y0=p[np.unique(F)][:,1].min();k=1/ (js[B.index('thigh_l')][1]-y0) *.92   # mesma altura de quadril nos dois
    off=np.array([0,-y0,-js[0][2]]);OF[s]=(off,k);P[s]=((p+off)*k,(js+off)*k,(tip+off)*k)
u=np.unique(F);inv=-np.ones(len(V),int);inv[u]=np.arange(len(u));f=inv[F]
pm=P['male'][0][u]
N=9000
v2,f2=fast_simplification.simplify(pm.astype(np.float32),f.astype(np.int32),target_count=N,agg=3)
_,ni=cKDTree(pm).query(v2)
# nas duas formas a malha usa os mesmos vértices de origem
fem=P['female'][0][u][ni];mal=pm[ni]
w=M[u][ni];w=np.hstack([w,np.zeros((len(w),4))]);w/=w.sum(1,keepdims=True)
# dedos (menos o polegar) em dois ossos, para a mão fechar na barra
DE=['index','middle','ring','pinky'];FI=np.zeros((len(V),4))
for si,x in enumerate(('_l','_r')):
    for d in DE:
        for n in(1,2,3):
            for i,v in W[f'{d}_0{n}{x}']:FI[i,si*2+(n>1)]+=v
FI=FI[u][ni]
# torção do antebraço dividida em dois ossos
for si,s in enumerate(('_l','_r')):
    a=P['male'][1][B.index('lowerarm'+s)];b=P['male'][1][B.index('hand'+s)];d=b-a
    t=np.clip(((mal-a)@d)/(d@d),0,1);i=B.index('lowerarm'+s);w[:,len(B)+si]=w[:,i]*t;w[:,i]*=1-t
for si,x in enumerate(('_l','_r')):
    h=B.index('hand'+x);f1=np.minimum(FI[:,si*2],w[:,h]);w[:,h]-=f1;f2_=np.minimum(FI[:,si*2+1],w[:,h]);w[:,h]-=f2_;w[:,len(B)+2+si*2]=f1;w[:,len(B)+3+si*2]=f2_
ix=np.argsort(-w,1)[:,:4];ww=np.take_along_axis(w,ix,1);ww/=ww.sum(1,keepdims=True)
wb=np.floor(ww*255).astype(int);wb[:,0]+=255-wb.sum(1)
# descarta triângulos degenerados e reordena
ff=f2[(ni[f2[:,0]]!=ni[f2[:,1]])&(ni[f2[:,1]]!=ni[f2[:,2]])&(ni[f2[:,0]]!=ni[f2[:,2]])]
uq,iv=np.unique(ni,return_inverse=True);first=np.array([np.where(ni==q)[0][0] for q in uq]);ff=iv[ff];mal,fem,ix,wb=mal[first],fem[first],ix[first],wb[first]
o=[];seen={}
for i in ff.ravel():
    if i not in seen:seen[i]=len(seen);o.append(i)
ff=np.array([[seen[i] for i in t] for t in ff]);mal,fem,ix,wb=mal[o],fem[o],ix[o],wb[o]
q=lambda a:np.round(a*16000).astype('<i2')
raw=struct.pack('<HH',len(mal),len(ff))+q(mal).T.tobytes()+(q(fem)-q(mal)).astype('<i2').T.tobytes()+ix.astype('u1').T.tobytes()+wb.astype('u1').T.tobytes()
fl=ff.ravel().astype(int);raw+=np.diff(np.concatenate([[0],fl])).astype('<i2').tobytes()
z=gzip.compress(raw,9,mtime=0)
jm=[[[round(float(x),3) for x in r] for r in P[s][1]] for s in P]
hx=[]
for n in P:
    p=body(n);g=lambda b:jp(p,rig[b]['head']);d=g('middle_02_l')-g('hand_l');d/=np.linalg.norm(d);c=np.cross(d,g('index_01_l')-g('pinky_01_l'));c-=d*(c@d);c/=np.linalg.norm(c);hx.append([[round(float(x),3) for x in d],[round(float(x),3) for x in c]])
fj=[[[round(float(x),3) for x in np.mean([jp((body(n)+OF[n][0])*OF[n][1],rig[f'{d}_0{k}_l']['head']) for d in DE],0)] for k in(1,2)] for n in P]
print(json.dumps(dict(j=jm,f=fj,h=hx,b=base64.b64encode(z).decode()),separators=(',',':')))
