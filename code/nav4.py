"""Trajet complet guide par les IMAGES, v4 : depart confirme par deux recherches, recalage confirme, arrivee affinee.
usage : serie.py nav4 <duree_s> <graine>
En route : une paire stereo vers l'avant tous les 60 m, un tour d'horizon tous les 600 m.
A chaque tour d'horizon la position est recherchee dans TOUTE la ria et comparee a celle suivie."""
from vision3 import *
from fuse2 import *
from vision import remplir
A60=np.radians(np.arange(-30,30)+0.);S60=1/np.cos(A60)
class Bateau(World):
  def __init__(s,x,y,h):
    super().__init__(x,y,h);s.des=rng.normal(0,.05);s.n=0
  def avant(s):
    b0,_,bb,g=profil3(*paire(s.x,s.y,np.degrees(s.h),s.des,t=rng.uniform(0,99)),A60);b=float(np.median(bb))-1. if len(bb)>8 else np.nan
    return complete(b0,*g,A60,0. if np.isnan(b) else b),b
  def tour(s):
    s.n+=1;_,o,b,_=tour3(s.x,s.y,s.h,s.des,t=rng.uniform(0,99));return o,b
_g=np.load('monde/terrain.npz');_z=_g['Z'];_z=cv2.resize(_z,(round(_z.shape[1]*5/M),round(_z.shape[0]*5/M)),interpolation=cv2.INTER_NEAREST)
_z=cv2.copyMakeBorder(_z,0,max(0,H-_z.shape[0]),0,max(0,Wd-_z.shape[1]),cv2.BORDER_REPLICATE)[:H,:Wd];D3=dt((_z<float(__import__('os').environ.get('HAUT',0.1))).astype(np.uint8))   # relief visible = au moins HAUT metres
def faux(s,rel,sec):                            # FAUX=1 : mesures calculees (mise au point rapide), taux d'erreur releves sur les images
  r=cast2(D3,np.array([s.x]),np.array([s.y]),(rel+s.h)[None],4000.)[0]*M;b=f0*np.radians(s.des);d=FB/np.maximum(abs(r),20)
  o=np.where(r<0,0,d+b*sec+rng.normal(0,.4,len(r)));u=rng.random(len(r));o=np.where((u<.07)&(r>0),o-.35*d,o);o=np.where(u>.99,rng.uniform(5,60,len(r)),o);o[(u>.07)&(u<.09)]=np.nan
  return o,b+rng.normal(0,.3)
import os
if os.environ.get('FAUX'):
  Bateau.avant=lambda s:faux(s,A60,S60)
  def _t(s): s.n+=1;return faux(s,FULL,SEC)
  Bateau.tour=_t
PIV=3.15                                          # au moteur, le bateau peut pivoter presque sur place
def ecart(p,q): return np.hypot(p[0]-q[0],p[1]-q[1])*M
def cap_libre(o,b,vers=0.):                     # cap relatif degage le plus proche de 'vers', terre gardee en vue
  z=np.where(np.isnan(o),0,np.where(o==0,0,o-b*SEC));c=[]
  for i in range(0,360,10): c.append(np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90))
  near=np.array(c);a=np.radians(np.arange(0,360,10))-np.pi;return a[(near+8*(near<3)+4*np.abs(wrap(a-vers))).argmin()]
class Suivi:
  """Tours d'horizon memorises + odometrie, pour la recherche dans toute la ria."""
  def __init__(s): s.o=[];s.b=[];s.p=[];s.X=s.Y=s.H=0.
  def bouge(s,f,r,d): s.X+=f*np.cos(s.H)-r*np.sin(s.H);s.Y+=f*np.sin(s.H)+r*np.cos(s.H);s.H+=d
  def ajoute(s,o,b): s.o.append(o);s.b.append(b);s.p.append((s.X,s.Y,s.H));s.o,s.b,s.p=s.o[-6:],s.b[-6:],s.p[-6:]
  def avance(s,p,q):                            # position p connue a la pose q -> position a la derniere pose
    x,y,h=q;a,b,c=s.p[-1];dx,dy=a-x,b-y;f,d=dx*np.cos(h)+dy*np.sin(h),-dx*np.sin(h)+dy*np.cos(h)
    return np.array([p[0]+f*np.sin(p[2])+d*np.cos(p[2]),p[1]-f*np.cos(p[2])+d*np.sin(p[2]),p[2]+c-h])
  def cherche(s,k=6):
    x,y,h=s.p[-1];odo=[]                         # repere de la derniere vue
    for a,b,c in s.p[-k:]: dx,dy=a-x,b-y;odo.append((dx*np.cos(h)+dy*np.sin(h),-dx*np.sin(h)+dy*np.cos(h),c-h))
    p,m=fuse2(FULL,[remplir(q) for q in s.o[-k:]],odo,True,b0=float(np.median(s.b[-k:])),sb=1.);return p,m
def nuage(p,n=600): return np.c_[p[0]+rng.normal(0,60/M,n),p[1]+rng.normal(0,60/M,n),p[2]+rng.normal(0,.04,n),p[3]+rng.normal(0,.5,n),rng.normal(1,.03,n)]
def poids(S,o,rel,sec):
  S[:,0]=np.clip(S[:,0],2,Wd-4);S[:,1]=np.clip(S[:,1],2,H-4);v=~np.isnan(o);k=max(1,int(v.sum()//60))
  idx=np.where(v)[0][::k]
  if len(idx)<5: return np.zeros(len(S))
  r=cast2(D0,S[:,0],S[:,1],rel[idx][None]+S[:,2:3],4000.)*M;ex=r<0;r=np.maximum(np.abs(r),20);d=FB/r;ob=o[idx][None]
  e=(np.where(ob==0,0,ob-S[:,3:4]*sec[idx][None])-d)/np.sqrt(.25+(d*SMAP/r)**2);c=np.where(ex,np.maximum(e,0)**2+CEXIT,e*e)
  return -np.minimum(c,np.where(e<0,CLOIN,9)).sum(1)/12-(D0[S[:,1].astype(int),S[:,0].astype(int)]<=0)*5
def injecte(S,W_,p,o,rel,sec):                  # moitie du nuage autour du recalage global, les mesures tranchent
  n=len(S);m=n//2;S=S[np.searchsorted(np.cumsum(W_),(rng.random()+np.arange(n))/n).clip(0,n-1)]
  S[:m,:4]=np.c_[p[0]+rng.normal(0,25/M,m),p[1]+rng.normal(0,25/M,m),p[2]+rng.normal(0,.015,m),p[3]+rng.normal(0,.3,m)]
  lw=poids(S,o,rel,sec);lw-=lw.max();W_=np.exp(lw);return S,lw,W_/W_.sum()
def moyenne(S,W_): return np.array([W_@S[:,0],W_@S[:,1],np.arctan2(W_@np.sin(S[:,2]),W_@np.cos(S[:,2]))])
def trajet(w,but,trace=None):
  prec=None;T=Suivi();o,b=w.tour();T.ajoute(o,b);ev=[]
  def fin(r,E=None): return dict(res=r,ev=ev,n_tours=w.n)
  while 1:                                       # 1. se reperer : 4 a 8 tours d'horizon
    dh=cap_libre(o,b)                             # cap choisi au tour d'horizon, puis 300 m en surveillant l'avant
    for j in range(5):
      u=w.move(float(np.clip(dh,-PIV,PIV)));dh=dh-float(np.clip(dh,-PIV,PIV))
      if w.dead: return fin(w.dead+' phase 1')
      T.bouge(*u)
      if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=None))
      if j<4:
        oa,ba=w.avant();ba=b if np.isnan(ba) else ba;z=np.where(np.isnan(oa)|(oa==0),0,oa-ba*S60)
        if FB/max(np.percentile(z,85),1)<200: oa,ba=w.tour();dh=cap_libre(oa,ba)
    o,b=w.tour();T.ajoute(o,b)
    if len(T.o)>=4:
      p,m=T.cherche()
      ok=prec is not None and ecart(T.avance(*prec),p)<120;prec=(p.copy(),T.p[-1])
      if (ok and m>130) or w.n>=40: break
  ev.append(('depart',ecart(p,(w.x,w.y)),float(m)));S=nuage(p);n=len(S);lw=np.zeros(n);route=None;err=[];sus=None;prochain=10
  for t in range(260):
    spin=t>=prochain
    if spin: prochain=t+10
    if not spin: o,b=w.avant();rel,sec=A60,S60
    else: o,b=w.tour();rel,sec=FULL,SEC;T.ajoute(o,b)
    lw+=poids(S,o,rel,sec)
    if not np.isnan(b): lw+=-.5*((S[:,3]-b)/.7)**2
    lw-=lw.max();W_=np.exp(lw);W_/=W_.sum();E=np.array([W_@S[:,0],W_@S[:,1],np.arctan2(W_@np.sin(S[:,2]),W_@np.cos(S[:,2]))])
    arr=ecart(E,but)<40
    if spin or arr:                              # 2. verification dans toute la ria
      if arr and not spin: oo,bb_=w.tour();T.ajoute(oo,bb_)
      p,m=T.cherche(5);g=ecart(p,E)
      if arr and not spin: o,b,rel,sec=oo,bb_,FULL,SEC
      if g>250:                                  # desaccord : on ne change d'avis que si une 2e recherche confirme
        arr=False
        if m>60:
          if sus is not None and ecart(T.avance(*sus),p)<150:
            ev.append(('recale',ecart(E,(w.x,w.y)),ecart(p,(w.x,w.y)),float(m)));S=nuage(p);lw=np.zeros(n);W_=np.ones(n)/n;E=p[:3].copy();route=None;sus=None
          else: ev.append(('doute',ecart(E,(w.x,w.y)),ecart(p,(w.x,w.y)),float(m)));sus=(p.copy(),T.p[-1]);prochain=t+3
      else:
        sus=None
        if m>60: S,lw,W_=injecte(S,W_,p,o,rel,sec);E=moyenne(S,W_);arr=ecart(E,but)<40
      if arr: err.append(ecart(E,(w.x,w.y)));r=fin('arrive');r['err']=err;return r
    err.append(ecart(E,(w.x,w.y)))
    if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=tuple(E)))
    if route is None or t%8==0:
      try: route=plan(np.clip(E[:2],5,[Wd-6,H-6]),but)
      except KeyError: route=np.array([E[:2],but])
    i=np.hypot(route[:,0]-E[0],route[:,1]-E[1]).argmin();q=route[min(i+int(110/M/CELL),len(route)-1)]
    dh=float(np.clip(wrap(np.arctan2(q[0]-E[0],-(q[1]-E[1]))-E[2]),-.8,.8))
    b1=0. if np.isnan(b) else b;z=np.where(np.isnan(o)|(o==0),0,o-b1*sec);k=np.abs(rel-np.clip(dh,-.5,.5))<.2   # 3. securite : la route est-elle libre ?
    if FB/max(np.percentile(z[k],80),1)<150:
      oo,bb_=w.tour();dh=float(np.clip(cap_libre(oo,bb_,dh),-1.6,1.6))
    f,r_,d=w.move(dh)
    if w.dead: r=fin(w.dead);r['err']=err;return r
    T.bouge(f,r_,d)
    if 1/np.sum(W_**2)<n/2: S=S[np.searchsorted(np.cumsum(W_),(rng.random()+np.arange(n))/n).clip(0,n-1)];lw=np.zeros(n)
    f=f/S[:,4]+rng.normal(0,1.2,n);r_=r_/S[:,4]+rng.normal(0,1.2,n);s,c=np.sin(S[:,2]),np.cos(S[:,2])
    S[:,0]+=f*s+r_*c;S[:,1]+=-f*c+r_*s;S[:,2]+=d+rng.normal(0,.012,n);S[:,3]+=rng.normal(0,.05,n)
  r=fin('non arrive');r['err']=err;return r
