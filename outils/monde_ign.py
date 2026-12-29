"""Construit le monde simule d'une baie a partir des donnees ouvertes de l'IGN espagnol (relief MDT, photo aerienne PNOA ; CC BY 4.0 scne.es).
usage, depuis zones/<baie> : monde_ign.py        lit geo.json, ecrit monde/ et water_mdt.png ; les telechargements restent dans dl/
Repere 3D : metres, x = est, y = nord, z = altitude, origine = centre du cadre. Arbres et toits : hauteurs APPROCHEES deduites des couleurs."""
import json,math,os,glob,time,cv2,numpy as np,rasterio,requests
from concurrent.futures import ThreadPoolExecutor
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling
from rasterio.transform import Affine
from scipy.ndimage import gaussian_filter
G=json.load(open('geo.json'));R_=6378137;X0,Y0,S,M=G['X0'],G['Y0'],G['merc_per_px'],G['m_per_px'];W,H=G['taille'];K=M/S
os.makedirs('dl',exist_ok=True);os.makedirs('monde',exist_ok=True)
# 1. telechargement par morceaux
lon=lambda x:math.degrees(x/R_);lat=lambda y:math.degrees(2*math.atan(math.exp(y/R_))-math.pi/2)
x0,x1,y0,y1=X0,X0+W*S,Y0-H*S,Y0;N=math.ceil(max(W,H)/800);wp=round(W*M/N/G.get('photo',.95));hp=round(H*M/N/G.get('photo',.95))
def prend(a):
  u,o=a
  for essai in range(4):
    if os.path.exists(o): return
    try:
      r=requests.get(u,timeout=120)
      if r.ok and not r.headers.get('content-type','').startswith('text'): open(o,'wb').write(r.content);return
    except requests.RequestException: pass
    time.sleep(3)
  raise SystemExit('echec : '+u)
mdt=lambda pas,a,b,c,d:f'https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=Elevacion4258_{pas}&FORMAT=image/tiff&SUBSET=Lat({a:.6f},{b:.6f})&SUBSET=Long({c:.6f},{d:.6f})'
L=[(mdt(25,lat(y0)-.05,lat(y1)+.05,lon(x0)-.06,lon(x1)+.06),'dl/mdt25.tif')];c=lambda a,b,i:a+(b-a)*i/N
for i in range(N):
  for j in range(N):
    A,B=lat(y0),lat(y1);C,D=lon(x0),lon(x1);L.append((mdt(2,c(A,B,i),c(A,B,i+1),c(C,D,j),c(C,D,j+1)),f'dl/mdt2_{i}{j}.tif'))
    L.append((f'https://www.ign.es/wms-inspire/pnoa-ma?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=OI.OrthoimageCoverage&STYLES=&CRS=EPSG:3857&FORMAT=image/jpeg&WIDTH={wp}&HEIGHT={hp}&BBOX={c(x0,x1,j):.3f},{c(y0,y1,i):.3f},{c(x0,x1,j+1):.3f},{c(y0,y1,i+1):.3f}',f'dl/o_{i}{j}.jpg'))
with ThreadPoolExecutor(3) as e: list(e.map(prend,L))
# 2. assemblage
o=np.vstack([np.hstack([cv2.imread(f'dl/o_{i}{j}.jpg') for j in range(N)]) for i in range(N)[::-1]]);cv2.imwrite('monde/ortho.jpg',o,[cv2.IMWRITE_JPEG_QUALITY,92])
src=[rasterio.open(f'dl/mdt2_{i}{j}.tif') for i in range(N) for j in range(N)];a,t=merge(src);z=np.full((H*2,W*2),np.nan,np.float32)
reproject(a[0],z,src_transform=t,src_crs=src[0].crs,dst_transform=Affine(S/2,0,X0,0,-S/2,Y0),dst_crs='EPSG:3857',src_nodata=src[0].nodata,dst_nodata=np.nan,resampling=Resampling.bilinear)
cv2.imwrite('water_mdt.png',(np.nan_to_num(z[::2,::2],nan=-1)<=.5).astype(np.uint8)*255)      # cote reelle : sert a verifier, jamais donnee au bateau
# 3. relief, arbres et toits
LX,LY=W*M,H*M;STEP=5.;nx,ny=int(LX/STEP)+1,int(LY/STEP)+1
U,V=np.meshgrid((np.arange(nx)*STEP/M*2).astype(np.float32),(np.arange(ny)*STEP/M*2).astype(np.float32))
Z=cv2.remap(cv2.GaussianBlur(z,(0,0),1.),U,V,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);terre=cv2.remap(z,U,V,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE)>0
q=cv2.resize(o,(nx,ny),interpolation=cv2.INTER_AREA);lum=cv2.cvtColor(cv2.GaussianBlur(q,(0,0),1),cv2.COLOR_BGR2HSV)[...,2].astype(int);r,g,b=[q[...,i].astype(float) for i in(2,1,0)]
foret=cv2.morphologyEx((terre&(g>r*1.02)&(lum<100)&(Z>4)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
toit=cv2.morphologyEx((terre&(r>g*1.05)&(r>b*1.03)&(lum>95)&(Z>3)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((2,2),np.uint8))
dens=gaussian_filter(toit.astype(float),12);nz=gaussian_filter(np.random.default_rng(0).normal(size=(ny,nx)),1.2);nz/=nz.std()      # ville dense : immeubles plus hauts
Zs=np.where(terre,Z,-3.)+foret*np.clip(9+2.5*nz,3,16)+toit*np.where(dens>.25,14+3*nz,6);Zs=np.where(terre,np.maximum(Zs,.6),-3.).astype(np.float32)
d=rasterio.open('dl/mdt25.tif');p=25/K;ext=4500.;F=np.zeros((int((LY+2*ext)/25)+1,int((LX+2*ext)/25)+1),np.float32)      # lointain, au pas de 25 m
reproject(d.read(1).astype(np.float32),F,src_transform=d.transform,src_crs=d.crs,dst_transform=Affine(p,0,X0-ext/K,0,-p,Y0+ext/K),dst_crs='EPSG:3857',resampling=Resampling.bilinear)
np.savez_compressed('monde/terrain.npz',Z=Zs,step=STEP,LX=LX,LY=LY,F=F,ext=ext)
# 4. phares et tours : geo.json, "reperes" : {nom : [latitude, longitude, hauteur, demi-largeur, [r, v, b]]}
out={}
for k,(la,lo,hh,w,col) in G.get('reperes',{}).items():
  X=(R_*np.radians(lo)-X0)*K;Y=-(R_*np.log(np.tan(np.pi/4+np.radians(la)/2))-Y0)*K;i,j=int(Y/STEP),int(X/STEP)
  out[k]=dict(x=X-LX/2,y=LY/2-Y,base=float(max(Z[i-1:i+2,j-1:j+2].max(),0)),h=hh,w=w,col=col)
json.dump(out,open('monde/reperes.json','w'),indent=1);print('monde',nx,ny,'terre %.2f'%terre.mean(),list(out))
