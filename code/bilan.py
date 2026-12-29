import json,glob,sys,numpy as np
R=[r for f in sorted(glob.glob(sys.argv[1]+'_*.json')) for r in json.load(open(f))];n=len(R)
if not n: sys.exit('aucun trajet')
f=np.array([r['fin'] for r in R]);a=np.array([r['res']=='arrive' for r in R]);ok=a&(f<100)
print(f'{n} trajets | reussis (moins de 100 m) {ok.sum()} ({100*ok.mean():.0f} %) | ecart median au but {np.median(f[a]):.0f} m, 90 % sous {np.percentile(f[a],90):.0f} m')
c={};[c.__setitem__(r['res'],c.get(r['res'],0)+1) for r in R];print(c)
d=[e for r in R for e in r['ev'] if e[0]=='depart'];print('mauvais reperage au depart (plus de 300 m) :',sum(e[1]>300 for e in d),'sur',len(d))
rc=[e for r in R for e in r['ev'] if e[0]=='recale'];print('recalages',len(rc),'dont faux',sum(e[2]>e[1] for e in rc))
for r,o in zip(R,ok):
  if not o: print(r['res'],'fin %.0f m'%r['fin'],'graine/essai',r['i'],[round(v) for v in r['start']],[round(v) for v in r['goal']],[(e[0],*[round(q) for q in e[1:]]) for e in r['ev']])
