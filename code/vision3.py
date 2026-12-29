"""Measurement v3: relief on the horizon + low shores below the horizon, down to the waterline.
Flat sea: dy pixels below the horizon, the sea has a disparity of dy*B/h. Anything closer is land.
The same computation on the nearby sea gives the alignment error b."""
from vision import *
HC=3.0;BANDS=((1,9),(6,16),(12,26),(20,40))
def match(gl,gr,x,y0,y1,dmin,dmax,w=24):
  t=gl[y0:y1,x-w:x+w+1]
  if t.std()<2.5: return np.nan,0.
  lo=max(0,int(x-w-dmax));hi=min(WB,int(x+w+1-dmin));s=gr[y0:y1,lo:hi]
  if s.shape[1]<=t.shape[1]+2: return np.nan,0.
  c=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED)[0];j=int(c.argmax())
  if not 0<j<len(c)-1: return np.nan,0.
  p=.5*(c[j-1]-c[j+1])/(c[j-1]-2*c[j]+c[j+1]+1e-9);return (x-w)-(lo+j+p),float(c[j])
def profile3(L,Rr,angs):
  base=profile(L,Rr,angs);gl,gr=[cv2.GaussianBlur(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(0,0),.8).astype(np.float32) for q in (L,Rr)]
  c0=HB//2;bb=[]
  for a in angs[2:-2:4]:                       # alignment, on the sea between 100 and 170 m
    x=int(round(WB/2+f0*np.tan(a)));d,q=match(gl,gr,x,c0+60,c0+96,20,90,40)
    if q>.6: bb.append(d-78*B/HC)
  o=base.copy();return base,o,bb,(gl,gr)
def complete(o,gl,gr,angs,b):
  """Adds the low shores. Rejects waves: single peak, and a neighbour (1 to 3 deg) giving the same distance."""
  c0=HB//2;n=len(angs);C=np.full((len(BANDS),n),np.nan)
  for i,a in enumerate(angs):
    x=int(round(WB/2+f0*np.tan(a)))
    if not 30<x<WB-30: continue
    for k,(y0,y1) in enumerate(BANDS):
      t=gl[c0+y0:c0+y1,x-24:x+25]
      if t.std()<2.5: continue
      lo=max(0,x-24-170);s=gr[c0+y0:c0+y1,lo:min(WB,x+25+12)];c=cv2.matchTemplate(s,t,cv2.TM_CCOEFF_NORMED)[0];q=int(c.argmax())
      if not 0<q<len(c)-1 or c[q]<.8: continue
      e=c.copy();e[max(0,q-6):q+7]=-1
      if e.max()>c[q]-.12: continue
      d=(x-24)-(lo+q+.5*(c[q-1]-c[q+1])/(c[q-1]-2*c[q]+c[q+1]+1e-9))
      if d-b>y1*B/HC+1.5: C[k,i]=d*np.cos(a)
  D=np.nanmax(np.where(np.isnan(C),-1e9,C),0);D[D<-1e8]=np.nan;out=o.copy()
  for i in range(n):
    if np.isnan(D[i]): continue
    v=np.r_[D[max(0,i-3):i],D[i+1:i+4]];tol=1.5+.12*D[i]
    if (np.abs(v-D[i])<tol).sum()>=3 and (np.isnan(o[i]) or o[i]==0 or D[i]>o[i]+.5): out[i]=D[i]
  return out
def full_turn3(x,y,h,misalign,**k):
  A0=np.full(360,np.nan);A1=A0.copy();S=[];bb=[];angs=np.radians(np.arange(-30,30)+0.)
  for c in range(6):
    P_=stereo_pair(x,y,np.degrees(h)-150+60*c,misalign,**k);b0,_,b_,g=profile3(*P_,angs);S.append((b0,g));bb+=b_
  b=float(np.median(bb))-1.0 if len(bb)>8 else 0.
  for c,(b0,g) in enumerate(S): A0[c*60:c*60+60]=b0;A1[c*60:c*60+60]=complete(b0,*g,angs,b)
  return A0,A1,b,len(bb)   # -1 px: constant offset due to the height of the sea strip
if __name__=='__main__':
  from fuse2 import cast2,SEC
  n=int(sys.argv[3]);t0=time.time();S={'v2':[],'v3':[]}
  for i in range(n):
    x,y=pick(150);h=rng.uniform(0,6.28);misalign=rng.normal(0,.05);a0,a1,b,nb=full_turn3(x,y,h,misalign,t=rng.uniform(0,99))
    r=cast2(DR,np.array([x]),np.array([y]),(FULL+h)[None],4000.)[0]*M;bv=-f0*np.radians(misalign)*-1
    for k,a in(('v2',a0),('v3',a1)): S[k].append(np.c_[r,np.where(a==0,0,a-bv*SEC),np.isnan(a)])
  for k,E in S.items():
    a=np.vstack(E);r=np.maximum(abs(a[:,0]),20);d=FB/r;t=(a[:,1]-d)/np.sqrt(.25+(d*25/r)**2);v=a[:,2]==0;l=a[:,0]>0
    print(k,n,'turns |',[(lo,hi,'n%d too near %.0f%% too far %.0f%%'%((m:=v&l&(r>=lo)&(r<hi)).sum(),100*(t[m]>3).mean(),100*(t[m]<-3).mean())) for lo,hi in((0,400),(400,1000),(1000,9e9))],'| off map n%d too near %.0f%%'%((v&~l).sum(),100*(t[v&~l]>3).mean()),f'{time.time()-t0:.0f}s')
