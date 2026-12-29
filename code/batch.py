"""usage: batch.py <nav3|nav4|nav5> <duration_s> <seed> [name]: each trip has its own seed, so all versions get the same starts and goals"""
import sys,json,time,importlib
mod,T_,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);name=sys.argv[4] if len(sys.argv)>4 else mod;sys.argv=[mod,str(T_),str(seed)]
import numpy as np
V=importlib.import_module(mod);rng=V.rng;t0=time.time();out=[];i=0
while time.time()-t0<T_:
  rng.bit_generator.state=np.random.default_rng([seed,i]).bit_generator.state;i+=1
  x,y=V.pick(150);g=V.pick(150)
  if V.dist_m((x,y),g)<1500: continue
  w=V.Boat(x,y,rng.uniform(0,6.28));t=time.time();r=V.trip(w,g)
  r.update(i=i,start=(x,y),goal=g,end=(w.x,w.y),final_dist=float(V.dist_m((w.x,w.y),g)),log=[tuple(map(float,q)) for q in w.log],s=time.time()-t)
  out.append(r);json.dump(out,open(f'{name}_{seed}.json','w'),default=float);print(seed,i,r['res'],'ended %.0f m from the goal'%r['final_dist'],'steps',len(w.log),'full turns',w.n,[(e[0],*[round(float(q)) for q in e[1:]]) for e in r['ev']],f"{r['s']:.0f}s",flush=True)
