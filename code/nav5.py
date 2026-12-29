"""v5: the tracked position stays in charge. Rival positions found in the bay are tracked in parallel on the same
images; we only switch if one of them explains the accumulated measurements clearly better. usage: batch.py nav5 <duration_s> <seed>"""
import nav4
from nav4 import *
nav4.CEXIT=1.5
FORCE=os.environ.get('FORCE')
THRESH,MIN_VIEWS=float(os.environ.get("THRESH",80)),8     # initially 45; raised after 11 wrong switches in 142 trips
class Cloud:
  def __init__(s,p,n=600,sp=60.):
    s.n=n;s.S=np.c_[p[0]+rng.normal(0,sp/M,n),p[1]+rng.normal(0,sp/M,n),p[2]+rng.normal(0,.04,n),p[3]+rng.normal(0,.5,n),rng.normal(1,.03,n)];s.lw=np.zeros(n);s.Z=0.;s.ref=0.;s.views=0
  def W(s): w=np.exp(s.lw-s.lw.max());return w/w.sum()
  def resample(s): n=s.n;return s.S[np.searchsorted(np.cumsum(s.W()),(rng.random()+np.arange(n))/n).clip(0,n-1)]
  def moved(s,f,r,d):
    n=s.n
    if 1/np.sum(s.W()**2)<n/2: s.S=s.resample();s.lw=np.zeros(n)
    S=s.S;f=f/S[:,4]+rng.normal(0,1.2,n);r=r/S[:,4]+rng.normal(0,1.2,n);a,c=np.sin(S[:,2]),np.cos(S[:,2])
    S[:,0]+=f*a+r*c;S[:,1]+=-f*c+r*a;S[:,2]+=d+rng.normal(0,.012,n);S[:,3]+=rng.normal(0,.05,n)
  def observe(s,o,b,rel,sec):
    l=weights(s.S,o,rel,sec)
    if not np.isnan(b): l=l-.5*np.minimum(((s.S[:,3]-b)/.7)**2,20)
    m0=s.lw.max();w0=np.exp(s.lw-m0).sum();s.lw=s.lw+l;m=s.lw.max();s.Z+=m+np.log(np.exp(s.lw-m).sum())-m0-np.log(w0);s.views+=1
  def refine(s,p,o,rel,sec):                      # half of the cloud around the global fix, the measurements decide
    m=s.n//2;S=s.resample();S[:m,:4]=np.c_[p[0]+rng.normal(0,25/M,m),p[1]+rng.normal(0,25/M,m),p[2]+rng.normal(0,.015,m),p[3]+rng.normal(0,.3,m)];s.S=S;s.lw=weights(S,o,rel,sec)
  def pos(s): return mean_pose(s.S,s.W())
CLOSE_ROWS=((20,32),(28,40),(38,52),(50,66))             # rows below the horizon where low rocks show up, between 60 and 300 m
def rocks(gl,gr,angs,b):
  """Low, close obstacles: disparity clearly above that of the sea on the same row. Returns (angle, distance)."""
  c0=HB//2;n=len(angs);C=np.zeros((len(CLOSE_ROWS),n))
  for i,a in enumerate(angs):
    x=int(round(WB/2+f0*np.tan(a)))
    if not 30<x<WB-30: continue
    for k,(y0,y1) in enumerate(CLOSE_ROWS):
      if gl[c0+y0:c0+y1,x-24:x+25].std()<2.5: continue
      d,q=match(gl,gr,x,c0+y0,c0+y1,-5,170)
      if q>.75 and d-b>y1*B/HC+2.5: C[k,i]=(d-b)*np.cos(a)
  D=C.max(0);return [(float(angs[i]),float(FB/D[i])) for i in range(n) if D[i]>0 and (np.abs(D[max(0,i-2):i+3]-D[i])<1.5+.1*D[i]).sum()>=3]
class Boat(nav4.Boat):
  close_by=()
  def look_ahead(s):
    if os.environ.get('SYNTH'): return super().look_ahead()
    b0,_,bb,g=profile3(*stereo_pair(s.x,s.y,np.degrees(s.h),s.misalign,t=rng.uniform(0,99)),A60);b=float(np.median(bb))-1. if len(bb)>8 else np.nan;c=0. if np.isnan(b) else b
    s.close_by=rocks(*g,A60,c);return complete(b0,*g,A60,c),b
  def full_turn(s):                                    # full_turn3 + low rocks all around
    if os.environ.get('SYNTH'): return super().full_turn()
    s.n+=1;t=rng.uniform(0,99);S=[];bb=[];o=np.full(360,np.nan);s.close_by=[]
    for c in range(6): P_=stereo_pair(s.x,s.y,np.degrees(s.h)-150+60*c,s.misalign,t=t);b0,_,b_,g=profile3(*P_,A60);S.append((b0,g));bb+=b_
    b=float(np.median(bb))-1. if len(bb)>8 else 0.
    for c,(b0,g) in enumerate(S): o[c*60:c*60+60]=complete(b0,*g,A60,b);s.close_by+=[(wrap(a+np.radians(-150+60*c)),q) for a,q in rocks(*g,A60,b)]
    return o,b
def ahead(w,dh,limit): return [a for a,r in w.close_by if r<limit and abs(a-np.clip(dh,-.4,.4))<.3]
def candidates(T,k):
  x,y,h=T.p[-1];odo=[((a-x)*np.cos(h)+(b-y)*np.sin(h),-(a-x)*np.sin(h)+(b-y)*np.cos(h),c-h) for a,b,c in T.p[-k:]];L=[]
  for c,q in fuse2(FULL,[fill_gaps(z) for z in T.o[-k:]],odo,b0=float(np.median(T.b[-k:])),sb=1.,return_all=True):
    if all(dist_m(q,r)>200 for _,r in L): L.append((c,q))
  return L,(L[1][0]-L[0][0] if len(L)>1 else 999.)
def clear_heading(o,b,toward=0.,w=None):                       # land in sight between 800 m and 2 km if possible; otherwise towards land, never out to sea
  z=np.where(np.isnan(o)|(o==0),0,o-b*SEC);near=np.array([np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90) for i in range(0,360,10)]);a=np.radians(np.arange(0,360,10))-np.pi
  l=~np.isnan(o)&(z<1);gx_,gy_=np.mean(l*np.cos(FULL)),np.mean(l*np.sin(FULL))   # direction of the open sea (horizon without land): to be avoided
  ev_=np.zeros(36)
  for e,r in(w.close_by if w is not None else ()):
    if r<230: ev_=np.maximum(ev_,40*(np.abs(wrap(a-e))<.45))
  return a[(ev_+np.maximum(near,3)+(near<3)*(6+5*(3-near))+(near>25)*30+4*np.abs(wrap(a-toward))+30*(gx_*np.cos(a)+gy_*np.sin(a))).argmin()]
def blocked(o,b,rel,sec,dh,limit=150):             # obstacle within a +-15 deg corridor, even a narrow one (breakwater, rock)
  z=np.where(np.isnan(o)|(o==0),0,o-(0. if np.isnan(b) else b)*sec);k=np.abs(rel-np.clip(dh,-.3,.3))<.26;q=np.sort(z[k]);return len(q)>3 and FB/max(q[-3],1)<limit
def trip(w,target,trace=None):
  T=Tracker();o,b=w.full_turn();T.add_turn(o,b);ev=[];prev_fix=None
  def finish(r,err=None):
    d=dict(res=r,ev=ev,n_full_turns=w.n)
    if err is not None: d['err']=err
    return d
  while 1:                                        # 1. find the position
    dh=clear_heading(o,b,0.,w)
    for j in range(5):
      u=w.move(float(dh));dh=0.
      if w.dead: return finish(w.dead+' phase 1')
      T.moved(*u)
      if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=None))
      if j<4:
        oa,ba=w.look_ahead();ba=b if np.isnan(ba) else ba
        pr=ahead(w,0.,220)
        if pr or blocked(oa,ba,A60,S60,0.,220): oa,ba=w.full_turn();dh=clear_heading(oa,ba,0.,w)
    o,b=w.full_turn();T.add_turn(o,b)
    if len(T.o)>=4:
      L,m=candidates(T,6);p=L[0][1];ok=prev_fix is not None and dist_m(T.carry_over(*prev_fix),p)<120;prev_fix=(p.copy(),T.p[-1])
      if (ok and m>130) or w.n>=40: break
  if FORCE and len(L)>1: L[0],L[1]=L[1],L[0];p=L[0][1]   # test: start from a wrong position on purpose
  ev.append(('start_fix',dist_m(p,(w.x,w.y)),float(m)));A_=Cloud(p);R=[Cloud(q) for c,q in L[1:4]];route=None;err=[];next_spin=10;att=0
  for t in range(260):
    spin=t>=next_spin
    if spin: next_spin=t+10;o,b=w.full_turn();rel,sec=FULL,SEC;T.add_turn(o,b)
    else: o,b=w.look_ahead();rel,sec=A60,S60
    for N in[A_]+R: N.observe(o,b,rel,sec)
    E=A_.pos();arr=dist_m(E,target)<40
    if spin or arr:
      if not spin: o,b=w.full_turn();rel,sec=FULL,SEC;T.add_turn(o,b);next_spin=t+10
      L,m=candidates(T,5);p=L[0][1]
      if dist_m(p,E)<=250:
        if m>60: A_.refine(p,o,rel,sec);E=A_.pos();arr=dist_m(E,target)<40
      elif all(dist_m(p,N.pos())>200 for N in R):  # new rival
        ev.append(('rival',dist_m(E,(w.x,w.y)),dist_m(p,(w.x,w.y)),float(m)));N=Cloud(p);N.ref=A_.Z;R.append(N)
    D=[N.Z-(A_.Z-N.ref) for N in R]               # accumulated evidence of each rival minus that of the tracked position
    if R:
      i=int(np.argmax(D));N=R[i]
      if N.views>=MIN_VIEWS and D[i]>THRESH:
        ev.append(('switch',dist_m(E,(w.x,w.y)),dist_m(N.pos(),(w.x,w.y)),D[i]));V_=A_;z=A_.Z
        R=[q for q in R if q is not N]
        for q in R: q.ref+=N.Z-z-D[i]             # each rival keeps its lag behind the tracked position, plus the lead of the new one
        V_.ref=0.;V_.Z=N.Z-D[i];V_.views=N.views;A_=N;R.append(V_);route=None;E=A_.pos();arr=dist_m(E,target)<40;D=[q.Z-(A_.Z-q.ref) for q in R]
    k=[i for i in np.argsort(D)[::-1] if D[i]>-60 and dist_m(R[i].pos(),E)>100][:4]
    if arr and any(D[i]>-10 for i in k) and att<15: att+=1;arr=False   # a rival is still credible: keep observing around the goal
    R=[R[i] for i in k]
    err.append(dist_m(E,(w.x,w.y)))
    if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=tuple(E)))
    if arr: return finish('arrived',err)
    if route is None or t%8==0:
      try: route=plan(np.clip(E[:2],5,[Wd-6,H-6]),target)
      except KeyError: route=np.array([E[:2],target])
    i=np.hypot(route[:,0]-E[0],route[:,1]-E[1]).argmin();q=route[min(i+int(110/M/CELL),len(route)-1)]
    dh=float(np.clip(wrap(np.arctan2(q[0]-E[0],-(q[1]-E[1]))-E[2]),-1.5,1.5))
    pr=ahead(w,dh,150)
    if pr or blocked(o,b,rel,sec,dh): oo,bb=w.full_turn();dh=float(clear_heading(oo,bb,dh,w))
    w.close_by=()
    u=w.move(dh)
    if w.dead: return finish(w.dead,err)
    T.moved(*u)
    for N in[A_]+R: N.moved(*u)
  return finish('not arrived',err)
