"""2D position finding: profile of distances to the coast -> position + heading, without GPS or compass."""
import cv2,json,sys,time,numpy as np
from numba import njit,prange
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter,map_coordinates
G=json.load(open('geo.json'));M=G['m_per_px'];rng=np.random.default_rng(int(sys.argv[2]) if len(sys.argv)>2 else 1)
MAP_=cv2.imread(__import__('os').environ.get('MAP','water.png'),0);WATER=tuple(G.get('water',(1100,900)))   # one point in the bay
lab=cv2.connectedComponents((MAP_>(200 if (MAP_==128).any() else 127)).astype(np.uint8))[1]
W=(lab==lab[WATER]).astype(np.uint8)          # connected water of the bay
H,Wd=W.shape
F,B=3326.,2.0;FB=F*B                              # 4K camera, 60 deg, 2 m baseline
@njit(parallel=True,cache=True)
def cast(D,xs,ys,az,maxr):
  n=len(xs);k=az.shape[1];out=np.zeros((n,k),np.float32);h,w=D.shape
  for i in prange(n):
    for j in range(k):
      dx=np.sin(az[i,j]);dy=-np.cos(az[i,j]);r=0.;res=np.inf
      while r<maxr:
        x=xs[i]+dx*r;y=ys[i]+dy*r
        if x<0 or y<0 or x>=w-1 or y>=h-1: break
        d=D[int(y),int(x)]
        if d<=0: res=r;break
        r+=max(.5,d*.9)
      out[i,j]=res
  return out
dt=lambda w:cv2.distanceTransform(w,cv2.DIST_L2,5).astype(np.float32)
D0=dt(W);D0[MAP_==128]=-1                     # 128 = off the map: unknown, same rule as the edge of the frame
def warp(sig):                                     # "reality" differs from the map
  f=[gaussian_filter(rng.normal(size=(H//8+1,Wd//8+1)),15) for _ in 'xy']
  f=[cv2.resize((q/q.std()*sig/M).astype(np.float32),(Wd,H)) for q in f]
  yy,xx=np.mgrid[:H,:Wd].astype(np.float32)
  return dt(cv2.remap(W,xx+f[0],yy+f[1],cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE))
A=2*np.pi*np.arange(180)/180
gy,gx=np.mgrid[6:H:12,6:Wd:12];ok=D0[gy,gx]>8;gx=gx[ok].astype(float);gy=gy[ok].astype(float)
R=cast(D0,gx,gy,np.tile(A,(len(gx),1)),4000.)*M
P=(FB/np.maximum(R,20)).astype(np.float32);SP=np.sqrt(1**2+(P*25/np.maximum(np.where(np.isinf(R),1e9,R),20))**2).astype(np.float32)
@njit(parallel=True,cache=True)
def coarse(P,S,obs,idx):
  n,K=P.shape;out=np.zeros((n,K),np.float32)
  for i in prange(n):
    for h in range(K):
      c=0.
      for q in range(len(idx)):
        t=(idx[q]+h)%K;e=(obs[q]-P[i,t])/S[i,t];c+=min(e*e,9.)
      out[i,h]=c
  return out
def model(p,rel):
  return cast(D0,np.array([p[0]]),np.array([p[1]]),(rel+p[2])[None],4000.)[0]*M
def locate(rel,obs):
  sel=np.arange(len(rel))[::max(1,len(rel)//45)] if len(rel)>60 else np.arange(len(rel))
  idx=np.round(rel[sel]/(2*np.pi/180)).astype(int)
  BB=np.arange(-6,6.1,2);CC=[coarse(P,SP,(obs[sel]-b).astype(np.float32),idx)+(b/3)**2 for b in BB]
  kb=np.argmin([c.min(1) for c in CC],0);C=np.stack([CC[k][i] for i,k in enumerate(kb)])
  best=[];Cm=C.min(1)
  for i in np.argsort(Cm):
    if all(np.hypot(gx[i]-gx[j],gy[i]-gy[j])>40 for j in best): best.append(i)
    if len(best)==12: break
  sols=[]
  def res(p):
    r=model(p,rel);d=FB/np.maximum(r,20);s=np.sqrt(.5**2+(d*15/np.maximum(np.where(np.isinf(r),1e9,r),20))**2)
    e=(obs-d-p[3])/s
    return np.r_[np.sqrt(np.minimum(e*e,9)+0)*np.sign(e),p[3]/3]
  from scipy.optimize import minimize
  for i in best:
    x0=np.array([gx[i],gy[i],A[C[i].argmin()],BB[kb[i]]])
    f=lambda p:np.sum(res(p)**2)
    sx=np.array([x0,x0+[8,0,0,0],x0+[0,8,0,0],x0+[0,0,.03,0],x0+[0,0,0,2]])
    m=minimize(f,x0,method='Nelder-Mead',options=dict(initial_simplex=sx,maxiter=250,xatol=.05,fatol=.1));sols.append((m.fun,m.x))
  return min(sols,key=lambda t:t[0])[1]
LR=cv2.connectedComponents((cv2.imread('water_dem.png',0)>127).astype(np.uint8))[1];DR=dt((LR==LR[WATER]).astype(np.uint8))
from scipy.optimize import minimize
GI=np.full((H//12+2,Wd//12+2),-1);GI[(gy-6).astype(int)//12,(gx-6).astype(int)//12]=np.arange(len(gx))
BB=np.arange(-6,6.1,2)
def fuse(rel,obs,odo):
  """odo[k] = (forward, right, heading change) of view k in the frame of view 0 (px, rad). obs[k] = disparities."""
  sel=np.arange(len(rel))[::8];idx=np.round(rel[sel]/(2*np.pi/180)).astype(int)
  bestC=None
  look=[]
  for f,r,dh in odo:
    X=gx[:,None]+f*np.sin(A)[None]+r*np.cos(A)[None];Y=gy[:,None]-f*np.cos(A)[None]+r*np.sin(A)[None]
    iy=np.round((Y-6)/12).astype(int);ix=np.round((X-6)/12).astype(int)
    okk=(iy>=0)&(ix>=0)&(iy<GI.shape[0])&(ix<GI.shape[1]);g=np.where(okk,GI[np.clip(iy,0,GI.shape[0]-1),np.clip(ix,0,GI.shape[1]-1)],-1)
    look.append((g,(np.arange(180)+int(round(dh/(2*np.pi/180))))%180))
  for b in BB:
    T=np.full((len(gx),180),(b/3)**2,np.float32)
    for (g,hh),o in zip(look,obs):
      C=coarse(P,SP,(o[sel]-b).astype(np.float32),idx);T+=np.where(g>=0,C[g,hh[None]],9.*len(sel))
    if bestC is None: bestC=T;bb=np.full(T.shape,b)
    else: m=T<bestC;bestC[m]=T[m];bb[m]=b
  Cm=bestC.min(1);best=[]
  for i in np.argsort(Cm):
    if all(np.hypot(gx[i]-gx[j],gy[i]-gy[j])>40 for j in best): best.append(i)
    if len(best)==6: break
  o=np.array(odo);r2=rel[::3]
  def f(p):
    s,c=np.sin(p[2]),np.cos(p[2]);X=p[0]+o[:,0]*s+o[:,1]*c;Y=p[1]-o[:,0]*c+o[:,1]*s
    if (X<1).any() or (Y<1).any() or (X>Wd-2).any() or (Y>H-2).any(): return 1e6
    r=cast(D0,X,Y,r2[None]+p[2]+o[:,2:3],4000.)*M;d=FB/np.maximum(r,20)
    s2=.25+(d*15/np.maximum(np.where(np.isinf(r),1e9,r),20))**2
    return np.minimum((np.array(obs)[:,::3]-d-p[3])**2/s2,9).sum()+(p[3]/3)**2
  sols=[]
  for i in best:
    h=bestC[i].argmin();x0=np.array([gx[i],gy[i],A[h],bb[i,h]])
    sx=np.array([x0,x0+[8,0,0,0],x0+[0,8,0,0],x0+[0,0,.03,0],x0+[0,0,0,2]])
    m=minimize(f,x0,method='Nelder-Mead',options=dict(initial_simplex=sx,maxiter=200,xatol=.05,fatol=.1));sols.append((m.fun,m.x))
  return min(sols,key=lambda t:t[0])[1]
rows=[] 
def trial(K,step):
  while 1:
    x,y,h=rng.uniform(0,Wd),rng.uniform(0,H),rng.uniform(0,2*np.pi)
    pos=[(x,y,h)];turn=rng.uniform(-.4,.4,K)
    for k in range(1,K):
      a,b,c=pos[-1];c+=turn[k];pos.append((a+step/M*np.sin(c),b-step/M*np.cos(c),c))
    Q=np.array(pos)
    if (Q[:,0]>1).all() and (Q[:,1]>1).all() and (Q[:,0]<Wd-2).all() and (Q[:,1]<H-2).all() and (DR[Q[:,1].astype(int),Q[:,0].astype(int)]*M>100).all(): break
  rel=np.radians(np.arange(-180,180,1.));bias=rng.normal(0,3);obs=[]
  R_=cast(DR,Q[:,0],Q[:,1],rel[None]+Q[:,2:3],4000.)*M
  for r in R_:
    o=FB/np.maximum(r,20)+rng.normal(0,.5,360)+bias;bad=rng.random(360)<.1;o[bad]=FB/rng.uniform(50,1500,bad.sum());obs.append(o)
  # visual odometry: 3 % scale error, 1 deg heading drift per leg
  sc=1+rng.normal(0,.03);odo=[(0.,0.,0.)];px=py=0.;hh=0.
  for k in range(1,K):
    hh+=turn[k]+np.radians(rng.normal(0,1));px+=sc*step/M*np.cos(hh);py+=sc*step/M*np.sin(hh);odo.append((px,py,hh))
  e=[]
  for kk in (1,K):
    p=fuse(rel,obs[:kk],odo[:kk]);f,r,dh=odo[kk-1];s,c=np.sin(p[2]),np.cos(p[2])
    X,Y=p[0]+f*s+r*c,p[1]-f*c+r*s;e.append(float(np.hypot(X-Q[kk-1,0],Y-Q[kk-1,1])*M))
  return e+[float(Q[-1,0]),float(Q[-1,1])]
if __name__=='__main__':
  n,seed=map(int,sys.argv[1:3]);t=time.time();res=[]
  while len(res)<n and time.time()-t<80: res.append(trial(4,300.))
  json.dump(res,open(f'fus_{seed}.json','w'));print(len(res),round(time.time()-t))
