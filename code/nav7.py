"""v7: fewer full turns. The boat only turns when its position becomes blurred, when a rival position stays credible,
in front of an obstacle, on arrival, or after a long stretch without a turn. Images by default; SYNTH=1: fast test. usage: batch.py nav7 <duration_s> <seed>"""
import os,importlib
os.environ.setdefault('SIG2','1')                  # must be set before the other modules load
import nav5
from nav5 import *
Boat=importlib.import_module('nav6_synth' if os.environ.get('SYNTH') else 'nav6').Boat
START_MARGIN=float(os.environ.get('START_MARGIN',90))
STRICT=int(os.environ.get('STRICT',0));CONFIRM=int(os.environ.get('CONFIRM',1));MAX_SPREAD=float(os.environ.get('MAX_SPREAD',60));MAX_WAIT=int(os.environ.get('MAX_WAIT',30))
def spread(s): w=s.W();return M*float(np.sqrt(w@(s.S[:,0]-w@s.S[:,0])**2+w@(s.S[:,1]-w@s.S[:,1])**2))   # spread of the cloud, in metres
nav5.Cloud.spread=spread
def off_map(p):                                      # headings that, from the best known position, would leave the map within 400 m
  a=np.radians(np.arange(0,360,10))-np.pi+p[2];z=np.zeros(36)
  for d in range(60,401,20):
    x,y=p[0]+d/M*np.sin(a),p[1]-d/M*np.cos(a);h=(x<8)|(y<8)|(x>Wd-9)|(y>H-9);k=D0[np.clip(y,0,H-1).astype(int),np.clip(x,0,Wd-1).astype(int)]<0
    z=np.maximum(z,np.where(h|k,60*(1-d/800),0))
  return z
def clear_heading(o,b,toward=0.,w=None,z0=0.):                       # land in sight between 800 m and 2 km if possible; otherwise towards land, never out to sea
  z=np.where(np.isnan(o)|(o==0),0,o-b*SEC);near=np.array([np.percentile(np.roll(z,-i)[np.r_[0:25,-25:0]],90) for i in range(0,360,10)]);a=np.radians(np.arange(0,360,10))-np.pi
  l=~np.isnan(o)&(z<1);gx_,gy_=np.mean(l*np.cos(FULL)),np.mean(l*np.sin(FULL))   # direction of the open sea (horizon without land): to be avoided
  ev_=np.zeros(36)
  for e,r in(w.close_by if w is not None else ()):
    if r<230: ev_=np.maximum(ev_,40*(np.abs(wrap(a-e))<.45))
  return a[(z0+ev_+np.maximum(near,3)+(near<3)*(6+5*(3-near))+(near>25)*30+4*np.abs(wrap(a-toward))+30*(gx_*np.cos(a)+gy_*np.sin(a))).argmin()]
def trip(w,target,trace=None):
  T=Tracker();ev=[];prev_fix=None;w.cause={}
  def full_turn(k):                                    # every full turn, whatever its cause, also helps to find the position
    w.cause[k]=w.cause.get(k,0)+1;o,b=w.full_turn();T.add_turn(o,b);return o,b
  o,b=full_turn('start')
  def finish(r,err=None):
    d=dict(res=r,ev=ev,n_full_turns=w.n,cause=w.cause)
    if err is not None: d['err']=err
    return d
  def choose_heading(o,b,v,p): return clear_heading(o,b,v,w,off_map(p))
  while 1:                                        # 1. find the position: set off as soon as two searches in a row give the same place, without ambiguity
    L,m=candidates(T,6);p=L[0][1];ok=prev_fix is not None and dist_m(T.carry_over(*prev_fix),p)<120;prev_fix=(p.copy(),T.p[-1]);k=len(T.o)
    if (ok and m>START_MARGIN) or w.n>=40: break
    dh=choose_heading(o,b,0.,p)
    for j in range(5):
      u=w.move(float(dh));dh=0.
      if w.dead: return finish(w.dead+' phase 1')
      T.moved(*u)
      if trace is not None: trace.append(dict(p=(w.x,w.y,w.h),e=None))
      if j<4:
        oa,ba=w.look_ahead();ba=b if np.isnan(ba) else ba
        pr=ahead(w,0.,220)
        if pr or blocked(oa,ba,A60,S60,0.,220): oa,ba=full_turn('start_obstacle');dh=choose_heading(oa,ba,0.,T.carry_over(*prev_fix))
    o,b=full_turn('start')
  if FORCE and len(L)>1: L[0],L[1]=L[1],L[0];p=L[0][1]   # test: start from a wrong position on purpose
  ev.append(('start_fix',dist_m(p,(w.x,w.y)),float(m)));A_=Cloud(p);R=[Cloud(q) for c,q in L[1:4]];route=None;err=[];last_turn=-1;att=0;wait_until=0;k0=len(T.o)   # quick start: position checked 360 m further on
  def confirmed(N):                                # before changing our mind: one full turn; refused if the search over the whole map still points to the tracked position
    nonlocal last_turn,wait_until,o,b,rel,sec
    if t<wait_until: return False
    if last_turn!=t:
      o,b=full_turn('confirm');rel,sec=FULL,SEC;last_turn=t   # these measurements are also used for safety, below
      for q in[A_]+R: q.observe(o,b,rel,sec)
    c=candidates(T,5)[0][0][1];g=N.Z-(A_.Z-N.ref)>THRESH and (dist_m(c,N.pos())<250 if STRICT else dist_m(c,A_.pos())>250)
    if not g: wait_until=t+8
    return g
  for t in range(260):
    fl=A_.spread();q=t-last_turn;cause='spread' if fl>MAX_SPREAD and q>=4 else 'rival' if R and q>=10 else 'check' if t==6 and k0<4 and q>=3 else 'wait' if q>=MAX_WAIT else None
    spin=cause is not None
    if spin: o,b=full_turn(cause);rel,sec=FULL,SEC;last_turn=t
    else: o,b=w.look_ahead();rel,sec=A60,S60
    for N in[A_]+R: N.observe(o,b,rel,sec)
    E=A_.pos();arr=dist_m(E,target)<40
    if spin or arr:
      if not spin: o,b=full_turn('arrival');rel,sec=FULL,SEC;last_turn=t
      L,m=candidates(T,5);p=L[0][1]
      if dist_m(p,E)<=250:
        if m>60: A_.refine(p,o,rel,sec);E=A_.pos();arr=dist_m(E,target)<40
      elif all(dist_m(p,N.pos())>200 for N in R):  # new rival
        ev.append(('rival',dist_m(E,(w.x,w.y)),dist_m(p,(w.x,w.y)),float(m)));N=Cloud(p);N.ref=A_.Z;R.append(N)
    D=[N.Z-(A_.Z-N.ref) for N in R]               # accumulated evidence of each rival minus that of the tracked position
    if R:
      i=int(np.argmax(D));N=R[i]
      if N.views>=MIN_VIEWS and D[i]>THRESH and not (CONFIRM and not confirmed(N)):
        D=[q.Z-(A_.Z-q.ref) for q in R]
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
    if pr or blocked(o,b,rel,sec,dh):
      if last_turn==t: oo,bb=o,b
      else:                                       # this turn also helps to find the position
        oo,bb=full_turn('obstacle');last_turn=t
        for N in[A_]+R: N.observe(oo,bb,FULL,SEC)
      dh=float(choose_heading(oo,bb,dh,E))
    w.close_by=()
    u=w.move(dh)
    if w.dead: return finish(w.dead,err)
    T.moved(*u)
    for N in[A_]+R: N.moved(*u)
  return finish('not arrived',err)
