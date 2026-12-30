"""Result charts, from results/. Run from the repository root. usage: charts.py [version, nav7 by default]"""
from lang import T
import sys,json,glob,numpy as np,cv2
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
read=lambda v,z:[k for f in sorted(glob.glob(f'results/{v}/{z}_*.json')) for k in json.load(open(f))]
version=sys.argv[1] if len(sys.argv)>1 else 'nav7';S={z:read(version,z) for z in('coruna','santander')};NAMES=dict(coruna=T('A Coruña','A Coruña'),santander='Santander')
ok=lambda k:k['res']=='arrived' and k['final_dist']<100
def wilson(o):
  n=len(o);p=sum(map(ok,o))/n;z=1.96;c=(p+z*z/2/n)/(1+z*z/n);h=z/(1+z*z/n)*np.sqrt(p*(1-p)/n+z*z/4/n/n);return 100*p,100*(c-h),100*min(1,c+h)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':'#191919','axes.edgecolor':'#bbbbbb','axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666'})
f,A=plt.subplots(1,2,figsize=(12,8.2),gridspec_kw=dict(width_ratios=[1,1]))
for a,(z,o) in zip(A,S.items()):
  w=cv2.imread(f'zones/{z}/water.png',0);G=json.load(open(f'zones/{z}/geo.json'));K=G['m_per_px']/1000;H,W=w.shape
  im=np.where((w>127)[...,None],np.uint8([222,236,245]),np.uint8([226,222,212]));a.imshow(im,extent=(0,W*K,H*K,0))
  for k in o:
    p=np.array(k['log'])*K;c='#257de0' if ok(k) else '#ec4647';a.plot(p[:,0],p[:,1],lw=1.5,color=c,alpha=.8);a.plot(p[0,0],p[0,1],'o',ms=6,mfc='white',mec=c,mew=1.5);a.plot(k['goal'][0]*K,k['goal'][1]*K,'o',ms=7,color=c,mec='white')
    if not ok(k): a.plot(k['end'][0]*K,k['end'][1]*K,'X',ms=10,mfc=c,mec='white',zorder=5)
  a.set_title(T(f'{NAMES[z]}: {sum(map(ok,o))} of {len(o)} trips successful',f'{NAMES[z]}: {sum(map(ok,o))} de {len(o)} trayectos con éxito'),loc='left',weight='bold',fontsize=12);a.set_xlabel('km')
  e=[k['final_dist'] for k in o if k['res']=='arrived'];t=[k['n_full_turns'] for k in o];L=[np.hypot(*np.diff(np.array(k['log'])[:,:2],axis=0).T).sum()*K for k in o];r=[q for k in o for q in k['ev'] if q[0]=='switch']
  print(z,len(o),'successful',sum(map(ok,o)),'%.0f %% [%.0f-%.0f]'%wilson(o),'median distance %.0f max %.0f'%(np.median(e),max(e)),'full turns',np.median(t),'km %.1f'%np.median(L),'wrong starts',sum(q[1]>300 for k in o for q in k['ev'] if q[0]=='start_fix'),'switches',len(r),{k['res'] for k in o})
h=[plt.Line2D([],[],marker='o',mfc='white',mec='#257de0',ls='',label=T('start','salida')),plt.Line2D([],[],marker='o',color='#257de0',ls='',label=T('goal','destino'))]
if any(not ok(k) for o in S.values() for k in o): h.append(plt.Line2D([],[],marker='X',color='#ec4647',label=T('failed trip','trayecto fallido')))
f.legend(handles=h,loc='lower center',ncol=3,frameon=False);f.tight_layout(rect=(0,.04,1,1));f.savefig(T('docs/media/trips.png','docs/media/es/trips.png'),dpi=130)
