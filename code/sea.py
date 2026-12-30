"""Tilt from the sea. On the water, disparity is dy*B/HC + c, where c combines the alignment error and the tilt of THIS image.
A shore whose waterline is at dy therefore has the disparity dy*B/HC + c: the tilt need not be known separately."""
from waterline import *
def rigid_pair(x,y,hdeg,misalign,pitch=0.,roll=0.,**k):
  """Rigid pair: when the boat rolls, both cameras go up and down together with their mount."""
  X,Y=x*M-R3.LX/2,R3.LY/2-y*M;a,p=np.radians(hdeg),np.radians(roll);dx,dy,dz=np.cos(a)*np.cos(p),-np.sin(a)*np.cos(p),np.sin(p);k=dict(k,pitch=pitch,roll=roll)
  return sensor(R3.view(X-dx,Y-dy,3-dz,hdeg,**k),1.),sensor(R3.view(X+dx,Y+dy,3+dz,hdeg+misalign,**k),rng.uniform(.93,1.07))
def sea_fit(L,Rr):
  gl,gr=[cv2.GaussianBlur(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(0,0),.8).astype(np.float32) for q in (L,Rr)];c0=HB//2;P=[]
  for a in np.radians(np.arange(-28,29,2.)):
    x=int(round(WB/2+f0*np.tan(a)))
    for y0,y1 in((48,72),(66,94),(88,118)):
      m=(y0+y1-1)/2*B/HC;d,q=match(gl,gr,x,c0+y0,c0+y1,int(m)-22,int(m)+24,40)
      if q>.6: P.append((np.tan(a),d-m,y0))
  P=np.array(P).reshape(-1,3)
  if len(P)<12: return None
  k=np.ones(len(P),bool);A_=np.c_[np.ones(len(P)),P[:,0]]
  p=np.array([np.median(P[:,1]),0.])
  for _ in range(5): r=P[:,1]-A_@p;k=np.abs(r)<max(2.5*1.48*np.median(np.abs(r)),.5);p=np.linalg.lstsq(A_[k],P[k,1],rcond=None)[0]
  return p,int(k.sum()),P
