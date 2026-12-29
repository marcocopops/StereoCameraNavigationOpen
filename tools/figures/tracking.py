"""Tracking on the way: measured distances laid on the map, and close-up of the cloud of possible positions.
usage, from zones/coruna: tracking.py <trip.pkl> <output.gif>"""
import sys,os,pickle,subprocess,shutil;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
rec,out=sys.argv[1:3];sys.argv=['x','0','1']
import numpy as np,cv2
from fuse2 import *
from lang import T
from PIL import Image,ImageDraw,ImageFont
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
BLUE,ORANGE,GREEN,RED,INK,GREY=(37,125,224),(244,114,48),(0,138,23),(214,40,60),(25,25,25),(102,102,102)
D=pickle.load(open(rec,'rb'));J=D['J'];w=cv2.imread('water.png',0);f0=np.full(w.shape+(3,),(222,236,245),np.uint8);f0[w<=127]=(214,209,198)
E=[];o=b=None;ob='';route=[]
for j in J:
  if j[0] in('ahead','full_turn'): o,b,ob=j[2],j[3],j[0]
  if j[0]=='step': E.append((j[1],np.array(j[2]),j[3],o,b,ob,j[6]));o=None
CW,HT=470,470;d='/tmp/tracking';shutil.rmtree(d,ignore_errors=True);os.makedirs(d);n=0
def map_view(c,span): k=CW/span;return Image.fromarray(cv2.warpAffine(f0,np.array([[k,0,CW/2-c[0]*k],[0,k,HT/2-c[1]*k]]),(CW,HT),flags=cv2.INTER_AREA if k<1 else cv2.INTER_LINEAR,borderValue=(245,245,245))),(lambda q:((q[0]-c[0])*k+CW/2,(q[1]-c[1])*k+HT/2)),k
def scale_bar(dr,k,m): e=m/M*k;dr.line([CW-14-e,HT-14,CW-14,HT-14],fill=INK,width=3);dr.text((CW-14-e/2,HT-20),f'{m} m' if m<1000 else f'{m//1000} km',font=P(17),fill=INK,anchor='ms')
c1=np.mean([e[1][:2] for e in E],0)-np.array([500/M,0])
for (p,e,S,o,b,ob,route) in E:
  im=Image.new('RGB',(2*CW+20,HT+50),'white');m,s,k=map_view(c1,4400/M);dr=ImageDraw.Draw(m)
  if o is not None:
    if ob=='ahead': z=np.full(360,np.nan);z[150:210]=o;o=z
    dist=np.where(np.isnan(o),np.nan,np.where(o==0,np.inf,FB/np.maximum(o-b*SEC,FB/3000)));az=np.radians(np.arange(-180,180))+e[2];x0,y0=s(e)
    if ob=='ahead':
      for a in (-np.pi/6,np.pi/6): dr.line([(x0,y0),(x0+700*np.sin(e[2]+a),y0-700*np.cos(e[2]+a))],fill=(150,180,215),width=1)
    for q in range(360):
      if np.isfinite(dist[q]) and dist[q]<3000: X=x0+dist[q]/M*k*np.sin(az[q]);Y=y0-dist[q]/M*k*np.cos(az[q]);dr.ellipse([X-3,Y-3,X+3,Y+3],fill=BLUE)
  if route is not None and len(route)>1:
    l=[s(q) for q in route[::4]]
    for q in range(0,len(l)-1,2): dr.line([l[q],l[q+1]],fill=GREY,width=2)
  x,y=s(e);dr.ellipse([x-6,y-6,x+6,y+6],fill=ORANGE,outline='white');scale_bar(dr,k,1000);im.paste(m,(0,50))
  m,s,k=map_view(e,420/M);dr=ImageDraw.Draw(m)
  for q in S: x,y=s(q);dr.ellipse([x-2,y-2,x+2,y+2],fill=ORANGE)
  x,y=s(p);a=lambda t,l:(x+l*np.sin(p[2]+t),y-l*np.cos(p[2]+t));dr.polygon([a(0,20),a(2.5,13),a(np.pi,5),a(-2.5,13)],fill=GREEN,outline='white')
  x,y=s(e);dr.line([x-9,y,x+9,y],fill=INK,width=3);dr.line([x,y-9,x,y+9],fill=INK,width=3);scale_bar(dr,k,100);im.paste(m,(CW+20,50))
  dr=ImageDraw.Draw(im);t=T('Full turn laid on the map','Vuelta completa sobre el mapa') if ob=='full_turn' and o is not None else T('View ahead laid on the map','Vista al frente sobre el mapa');dr.text((0,8),t,font=P(24,1),fill=INK);dr.text((CW+20,8),T(f'{len(S)} possible positions, error {np.hypot(e[0]-p[0],e[1]-p[1])*M:.0f} m',f'{len(S)} posiciones posibles, error {np.hypot(e[0]-p[0],e[1]-p[1])*M:.0f} m'),font=P(24,1),fill=INK)
  for _ in range(3 if ob=='full_turn' and o is not None else 1): im.save(f'{d}/{n:03d}.png');n+=1
print(len(E),n);subprocess.run(['ffmpeg','-v','error','-y','-framerate','5','-i',d+'/%03d.png','-vf','split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0',out]);print(os.path.getsize(out)/1e6)
