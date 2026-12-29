"""Rejoue un trajet de nav5 avec images et enregistre tout ce que l'algorithme sait a chaque pas, pour dessiner les figures du README.
usage, depuis le dossier d'une zone : enregistre.py <graine> <numero du trajet> <sortie.pkl>
Le trajet lui-meme n'est pas modifie : on ajoute seulement des points d'observation dans le code de nav5.trajet."""
import sys,os,pickle,inspect
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../code'))
graine,num,sortie=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3];sys.argv=['x','0','1']
import numpy as np,nav5 as N5
from nav5 import *
J=[];rng=N5.rng
B=N5.Bateau;_a,_t,_m=B.avant,B.tour,B.move
def avant(s): o,b=_a(s);J.append(('avant',(s.x,s.y,s.h),o.copy(),b));return o,b
def tour(s): o,b=_t(s);J.append(('tour',(s.x,s.y,s.h),o.copy(),b));return o,b
def move(s,dh): u=_m(s,dh);J.append(('move',(s.x,s.y,s.h),u));return u
B.avant,B.tour,B.move=avant,tour,move
def depart(l): J.append(('recherche',(l['w'].x,l['w'].y,l['w'].h),[(float(c),q.copy()) for c,q in l['L']],float(l['m']),list(l['T'].o[-6:]),list(l['T'].b[-6:]),list(l['T'].p[-6:])))
def pas(l):
  w=l['w'];A=l['A_'];J.append(('pas',(w.x,w.y,w.h),tuple(l['E']),A.S[:,:3].astype(np.float32),A.W().astype(np.float32),[(n.pos(),n.S[::3,:2].astype(np.float32)) for n in l['R']],None if l['route'] is None else np.array(l['route']),list(l['ev'])))
  print(len(J),round(l['err'][-1]),flush=True)
s=inspect.getsource(N5.trajet)
for a,b in(("L,m=candidats(T,6);","L,m=candidats(T,6);depart(locals());"),("    err.append(ecart(E,(w.x,w.y)))\n","    err.append(ecart(E,(w.x,w.y)))\n    pas(locals())\n")):
  assert s.count(a)==1;s=s.replace(a,b)
N5.depart,N5.pas=depart,pas;exec(compile(s,'nav5.trajet','exec'),N5.__dict__)
rng.bit_generator.state=np.random.default_rng([graine,num]).bit_generator.state       # meme tirage que serie.py
x,y=pick(150);g=pick(150);w=B(x,y,rng.uniform(0,6.28));h0=w.h;r=N5.trajet(w,g)
pickle.dump(dict(J=J,M=M,start=(x,y,h0),goal=g,res=r['res'],ev=r['ev'],err=r.get('err'),fin=float(ecart((w.x,w.y),g)),des=w.des,log=w.log),open(sortie,'wb'));print(r['res'],ecart((w.x,w.y),g),r['ev'],w.n)
