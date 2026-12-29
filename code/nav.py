"""End-to-end autonomous navigation in 2D. World = IGN coast; boat's map = OpenStreetMap.
usage: nav.py <duration_s> <seed>"""
import sys,json,time,heapq,numpy as np
sys.argv=[sys.argv[0]]+sys.argv[1:]
from loc_fusion import *
import loc_fusion as L
@njit(fastmath=True,cache=True)
def coarse_fast(P2,I2,obs,idx):
  n=P2.shape[0];K=P2.shape[1]//2;out=np.zeros((n,K),np.float32);cap=np.float32(9)
  for i in range(n):
    p=P2[i];s=I2[i];c=out[i]
    for q in range(len(idx)):
      a=idx[q]%K;o=obs[q]
      for h in range(K):
        e=(o-p[a+h])*s[a+h];e=e*e;c[h]+=e if e<cap else cap
  return out
P2=np.hstack([P,P]);I2=np.hstack([1/SP,1/SP]).astype(np.float32)
L.coarse=lambda p,s,o,idx:coarse_fast(P2,I2,o,idx.astype(np.int64))
V,DTs=2.5,24.                       # 2.5 m/s (5 knots), one measurement every 24 s = 60 m
CELL=4;DC=D0[CELL//2::CELL,CELL//2::CELL]*M;hc,wc=DC.shape
def plan(a,b):                      # A* on the boat's map, with a margin from the coast
  s=(int(a[1]//CELL),int(a[0]//CELL));g=(int(b[1]//CELL),int(b[0]//CELL))
  pen=np.where(DC<40,1e6,1+6*np.clip((200-DC)/200,0,1)**2)
  dist={s:0.};prev={};pq=[(0.,s)];N8=[(i,j,np.hypot(i,j)) for i in(-1,0,1) for j in(-1,0,1) if i or j]
  while pq:
    f,u=heapq.heappop(pq)
    if u==g: break
    if f-np.hypot(u[0]-g[0],u[1]-g[1])>dist[u]+1e-6: continue
    for i,j,w in N8:
      v=(u[0]+i,u[1]+j)
      if 0<=v[0]<hc and 0<=v[1]<wc:
        d=dist[u]+w*pen[v]
        if d<dist.get(v,1e18): dist[v]=d;prev[v]=u;heapq.heappush(pq,(d+np.hypot(v[0]-g[0],v[1]-g[1]),v))
  path=[g];
  while path[-1]!=s: path.append(prev[path[-1]])
  return (np.array(path[::-1])[:,::-1]+.5)*CELL
wrap=lambda a:(a+np.pi)%(2*np.pi)-np.pi
class World:
  def __init__(s,x,y,h):
    s.x,s.y,s.h=x,y,h;s.bias=rng.normal(0,3);s.sc=1+rng.normal(0,.03);s.cur=rng.uniform(0,.3);s.ca=rng.uniform(0,2*np.pi);s.dead=False;s.log=[(x,y)]
  def look(s,rel):
    r=cast(DR,np.array([s.x]),np.array([s.y]),(rel+s.h)[None],4000.)[0]*M
    o=FB/np.maximum(r,20)+rng.normal(0,.5,len(rel))+s.bias;b=rng.random(len(rel))<.1;o[b]=FB/rng.uniform(50,1500,b.sum());return o,r
  def move(s,dh):                   # returns noisy visual odometry (forward, right, heading change), current included
    x0,y0,h0=s.x,s.y,s.h
    for k in range(8):
      s.h+=dh/8;v=V*DTs/8/M;c=s.cur*DTs/8/M
      s.x+=v*np.sin(s.h)+c*np.sin(s.ca);s.y+=-v*np.cos(s.h)-c*np.cos(s.ca)
      if not(1<s.x<Wd-2 and 1<s.y<H-2) or D0[int(s.y),int(s.x)]<0: s.dead='out of area'
      elif DR[int(s.y),int(s.x)]*M<8: s.dead='aground'
      if s.dead: break
    s.log.append((s.x,s.y));dx,dy=s.x-x0,s.y-y0
    f=dx*np.sin(h0)-dy*np.cos(h0);r=dx*np.cos(h0)+dy*np.sin(h0)
    return s.sc*f+rng.normal(0,.5),s.sc*r+rng.normal(0,.5),dh+np.radians(rng.normal(0,.45))
FULL=np.radians(np.arange(-180,180,1.))
def run(w,goal,fov,fix):
  """Phase 1: find the position (4 full turns). Phase 2: route + particle filter."""
  obs=[w.look(FULL)[0]];odo=[(0.,0.,0.)];px=py=th=0.
  for k in range(3):
    for j in range(5):
      z=np.median(np.stack([w.look(FULL)[0] for _ in range(3)]),0);z=z-np.percentile(z,5)   # heads for open space, without knowing its position
      near=np.array([np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90) for i in range(0,360,10)])
      a=wrap(FULL[(180+np.arange(0,360,10))%360]*0+np.radians(np.arange(0,360,10))-np.pi)
      cost=near+8*(near<1.5)+4*np.abs(a)   # keep land in sight without getting close to it
      dh=np.clip(a[cost.argmin()],-.6,.6)
      f,r,d=w.move(dh)
      if w.dead: return w.dead+' phase 1',None
      px+=f*np.sin(th)+r*np.cos(th);py+=f*np.cos(th)-r*np.sin(th);th+=d
    obs.append(w.look(FULL)[0]);odo.append((py,px,th))
  p=fix(obs,odo);f,r,dh=odo[-1];s,c=np.sin(p[2]),np.cos(p[2]);e=np.array([p[0]+f*s+r*c,p[1]-f*c+r*s,p[2]+dh])
  init=np.hypot(e[0]-w.x,e[1]-w.y)*M
  n=600;S=np.c_[e[0]+rng.normal(0,60/M,n),e[1]+rng.normal(0,60/M,n),e[2]+rng.normal(0,.05,n),p[3]+rng.normal(0,1,n),rng.normal(1,.03,n)]
  rel=np.radians(np.arange(-fov/2,fov/2,fov/60));lw=np.zeros(n);path=None;errs=[]
  for t in range(220):
    o,_=w.look(rel);S[:,0]=np.clip(S[:,0],1,Wd-3);S[:,1]=np.clip(S[:,1],1,H-3)
    R=cast(D0,S[:,0],S[:,1],rel[None]+S[:,2:3],4000.)*M;d=FB/np.maximum(R,20)
    s2=.25+(d*15/np.maximum(np.where(np.isinf(R),1e9,R),20))**2
    lw+=-np.minimum((o[None]-d-S[:,3:4])**2/s2,9).sum(1)/2/6-(D0[S[:,1].astype(int),S[:,0].astype(int)]<=0)*5
    lw-=lw.max();W_=np.exp(lw);W_/=W_.sum();E=np.array([W_@S[:,0],W_@S[:,1],np.arctan2(W_@np.sin(S[:,2]),W_@np.cos(S[:,2]))]);b=W_@S[:,3]
    errs.append(np.hypot(E[0]-w.x,E[1]-w.y)*M)
    if np.hypot(E[0]-goal[0],E[1]-goal[1])*M<30: return 'arrived',(init,errs)
    if path is None or t%8==0:
      try: path=plan(np.clip(E[:2],3,[Wd-4,H-4]),goal)
      except KeyError: path=np.array([E[:2],goal])
    i=np.hypot(path[:,0]-E[0],path[:,1]-E[1]).argmin();q=path[min(i+int(110/M/CELL),len(path)-1)]
    tgt=np.arctan2(q[0]-E[0],-(q[1]-E[1]));dh=np.clip(wrap(tgt-E[2]),-.8,.8)
    # safety: direct distances ahead, smoothed, without the map
    dist=FB/np.maximum(np.median(np.stack([w.look(np.radians(np.arange(-90,91,3.)))[0] for _ in range(3)]),0)-b,1)
    aa=np.radians(np.arange(-90,91,3.));free=np.array([np.percentile(dist[np.abs(aa-x)<.25],20) for x in aa])
    if free[np.abs(aa-dh).argmin()]<110: 
      okk=free>=110;dh=aa[np.where(okk,np.abs(aa-dh),9).argmin()] if okk.any() else 1.5
    f,r,d=w.move(dh)
    if w.dead: return w.dead,(init,errs)
    if 1/np.sum(W_**2)<n/2:
      S=S[np.searchsorted(np.cumsum(W_),(rng.random()+np.arange(n))/n).clip(0,n-1)];lw=np.zeros(n)
    f=f/S[:,4]+rng.normal(0,1.2,n);r=r/S[:,4]+rng.normal(0,1.2,n);s,c=np.sin(S[:,2]),np.cos(S[:,2])
    S[:,0]+=f*s+r*c;S[:,1]+=-f*c+r*s;S[:,2]+=d+rng.normal(0,.012,n);S[:,3]+=rng.normal(0,.05,n)
  return 'not arrived',(init,errs)
def pick(m):
  while 1:
    x,y=rng.uniform(0,Wd),rng.uniform(150,H)
    if DR[int(y),int(x)]*M>m and D0[int(y),int(x)]*M>m: return x,y
if __name__=='__main__':
  T,seed=float(sys.argv[1]),int(sys.argv[2]);t0=time.time();out=[]
  while time.time()-t0<T:
    x,y=pick(150);g=pick(150)
    if np.hypot(g[0]-x,g[1]-y)*M<1500: continue
    h=rng.uniform(0,2*np.pi);st=rng.bit_generator.state
    for fov in (60,360):
      rng.bit_generator.state=st;w=World(x,y,h);t=time.time();res,inf=run(w,g,fov,lambda o,d:fuse(FULL,o,d))
      out.append(dict(fov=fov,res=res,start=(x,y),goal=g,end=(w.x,w.y),err_fin=float(np.hypot(w.x-g[0],w.y-g[1])*M),init=float(inf[0]) if inf else None,errs=[float(v) for v in inf[1]] if inf else [],log=[tuple(map(float,q)) for q in w.log],s=time.time()-t))
  json.dump(out,open(f'nav_{seed}.json','w'))
