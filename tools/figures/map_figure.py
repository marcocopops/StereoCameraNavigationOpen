"""Figures: from OpenStreetMap to the boat's map, and the simulated world seen from the air.  usage: map_figure.py <output folder> [--world]  (from the repository root)"""
import sys,os
O=os.path.abspath(sys.argv[1]);sys.path[:0]=[os.path.abspath('tools'),os.path.abspath('code')];os.chdir('zones/santander')
import numpy as np,cv2
from osm_map import draw,WATER,HARD,W,H
from lang import T
from PIL import Image,ImageDraw,ImageFont
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s);INK,GREY=(25,25,25),(102,102,102)
k=500/W;ph=int(H*k);im=lambda a:Image.fromarray(a).resize((500,ph),Image.LANCZOS);LAND,WATERC=(226,222,212),(222,236,245)
a=np.full((H,W,3),LAND,np.uint8)
for c,col in((WATER-{'ocean'},(120,190,230)),({'ocean'},(144,205,235)),({'beach','sand','shingle'},(250,215,130)),({'wetland'},(140,190,140)),({'islet','bare_rock','rock','reef','breakwater'},(150,110,90))): a[draw(c)>0]=col
m=cv2.imread('water.png',0);r=cv2.imread('water_dem.png',0);b=np.where((m>0)[...,None],np.uint8(WATERC),np.uint8(LAND));edge_px=lambda x:cv2.dilate(cv2.morphologyEx((x>0).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)),np.ones((9,9),np.uint8))>0
c=b.copy();b[edge_px(m)]=(37,125,224);c[(m>0)&(r==0)]=(244,150,90)
f=Image.new('RGB',(1600,ph+100),'white');d=ImageDraw.Draw(f)
for i,(q,t,u) in enumerate(((a,T('1. OpenStreetMap data','1. Datos de OpenStreetMap'),T('sea, rivers, beaches, mudflats, rocks','mar, ríos, playas, marismas, rocas')),(b,T("2. The boat's map",'2. El mapa del barco'),T('only “land” or “water” is kept','solo guarda «tierra» o «agua»')),(c,T('3. Its flaws','3. Sus defectos'),T('orange: dry in the simulated world','naranja: en seco en el mundo simulado')))):
  f.paste(im(q),(i*550,90));d.text((i*550,6),t,font=P(27,1),fill=INK);d.text((i*550,46),u,font=P(21),fill=GREY)
f.save(O+'/map.png')
if '--world' in sys.argv:
  os.chdir('../coruna');from render import Renderer
  R=Renderer(1600,760,55);v=R.view(-200,-6500,1700,0,pitch=-18,vis=60000.);cv2.imwrite(O+'/world.jpg',v[60:],[1,88])
