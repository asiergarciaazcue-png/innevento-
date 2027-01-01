import pickle,numpy as np,sys
from piezas3 import *
from scipy.io import wavfile
p,pi,se,li,tot,sp,N,I,Is=preparar();mo=pickle.load(open('motor.pkl','rb'));vo=pickle.load(open('voces.pkl','rb'));tt=np.arange(N)/SR;Z=lambda:np.zeros((2,N))
INI=[s[1] for s in se];bar=lambda s,c:(INI[s]+4*(c-1))*sp
def pon(z,t,x,g=1.):
    i=int(t*SR);n=min(x.shape[1],N-i);z[:,i:i+n]+=x[:,:n]*g
pn,ca,go,de=Z(),Z(),Z(),Z();r=np.random.default_rng(5)
for k,(b,d,m,v) in enumerate(pi['arpegio']):
    if r.uniform()<.38 and k%4:continue
    pon(pn,b*sp+r.uniform(0,.035),piano(m-(12 if k%4==3 else 0),r.uniform(.5,.85),k))
b7=INI[7]
for b,ns in M._frases(pi['melodia']):
    if b<b7:continue
    c=b
    for m,d in ns:pon(pn,c*sp+r.uniform(0,.04),piano(m,.85 if b<b7+24 else .7,int(c*9),8));c+=d
for c,ns in((1,(40,55,66)),(3,(38,55,71)),(5,(36,55,64)),(7,(40,55,67)),(9,(40,59))):
    for j,m in enumerate(ns):pon(pn,bar(7,c)+.05+j*.11,piano(m,.5,900+c*7+j,9))
eco=Z();x=pn.copy()
for k in(1,2,3,4):
    x=S.sosfilt(S.butter(1,[200,2600],'band',fs=SR,output='sos'),x,axis=1)*.5;dl=int(.75*sp*k*SR);eco[:,dl:]+=x[::-1 if k%2 else 1,:N-dl]
pn+=eco
for s,c,v in((0,1,1),(0,5,.7),(1,1,.6),(2,1,.4),(3,1,.7),(3,5,.5),(5,1,1.5),(5,3,1.1),(5,5,1.3),(5,7,1.1),(6,1,1.2),(7,1,.45)):pon(go,bar(s,c),golpe(v))
for k in range(0,22,2):pon(go,INI[4]*sp+k*sp,golpe(.16+.018*k,2.5));pon(go,INI[4]*sp+(k+.38)*sp,golpe(.1+.012*k,2.5))
for s,c,m,v in((1,5,64,.35),(3,1,64,.7),(3,3,62,.5),(3,5,60,.6),(3,7,65,.5),(5,1,64,1),(5,5,60,.8),(5,7,65,.8),(7,1,64,.5),(7,9,59,.5)):pon(ca,bar(s,c)+.02,campana(m,v))
pon(de,bar(0,2),destello(.8));pon(de,bar(1,1),destello(.5));pon(de,bar(3,1),destello(.6));pon(de,bar(5,1)-1.9,destello(.7,True));pon(de,bar(5,1),destello(1.1));pon(de,bar(6,3),destello(.5))
ir=B.sala(int(8*SR),7.,.06,77,[([90,350],.95),([350,1400],1.05),([1400,3800],.7),([3800,9000],.3)])
conv=lambda x:np.array([S.fftconvolve(x[c],ir[c])[:N] for c in(0,1)])
vac=np.ones(N)
for s in se:
    v=s[4].get('vacio_final')
    if v:f=(s[1]+s[2])*sp;vac=np.minimum(vac,np.interp(tt,[f-v*sp-.35,f-v*sp,f-.05,f],[1,.2,.2,1]))
X_=None
T={ # nivel por sección (dB), envío a sala, corte grave
'solo':((X_,X_,-19,-17.5,-17,-13,X_,-29),1.5,110),'metales':((X_,-25,-25,-22,-18,-13,X_,-31),1.1,70),'coro':((-35,-35,-37,-22,-21,-16,-21,-31),1.0,160),'fluxcoro':((-31,-33,-33,-28,-25,-21,-24,-30),1.2,200),
'piano':((X_,-23,X_,-26,X_,X_,X_,-22.5),1.0,70),'golpes':((-25,-29,-31,-25,-24,-17,-25,-32),1.0,24),'campanas':((X_,-36,X_,-29,X_,-25,X_,-34),1.3,200),'destellos':((-37,-39,X_,-38,X_,-31,-38,X_),1.3,900),'lluvia':((-36,-41,-45,-46,-46,-44,-38,-37),0,0)}
src=dict(vo,piano=pn,golpes=go,campanas=ca,destellos=de,lluvia=lluvia(N));st={};lim=[(int(s[1]*sp*SR),int((s[1]+s[2])*sp*SR) if i<7 else N) for i,s in enumerate(se)]
for k,(nv,sal,hp) in T.items():
    x=src[k].astype(float)*vac
    if hp:x=S.sosfilt(S.butter(2,hp,'high',fs=SR,output='sos'),x,axis=1)
    g=np.zeros(N)
    w=x*.6+(conv(x)*sal if sal else x*.4);ult=0
    for (a,b),d in zip(lim,nv):                       # la ganancia se aplica antes de la sala para no cortar las colas
        e=np.sqrt((w[:,a:min(b,a+int(40*SR))]**2).mean());g[a:b]=10**(d/20)/e if d is not None and e>1e-7 else -1
    c=g[::441].copy();last=next(v for v in c if v>0)
    for i in range(len(c)):
        if c[i]<0:c[i]=last
        last=c[i]
    c=G(c,25,mode='nearest');g=np.interp(np.arange(N),np.arange(len(c))*441,c);y=x*g
    st[k]=y*.6+(conv(y)*sal if sal else y*.4)
for k,q in(('bajo',.62),('pad',.9),('flux',1.3),('muro',.45)):st[k]=mo[k].astype(float)*q
fin=np.clip((N/SR-tt)/7,0,1)**1.3;ent=np.clip(tt/2.5,0,1);st={k:v*fin*(ent if k=='lluvia' else 1) for k,v in st.items()}
mx=sum(st.values())
mx=S.sosfilt(S.butter(2,26,'high',fs=SR,output='sos'),mx);ref=np.percentile(abs(mx),99.95);mx=np.tanh(mx/ref*.95)+0;mx=S.sosfiltfilt(S.butter(1,13000,fs=SR,output='sos'),mx)
assert np.isfinite(mx).all()
q=lambda x:f'{max(-99,10*np.log10((x**2).mean()+1e-12)):6.1f}'
print(' '*13+' '.join(f'{k[:6]:>6}' for k in st))
for s,(a,b) in zip(se,lim):print(f'{s[0][:13]:13}'+' '.join(q(v[:,a:b]) for v in st.values()),'|',q(mx[:,a:b]))
g=np.interp(tt,[INI[0]*sp,INI[1]*sp,INI[2]*sp,INI[3]*sp,INI[5]*sp-2,INI[5]*sp,INI[6]*sp,INI[6]*sp+6,INI[7]*sp,tot*sp],[6,4.5,3,2,1,0,0,3,4.5,6.5])
y=mx*10**(g/20);y*=.5/abs(y).max();wavfile.write('mezcla.wav',SR,(y.T*(2**31-1)).astype(np.int32))
pickle.dump({k:v.astype(np.float32) for k,v in st.items()},open('st.pkl','wb'))
