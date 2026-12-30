"""Waterline: for each angle, first row (going up from the boat) where the colour stops being that of water.
Flat sea, camera at HC m: a shore r metres away meets the water dy = f*HC/(r*cos a) pixels below the horizon. Returns dy (nan = nothing certain)."""
from vision3 import *
HALF_W=20;ROWS=117
def strips(L,angs):
  c0=HB//2;x=np.round(WB/2+f0*np.tan(angs)).astype(int).clip(HALF_W,WB-HALF_W-1);I=L[c0:c0+ROWS].astype(np.float32)
  S=np.cumsum(np.concatenate([np.zeros((ROWS,1,3),np.float32),I],1,dtype=np.float64),1);v=(S[:,x+HALF_W]-S[:,x-HALF_W])/(2*HALF_W)+1
  B,G,R=v[...,0],v[...,1],v[...,2];return np.stack([np.log(B/R),np.log(G/R),.35*np.log(B+G+R)],-1)     # (dy, angle, 3)
def water_model(Fs):
  """Colours of the water: a line (clear water to dark wave), learned from the bottom of the images of one full turn."""
  Q=np.concatenate([F[50:].reshape(-1,3) for F in Fs]);m=np.median(Q,0)
  for _ in range(4):
    C=np.cov((Q-m).T);u=np.linalg.eigh(C)[1][:,2];t=(Q-m)@u;p=np.linalg.norm(Q-m-t[:,None]*u,axis=1);k=p<max(3*np.median(p),.01);Q=Q[k];m=Q.mean(0)
  t=(Q-m)@u;p=np.linalg.norm(Q-m-t[:,None]*u,axis=1);return m,u,np.percentile(t,[.2,99.8]),max(float(p.std()+p.mean()),.006)
def shore_rows(F,mod,sp=4.,pitch=0.):
  m,u,(t0,t1),s=mod;d=F-m;t=d@u;p=np.linalg.norm(d-t[...,None]*u,axis=-1);margin=.25*(t1-t0)
  z=((p>sp*s)|(t<t0-margin)|(t>t1+margin)).astype(np.float32)               # 1 = not water
  n=z.shape[1];out=np.full(n,np.nan);S=np.concatenate([np.zeros((1,n)),np.cumsum(z,0)])
  for i in range(n):
    if z[-12:,i].mean()>.6: out[i]=ROWS;continue                      # land already at the very bottom
    for y in range(ROWS-1,0,-1):
      h=max(3,min(12,y//2+1))                                            # above the waterline, a good thickness of land
      if z[y,i] and y+1>=2 and (S[y+1,i]-S[max(0,y+1-h),i])>=.8*min(h,y+1): out[i]=y+1;break
  return out+pitch
