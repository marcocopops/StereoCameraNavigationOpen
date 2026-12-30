"""v6: v5 + waterline. The distance first comes from where the water meets the shore; stereo completes it.
The nearby sea, seen by both cameras, gives the disparity of the water in each image: the tilt need not be known.
TILT = real tilt of the images in degrees (pitch and roll, drawn for each image), unknown to the boat."""
import os;os.environ.setdefault('SIG2','1')         # wider tolerance, because of the tilt; must be set before nav5 loads
import nav5
from nav5 import *
from sea import rigid_pair,sea_fit,strips,water_model,shore_rows,ROWS
TILT=float(os.environ.get('TILT',.05))
def snap(s,hdeg,t): p=rng.normal(0,TILT,2);return rigid_pair(s.x,s.y,hdeg,s.misalign,pitch=p[0],roll=p[1],t=t)
def merge(o,F,mod,angs,m,b=0.):
  if m is None: return o
  p=m[0];dy=shore_rows(F,mod,3.);c=np.cos(angs)                            # -0.6 px: constant offset of the measurement on the sea
  o=np.where(o-b/c>4,0.,o)
  return np.where(np.isfinite(dy)&(dy>=3),(np.minimum(dy,ROWS)*B/HC+p[0]+p[1]*np.tan(angs)-.6)*c,o)
class Boat(nav5.Boat):
  def look_ahead(s):
    L,R_=snap(s,np.degrees(s.h),rng.uniform(0,99));b0,_,bb,g=profile3(L,R_,A60);b=float(np.median(bb))-1. if len(bb)>8 else np.nan;c=0. if np.isnan(b) else b
    s.close_by=rocks(*g,A60,c);F=strips(L,A60);return merge(complete(b0,*g,A60,c),F,water_model([F]),A60,sea_fit(L,R_),c),b
  def full_turn(s):
    s.n+=1;s.turned_at=getattr(s,'turned_at',[])+[len(s.log)-1];t=rng.uniform(0,99);S=[];bb=[];o=np.full(360,np.nan);s.close_by=[]
    for c in range(6): L,R_=snap(s,np.degrees(s.h)-150+60*c,t);b0,_,b_,g=profile3(L,R_,A60);S.append((b0,g,strips(L,A60),sea_fit(L,R_)));bb+=b_
    b=float(np.median(bb))-1. if len(bb)>8 else 0.;mod=water_model([q[2] for q in S])
    for c,(b0,g,F,m) in enumerate(S): o[c*60:c*60+60]=merge(complete(b0,*g,A60,b),F,mod,A60,m,b);s.close_by+=[(wrap(a+np.radians(-150+60*c)),q) for a,q in rocks(*g,A60,b)]
    return o,b
