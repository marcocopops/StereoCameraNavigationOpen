"""Film d'un trajet complet : vue de la camera, positions possibles sur la carte, erreur.
usage, depuis zones/coruna : trajet.py <trajet.pkl> <sortie.gif> [images intermediaires=2]"""
import sys,os,pickle,subprocess,shutil,json;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
import numpy as np,cv2
from rendu import Rendu
from PIL import Image,ImageDraw,ImageFont
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
BLEU,ORANGE,VERT,ROUGE,ENCRE,GRIS,MAG=(37,125,224),(244,114,48),(0,138,23),(214,40,60),(25,25,25),(102,102,102),(160,60,200)
pas=int(os.environ.get('PAS',1));D=pickle.load(open(sys.argv[1],'rb'));sortie=sys.argv[2];NI=int(sys.argv[3]) if len(sys.argv)>3 else 2;M=D['M'];but=np.array(D['goal'])
F=[dict(p=D['start'],e=None,t=0)];n=0;ph=1
TOURS=set()                                       # etapes ou le bateau a fait un tour sur lui-meme
for j in D['J']:
  if j[0]=='tour': TOURS.add(n)
  if j[0]=='move': 
    n+=1
    if ph==1: F.append(dict(p=j[1],e=None,t=n*24))
  if j[0]=='pas':
    if ph==1: F.pop()
    ph=2;F.append(dict(p=j[1],e=np.array(j[2]),S=j[3],W=j[4],R=j[5],route=j[6],t=n*24))
w0=cv2.imread('water.png',0);H,Wd=w0.shape
WW,HH,MW=960,600,390;CW,CH=WW-MW-10,300
pts=np.array([f['p'][:2] for f in F]+[but]);lo,hi=pts.min(0),pts.max(0);c=(lo+hi)/2;hh=max((hi-lo)[1]*1.22,(hi-lo)[0]*1.35*HH/MW,H*float(os.environ.get('CADRE',.45)));k=HH/hh;c[1]=np.clip(c[1],hh/2,H-hh/2);c[0]=np.clip(c[0],hh*MW/HH/2,Wd-hh*MW/HH/2)
f0=np.full((H,Wd,3),(222,236,245),np.uint8);f0[w0<=127]=(226,222,212)
carte=cv2.warpAffine(f0,np.array([[k,0,MW/2-c[0]*k],[0,k,HH/2-c[1]*k]]),(MW,HH),flags=cv2.INTER_AREA,borderValue=(245,245,245));s=lambda q:(float((q[0]-c[0])*k+MW/2),float((q[1]-c[1])*k+HH/2))
R=Rendu(1140,900);err=[None if f['e'] is None else float(np.hypot(f['e'][0]-f['p'][0],f['e'][1]-f['p'][1])*M) for f in F];emax=max(120,max(e for e in err if e)*1.1);k1=next(i for i,e in enumerate(err) if e is not None)
d_='/tmp/trj_'+os.path.basename(sortie);PART=os.environ.get('PART');os.makedirs(d_,exist_ok=True)   # PART=k/n : ne dessine qu'une image sur n ; PART=fin : assemble
def fleche(dr,q,h,col,r): x,y=s(q);a=lambda t,l:(x+l*np.sin(h+t),y-l*np.cos(h+t));dr.polygon([a(0,r*1.5),a(2.5,r),a(np.pi,r*.4),a(-2.5,r)],fill=col,outline='white')
def image(i,u,num,dur=1,spin=None):
  if PART and (PART=='fin' or num%int(PART[2:])!=int(PART[0])): return num+dur
  a,b=F[i],F[min(i+pas,len(F)-1)];dh=(b['p'][2]-a['p'][2]+np.pi)%(2*np.pi)-np.pi;p=(a['p'][0]*(1-u)+b['p'][0]*u,a['p'][1]*(1-u)+b['p'][1]*u,a['p'][2]+dh*u+(2*np.pi*spin if spin is not None else 0))
  if spin is not None and i==k1 and spin<.8: a=dict(a,e=None)     # la recherche n'aboutit qu'a la fin du tour
  im=Image.new('RGB',(WW,HH),'white');v=R.vue(p[0]*M-R.LX/2,R.LY/2-p[1]*M,3.,np.degrees(p[2]),t=0.)[:,:,::-1];v=v[165:765];im.paste(Image.fromarray(v.copy()).resize((CW,CH),Image.LANCZOS),(0,0))
  m=Image.fromarray(carte);dr=ImageDraw.Draw(m)
  if a['e'] is not None:
    if a['route'] is not None and len(a['route'])>1: 
      l=[s(q) for q in a['route'][::4]]; 
      for q in range(0,len(l)-1,2): dr.line([l[q],l[q+1]],fill=GRIS,width=2)
    for pr,S in a['R']:
      for q in S[::2]: X,Y=s(q);dr.rectangle([X-1,Y-1,X+1,Y+1],fill=MAG)
    for q in a['S'][::2]: X,Y=s(q);dr.rectangle([X-1,Y-1,X+1,Y+1],fill=ORANGE)
  dr.line([s(f['p']) for f in F[:i+1]]+[s(p)],fill=VERT,width=3)
  e=1000/M*k;dr.line([MW-14-e,HH-16,MW-14,HH-16],fill=ENCRE,width=3);dr.text((MW-14-e/2,HH-22),'1 km',font=P(15),fill=ENCRE,anchor='ms')
  for q in sorted(TOURS):
    if q<i or (q==i and (spin is None or spin>.8)): x,y=s(F[q]['p']);dr.ellipse([x-7,y-7,x+7,y+7],outline=BLEU,width=3)
  if spin is not None:
    x,y=s(p);g=np.degrees(p[2])-90;dr.pieslice([x-60,y-60,x+60,y+60],g-30,g+30,fill=(160,200,245),outline=BLEU);dr.arc([x-60,y-60,x+60,y+60],np.degrees(a['p'][2])-120,g+30,fill=BLEU,width=4)
  x,y=s(but)
  for r,cc in((11,ROUGE),(7,(255,255,255)),(4,ROUGE)): dr.ellipse([x-r,y-r,x+r,y+r],fill=cc)
  fleche(dr,p,p[2],VERT,8)
  if a['e'] is not None: x,y=s(a['e']*(1-u)+(b['e'] if b['e'] is not None else a['e'])*u);dr.ellipse([x-12,y-12,x+12,y+12],outline=ORANGE,width=3)
  im.paste(m,(WW-MW,0));dr=ImageDraw.Draw(im);y=CH+14
  fini=i>=len(F)-1;tit,sub=(("Je cherche où je suis","Je regarde tout autour en avançant") if a['e'] is None else (("Arrivé",f"à {D['fin']:.0f} m du but") if fini else ("Je me suis trouvé, je rejoins le but",f"Erreur de position : {err[i]:.0f} m")))
  if spin is not None: tit="Je fais un tour sur moi-même"
  nt=sum(q<i or (q==i and (spin is None or spin>.8)) for q in TOURS);tt=f'Tours complets : {nt}';xx=CW-14-dr.textlength(tt,font=P(19,1));dr.text((xx,y+36),tt,font=P(19,1),fill=ENCRE);dr.ellipse([xx-24,y+40,xx-8,y+56],outline=BLEU,width=3)
  dr.text((8,y),tit,font=P(25,1),fill=ENCRE);dr.text((8,y+36),sub,font=P(19),fill=GRIS)
  x0,y0,x1,y1=52,CH+112,CW-14,HH-58;sx=lambda q:x0+(x1-x0)*q/(len(F)-1);sy=lambda e:y1-(y1-y0)*e/emax
  for e in range(0,int(emax)+1,50): dr.line([x0,sy(e),x1,sy(e)],fill=(230,230,230));dr.text((x0-8,sy(e)),f'{e}',font=P(15),fill=GRIS,anchor='rm')
  dr.rectangle([x0,y0-4,sx(k1),y1],fill=(242,242,242));dr.text((x0+8,y0+2),'repérage',font=P(15),fill=GRIS);dr.text((x1,y0-12),'erreur de position (m)',font=P(15),fill=GRIS,anchor='rm')
  l=[(sx(q),sy(err[q])) for q in range(k1,i+1)]
  if len(l)>1: dr.line(l,fill=ORANGE,width=3)
  for q in TOURS:
    if q<i or (q==i and (spin is None or spin>.8)): X=sx(q);dr.ellipse([X-5,y1-5,X+5,y1+5],fill='white',outline=BLEU,width=3)
  X=8;yy=HH-30
  for cc,t in((VERT,'position réelle'),(ORANGE,'positions possibles'),(MAG,'autres hypothèses'),(ROUGE,'but')): dr.ellipse([X,yy+3,X+11,yy+14],fill=cc);dr.text((X+16,yy-2),t,font=P(15),fill=ENCRE);X+=30+dr.textlength(t,font=P(15))
  for q in range(dur): im.save(f'{d_}/{num+q:04d}.png')
  return num+dur
num=0;NT=8
for i in sorted(set(range(0,len(F),pas))|{len(F)-1}|TOURS):
  if i in TOURS:
    for q in range(NT): num=image(i,0,num,spin=(q+1)/NT)
  if i==len(F)-1: num=image(i,0,num,18);break
  for z in range(NI): num=image(i,z/NI,num)
if PART and PART!='fin': sys.exit()
print(len(TOURS),'tours',len(F),num,D['res'],D['fin'],D['ev'])
subprocess.run(['ffmpeg','-v','error','-y','-framerate',os.environ.get('FPS','12'),'-i',d_+'/%04d.png','-vf','split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle','-loop','0',sortie]);print(os.path.getsize(sortie)/1e6,'Mo')
