"""Off-screen stereo rendering (EGL: CPU or GPU). Camera: 60 deg, 3840x2160, 2 m baseline, 3 m above the water."""
import moderngl,numpy as np,json,cv2,os
D=os.environ.get('WORLD','world')
VS="""#version 330
uniform mat4 VP;in vec3 p;in vec2 t;in vec3 c;out vec2 uv;out vec3 col;out vec3 w;
void main(){uv=t;col=c;w=p;gl_Position=VP*vec4(p,1);}"""
FS="""#version 330
uniform sampler2D T;uniform vec3 eye;uniform vec3 sun;uniform float vis;uniform float time;in vec2 uv;in vec3 col;in vec3 w;out vec4 f;
float hs(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float ns(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(hs(i),hs(i+vec2(1,0)),u.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),u.x),u.y);}
void main(){vec3 k;vec3 d=w-eye;float r=length(d);vec3 V=-d/r;
 vec3 sky=mix(vec3(.74,.82,.90),vec3(.35,.55,.82),clamp(-V.z*2.,0.,1.));
 if(col.r<0.){ // water
  float a=1./(1.+r*r/40000.);vec2 q=w.xy;float e=.6;
  vec3 n=normalize(vec3((ns(q*.35+time)-ns(q*.35+vec2(e,0)+time))*a+(ns(q*1.7)-ns(q*1.7+vec2(e,0)))*a*.5,(ns(q*.35+time)-ns(q*.35+vec2(0,e)+time))*a+(ns(q*1.7)-ns(q*1.7+vec2(0,e)))*a*.5,2.2));
  float F=.03+.97*pow(1.-max(dot(n,V),0.),5.);vec3 R=reflect(-V,n);
  k=mix(vec3(.03,.13,.17),mix(vec3(.70,.79,.88),vec3(.35,.55,.82),clamp(R.z*2.,0.,1.)),clamp(F,0.,.75));
  k+=vec3(1.,.95,.8)*pow(max(dot(R,sun),0.),300.)*.8;
 }else{vec3 n=normalize(cross(dFdx(w),dFdy(w)));if(n.z<0.)n=-n;
  vec3 b=uv.x<0.?col:texture(T,uv).rgb;if(uv.x>=0.&&n.z<.55)b=mix(b,vec3(.62,.60,.56),.35);
  k=b*(.55+.75*max(dot(n,sun),0.));}
 f=vec4(mix(k,vec3(.74,.82,.90),1.-exp(-3.*r/vis)),1);}"""
class Renderer:
  def __init__(s,w=3840,h=2160,fov=60):
    s.w,s.h=w,h;s.f=w/2/np.tan(np.radians(fov/2));s.c=moderngl.create_standalone_context(backend='egl')
    s.p=s.c.program(VS,FS);s.name=s.c.info['GL_RENDERER']
    g=np.load(f'{D}/terrain.npz');Z=g['Z'];st=float(g['step']);LX,LY=float(g['LX']),float(g['LY']);s.LX,s.LY=LX,LY
    ny,nx=Z.shape;X,Y=np.meshgrid(np.arange(nx)*st,np.arange(ny)*st)
    v=np.c_[(X-LX/2).ravel(),(LY/2-Y).ravel(),Z.ravel(),(X/LX).ravel(),(Y/LY).ravel(),np.zeros((nx*ny,3))].astype('f4')
    def tri(nx,ny,keep):
      i=np.arange(nx*ny).reshape(ny,nx);a,b,c,d=[q[keep] for q in (i[:-1,:-1],i[:-1,1:],i[1:,:-1],i[1:,1:])]
      return np.c_[a,c,b,b,c,d].astype('i4')
    m=np.maximum.reduce([Z[:-1,:-1],Z[:-1,1:],Z[1:,:-1],Z[1:,1:]])>0
    s.o=[s.vao(v,tri(nx,ny,m))]
    F=g['F'];e=float(g['ext']);fy,fx=F.shape;X,Y=np.meshgrid(np.arange(fx)*25-e-LX/2,LY/2+e-np.arange(fy)*25)
    F=np.where(F>0,F+4*(np.random.default_rng(0).random(F.shape)),-3);c=np.where(F[...,None]>60,[.17,.24,.13],[.30,.34,.22])
    v=np.c_[X.ravel(),Y.ravel(),F.ravel(),np.full((fx*fy,2),-1.),c.reshape(-1,3)].astype('f4')
    ins=(np.abs(X[:-1,:-1]+12)<LX/2-15)&(np.abs(Y[:-1,:-1]-12)<LY/2-15);s.o.append(s.vao(v,tri(fx,fy,~ins)))
    s.o.append(s.vao(np.array([[a*4e4,b*4e4,0,-1,-1,-1,0,0] for a,b in((-1,-1),(1,-1),(-1,1),(1,1))],'f4'),np.array([[0,1,2,2,1,3]],'i4')))
    for q in json.load(open(f'{D}/landmarks.json')).values():
      x,y,w,z0,h=q['x'],q['y'],q['w'],q['base']-2,q['h']+2;C=[[x+a*w,y+b*w,z0+t*h] for t in(0,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
      I=[[i,(i+1)%4,4+i,4+i,(i+1)%4,4+(i+1)%4] for i in range(4)]+[[4,5,6,4,6,7]]
      s.o.append(s.vao(np.array([p+[-1,-1]+list(q['col']) for p in C],'f4'),np.array(I,'i4')))
    o=cv2.imread(f'{D}/ortho.jpg')[:,:,::-1];s.t=s.c.texture((o.shape[1],o.shape[0]),3,o.tobytes(),alignment=1);s.t.build_mipmaps();s.t.anisotropy=8.;s.t.use(0)
    ms=min(4,s.c.max_samples);w,h=s.w,s.h;s.ms=s.c.framebuffer([s.c.renderbuffer((w,h),3,samples=ms)],s.c.depth_renderbuffer((w,h),samples=ms))
    s.fb=s.c.framebuffer([s.c.renderbuffer((w,h),3)])
  def vao(s,v,i):return s.c.vertex_array(s.p,[(s.c.buffer(v.tobytes()),'3f 2f 3f','p','t','c')],s.c.buffer(i.tobytes()))
  def view(s,x,y,z,heading,pitch=0.,roll=0.,vis=25000.,sun_pos=(140,40),t=0.):
    """heading in degrees (0 = north, 90 = east). Returns a BGR image."""
    a,b,r=np.radians([heading,pitch,roll]);f=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)]);d=np.array([np.cos(a),-np.sin(a),0]);u=np.cross(d,f)
    d,u=d*np.cos(r)+u*np.sin(r),u*np.cos(r)-d*np.sin(r);e=np.array([x,y,z]);R=np.eye(4);R[:3,:3]=[d,u,-f];R[:3,3]=-R[:3,:3]@e
    n,F=.8,50000.;P=np.zeros((4,4));P[0,0]=2*s.f/s.w;P[1,1]=2*s.f/s.h;P[2,2]=-(F+n)/(F-n);P[2,3]=-2*F*n/(F-n);P[3,2]=-1
    s.p['VP'].write((P@R).T.astype('f4').tobytes())
    az,el=np.radians(sun_pos)
    for k,v in dict(eye=tuple(e),sun=(np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)),vis=vis,time=t).items(): s.p[k].value=v
    s.ms.use();s.c.enable(moderngl.DEPTH_TEST);s.ms.clear(.74,.82,.90)
    for o in s.o:o.render()
    s.c.copy_framebuffer(s.fb,s.ms);return cv2.flip(np.frombuffer(s.fb.read(components=3,alignment=1),np.uint8).reshape(s.h,s.w,3),0)[:,:,::-1].copy()
  def stereo(s,x,y,z,heading,base=2.,**k):
    a=np.radians(heading);dx,dy=np.cos(a)*base/2,-np.sin(a)*base/2;return s.view(x-dx,y-dy,z,heading,**k),s.view(x+dx,y+dy,z,heading,**k)
