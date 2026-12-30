"""The same trip before and after the change that reduces the number of full turns: map with one blue circle per turn.
usage, from a zone folder: turns.py <trip with nav5.pkl> <trip with nav7.pkl> <output.png>   (both from record.py)"""
import sys,json,pickle,cv2,numpy as np
from lang import T,num
from PIL import Image,ImageDraw,ImageFont
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s)
BLUE,GREEN,RED,INK,GREY=(37,125,224),(0,138,23),(214,40,60),(25,25,25),(102,102,102)
D=[pickle.load(open(f,'rb')) for f in sys.argv[1:3]];M=D[0]['M'];w=cv2.imread('water.png',0);im0=np.full(w.shape+(3,),(222,236,245),np.uint8);im0[w<=127]=(226,222,212)
L=[np.array(d['log'])[:,:2] for d in D];q=np.vstack(L+[np.array([D[0]['goal']])]);lo,hi=q.min(0),q.max(0);c=(lo+hi)/2;W,H=790,760
k=min(W/((hi-lo)[0]+900/M),H/((hi-lo)[1]+900/M));base=cv2.warpAffine(im0,np.array([[k,0,W/2-c[0]*k],[0,k,H/2-c[1]*k]]),(W,H),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC,borderValue=(245,245,245));s=lambda p:(float((p[0]-c[0])*k+W/2),float((p[1]-c[1])*k+H/2))
out=Image.new('RGB',(2*W+20,H+90),'white');do=ImageDraw.Draw(out)
for i,(d,l) in enumerate(zip(D,L)):
  m=Image.fromarray(base);dr=ImageDraw.Draw(m);dr.line([s(p) for p in l],fill=GREEN,width=5,joint='curve');turns=[j[1] for j in d['J'] if j[0]=='full_turn']
  for p in turns: x,y=s(p);dr.ellipse([x-13,y-13,x+13,y+13],outline=BLUE,width=5)
  x,y=s(d['goal'])
  for r,cc in((17,RED),(11,(255,255,255)),(6,RED)): dr.ellipse([x-r,y-r,x+r,y+r],fill=cc)
  x,y=s(l[0]);dr.ellipse([x-7,y-7,x+7,y+7],fill=GREEN);dr.text((x-10,y-46),T('start','salida'),font=P(23,1),fill=INK)
  e=500/M*k;dr.line([W-24-e,H-24,W-24,H-24],fill=INK,width=4);dr.text((W-24-e/2,H-32),'500 m',font=P(21),fill=INK,anchor='ms');out.paste(m,(i*(W+20),90))
  km=np.hypot(*np.diff(l,axis=0).T).sum()*M/1000
  do.text((i*(W+20),4),(T('Before','Antes'),T('Now','Ahora'))[i]+T(f': {len(turns)} full turns',f': {len(turns)} vueltas completas'),font=P(32,1),fill=INK);do.text((i*(W+20),48),num(T(f'{km:.1f} km travelled',f'{km:.1f} km recorridos')),font=P(23),fill=GREY)
out.save(sys.argv[3])
