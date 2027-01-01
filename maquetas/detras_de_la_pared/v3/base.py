import sys,json,numpy as np
from multiprocessing import Pool
sys.path.insert(0,'../../../.claude/skills/taller-compositivo/scripts'); sys.dont_write_bytecode=True
import componer as C, motor_cs80 as M
from scipy import signal as S
from scipy.ndimage import gaussian_filter1d as G
from scipy.io import wavfile
SR,SB,TAU=44100,22050,2*np.pi
hz=M.hz
def res(f,fs,gs,bws,base):return base+sum(g/(1+((f-c)/b)**2) for c,g,b in zip(fs,gs,bws))
def aditivo(f,env,tope):
    """env(k,f_k)->amplitud a ritmo de control"""
    st=64;x=np.arange(len(f));xc=x[::st];ph=TAU*np.cumsum(f)/SB;o=np.zeros(len(f))
    for k in range(1,int(tope/f.min())+1):
        a=env(k,f[::st]*k)*np.clip((tope-f[::st]*k)/800,0,1)
        if a.max()>1e-4:o+=np.interp(x,xc,a)*np.sin(k*ph+k*k*.7)
    return o
def saxo(a):
    notas,I,sem=a;r=np.random.default_rng(sem);cola=.35;Tt=sum(d for _,d in notas);n=int((Tt+cola)*SB);t=np.arange(n)/SB
    p=np.zeros(n);d=np.zeros(n);vb=np.zeros(n);lig=np.ones(n);c=0
    for i,(m,l) in enumerate(notas):
        a0=int(c*SB);a1=n if i==len(notas)-1 else int((c+l)*SB);u=t[a0:a1]-c;q=u/l
        p[a0:a1]=m-(1.1 if i==0 else .35)*np.exp(-u/(.07 if i==0 else .035))
        d[a0:a1]=(.55+.45*np.sin(np.pi*np.clip(q*.9+.12,0,1))) if l>=2 else .62+.1*i/len(notas)
        vb[a0:a1]=np.clip((u-.6)/1.1,0,1)*(l>=2)
        if i:lig*=1-.28*np.exp(-((t-c)/.025)**2)
        c+=l
    p-= .9*np.clip((t-(Tt-.12))/.4,0,1)**1.5
    p=G(p,.018*SB);d=G(d,.06*SB);vb=G(vb,.05*SB);w=np.sin(TAU*(4.9*t+.12*np.sin(TAU*.31*t)))
    p=p+.17*vb*w+.05*M._deriva(n,SB,1.2,sem)+.02*M._deriva(n,SB,9,sem+1)
    D=np.clip(d*(.42+.72*I)+.06*vb*w,.05,1.1);Dc=D[::64]
    sh=[1+.13*M._deriva(len(Dc),SB/64,5,sem*100+k) for k in range(70)]
    E=lambda k,fk:k**-(2.15-1.25*Dc)*res(fk,(560,1250,2700,4200),(1.5,.85,.5*Dc+.1,.25*Dc),(190,330,600,900),.22)*sh[min(k,69)]
    f=hz(p);x=aditivo(f,E,9500)
    gr=np.clip((D-.78)/.3,0,1);x*=1+gr*.5*np.sin(TAU*np.cumsum(f*.5+3*M._deriva(n,SB,6,sem+3))/SB)   # gruñido solo en lo alto
    ru=r.standard_normal(n);soplo=S.sosfilt(S.butter(2,[1100,5200],'band',fs=SB,output='sos'),ru)*(1+.7*np.sin(TAU*np.cumsum(f)/SB))
    ch=np.exp(-t/.05)
    x=np.tanh(1.1*x)+soplo*(.025+.04*(1-np.clip(D,0,1))+.12*ch)
    e=np.clip(t/.055,0,1)**.8*np.clip((Tt+cola-t)/cola,0,1)**1.3*lig*(.35+.8*D)*(1+.1*vb*w)
    return S.resample_poly(x*e,2,1)
def coro(a):
    linea,I,N2,sem,ch=a   # linea [(t,dur,midi)]
    t=np.arange(N2)/SB;p=np.zeros(N2)
    for t0,d,m in linea:p[int(t0*SB):]=m
    p=np.interp(t,t[::64],G(p[::64],.22*SB/64,mode='nearest'))+.09*M._deriva(N2,SB,.35,sem)+.03*ch
    v=np.clip(.35+.5*I+.3*M._deriva(N2,SB,.12,sem+7),0,1)[::64]
    mez=lambda a,b:a+(b-a)*v
    E=lambda k,fk:k**-1.15*res(fk,(mez(380,720),mez(760,1180),2600),(1.3,.8,.16),(95,130,260),.03)
    x=aditivo(hz(p),E,4200)
    so=S.sosfilt(S.butter(2,[700,3200],'band',fs=SB,output='sos'),np.random.default_rng(sem).standard_normal(N2))*.05
    return ch,(x+so)*(.8+.2*M._deriva(N2,SB,.5,sem+9))
def fantasma(a):
    m,d,sem=a;n=int(d*SB);t=np.arange(n)/SB   # continúa la nota del saxo con una voz de Flux que se tuerce
    y=M._flux_voz(d,[(0,m),(d*.5,m),(d,m-.5)],.22,sem);e=np.sin(np.clip(np.arange(y.shape[1])/y.shape[1],0,1)*np.pi)**1.2
    return y*e
def sala(n,rt,pre,sem,bandas):
    r=np.random.default_rng(sem);t=np.arange(n)/SR;o=[]
    for _ in(0,1):
        h=sum(S.sosfilt(S.butter(2,b,'band',fs=SR,output='sos'),r.standard_normal(n))*10**(-3*t/(rt*k)) for b,k in bandas)*np.minimum(1,t/.05)
        o.append(np.concatenate([np.zeros(int(pre*SR)),h/np.sqrt((h**2).sum())]))
    return o
if __name__=='__main__':
    p=json.load(open('pared_v2.json'));pistas,secc,lista,total=C.construir(p);sp=60/p['bpm']
    import os,pickle
    if not os.path.exists('motor.pkl'):pickle.dump(M.renderizar(p,pistas,secc,lista,total)[1],open('motor.pkl','wb'))
    st=pickle.load(open('motor.pkl','rb'));N=st['pad'].shape[1];tt=np.arange(N)/SR
    I=M._intensidad(secc,sp,N//M.BLQ+2);Is=np.interp(np.arange(N),np.arange(len(I))*M.BLQ,I)
    I2=Is[::2];N2=len(I2);sec=lambda b:next(i for i,s in enumerate(secc) if b<s[1]+s[2]-1e-6)
    fr=M._frases(pistas['melodia']);lin=[[] for _ in range(4)]
    pads={};[pads.setdefault(b,[]).append((b*sp,d*sp/.98,m)) for b,d,m,_ in pistas['pad']]
    for b in sorted(pads):
        for k,x in enumerate(sorted(pads[b],key=lambda z:z[2])):lin[k].append(x)
    jobs=[(l,I2,N2,10*k+c+2,c) for k,l in enumerate(lin) for c in(-1,1)]
    with Pool(4) as P:
        c_=P.map_async(coro,jobs,1);s_=P.map_async(saxo,[([(m,d*sp) for m,d in ns],float(Is[int(b*sp*SR)+200]),k+1) for k,(b,ns) in enumerate(fr)],1)
        g_=P.map_async(fantasma,[(ns[-1][0],ns[-1][1]*sp*.6+4.5,k+70) for k,(b,ns) in enumerate(fr)],1)
        cc,ss,gg=c_.get(),s_.get(),g_.get()
    K=np.zeros((2,N))
    for ch,x in cc:
        y=S.resample_poly(x,2,1)[:N];a=.82 if ch<0 else .3;K[0,:len(y)]+=y*a;K[1,:len(y)]+=y*(1.12-a)
    sx,fan=np.zeros(N),np.zeros((2,N))
    synt=[2]                                             # en esta sección manda el sintetizador
    for k,(b,ns) in enumerate(fr):
        i=int((b*sp+.03+.02*np.sin(k*2.3))*SR);g=.0 if sec(b) in synt else 1.
        y=ss[k];n=min(len(y),N-i);sx[i:i+n]+=y[:n]*g
        j=int((b+sum(d for _,d in ns)-ns[-1][1]*.6)*sp*SR);z=gg[k];n=min(z.shape[1],N-j);fan[:,j:j+n]+=z[:,:n]
    # pedales del saxo: saturación, eco de cinta con vaivén y filtro
    sx=S.sosfilt(S.butter(2,110,'high',fs=SR,output='sos'),sx);sx/=np.abs(sx).max();sx=np.tanh(1.5*sx)/1.1
    eco=np.zeros((2,N));x=sx.copy()
    for r in range(1,6):
        x=S.sosfilt(S.butter(1,[250,2600*.84**r],'band',fs=SR,output='sos'),x)*.62
        ret=(.75*r+.0035*r*np.sin(TAU*.37*tt+r))*SR;y=np.interp(np.arange(N)-ret,np.arange(N),x,left=0)
        eco[r%2]+=y*.95;eco[(r+1)%2]+=y*.35
    B=[([150,400],1),([400,1500],1.05),([1500,4000],.75),([4000,9000],.35)];ir=sala(int(6.5*SR),5.5,.045,5,B)
    conv=lambda x:np.array([S.fftconvolve(x[c],ir[c])[:N] for c in(0,1)])
    est=lambda x:np.array([x,x])
    rms=lambda x:np.sqrt((x**2).mean(0)[(x**2).mean(0)>1e-8].mean())
    db=lambda v:10**(np.interp(Is,M.X,v)/20)
    saxo_=(est(sx)*.9+eco*.55+conv(est(sx)*.55+eco*.35)*1.5)*db((-17.5,-16,-14.5,-12.5,-10.5,-9.5))
    K=S.sosfilt(S.butter(2,140,'high',fs=SR,output='sos'),K)
    K=(K*.55+conv(K)*.9);K*=db((-25,-22.5,-20,-17,-14,-11))/rms(K)
    fan=(fan*.5+conv(fan)*.8);fan*=db((-28,-25,-23,-21,-19,-17))/rms(fan)
    aut=np.zeros(N)+.3
    for i,s in enumerate(secc):aut[int(s[1]*sp*SR):int((s[1]+s[2])*sp*SR)]=1.5 if i in synt else .75 if i==4 else .3
    aut=G(aut[::441],60);aut=np.interp(np.arange(N),np.arange(len(aut))*441,aut)
    st['cs80']=st.pop('solistas')*aut;st['saxo']=saxo_;st['coro']=K;st['flux_eco']=fan
    st['pad']=st['pad']*1.5;st['flux']=st['flux']*1.25;st['muro']=st['muro']*.6;st['aire']=st['aire']*1.3
    vac=np.ones(N)
    for s in secc:
        v=s[4].get('vacio_final')
        if v:fin=(s[1]+s[2])*sp;vac=np.minimum(vac,np.interp(tt,[fin-v*sp-.4,fin-v*sp,fin-.05,fin],[1,.25,.25,1]))
    final=np.clip((N/SR-tt)/6,0,1)**1.4
    for k in('saxo','coro','flux_eco'):st[k]=st[k]*vac*final
    mx=sum(st.values());ref=np.percentile(abs(mx),99.9);mx=np.tanh(mx/ref*1.0)
    mx=S.sosfilt(S.butter(2,28,'high',fs=SR,output='sos'),mx);assert np.isfinite(mx).all()
    esc=.8/abs(mx).max();wavfile.write('mezcla.wav',SR,(mx.T*esc*32767).astype(np.int16))
    for k,v in st.items():wavfile.write(f'st_{k}.wav',SR,(np.clip(v.T/ref*esc,-1,1)*32767).astype(np.int16))
    print('seccion       '+' '.join(f'{k[:7]:>7}' for k in st))
    for s in secc:
        a,b=int(s[1]*sp*SR),int((s[1]+s[2])*sp*SR);print(f'{s[0][:13]:13} '+' '.join(f'{10*np.log10(((v[:,a:b]/ref*esc)**2).mean()+1e-12):7.1f}' for v in st.values()),f'| {10*np.log10(((mx[:,a:b]*esc)**2).mean()):.1f}')
