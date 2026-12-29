"""Finding the position from rendered stereo IMAGES (no longer from computed distances). Full turn = 6 pairs of 60 deg.
usage: vision.py <duration_s> <seed>"""
import sys,json,time,numpy as np,cv2
from nav import *
from render import Renderer
R3=Renderer(3840,240);HB,WB=240,3840;f0=R3.f
def sensor(a,g):return np.clip(a.astype(np.float32)*g+rng.normal(0,3,a.shape),0,255).astype(np.uint8)
def stereo_pair(x,y,hdeg,misalign,**k):
  X,Y=x*M-R3.LX/2,R3.LY/2-y*M;a=np.radians(hdeg);dx,dy=np.cos(a),-np.sin(a)
  return sensor(R3.view(X-dx,Y-dy,3,hdeg,**k),1.),sensor(R3.view(X+dx,Y+dy,3,hdeg+misalign,**k),rng.uniform(.93,1.07))
def profile(L,Rr,angs):
  """Disparity of the first relief at horizon level, for each angle. nan = doubt, 0 = open sea."""
  gl,gr=[cv2.GaussianBlur(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(0,0),.8).astype(np.float32) for q in (L,Rr)]
  o=np.full(len(angs),np.nan);y1,y0=HB//2+1,HB//2-23
  for i,a in enumerate(angs):
    x=int(round(WB/2+f0*np.tan(a)));best=None
    if not 30<x<WB-30: continue
    t=gl[y0:y1,x-24:x+25]
    upper=gl[y0-60:y0-40,x-24:x+25]
    if t.std()<4.0 and abs(t[:16].mean()-upper.mean())<10: o[i]=0;continue        # sky down to the horizon
    lo=max(0,x-24-170);s=gr[y0:y1,lo:min(WB,x+25+20)]
    c=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED)[0];j=int(c.argmax())
    if c[j]<.7 or not 0<j<len(c)-1: continue
    p=.5*(c[j-1]-c[j+1])/(c[j-1]-2*c[j]+c[j+1]+1e-9);o[i]=(x-24)-(lo+j+p)
    o[i]*=np.cos(a)
  return o
def full_turn(x,y,h,misalign,**k):
  out=np.full(360,np.nan)
  for c in range(6):
    cd=-150+60*c;idx=np.arange(c*60,c*60+60);L_,R_=stereo_pair(x,y,np.degrees(h)+cd,misalign,**k)
    out[idx]=profile(L_,R_,np.radians(np.arange(-30,30)+0.))
  return out
def fill_gaps(o):                      # doubt -> neutral value, capped penalty
  o=o.copy();o[np.isnan(o)]=1e4;return o
if __name__=='__main__':
  T,seed=float(sys.argv[1]),int(sys.argv[2]);t0=time.time();res=[]
  while time.time()-t0<T:
    while 1:
      x,y,h=*pick(150),rng.uniform(0,2*np.pi);pos=[(x,y,h)];turn=rng.uniform(-.4,.4,4)
      for k in range(1,4):
        a,b,c=pos[-1];c+=turn[k];pos.append((a+300/M*np.sin(c),b-300/M*np.cos(c),c))
      Q=np.array(pos)
      if (Q[:,0]>1).all() and (Q[:,1]>1).all() and (Q[:,0]<Wd-2).all() and (Q[:,1]<H-2).all() and (DR[Q[:,1].astype(int),Q[:,0].astype(int)]*M>100).all(): break
    misalign=rng.normal(0,.05);t=time.time();obs=[full_turn(*q,misalign,t=rng.uniform(0,99)) for q in pos];tv=time.time()-t
    RR=cast(DR,Q[:,0],Q[:,1],FULL[None]+Q[:,2:3],4000.)*M;dv=FB/np.maximum(RR,20);ob=np.array(obs)
    e=ob-dv;v=~np.isnan(ob);b=np.median(e[v]);qual=(float(v.mean()),float(b),float((np.abs(e[v]-b)<2).mean()))
    sc=1+rng.normal(0,.03);odo=[(0.,0.,0.)];px=py=hh=0.
    for k in range(1,4): hh+=turn[k]+np.radians(rng.normal(0,1));px+=sc*300/M*np.cos(hh);py+=sc*300/M*np.sin(hh);odo.append((px,py,hh))
    er=[]
    for kk in (1,4):
      p=fuse(FULL,[fill_gaps(q) for q in obs[:kk]],odo[:kk]);f,r,dh=odo[kk-1];s,c=np.sin(p[2]),np.cos(p[2])
      er.append(float(np.hypot(p[0]+f*s+r*c-Q[kk-1,0],p[1]-f*c+r*s-Q[kk-1,1])*M))
    res.append(dict(e1=er[0],e4=er[1],q=qual,x=x,y=y));print('error after 1 turn %.0f m, 4 turns %.0f m | valid measurements %.0f%%, bias %.1f px, within 2 px %.0f%% | images %.0fs total %.0fs'%(*er,qual[0]*100,qual[1],qual[2]*100,tv,time.time()-t),flush=True)
  json.dump(res,open(f'vis_{seed}.json','w'))
