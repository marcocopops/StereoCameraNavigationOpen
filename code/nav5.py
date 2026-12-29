"""v5 : la position suivie garde la main. Les positions rivales trouvees dans la ria sont suivies en parallele sur les memes
images ; on ne change que si l'une d'elles explique nettement mieux les mesures cumulees. usage : serie.py nav5 <duree_s> <graine>"""
import nav4
from nav4 import *
nav4.CEXIT=1.5
FORCE=os.environ.get('FORCE')
SEUIL,VUES=float(os.environ.get("SEUIL",80)),8     # 45 au depart ; releve apres 11 faux changements sur 142 trajets
class Nuage:
  def __init__(s,p,n=600,sp=60.):
    s.n=n;s.S=np.c_[p[0]+rng.normal(0,sp/M,n),p[1]+rng.normal(0,sp/M,n),p[2]+rng.normal(0,.04,n),p[3]+rng.normal(0,.5,n),rng.normal(1,.03,n)];s.lw=np.zeros(n);s.Z=0.;s.ref=0.;s.vues=0
  def W(s): w=np.exp(s.lw-s.lw.max());return w/w.sum()
  def tirage(s): n=s.n;return s.S[np.searchsorted(np.cumsum(s.W()),(rng.random()+np.arange(n))/n).clip(0,n-1)]
  def bouge(s,f,r,d):
    n=s.n
    if 1/np.sum(s.W()**2)<n/2: s.S=s.tirage();s.lw=np.zeros(n)
    S=s.S;f=f/S[:,4]+rng.normal(0,1.2,n);r=r/S[:,4]+rng.normal(0,1.2,n);a,c=np.sin(S[:,2]),np.cos(S[:,2])
    S[:,0]+=f*a+r*c;S[:,1]+=-f*c+r*a;S[:,2]+=d+rng.normal(0,.012,n);S[:,3]+=rng.normal(0,.05,n)
  def voit(s,o,b,rel,sec):
    l=poids(s.S,o,rel,sec)
    if not np.isnan(b): l=l-.5*np.minimum(((s.S[:,3]-b)/.7)**2,20)
    m0=s.lw.max();w0=np.exp(s.lw-m0).sum();s.lw=s.lw+l;m=s.lw.max();s.Z+=m+np.log(np.exp(s.lw-m).sum())-m0-np.log(w0);s.vues+=1
  def affine(s,p,o,rel,sec):                      # moitie du nuage autour du recalage global, les mesures tranchent
    m=s.n//2;S=s.tirage();S[:m,:4]=np.c_[p[0]+rng.normal(0,25/M,m),p[1]+rng.normal(0,25/M,m),p[2]+rng.normal(0,.015,m),p[3]+rng.normal(0,.3,m)];s.S=S;s.lw=poids(S,o,rel,sec)
  def pos(s): return moyenne(s.S,s.W())
PRES=((20,32),(28,40),(38,52),(50,66))             # lignes sous l'horizon ou apparaissent les rochers bas, entre 60 et 300 m
def rochers(gl,gr,angs,b):
  """Obstacles bas et proches : disparite nettement superieure a celle de la mer sur la meme ligne. Rend (angle, distance)."""
  c0=HB//2;n=len(angs);C=np.zeros((len(PRES),n))
  for i,a in enumerate(angs):
    x=int(round(WB/2+f0*np.tan(a)))
    if not 30<x<WB-30: continue
    for k,(y0,y1) in enumerate(PRES):
      if gl[c0+y0:c0+y1,x-24:x+25].std()<2.5: continue
      d,q=match(gl,gr,x,c0+y0,c0+y1,-5,170)
      if q>.75 and d-b>y1*B/HC+2.5: C[k,i]=(d-b)*np.cos(a)
  D=C.max(0);return [(float(angs[i]),float(FB/D[i])) for i in range(n) if D[i]>0 and (np.abs(D[max(0,i-2):i+3]-D[i])<1.5+.1*D[i]).sum()>=3]
class Bateau(nav4.Bateau):
  pres=()
  def avant(s):
    if os.environ.get('FAUX'): return super().avant()
    b0,_,bb,g=profil3(*paire(s.x,s.y,np.degrees(s.h),s.des,t=rng.uniform(0,99)),A60);b=float(np.median(bb))-1. if len(bb)>8 else np.nan;c=0. if np.isnan(b) else b
    s.pres=rochers(*g,A60,c);return complete(b0,*g,A60,c),b
  def tour(s):                                    # tour3 + rochers bas tout autour
    if os.environ.get('FAUX'): return super().tour()
    s.n+=1;t=rng.uniform(0,99);S=[];bb=[];o=np.full(360,np.nan);s.pres=[]
    for c in range(6): P_=paire(s.x,s.y,np.degrees(s.h)-150+60*c,s.des,t=t);b0,_,b_,g=profil3(*P_,A60);S.append((b0,g));bb+=b_
    b=float(np.median(bb))-1. if len(bb)>8 else 0.
    for c,(b0,g) in enumerate(S): o[c*60:c*60+60]=complete(b0,*g,A60,b);s.pres+=[(wrap(a+np.radians(-150+60*c)),q) for a,q in rochers(*g,A60,b)]
    return o,b
def devant(w,dh,seuil): return [a for a,r in w.pres if r<seuil and abs(a-np.clip(dh,-.4,.4))<.3]
def candidats(T,k):
  x,y,h=T.p[-1];odo=[((a-x)*np.cos(h)+(b-y)*np.sin(h),-(a-x)*np.sin(h)+(b-y)*np.cos(h),c-h) for a,b,c in T.p[-k:]];L=[]
  for c,q in fuse2(FULL,[remplir(z) for z in T.o[-k:]],odo,b0=float(np.median(T.b[-k:])),sb=1.,tout=True):
    if all(ecart(q,r)>200 for _,r in L): L.append((c,q))
  return L,(L[1][0]-L[0][0] if len(L)>1 else 999.)
def cap_libre(o,b,vers=0.,w=None):                       # terre en vue entre 800 m et 2 km si possible ; sinon vers la terre, jamais vers le large
  z=np.where(np.isnan(o)|(o==0),0,o-b*SEC);near=np.array([np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90) for i in range(0,360,10)]);a=np.radians(np.arange(0,360,10))-np.pi
  l=~np.isnan(o)&(z<1);gx_,gy_=np.mean(l*np.cos(FULL)),np.mean(l*np.sin(FULL))   # direction du large (horizon sans terre) : a fuir
  ev_=np.zeros(36)
  for e,r in(w.pres if w is not None else ()):
    if r<230: ev_=np.maximum(ev_,40*(np.abs(wrap(a-e))<.45))
  return a[(ev_+np.maximum(near,3)+(near<3)*(6+5*(3-near))+(near>25)*30+4*np.abs(wrap(a-vers))+30*(gx_*np.cos(a)+gy_*np.sin(a))).argmin()]
def bouche(o,b,rel,sec,dh,seuil=150):             # obstacle dans un couloir de +-15 deg, meme etroit (digue, rocher)
  z=np.where(np.isnan(o)|(o==0),0,o-(0. if np.isnan(b) else b)*sec);k=np.abs(rel-np.clip(dh,-.3,.3))<.26;q=np.sort(z[k]);return len(q)>3 and FB/max(q[-3],1)<seuil
def trajet(w,but,trace=None):
  T=Suivi();o,b=w.tour();T.ajoute(o,b);ev=[];prec=None
  def fin(r,err=None):
    d=dict(res=r,ev=ev,n_tours=w.n)
    if err is not None: d['err']=err
    return d
  while 1:                                        # 1. se reperer
    dh=cap_libre(o,b,0.,w)
    for j in range(5):
      u=w.move(float(dh));dh=0.
      if w.dead: return fin(w.dead+' phase 1')
      T.bouge(*u)
      if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=None))
      if j<4:
        oa,ba=w.avant();ba=b if np.isnan(ba) else ba
        pr=devant(w,0.,220)
        if pr or bouche(oa,ba,A60,S60,0.,220): oa,ba=w.tour();dh=cap_libre(oa,ba,0.,w)
    o,b=w.tour();T.ajoute(o,b)
    if len(T.o)>=4:
      L,m=candidats(T,6);p=L[0][1];ok=prec is not None and ecart(T.avance(*prec),p)<120;prec=(p.copy(),T.p[-1])
      if (ok and m>130) or w.n>=40: break
  if FORCE and len(L)>1: L[0],L[1]=L[1],L[0];p=L[0][1]   # essai : partir expres d'une fausse position
  ev.append(('depart',ecart(p,(w.x,w.y)),float(m)));A_=Nuage(p);R=[Nuage(q) for c,q in L[1:4]];route=None;err=[];prochain=10;att=0
  for t in range(260):
    spin=t>=prochain
    if spin: prochain=t+10;o,b=w.tour();rel,sec=FULL,SEC;T.ajoute(o,b)
    else: o,b=w.avant();rel,sec=A60,S60
    for N in[A_]+R: N.voit(o,b,rel,sec)
    E=A_.pos();arr=ecart(E,but)<40
    if spin or arr:
      if not spin: o,b=w.tour();rel,sec=FULL,SEC;T.ajoute(o,b);prochain=t+10
      L,m=candidats(T,5);p=L[0][1]
      if ecart(p,E)<=250:
        if m>60: A_.affine(p,o,rel,sec);E=A_.pos();arr=ecart(E,but)<40
      elif all(ecart(p,N.pos())>200 for N in R):  # nouvelle rivale
        ev.append(('rivale',ecart(E,(w.x,w.y)),ecart(p,(w.x,w.y)),float(m)));N=Nuage(p);N.ref=A_.Z;R.append(N)
    D=[N.Z-(A_.Z-N.ref) for N in R]               # evidence cumulee de chaque rivale moins celle de la position suivie
    if R:
      i=int(np.argmax(D));N=R[i]
      if N.vues>=VUES and D[i]>SEUIL:
        ev.append(('recale',ecart(E,(w.x,w.y)),ecart(N.pos(),(w.x,w.y)),D[i]));V_=A_;z=A_.Z
        R=[q for q in R if q is not N]
        for q in R: q.ref+=N.Z-z-D[i]             # chaque rivale garde son retard sur la position suivie, augmente de l'avance de la nouvelle
        V_.ref=0.;V_.Z=N.Z-D[i];V_.vues=N.vues;A_=N;R.append(V_);route=None;E=A_.pos();arr=ecart(E,but)<40;D=[q.Z-(A_.Z-q.ref) for q in R]
    k=[i for i in np.argsort(D)[::-1] if D[i]>-60 and ecart(R[i].pos(),E)>100][:4]
    if arr and any(D[i]>-10 for i in k) and att<15: att+=1;arr=False   # rivale encore credible : continuer a observer autour du but
    R=[R[i] for i in k]
    err.append(ecart(E,(w.x,w.y)))
    if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=tuple(E)))
    if arr: return fin('arrive',err)
    if route is None or t%8==0:
      try: route=plan(np.clip(E[:2],5,[Wd-6,H-6]),but)
      except KeyError: route=np.array([E[:2],but])
    i=np.hypot(route[:,0]-E[0],route[:,1]-E[1]).argmin();q=route[min(i+int(110/M/CELL),len(route)-1)]
    dh=float(np.clip(wrap(np.arctan2(q[0]-E[0],-(q[1]-E[1]))-E[2]),-1.5,1.5))
    pr=devant(w,dh,150)
    if pr or bouche(o,b,rel,sec,dh): oo,bb=w.tour();dh=float(cap_libre(oo,bb,dh,w))
    w.pres=()
    u=w.move(dh)
    if w.dead: return fin(w.dead,err)
    T.bouge(*u)
    for N in[A_]+R: N.bouge(*u)
  return fin('non arrive',err)
