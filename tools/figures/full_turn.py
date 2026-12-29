"""Figures of the position search at the start: the full turn, then the cost of every point in the bay after 1, 2, 3, 4... turns.
usage, from zones/coruna: full_turn.py <trip.pkl from record.py> <output folder>"""
import sys,os,pickle,subprocess,glob,shutil;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
rec,O=sys.argv[1:3];sys.argv=['x','0','1']
import numpy as np,cv2
from fuse2 import *
from vision import fill_gaps
from render import Renderer
from lang import T
from PIL import Image,ImageDraw,ImageFont
P_=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
BLUE,ORANGE,GREEN,INK,GREY=(37,125,224),(244,114,48),(0,138,23),(25,25,25),(102,102,102)
D=pickle.load(open(rec,'rb'));J=D['J'];r=[j for j in J if j[0]=='search'][-1];true_turns=[j for j in J if j[0]=='full_turn'];ob,bs,ps=r[4],r[5],r[6]
def true_pose(o): return next(j[1] for j in true_turns if np.array_equal(np.nan_to_num(j[2]),np.nan_to_num(o)))
Q=[true_pose(o) for o in ob];print('full turns',len(ob),'final error',np.hypot(r[2][0][1][0]-Q[-1][0],r[2][0][1][1]-Q[-1][1])*M)
def gif(d,out,fps,col=128): subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(fps),'-i',d+'/%03d.png','-vf',f'split[a][b];[a]palettegen=max_colors={col}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0',out])
def fresh_dir(d): shutil.rmtree(d,ignore_errors=True);os.makedirs(d);return d
land=cv2.imread('water_dem.png',0)<=127;boat_map=cv2.imread('water.png',0)
backdrop=np.full((H,Wd,3),(222,236,245),np.uint8);backdrop[land]=(226,222,212)
backdrop2=np.full((H,Wd,3),(255,255,255),np.uint8);backdrop2[boat_map<=127]=(226,222,212)
# 1. full turn
def horizon():
 o,b,(x,y,h)=ob[0],bs[0],Q[0];dist=np.where(np.isnan(o),np.nan,np.where(o==0,np.inf,FB/np.maximum(o-b*SEC,FB/3000)));az=np.radians(np.arange(-180,180))+h
 R=Renderer(960,300);pv=[]
 for c in range(6): a=np.degrees(h)-150+60*c;pv.append(R.view(x*M-R.LX/2,R.LY/2-y*M,3.,a)[:,:,::-1][40:180])   # 6 views of 60 degrees
 # cylindrical projection so that the 6 views join up
 t=np.radians(np.linspace(-30,30,200,endpoint=False));u=(480+R.f*np.tan(t)).astype(np.float32)
 pano=np.hstack([cv2.remap(p,np.tile(u,(140,1)),np.tile(np.arange(140,dtype=np.float32)[:,None],(1,200)),cv2.INTER_LINEAR) for p in pv]);pano=cv2.resize(pano,(1200,130),interpolation=cv2.INTER_CUBIC)
 dd=fresh_dir('/tmp/tg');S=520;radius=2600/M*1.05;k=S/2/radius;A=np.array([[k*1.15,0,600-x*k*1.15],[0,k*1.15,S*.4-y*k*1.15]]);loc=cv2.warpAffine(backdrop,A,(1200,S),flags=cv2.INTER_AREA,borderValue=(245,245,245));k*=1.15
 for n,i in enumerate(list(range(0,361,6))+[360]*14):
   im=Image.new('RGB',(1200,130+S+44),'white');im.paste(Image.fromarray(pano),(0,40));im.paste(Image.fromarray(loc),(0,44+130));dr=ImageDraw.Draw(im)
   dr.text((0,4),T("The six views side by side: 360° around the boat (heights stretched about 4 times)","Las seis vistas unidas: 360° alrededor del barco (alturas ampliadas unas 4 veces)"),font=P_(24,1),fill=INK);c=(600,174+S*.4)
   if i<360: X=i/360*1200;dr.rectangle([X-10,42,X+10,170],outline=ORANGE,width=4);dr.line([c,(c[0]+900*np.sin(az[min(i,359)]),c[1]-900*np.cos(az[min(i,359)]))],fill=ORANGE,width=3)
   for q in range(min(i,360)):
     if np.isfinite(dist[q]):
       px=c[0]+dist[q]/M*k*np.sin(az[q]);py=c[1]-dist[q]/M*k*np.cos(az[q])
       if py>176: dr.ellipse([px-4,py-4,px+4,py+4],fill=BLUE)
   dr.rectangle([0,0,1200,40],fill='white');dr.text((0,4),T("The six views side by side: 360° around the boat (heights stretched about 4 times)","Las seis vistas unidas: 360° alrededor del barco (alturas ampliadas unas 4 veces)"),font=P_(24,1),fill=INK)
   dr.ellipse([c[0]-9,c[1]-9,c[0]+9,c[1]+9],fill=ORANGE,outline='white',width=2);e=1000/M*k
   dr.rectangle([14,44+130+S-46,14+e+20,44+130+S-8],fill='white');dr.line([24,44+130+S-16,24+e,44+130+S-16],fill=INK,width=3);dr.text((24,44+130+S-44),'1 km',font=P_(18),fill=INK)
   dr.rectangle([14,186,470,252],fill='white');dr.ellipse([26,198,36,208],fill=BLUE);dr.text((46,190),T("distance measured by the cameras","distancia medida por las cámaras"),font=P_(20),fill=INK);dr.rectangle([24,226,38,240],fill=(226,222,212),outline=GREY);dr.text((46,220),T("real coast, unknown to the boat","costa real, que el barco no conoce"),font=P_(20),fill=INK)
   im.resize((900,round(im.height*.75)),Image.LANCZOS).save(f'{dd}/{n:03d}.png')
 gif(dd,O+'/full_turn.gif',10)
# 2. cost of every point in the bay, same computation as the coarse search in fuse2
def cost_map(kk):
  x0,y0,h0=ps[kk-1];odo=[((a-x0)*np.cos(h0)+(q-y0)*np.sin(h0),-(a-x0)*np.sin(h0)+(q-y0)*np.cos(h0),c-h0) for a,q,c in ps[:kk]];sel=np.arange(0,360,8);idx=np.round(FULL[sel]/(2*np.pi/180)).astype(np.int64);b0=float(np.median(bs[:kk]));best=None
  for bb in b0+np.array([-1.,0.,1.]):
    T=np.full((len(gx),180),(bb-b0)**2,np.float32)
    for (f,r_,dh),oo in zip(odo,[fill_gaps(q) for q in ob[:kk]]):
      X=gx[:,None]+f*np.sin(A_)[None]+r_*np.cos(A_)[None];Y=gy[:,None]-f*np.cos(A_)[None]+r_*np.sin(A_)[None];iy=np.round((Y-6)/12).astype(int);ix=np.round((X-6)/12).astype(int);k=(iy>=0)&(ix>=0)&(iy<GI.shape[0])&(ix<GI.shape[1])
      g=np.where(k,GI[np.clip(iy,0,GI.shape[0]-1),np.clip(ix,0,GI.shape[1]-1)],-1);hh=(np.arange(180)+int(round(dh/(2*np.pi/180))))%180
      C=coarse3(P3,I3,E3,np.where(oo[sel]==0,0,oo[sel]-bb*SEC[sel]).astype(np.float32),idx);T+=np.where(g>=0,C[g,hh[None]],9.*len(sel))
    best=T if best is None else np.minimum(best,T)
  return best.min(1)
A_=2*np.pi*np.arange(180)/180
K=int(os.environ.get('K',0))   # K=n: only the cost with n turns (slow); otherwise only the animation
if K: np.savez('/tmp/cost_%d.npz'%K,C=cost_map(K),Q=np.array(Q));sys.exit()
horizon()
