"""Global fix v2: a ray leaving the map no longer means 'open sea' but 'at least as far as the edge'.
The camera alignment error also varies with the angle in the image (b / cos)."""
from nav import *
from scipy.optimize import minimize
@njit(cache=True)
def cast2(D,xs,ys,az,maxr):            # distance (px); negative = left the map frame at that distance
  n,k=az.shape;out=np.zeros((n,k),np.float32);h,w=D.shape
  for i in range(n):
    for j in range(k):
      dx=np.sin(az[i,j]);dy=-np.cos(az[i,j]);r=0.;res=-maxr
      while r<maxr:
        x=xs[i]+dx*r;y=ys[i]+dy*r
        if x<0 or y<0 or x>=w-1 or y>=h-1: res=-max(r,1.);break
        d=D[int(y),int(x)]
        if d<=0: res=max(r,.5) if d==0 else -max(r,1.);break
        r+=max(.5,d*.9)
      out[i,j]=res
  return out
import os;SMAP=25.;SIG2=float(os.environ.get('SIG2',.25));CEXIT=1.;CFAR=float(os.environ.get('CFAR',3))   # cost ceiling when the measurement is FARTHER than the map: low, invisible shore
r_=cast2(D0,gx,gy,np.tile(A,(len(gx),1)),4000.)*M;e_=(r_<0);ra=np.maximum(np.abs(r_),20)
p_=(FB/ra).astype(np.float32);i_=(1/np.sqrt(4*SIG2+(p_*(SMAP+10)/ra)**2)).astype(np.float32)
P3,I3,E3=[np.hstack([q,q]) for q in (p_,i_,e_)]
@njit(fastmath=True,cache=True)
def coarse3(P,I,X,obs,idx):
  n=P.shape[0];K=P.shape[1]//2;out=np.zeros((n,K),np.float32);cap=np.float32(9);far=np.float32(CFAR);one=np.float32(CEXIT);z=np.float32(0)
  for i in range(n):
    p=P[i];s=I[i];f=X[i];c=out[i]
    for q in range(len(idx)):
      a=idx[q]%K;o=obs[q]
      for h in range(K):
        e=(o-p[a+h])*s[a+h]
        v=(e*e if e>z else z)+one if f[a+h] else e*e
        lim=far if e<z else cap;c[h]+=v if v<lim else lim
  return out
SEC=1/np.cos(np.radians((np.arange(360)%60)-30.))
def fuse2(rel,obs,odo,detail=False,b0=0.,sb=3.,return_all=False):   # b0, sb: camera alignment measured on the sea, and its uncertainty
  sel=np.arange(0,360,8);idx=np.round(rel[sel]/(2*np.pi/180)).astype(np.int64);look=[];bestC=None
  for f,r,dh in odo:
    X=gx[:,None]+f*np.sin(A)[None]+r*np.cos(A)[None];Y=gy[:,None]-f*np.cos(A)[None]+r*np.sin(A)[None]
    iy=np.round((Y-6)/12).astype(int);ix=np.round((X-6)/12).astype(int);k=(iy>=0)&(ix>=0)&(iy<GI.shape[0])&(ix<GI.shape[1])
    look.append((np.where(k,GI[np.clip(iy,0,GI.shape[0]-1),np.clip(ix,0,GI.shape[1]-1)],-1),(np.arange(180)+int(round(dh/(2*np.pi/180))))%180))
  for b in (np.arange(-8,8.1,2) if sb>2 else b0+np.array([-1.,0.,1.])):
    T=np.full((len(gx),180),((b-b0)/sb)**2,np.float32)
    for (g,hh),o in zip(look,obs):
      C=coarse3(P3,I3,E3,np.where(o[sel]==0,0,o[sel]-b*SEC[sel])   # sky (exactly 0) = infinity, no bias
        .astype(np.float32),idx);T+=np.where(g>=0,C[g,hh[None]],9.*len(sel))
    if bestC is None: bestC=T;bb=np.full(T.shape,b)
    else: m=T<bestC;bestC[m]=T[m];bb[m]=b
  Cm=bestC.min(1);best=[]
  for i in np.argsort(Cm):
    if all(np.hypot(gx[i]-gx[j],gy[i]-gy[j])>40 for j in best): best.append(i)
    if len(best)==10: break
  o=np.array(odo);k3=np.arange(0,360,3);ob=np.array(obs)[:,k3]
  def f(p):
    s,c=np.sin(p[2]),np.cos(p[2]);X=p[0]+o[:,0]*s+o[:,1]*c;Y=p[1]-o[:,0]*c+o[:,1]*s
    if (X<1).any() or (Y<1).any() or (X>Wd-2).any() or (Y>H-2).any(): return 1e6
    r=cast2(D0,X,Y,rel[k3][None]+p[2]+o[:,2:3],4000.)*M;ex=r<0;r=np.maximum(np.abs(r),20);d=FB/r
    e=(np.where(ob==0,0,ob-p[3]*SEC[k3])-d)/np.sqrt(SIG2+(d*SMAP/r)**2);v=np.where(ex,np.maximum(e,0)**2+CEXIT,e*e)
    return np.minimum(v,np.where(e<0,CFAR,9)).sum()+((p[3]-b0)/sb)**2
  sols=[]
  for i in best:
    h=bestC[i].argmin();x0=np.array([gx[i],gy[i],A[h],bb[i,h]]);sx=np.array([x0,x0+[8,0,0,0],x0+[0,8,0,0],x0+[0,0,.03,0],x0+[0,0,0,2]])
    m=minimize(f,x0,method='Nelder-Mead',options=dict(initial_simplex=sx,maxiter=200,xatol=.05,fatol=.1));sols.append((m.fun,m.x))
  sols.sort(key=lambda t:t[0])
  if return_all: return sols
  if detail:                          # cost gap to the best solution located elsewhere (> 200 m)
    alt=[c for c,x in sols if np.hypot(x[0]-sols[0][1][0],x[1]-sols[0][1][1])*M>200];return sols[0][1],(alt[0]-sols[0][0] if alt else 999.)
  return sols[0][1]
