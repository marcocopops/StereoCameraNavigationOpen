import json,glob,sys,numpy as np
R=[r for f in sorted(glob.glob(sys.argv[1]+'_*.json')) for r in json.load(open(f))];n=len(R)
if not n: sys.exit('no trips')
f=np.array([r['final_dist'] for r in R]);a=np.array([r['res']=='arrived' for r in R]);ok=a&(f<100)
print(f'{n} trips | successful (under 100 m) {ok.sum()} ({100*ok.mean():.0f} %) | median distance to goal {np.median(f[a]):.0f} m, 90 % under {np.percentile(f[a],90):.0f} m')
c={};[c.__setitem__(r['res'],c.get(r['res'],0)+1) for r in R];print(c)
d=[e for r in R for e in r['ev'] if e[0]=='start_fix'];print('wrong fix at the start (over 300 m):',sum(e[1]>300 for e in d),'of',len(d))
rc=[e for r in R for e in r['ev'] if e[0]=='switch'];print('switches',len(rc),'of which wrong',sum(e[2]>e[1] for e in rc))
for r,o in zip(R,ok):
  if not o: print(r['res'],'ended at %.0f m'%r['final_dist'],'trip',r['i'],[round(v) for v in r['start']],[round(v) for v in r['goal']],[(e[0],*[round(q) for q in e[1:]]) for e in r['ev']])
