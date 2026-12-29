"""Stereo vision figures: what the two cameras see, then the point cloud computed from the two images.
usage, from zones/coruna: stereo.py <output folder>
The dense cloud is computed for illustration (OpenCV's SGBM). The boat itself keeps only one distance per degree."""
import sys,os,subprocess;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
import numpy as np,cv2,json
from lang import T,num
from PIL import Image,ImageDraw,ImageFont
from render import Renderer
O=sys.argv[1];M=json.load(open('geo.json'))['m_per_px'];rng=np.random.default_rng(0)
W,H=3840,1240;R=Renderer(W,H);f=R.f;B=2.;HC=3.
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
X,Y,HEADING=[float(v) for v in os.environ.get('VIEW','190,290,210').split(',')]
cap=lambda a,g:np.clip(a.astype(np.float32)*g+rng.normal(0,3,a.shape),0,255).astype(np.uint8)
L,D=R.stereo(X*M-R.LX/2,R.LY/2-Y*M,HC,HEADING);L,D=cap(L,1.),cap(D,1.02);cv2.imwrite('/tmp/left.png',L)
# dense disparity
n=int(os.environ.get('ND',64));s=cv2.StereoSGBM_create(0,n,7,8*49,32*49,1,0,8,150,2,cv2.STEREO_SGBM_MODE_SGBM_3WAY)
g=lambda q:cv2.GaussianBlur(cv2.cvtColor(q,cv2.COLOR_BGR2GRAY),(0,0),.8)
d=s.compute(g(L),g(D)).astype(np.float32)/16;d=cv2.medianBlur(d,5);v,u=np.mgrid[:H,:W].astype(np.float32);Z=f*B/np.maximum(d,.5);x=(u-W/2)/f*Z;z=HC-(v-H/2)/f*Z
hsv=cv2.cvtColor(L,cv2.COLOR_BGR2HSV);sky=(np.abs(L.astype(int)-[230,209,189]).max(2)<14)&(v<H/2)
ok=(d>1.5)&~sky&(z>.8)&(Z<1500);ok=cv2.erode(ok.astype(np.uint8),np.ones((5,5)))>0;ok[:,:n]=0
print('points',ok.sum(),'distances',np.percentile(Z[ok],[1,25,50,75,99]).round())

BLUE,ORANGE,INK,GREY=(37,125,224),(244,114,48),(25,25,25),(102,102,102)
rgb=lambda q:Image.fromarray(q[:,:,::-1].copy())
# 1. the two images, and the shift of a near point and of a far point
def point_shift(cx,cy):                                  # shift measured by correlation, as in vision3.match
  t=g(L)[cy-22:cy+23,cx-32:cx+33];z_=g(D)[cy-22:cy+23,cx-32-80:cx+33+10];c=cv2.matchTemplate(z_,t,cv2.TM_CCOEFF_NORMED)[0];j=int(c.argmax());p=.5*(c[j-1]-c[j+1])/(c[j-1]-2*c[j]+c[j+1]);return 80-j-p,c[j]
def stereo_pair(out,pts):
  im=Image.new('RGB',(1600,1200),'white');dr=ImageDraw.Draw(im);y0=60;k=1600/W;h0=int(760*k)
  dr.text((0,14),T("What the left camera sees","Lo que ve la cámara izquierda"),font=P(26,1),fill=INK);im.paste(rgb(L[0:760]).resize((1600,h0),Image.LANCZOS),(0,y0))
  for i,(cx,cy,col,name) in enumerate(pts):
    dd,q=point_shift(cx,cy);r=f*B/dd;w,h=170,62;dr.rectangle([(cx-w/2)*k,y0+(cy-h/2)*k,(cx+w/2)*k,y0+(cy+h/2)*k],outline=col,width=4)
    X0=i*810;Yt=y0+h0+28;dr.text((X0,Yt),name,font=P(26,1),fill=INK);z=4.6;ww,hh=790,int(h*z)
    for j,(I,t) in enumerate(((L,T('left','izquierda')),(D,T('right','derecha')))):
      yy=Yt+46+j*(hh+10);im.paste(rgb(I[cy-h//2:cy+h//2,cx-86:cx+86]).resize((ww,hh),Image.LANCZOS),(X0,yy));dr.rectangle([X0,yy,X0+112,yy+36],fill=INK);dr.text((X0+10,yy+4),t,font=P(22),fill='white')
      px=X0+ww/2-(0 if j==0 else dd*ww/172);yc=yy+hh/2;dr.ellipse([px-13,yc-13,px+13,yc+13],outline=col,width=5);dr.line([px,yy,px,yy+hh],fill=col,width=2)
      if j: dr.line([X0+ww/2,yy,X0+ww/2,yy+hh],fill='white',width=2);dr.line([px+13,yc,X0+ww/2,yc],fill='white',width=5)
    dr.text((X0,Yt+46+2*hh+18),num(T(f"Shift: {dd:.1f} pixels, so {r:.0f} m",f"Desplazamiento: {dd:.1f} píxeles, es decir, {r:.0f} m")),font=P(28,1),fill=INK);print(name,dd,q,r,'dense',f*B/d[cy,cx])
  im.crop((0,0,1600,Yt+46+2*hh+64)).save(out)
pts=[tuple(int(v) for v in q.split(',')) for q in os.environ.get('PTS','300,560;2075,330').split(';')]
stereo_pair(O+'/stereo.png',[(*pts[0],ORANGE,T('A nearby rock','Una roca cercana')),(*pts[1],BLUE,T('The tower, farther away','La torre, más lejos'))])
# 2. animated point cloud
p=np.c_[x[ok],Z[ok],z[ok]].astype(np.float32);c=L[ok][:,::-1];i=np.random.default_rng(1).permutation(len(p))[:900000];p,c=p[i],c[i]
def cloud(e,aim,w=960,h=520):            # simple projection, the nearest point wins
  fw=np.array(aim,float)-e;fw/=np.linalg.norm(fw);ri=np.cross(fw,[0,0,1]);ri/=np.linalg.norm(ri);up=np.cross(ri,fw);q=p-e
  zz=q@fw;F=w*.95;m=zz>5;X_=(w/2+F*(q@ri)/zz)[m];Y_=(h/2-F*(q@up)/zz)[m];zz=zz[m];cc=c[m]
  im=np.full((h,w,3),(16,24,34),np.uint8);o=np.argsort(-zz);X_,Y_,cc,zz=X_[o].astype(int),Y_[o].astype(int),cc[o],zz[o]
  for dx in(0,1):
    for dy in(0,1): t=(X_+dx>=0)&(X_+dx<w)&(Y_+dy>=0)&(Y_+dy<h);im[Y_[t]+dy,X_[t]+dx]=cc[t]
  J=Image.fromarray(im);dr=ImageDraw.Draw(J);pr=lambda v:((lambda u:(w/2+F*(u@ri)/(u@fw),h/2-F*(u@up)/(u@fw)) if u@fw>5 else None)(np.array(v,float)-e))
  for r in(200,400,600,800):                        # distance circles around the boat
    l=[pr((r*np.sin(t),r*np.cos(t),0)) for t in np.radians(np.arange(-30,31,2))]
    if all(l): dr.line(l,fill=(70,95,120),width=1);dr.text((l[-1][0]+6,l[-1][1]-8),f'{r} m',font=P(15),fill=(150,170,190))
  bo=pr((0,0,3));
  if bo:
    for t in(-30,30): fi=pr((850*np.sin(np.radians(t)),850*np.cos(np.radians(t)),0));fi and dr.line([bo,fi],fill=(244,114,48),width=2)
    dr.ellipse([bo[0]-7,bo[1]-7,bo[0]+7,bo[1]+7],fill=(244,114,48));dr.text((bo[0]+12,bo[1]-10),T('boat','barco'),font=P(17,1),fill=(244,150,90))
  return J
K=[(0,(0,-5,6),(0,600,62)),(10,(0,-5,6),(0,600,62)),(34,(-30,-330,430),(-20,560,0)),(56,(-640,60,330),(-20,620,20)),(92,(560,-60,330),(-20,600,20)),(114,(0,-5,6),(0,600,62))]   # start from the boat's view, fly up, come back
N=K[-1][0];os.makedirs('/tmp/ng',exist_ok=True)
for i in range(0,N,int(os.environ.get('STRIDE',1))):
  a,b_=[(q,r) for q,r in zip(K,K[1:]) if q[0]<=i<r[0]][0];t=(i-a[0])/(b_[0]-a[0]);t=t*t*(3-2*t);mix=lambda k:np.array(a[k],float)*(1-t)+np.array(b_[k],float)*t
  cloud(mix(1),mix(2)).save(f'/tmp/ng/{i:03d}.png')
subprocess.run(['ffmpeg','-v','error','-y','-framerate','12','-i','/tmp/ng/%03d.png','-vf','split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0',O+'/point_cloud.gif'])
