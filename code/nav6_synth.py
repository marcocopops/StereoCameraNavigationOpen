"""Fast test without images: exact distances to the shore, plus the TILT error (degrees) of each image."""
import os;os.environ.setdefault('SIG2','1')         # wider tolerance, because of the tilt; must be set before nav5 loads
import nav5
from nav5 import *
TILT=float(os.environ.get('TILT',.03))
def measure(s,rel,sec):
  o,b=nav4.synth(s,rel,sec);n=len(rel)//60;a=np.tile(A60,n);p=rng.normal(0,1,(2,n))*[[.45],[.7]];e=(np.repeat(p[0],60)+np.tan(a)*np.repeat(p[1],60))*np.cos(a)
  return np.where(np.isnan(o)|(o==0),o,np.maximum(o+e,.5)),b
class Boat(nav5.Boat):
  def look_ahead(s): return measure(s,A60,S60)
  def full_turn(s): s.n+=1;return measure(s,FULL,SEC)
