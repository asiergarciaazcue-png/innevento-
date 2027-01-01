import sys,json,pickle,os,numpy as np
from multiprocessing import Pool
sys.path.insert(0,'../../../.claude/skills/taller-compositivo/scripts');sys.dont_write_bytecode=True
import componer as C,motor_cs80 as M,base as B
from scipy import signal as S
from scipy.ndimage import gaussian_filter1d as G
SR,SB,TAU=44100,22050,2*np.pi
hz=M.hz
def metal(a):
    """Voz de CS-80: dos cadenas, filtro que se abre con la presión, cinta (glissando), vibrato de presión y caída final."""
    clave,t0,notas,vel,amp,sem,at0,cola,cae,pan=a
    T=sum(d for _,d in notas);n=int((T+cola)*SB);t=np.arange(n)/SB;st=32;tc=t[::st];nc=len(tc);r=np.random.default_rng(sem)
    p,fe,am,vb=(np.zeros(nc) for _ in range(4));c=0
    for i,(m,d) in enumerate(notas):
        k=(tc>=c)&((tc<c+d) if i<len(notas)-1 else True);u=tc[k]-c;at=min(at0,d*.6);s=np.sin(np.clip(u/at,0,1)*np.pi/2)**2
        p[k]=m
        if i:
            dm=notas[i-1][0]-m;g=.05 if abs(dm)<3 else .3;p[k]+=dm*(1-np.clip(u/g,0,1)**.7)     # cinta en los saltos
        elif at0<1:p[k]-=.6*np.exp(-u/.06)
        fe[k]=np.where(u<at,-1+2.2*s,1.2*np.exp(-np.maximum(0,u-at)/1.8))+.7*np.clip((u-1.4)/2.4,0,1)*np.clip((d-2)/1.5,0,1)
        am[k]=.6+.4*s;vb[k]=np.clip((u-.8)/1.6,0,1);c+=d
    if cae:p-=cae*np.clip((tc-(T-2.2))/(2.2+cola*.6),0,1)**1.6
    sg=lambda x,q:G(x,q*SB/st,mode='nearest')
    p=sg(p,.03);fe=sg(fe,.03);am=sg(am,.03);vb=sg(vb,.06)
    dv=M._deriva(nc,SB/st,.6,sem);p=p+(.2 if at0<1 else .05)*vb*np.sin(TAU*(5.1*tc+.12*np.sin(TAU*.27*tc)))+.04*dv
    up=lambda x:np.interp(t,tc,x);pf=up(p)
    e=up(am)*np.sin(np.clip(t/(.09 if at0<1 else .5),0,1)*np.pi/2)**2*np.clip((T+cola-t)/cola,0,1)**1.6
    l1,l2=np.clip(760*vel*2**(1.5*up(fe)),180,8000),np.clip(1100*vel*2**(1.3*up(fe)),180,8500)
    hpf=np.full(n,80.);o=[]
    for ch in(-1,1):
        en=ch*.05+.04*np.sin(TAU*.6*t+ch*1.4+sem)
        x=M._cadena(hz(pf+en),l1,hpf,1.4,.7,None,sem+ch)+.8*M._cadena(hz(pf-en*1.3),l2,np.clip(hpf*2.2,90,600),1.6,1.,.3+.08*np.sin(TAU*.4*t+ch),sem+5+ch)
        o.append(np.tanh(.75*(x+.35*np.sin(TAU*np.cumsum(hz(pf))/SB)))*e*(1+ch*pan))
    return clave,t0,(S.resample_poly(np.array(o),2,1,axis=-1)*amp).astype(np.float32)
def voces(a):
    """Coro de sintetizador (glis corto) o voces de Flux que resbalan (glis largo)."""
    clave,linea,Ia,N2,sem,ch,glis,at=a;t=np.arange(N2)/SB;st=64;tc=t[::st];p=np.full(len(tc),float(linea[0][2]));g=np.zeros(len(tc))
    for t0,d,m in linea:
        k=tc>=t0;p[k]=m;q=(tc>=t0)&(tc<t0+d);g[q]=1
    f=lambda x,q:G(x,q*SB/st,mode='nearest');p=f(p,glis);g=f(g,at)
    p=np.interp(t,tc,p)+.06*M._deriva(N2,SB,.4,sem)+ch*.05+.045*np.sin(TAU*.63*t+sem*1.7+ch)
    v=np.clip(.25+.6*Ia[::st]+.2*M._deriva(len(tc),SB/st,.15,sem+7),0,1);mz=lambda a,b:a+(b-a)*v
    E=lambda k,fk:k**-1.1*B.res(fk,(mz(400,740),mz(800,1200),2650,3300),(1.3,.8,.2,.1),(95,130,240,300),.035)
    x=B.aditivo(hz(p),E,4600);so=S.sosfilt(S.butter(2,[700,3500],'band',fs=SB,output='sos'),np.random.default_rng(sem).standard_normal(N2))*.045
    y=S.resample_poly((x+so)*np.interp(t,tc,g),2,1);a_=.85 if ch<0 else .25
    return clave,0.,np.array([y*a_,y*(1.1-a_)]).astype(np.float32)
def piano(m,v,sem,d=6.):
    n=int(d*SR);t=np.arange(n)/SR;f=hz(m);r=np.random.default_rng(sem);o=[]
    for ch in(-1,1):
        w=TAU*f*2**(ch*.03/12)*t;x=np.sin(w+(1.5*v*np.exp(-t/.5)+.25)*np.sin(w))*np.exp(-t/(2.4*(60/m)))+.16*v*np.sin(14.02*w)*np.exp(-t/.09)+.25*np.sin(2*w)*np.exp(-t/.9)
        o.append(x*(1+ch*.35*np.sin(TAU*4.1*t+r.uniform(0,6)))*np.clip(t/.004,0,1)*np.clip((d-t)/.5,0,1)*v)
    return np.array(o)
def campana(m,v,d=9.):
    t=np.arange(int(d*SR))/SR;o=[]
    for ch in(-1,1):o.append(sum(a*np.sin(TAU*hz(m)*q*(1+ch*.0006)*t+i)*np.exp(-t/(T*.9)) for i,(q,a,T) in enumerate(((.5,.5,4.5),(1,.9,3.5),(1.19,.45,2.6),(1.5,.3,2),(2,.6,2.2),(2.52,.3,1.3),(3.01,.25,1),(4.17,.18,.6),(5.43,.1,.35)))))
    return np.array(o)*v*np.clip(t/.003,0,1)
def golpe(v,d=6.):
    t=np.arange(int(d*SR))/SR;ph=TAU*np.cumsum(34+30*np.exp(-t/.06))/SR;x=np.sin(ph)*np.exp(-t/1.3)
    for q,a,T in((2.1,.5,.9),(3.15,.35,.7),(4.1,.2,.5)):x+=a*np.sin(TAU*36.7*q*t)*np.exp(-t/T)
    rn=np.random.default_rng(4).standard_normal((2,len(t)));r=S.sosfilt(S.butter(2,[60,420],'band',fs=SR,output='sos'),rn,axis=1)*np.exp(-t/.35)*.9
    return (x+r)*v*np.clip(t/.004,0,1)
def destello(v,sube=False):
    r=np.random.default_rng(11);N=int(7*SR);y=np.zeros((2,N));k=34
    for i in range(k):
        m=102-i*.9 if not sube else 72+i*.9;t0=int((i*.055+r.uniform(0,.02))*SR);n=N-t0;t=np.arange(n)/SR;f=hz(m)*(1+r.uniform(-.01,.01));x=(np.sin(TAU*f*t)+.4*np.sin(TAU*f*2.76*t))*np.exp(-t/r.uniform(.5,1.3));pn=r.uniform(.15,.85);y[0,t0:]+=x*pn;y[1,t0:]+=x*(1-pn)
    return y*v*.12
def lluvia(N):
    r=np.random.default_rng(21);x=r.standard_normal((2,N));y=.5*S.sosfilt(S.butter(1,[900,7000],'band',fs=SR,output='sos'),x,axis=1)+1.1*S.sosfilt(S.butter(2,[150,500],'band',fs=SR,output='sos'),x[::-1],axis=1)
    for _ in range(int(N/SR*26)):
        i=r.integers(0,N-4000);f=r.uniform(1400,5200);n=int(r.uniform(300,1500));t=np.arange(n)/SR;g=r.exponential(.5);pn=r.uniform();z=np.sin(TAU*f*(1+4*t)*t)*np.exp(-t*SR/n*4)*g;y[0,i:i+n]+=z*pn;y[1,i:i+n]+=z*(1-pn)
    return y*(1+.15*M._deriva(N,SR,.1,3))
def _w(j):return j[0](j[1])
def preparar():
    p=json.load(open('pared_v3.json'));pi,se,li,tot=C.construir(p);sp=60/p['bpm'];N=int((tot*sp+7)*SR);I=M._intensidad(se,sp,N//M.BLQ+2);return p,pi,se,li,tot,sp,N,I,np.interp(np.arange(N),np.arange(len(I))*M.BLQ,I)
if __name__=='__main__':
    p,pi,se,li,tot,sp,N,I,Is=preparar()
    if sys.argv[1]=='motor':pickle.dump(M.renderizar(p,pi,se,li,tot)[1],open('motor.pkl','wb'));sys.exit()
    en=lambda b:float(I[min(int(b*sp*100)+20,len(I)-1)]);J=[];sem=1
    sec=lambda b:next(i for i,s in enumerate(se) if b<s[1]+s[2]-1e-6)
    for b,ns in M._frases(pi['melodia']):
        i=en(b);s=sec(b);ns=[(m,d*sp) for m,d in ns];sem+=1
        if s==7 and b<se[7][1]+17:continue                               # al final lo toca el piano
        vel=np.interp(i,M.X,(.55,.6,.8,1,1.15,1.35));J.append((metal,('solo',b*sp+.02,ns,vel,1.,sem,.5,2.6,2 if s in(2,7) else 0,0.)))
        if s==5:J.append((metal,('solo',b*sp,[(m-12,d) for m,d in ns],vel*.9,.7,sem+300,.6,2.6,0,0.)))
    pads={};[pads.setdefault(b,[]).append((d/.98,m)) for b,d,m,_ in pi['pad']]
    from teoria import nota_pc
    for j,(s,b,d,a) in enumerate(li):
        if s in(0,6):continue
        i=en(b);D_=d*4*sp;ult=s==5 and j+1<len(li) and li[j+1][0]!=s;n_=sorted(m for _,m in pads[b]);r=40+(nota_pc(a.raiz)-40)%12
        for k,m in enumerate([r]+n_+([n_[-1]+12] if i>.8 else [])):J.append((metal,('metales',b*sp+.03*k*(i<.8),[(m,D_)],np.interp(i,M.X,(.38,.42,.55,.75,1,1.2)),.5,1000+j*9+k,min(1.6,D_*.5),2.2,7 if ult else 0,(-.5,.45,-.3,.5,0,.2)[k%6])))
    lin=[[] for _ in range(4)]
    for b in sorted(pads):
        for k,(d,m) in enumerate(sorted(pads[b],key=lambda z:z[1])):lin[k].append((b*sp,d*sp,m))
    I2=Is[::2]
    for k,l in enumerate(lin):
        for ch in(-1,1):J.append((voces,('coro',l,I2,len(I2),10*k+ch+3,ch,.03,.22)));
        J.append((voces,('fluxcoro',[(t,d,m+(12 if k==3 else 0)) for t,d,m in l],I2,len(I2),80+k,(-1)**k,.55,.3)))
    J.sort(key=lambda j:j[0] is not voces)
    st={}
    with Pool(4) as P:
        for c,t0,x in P.imap_unordered(_w,J,1):
            z=st.setdefault(c,np.zeros((2,N),np.float32));i=int(t0*SR);n=min(x.shape[1],N-i);z[:,i:i+n]+=x[:,:n]
    pickle.dump(st,open('voces.pkl','wb'));print({k:float(abs(v).max()) for k,v in st.items()})
