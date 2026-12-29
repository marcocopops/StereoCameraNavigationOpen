"""Figures : d'OpenStreetMap a la carte du bateau, et le monde simule vu du ciel.  usage : carte.py <dossier de sortie>  (depuis la racine du depot)"""
import sys,os
O=os.path.abspath(sys.argv[1]);sys.path[:0]=[os.path.abspath('outils'),os.path.abspath('code')];os.chdir('zones/santander')
import numpy as np,cv2
from carte_osm import dessine,EAU,DUR,W,H
from PIL import Image,ImageDraw,ImageFont
P=lambda s,b=0:ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%('SemiBold' if b else 'Regular'),s);ENCRE,GRIS=(25,25,25),(102,102,102)
k=500/W;ph=int(H*k);im=lambda a:Image.fromarray(a).resize((500,ph),Image.LANCZOS);TERRE,EAUC=(226,222,212),(222,236,245)
a=np.full((H,W,3),TERRE,np.uint8)
for c,col in((EAU-{'ocean'},(120,190,230)),({'ocean'},(144,205,235)),({'beach','sand','shingle'},(250,215,130)),({'wetland'},(140,190,140)),({'islet','bare_rock','rock','reef','breakwater'},(150,110,90))): a[dessine(c)>0]=col
m=cv2.imread('water.png',0);r=cv2.imread('water_mdt.png',0);b=np.where((m>0)[...,None],np.uint8(EAUC),np.uint8(TERRE));bord=lambda x:cv2.dilate(cv2.morphologyEx((x>0).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)),np.ones((9,9),np.uint8))>0
c=b.copy();b[bord(m)]=(37,125,224);c[(m>0)&(r==0)]=(244,150,90)
f=Image.new('RGB',(1600,ph+100),'white');d=ImageDraw.Draw(f)
for i,(q,t,u) in enumerate(((a,'1. Données OpenStreetMap','mer, rivières, plages, vasières, rochers'),(b,'2. La carte du bateau','il ne garde que « terre » ou « eau »'),(c,'3. Ses défauts','orange : à sec dans le monde simulé'))):
  f.paste(im(q),(i*550,90));d.text((i*550,6),t,font=P(27,1),fill=ENCRE);d.text((i*550,46),u,font=P(21),fill=GRIS)
f.save(O+'/carte.png')
if '--monde' in sys.argv:
  os.chdir('../coruna');from rendu import Rendu
  R=Rendu(1600,760,55);v=R.vue(-200,-6500,1700,0,tang=-18,vis=60000.);cv2.imwrite(O+'/monde.jpg',v[60:],[1,88])
