"""Builds the boat's map (land or water) from OpenStreetMap.
usage, from zones/<bay>: osm_map.py [--download]      reads geo.json (frame of the bay), writes coast_osm.geojson and water.png
The data comes from Overture Maps, which redistributes OpenStreetMap ((c) OpenStreetMap contributors, ODbL licence).
--download needs pyarrow, requests and shapely; without it, the program starts from coast_osm.geojson."""
import sys,re,io,json,time,cv2,numpy as np
import concurrent.futures as cf
VERSION='2026-12-16.0';URL='https://overturemaps-us-west-2.s3.amazonaws.com/';R=6378137.
WATER={'ocean','river','lagoon','lake','water','tidal_channel','reservoir'}                     # water surfaces
HARD={'islet','bare_rock','rock','reef','breakwater','beach','sand','shingle','wetland'}      # what the boat must avoid, even at sea
G=json.load(open('geo.json'));W,H=G['size'];S=G['merc_per_px'];MARGIN=200
def lonlat(x,y): return float(np.degrees((G['X0']+x*S)/R)),float(np.degrees(2*np.arctan(np.exp((G['Y0']-y*S)/R))-np.pi/2))
def pixels(c): c=np.asarray(c,float)[:,:2];return np.c_[(R*np.radians(c[:,0])-G['X0'])/S,(G['Y0']-R*np.log(np.tan(np.pi/4+np.radians(c[:,1])/2)))/S]
def download():                                  # remotely reads only the blocks that touch the bay
  import requests,pyarrow as pa,pyarrow.parquet as pq
  from shapely import wkb
  from shapely.geometry import box,mapping
  x0,y0=lonlat(-MARGIN,H+MARGIN);x1,y1=lonlat(W+MARGIN,-MARGIN);frame=box(x0,y0,x1,y1);s=requests.Session()
  class Remote(io.RawIOBase):
    def __init__(f,key,n): f.key,f.n,f.p=key,n,0
    def seekable(f): return True
    def readable(f): return True
    def tell(f): return f.p
    def seek(f,o,w=0): f.p={0:o,1:f.p+o,2:f.n+o}[w];return f.p
    def readinto(f,b):
      if not len(b) or f.p>=f.n: return 0
      for attempt in range(4):
        r=s.get(URL+f.key,headers={'Range':'bytes=%d-%d'%(f.p,min(f.p+len(b),f.n)-1)},timeout=100)
        if r.status_code==206: break
        time.sleep(2)
      r.raise_for_status();b[:len(r.content)]=r.content;f.p+=len(r.content);return len(r.content)
  def fetch_rows(a):
    f=pq.ParquetFile(Remote(*a),pre_buffer=False);md=f.metadata;ix={md.schema.column(i).path:i for i in range(md.num_columns)};out=[]
    for g in range(md.num_row_groups):
      st=lambda c:md.row_group(g).column(ix['bbox.'+c]).statistics
      if st('xmin').min>x1 or st('xmax').max<x0 or st('ymin').min>y1 or st('ymax').max<y0: continue
      for q in f.read_row_group(g,columns=['id','geometry','class','sources']).to_pylist():
        if q['class'] not in WATER|HARD: continue
        p=wkb.loads(q['geometry'])
        if p.geom_type in('Point','MultiPoint') or not p.intersects(frame): continue
        out.append(dict(type='Feature',id=q['id'],properties={'class':q['class'],'osm':q['sources'][0]['record_id']},geometry=mapping(p.intersection(frame))))
    return out
  L=[]
  for t in('land','water','infrastructure'):
    x=s.get(URL,params={'list-type':2,'prefix':f'release/{VERSION}/theme=base/type={t}/'},timeout=60).text
    with cf.ThreadPoolExecutor(12) as e: L+=[q for l in e.map(fetch_rows,[(a,int(b)) for a,b in re.findall(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',x)]) for q in l]
  L.sort(key=lambda q:(q['properties']['class'],q['id']))
  json.dump(dict(type='FeatureCollection',attribution="(c) OpenStreetMap contributors, ODbL 1.0, via Overture Maps "+VERSION,features=L),open('coast_osm.geojson','w'),separators=(',',':'))
def parts(g):
  if g['type']=='GeometryCollection': return [q for h in g['geometries'] for q in parts(h)]
  c=g['coordinates'];return {'Polygon':[('P',c)],'MultiPolygon':[('P',q) for q in c],'LineString':[('L',c)],'MultiLineString':[('L',q) for q in c]}.get(g['type'],[])
def draw(classes):
  m=np.zeros((H,W),np.uint8);f=lambda c:np.round((pixels(c)-.5)*16).astype(np.int32)
  for q in json.load(open('coast_osm.geojson'))['features']:
    if q['properties']['class'] not in classes: continue
    for t,c in parts(q['geometry']):
      if t=='P': k=np.zeros_like(m);cv2.fillPoly(k,[f(a) for a in c],1,shift=4);m|=k
      elif q['properties']['class']=='breakwater': cv2.polylines(m,[f(c)],False,1,2,shift=4)
  return m
if __name__=='__main__':
  if '--download' in sys.argv: download()
  w=draw(WATER)&~draw(HARD);lab=cv2.connectedComponents((w>0).astype(np.uint8))[1];w=(lab==lab[tuple(G['water'])])   # only the water connected to the bay
  cv2.imwrite('water.png',w.astype(np.uint8)*255);print('water %.1f %% of the frame'%(100*w.mean()))
