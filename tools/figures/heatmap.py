"""Map of the possible positions after 1, 2, 3... full turns (animation).
usage, from zones/coruna, after `K=n full_turn.py ...` for each number of turns: heatmap.py <output.gif> [number of turns]"""
import sys,os,subprocess,shutil;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
out=sys.argv[1];N=int(sys.argv[2]) if len(sys.argv)>2 else 4;sys.argv=['x','0','1']
import numpy as np,cv2
from loc_fusion import *
from lang import T
from PIL import Image,ImageDraw,ImageFont
P_=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
GREEN,INK,GREY=(0,138,23),(25,25,25),(102,102,102)
L=[np.load(f'/tmp/cost_{k}.npz') for k in range(1,N+1)];Q=L[-1]['Q'];w=cv2.imread('water.png',0);H_,W_=w.shape
y0,y1=int(max(0,min(gy)-10)),int(min(H_,max(gy)+10));backdrop=np.full((H_,W_,3),(222,236,245),np.float32);backdrop[w<=127]=(214,209,198)
RAMP=np.array([[222,236,245],[251,205,170],[244,114,48],[176,48,16],[90,12,10]],np.float32);k=640/W_;D='/tmp/heat';shutil.rmtree(D,ignore_errors=True);os.makedirs(D);n=0
Z=[];INFO=[]
for t,l in enumerate(L):
  C=l['C'];d=C-C.min();v=np.exp(-d/(2*60.));I=np.zeros((H_//12+2,W_//12+2),np.float32);I[(gy/12).astype(int),(gx/12).astype(int)]=v     # softened scale, for display
  z=cv2.resize(I,None,fx=12,fy=12,interpolation=cv2.INTER_LINEAR)[:H_,:W_];z=np.pad(z,((0,H_-z.shape[0]),(0,W_-z.shape[1])));Z.append(z)
  i=int(C.argmin());INFO.append((gx[i],gy[i],float(np.hypot(gx[i]-Q[t][0],gy[i]-Q[t][1])*M),float((v>.25).sum()*144*M*M/1e6)));print(t+1,INFO[-1],C.min(),np.sort(C)[:6].round())
def image(t,z,final_dist):
  global n
  a=np.clip(z,0,1)*(len(RAMP)-1);i=np.minimum(a.astype(int),len(RAMP)-2);col=RAMP[i]+(RAMP[i+1]-RAMP[i])*(a-i)[...,None];m=np.where((w<=127)[...,None],backdrop,col).astype(np.uint8)
  m=cv2.resize(m,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);im=Image.new('RGB',(640,m.shape[0]+84),'white');im.paste(Image.fromarray(m),(0,84));dr=ImageDraw.Draw(im)
  dr.text((8,6),T(f"After {t+1} full turn{'s' if t else ''}",f"Tras {t+1} vuelta{'s' if t else ''} completa{'s' if t else ''}"),font=P_(28,1),fill=INK);dr.text((8,46),T("the darker, the better the match with the map","más oscuro: más se parece la medida al mapa"),font=P_(19),fill=GREY)
  X,Y=Q[t][0]*k,Q[t][1]*k+84;dr.ellipse([X-13,Y-13,X+13,Y+13],outline=GREEN,width=4);s=T("true position","posición real");dr.text((X+20,Y-12),s,font=P_(19,1),fill=GREEN)
  im.save(f'{D}/{n:03d}.png');n+=1
z=np.zeros_like(Z[0])
for t in range(N):
  for u in np.linspace(.2,1,5): image(t,z*(1-u)+Z[t]*u,0)
  for _ in range(22 if t==N-1 else 10): image(t,Z[t],1)
  z=Z[t]
subprocess.run(['ffmpeg','-v','error','-y','-framerate','8','-i',D+'/%03d.png','-vf','split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0',out]);print(os.path.getsize(out)/1e6)
