"""Full trip guided by IMAGES, v4: start confirmed by two searches, confirmed global fixes, refined arrival.
usage: batch.py nav4 <duration_s> <seed>
On the way: one stereo pair ahead every 60 m, one full turn every 600 m.
At each full turn the position is searched for in the WHOLE bay and compared with the tracked one."""
from vision3 import *
from fuse2 import *
from vision import fill_gaps
A60=np.radians(np.arange(-30,30)+0.);S60=1/np.cos(A60)
class Boat(World):
  def __init__(s,x,y,h):
    super().__init__(x,y,h);s.misalign=rng.normal(0,.05);s.n=0
  def look_ahead(s):
    b0,_,bb,g=profile3(*stereo_pair(s.x,s.y,np.degrees(s.h),s.misalign,t=rng.uniform(0,99)),A60);b=float(np.median(bb))-1. if len(bb)>8 else np.nan
    return complete(b0,*g,A60,0. if np.isnan(b) else b),b
  def full_turn(s):
    s.n+=1;_,o,b,_=full_turn3(s.x,s.y,s.h,s.misalign,t=rng.uniform(0,99));return o,b
_g=np.load('world/terrain.npz');_z=_g['Z'];_z=cv2.resize(_z,(round(_z.shape[1]*5/M),round(_z.shape[0]*5/M)),interpolation=cv2.INTER_NEAREST)
_z=cv2.copyMakeBorder(_z,0,max(0,H-_z.shape[0]),0,max(0,Wd-_z.shape[1]),cv2.BORDER_REPLICATE)[:H,:Wd];D3=dt((_z<float(__import__('os').environ.get('MIN_HEIGHT',0.1))).astype(np.uint8))   # visible relief = at least MIN_HEIGHT metres
def synth(s,rel,sec):                            # SYNTH=1: computed measurements (fast tuning), error rates taken from the image runs
  r=cast2(D3,np.array([s.x]),np.array([s.y]),(rel+s.h)[None],4000.)[0]*M;b=f0*np.radians(s.misalign);d=FB/np.maximum(abs(r),20)
  o=np.where(r<0,0,d+b*sec+rng.normal(0,.4,len(r)));u=rng.random(len(r));o=np.where((u<.07)&(r>0),o-.35*d,o);o=np.where(u>.99,rng.uniform(5,60,len(r)),o);o[(u>.07)&(u<.09)]=np.nan
  return o,b+rng.normal(0,.3)
import os
if os.environ.get('SYNTH'):
  Boat.look_ahead=lambda s:synth(s,A60,S60)
  def _t(s): s.n+=1;return synth(s,FULL,SEC)
  Boat.full_turn=_t
PIVOT=3.15                                          # under engine, the boat can pivot almost on the spot
def dist_m(p,q): return np.hypot(p[0]-q[0],p[1]-q[1])*M
def clear_heading(o,b,toward=0.):                     # clear relative heading closest to 'toward', keeping land in sight
  z=np.where(np.isnan(o),0,np.where(o==0,0,o-b*SEC));c=[]
  for i in range(0,360,10): c.append(np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90))
  near=np.array(c);a=np.radians(np.arange(0,360,10))-np.pi;return a[(near+8*(near<3)+4*np.abs(wrap(a-toward))).argmin()]
class Tracker:
  """Remembered full turns + odometry, for the search over the whole bay."""
  def __init__(s): s.o=[];s.b=[];s.p=[];s.X=s.Y=s.H=0.
  def moved(s,f,r,d): s.X+=f*np.cos(s.H)-r*np.sin(s.H);s.Y+=f*np.sin(s.H)+r*np.cos(s.H);s.H+=d
  def add_turn(s,o,b): s.o.append(o);s.b.append(b);s.p.append((s.X,s.Y,s.H));s.o,s.b,s.p=s.o[-6:],s.b[-6:],s.p[-6:]
  def carry_over(s,p,q):                            # position p known at pose q -> position at the latest pose
    x,y,h=q;a,b,c=s.p[-1];dx,dy=a-x,b-y;f,d=dx*np.cos(h)+dy*np.sin(h),-dx*np.sin(h)+dy*np.cos(h)
    return np.array([p[0]+f*np.sin(p[2])+d*np.cos(p[2]),p[1]-f*np.cos(p[2])+d*np.sin(p[2]),p[2]+c-h])
  def search_bay(s,k=6):
    x,y,h=s.p[-1];odo=[]                         # frame of the latest view
    for a,b,c in s.p[-k:]: dx,dy=a-x,b-y;odo.append((dx*np.cos(h)+dy*np.sin(h),-dx*np.sin(h)+dy*np.cos(h),c-h))
    p,m=fuse2(FULL,[fill_gaps(q) for q in s.o[-k:]],odo,True,b0=float(np.median(s.b[-k:])),sb=1.);return p,m
def cloud(p,n=600): return np.c_[p[0]+rng.normal(0,60/M,n),p[1]+rng.normal(0,60/M,n),p[2]+rng.normal(0,.04,n),p[3]+rng.normal(0,.5,n),rng.normal(1,.03,n)]
def weights(S,o,rel,sec):
  S[:,0]=np.clip(S[:,0],2,Wd-4);S[:,1]=np.clip(S[:,1],2,H-4);v=~np.isnan(o);k=max(1,int(v.sum()//60))
  idx=np.where(v)[0][::k]
  if len(idx)<5: return np.zeros(len(S))
  r=cast2(D0,S[:,0],S[:,1],rel[idx][None]+S[:,2:3],4000.)*M;ex=r<0;r=np.maximum(np.abs(r),20);d=FB/r;ob=o[idx][None]
  e=(np.where(ob==0,0,ob-S[:,3:4]*sec[idx][None])-d)/np.sqrt(SIG2+(d*SMAP/r)**2);c=np.where(ex,np.maximum(e,0)**2+CEXIT,e*e)
  return -np.minimum(c,np.where(e<0,CFAR,9)).sum(1)/12-(D0[S[:,1].astype(int),S[:,0].astype(int)]<=0)*5
def inject(S,W_,p,o,rel,sec):                  # half of the cloud around the global fix, the measurements decide
  n=len(S);m=n//2;S=S[np.searchsorted(np.cumsum(W_),(rng.random()+np.arange(n))/n).clip(0,n-1)]
  S[:m,:4]=np.c_[p[0]+rng.normal(0,25/M,m),p[1]+rng.normal(0,25/M,m),p[2]+rng.normal(0,.015,m),p[3]+rng.normal(0,.3,m)]
  lw=weights(S,o,rel,sec);lw-=lw.max();W_=np.exp(lw);return S,lw,W_/W_.sum()
def mean_pose(S,W_): return np.array([W_@S[:,0],W_@S[:,1],np.arctan2(W_@np.sin(S[:,2]),W_@np.cos(S[:,2]))])
def trip(w,target,trace=None):
  prev_fix=None;T=Tracker();o,b=w.full_turn();T.add_turn(o,b);ev=[]
  def finish(r,E=None): return dict(res=r,ev=ev,n_full_turns=w.n)
  while 1:                                       # 1. find the position: 4 to 8 full turns
    dh=clear_heading(o,b)                             # heading chosen from the full turn, then 300 m while watching ahead
    for j in range(5):
      u=w.move(float(np.clip(dh,-PIVOT,PIVOT)));dh=dh-float(np.clip(dh,-PIVOT,PIVOT))
      if w.dead: return finish(w.dead+' phase 1')
      T.moved(*u)
      if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=None))
      if j<4:
        oa,ba=w.look_ahead();ba=b if np.isnan(ba) else ba;z=np.where(np.isnan(oa)|(oa==0),0,oa-ba*S60)
        if FB/max(np.percentile(z,85),1)<200: oa,ba=w.full_turn();dh=clear_heading(oa,ba)
    o,b=w.full_turn();T.add_turn(o,b)
    if len(T.o)>=4:
      p,m=T.search_bay()
      ok=prev_fix is not None and dist_m(T.carry_over(*prev_fix),p)<120;prev_fix=(p.copy(),T.p[-1])
      if (ok and m>130) or w.n>=40: break
  ev.append(('start_fix',dist_m(p,(w.x,w.y)),float(m)));S=cloud(p);n=len(S);lw=np.zeros(n);route=None;err=[];suspect=None;next_spin=10
  for t in range(260):
    spin=t>=next_spin
    if spin: next_spin=t+10
    if not spin: o,b=w.look_ahead();rel,sec=A60,S60
    else: o,b=w.full_turn();rel,sec=FULL,SEC;T.add_turn(o,b)
    lw+=weights(S,o,rel,sec)
    if not np.isnan(b): lw+=-.5*((S[:,3]-b)/.7)**2
    lw-=lw.max();W_=np.exp(lw);W_/=W_.sum();E=np.array([W_@S[:,0],W_@S[:,1],np.arctan2(W_@np.sin(S[:,2]),W_@np.cos(S[:,2]))])
    arr=dist_m(E,target)<40
    if spin or arr:                              # 2. check against the whole bay
      if arr and not spin: oo,bb_=w.full_turn();T.add_turn(oo,bb_)
      p,m=T.search_bay(5);g=dist_m(p,E)
      if arr and not spin: o,b,rel,sec=oo,bb_,FULL,SEC
      if g>250:                                  # disagreement: only change our mind if a second search confirms it
        arr=False
        if m>60:
          if suspect is not None and dist_m(T.carry_over(*suspect),p)<150:
            ev.append(('switch',dist_m(E,(w.x,w.y)),dist_m(p,(w.x,w.y)),float(m)));S=cloud(p);lw=np.zeros(n);W_=np.ones(n)/n;E=p[:3].copy();route=None;suspect=None
          else: ev.append(('doubt',dist_m(E,(w.x,w.y)),dist_m(p,(w.x,w.y)),float(m)));suspect=(p.copy(),T.p[-1]);next_spin=t+3
      else:
        suspect=None
        if m>60: S,lw,W_=inject(S,W_,p,o,rel,sec);E=mean_pose(S,W_);arr=dist_m(E,target)<40
      if arr: err.append(dist_m(E,(w.x,w.y)));r=finish('arrived');r['err']=err;return r
    err.append(dist_m(E,(w.x,w.y)))
    if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=tuple(E)))
    if route is None or t%8==0:
      try: route=plan(np.clip(E[:2],5,[Wd-6,H-6]),target)
      except KeyError: route=np.array([E[:2],target])
    i=np.hypot(route[:,0]-E[0],route[:,1]-E[1]).argmin();q=route[min(i+int(110/M/CELL),len(route)-1)]
    dh=float(np.clip(wrap(np.arctan2(q[0]-E[0],-(q[1]-E[1]))-E[2]),-.8,.8))
    b1=0. if np.isnan(b) else b;z=np.where(np.isnan(o)|(o==0),0,o-b1*sec);k=np.abs(rel-np.clip(dh,-.5,.5))<.2   # 3. safety: is the way clear?
    if FB/max(np.percentile(z[k],80),1)<150:
      oo,bb_=w.full_turn();dh=float(np.clip(clear_heading(oo,bb_,dh),-1.6,1.6))
    f,r_,d=w.move(dh)
    if w.dead: r=finish(w.dead);r['err']=err;return r
    T.moved(f,r_,d)
    if 1/np.sum(W_**2)<n/2: S=S[np.searchsorted(np.cumsum(W_),(rng.random()+np.arange(n))/n).clip(0,n-1)];lw=np.zeros(n)
    f=f/S[:,4]+rng.normal(0,1.2,n);r_=r_/S[:,4]+rng.normal(0,1.2,n);s,c=np.sin(S[:,2]),np.cos(S[:,2])
    S[:,0]+=f*s+r_*c;S[:,1]+=-f*c+r_*s;S[:,2]+=d+rng.normal(0,.012,n);S[:,3]+=rng.normal(0,.05,n)
  r=finish('not arrived');r['err']=err;return r
