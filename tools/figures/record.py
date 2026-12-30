"""Replays a trip with images and records everything the algorithm knows at each step, to draw the README figures.
usage, from a zone folder: record.py <seed> <trip number: "i" in the results> <output.pkl> [version, nav7 by default]
The trip itself is unchanged: observation points are simply added to the code of the trip function."""
import sys,os,pickle,inspect
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
seed,num,outfile=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3];version=sys.argv[4] if len(sys.argv)>4 else 'nav7';sys.argv=['x','0','1']
import importlib,numpy as np
MOD=importlib.import_module(version);globals().update({k:v for k,v in vars(MOD).items() if not k.startswith('__')})
J=[];rng=MOD.rng
B=MOD.Boat;_a,_t,_m=B.look_ahead,B.full_turn,B.move
def look_ahead(s): o,b=_a(s);J.append(('ahead',(s.x,s.y,s.h),o.copy(),b));return o,b
def full_turn(s): o,b=_t(s);J.append(('full_turn',(s.x,s.y,s.h),o.copy(),b));return o,b
def move(s,dh): u=_m(s,dh);J.append(('move',(s.x,s.y,s.h),u));return u
B.look_ahead,B.full_turn,B.move=look_ahead,full_turn,move
def on_search(l): J.append(('search',(l['w'].x,l['w'].y,l['w'].h),[(float(c),q.copy()) for c,q in l['L']],float(l['m']),list(l['T'].o[-6:]),list(l['T'].b[-6:]),list(l['T'].p[-6:])))
def on_step(l):
  w=l['w'];A=l['A_'];J.append(('step',(w.x,w.y,w.h),tuple(l['E']),A.S[:,:3].astype(np.float32),A.W().astype(np.float32),[(n.pos(),n.S[::3,:2].astype(np.float32)) for n in l['R']],None if l['route'] is None else np.array(l['route']),list(l['ev'])))
  print(len(J),round(l['err'][-1]),flush=True)
s=inspect.getsource(MOD.trip)
for a,b in(("L,m=candidates(T,6);","L,m=candidates(T,6);on_search(locals());"),("    err.append(dist_m(E,(w.x,w.y)))\n","    err.append(dist_m(E,(w.x,w.y)))\n    on_step(locals())\n")):
  assert s.count(a)==1;s=s.replace(a,b)
MOD.on_search,MOD.on_step=on_search,on_step;exec(compile(s,version+'.trip','exec'),MOD.__dict__)
rng.bit_generator.state=np.random.default_rng([seed,num-1]).bit_generator.state     # same draw as batch.py, which numbers its trips from 1
x,y=pick(150);g=pick(150);w=B(x,y,rng.uniform(0,6.28));h0=w.h;r=MOD.trip(w,g)
pickle.dump(dict(J=J,M=M,start=(x,y,h0),goal=g,res=r['res'],ev=r['ev'],err=r.get('err'),final_dist=float(dist_m((w.x,w.y),g)),n_full_turns=w.n,cause=r.get('cause'),end=(w.x,w.y),misalign=w.misalign,log=w.log),open(outfile,'wb'));print(r['res'],dist_m((w.x,w.y),g),r['ev'],w.n)
