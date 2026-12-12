"""Geometry authoring helpers for the native valley. Units are metres, Y is up, +Z is the front of prefab buildings."""
from pathlib import Path
from collections import defaultdict
import math,struct,json,shutil,io
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
GAME=ROOT.parent/'native_project'
CACHE=ROOT/'cache';RESEARCH=ROOT.parent/'research'
DATA=GAME/'data';TEX=GAME/'textures';MODELS=GAME/'models'
for p in [DATA,TEX,MODELS]:p.mkdir(exist_ok=True,parents=True)
def dump(path,doc):Path(path).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def rgba(color):
    if not isinstance(color,str):return color
    v=color.strip('#');return tuple(int(v[i:i+2],16)/255 for i in (0,2,4))+(1.,)
def norm(a):
    a=np.asarray(a,float);return a/(np.linalg.norm(a) or 1)
class Mesh:
    def __init__(self):self.s={}
    def part(self,m):
        if m not in self.s:self.s[m]=[[],[],[],[],[]]
        return self.s[m]
    def face(self,m,points,uv=None,col='#ffffff',normal=None):
        p,n,t,c,idx=self.part(m);base=len(p);k=len(points)
        a,b,d=points[:3];nx=(b[1]-a[1])*(d[2]-a[2])-(b[2]-a[2])*(d[1]-a[1]);ny=(b[2]-a[2])*(d[0]-a[0])-(b[0]-a[0])*(d[2]-a[2]);nz=(b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
        size=math.sqrt(nx*nx+ny*ny+nz*nz)
        if size<1e-9:return
        N=(nx/size,ny/size,nz/size);flip=normal is not None and sum(a*b for a,b in zip(N,normal))<0
        if flip:N=tuple(-v for v in N)
        if uv is None:
            scale=2.7 if m not in ['brick','floorboard','roof'] else 2
            if abs(N[1])>.65:uv=[(v[0]/scale,v[2]/scale) for v in points]
            elif abs(N[0])>.65:uv=[(v[2]/scale,-v[1]/scale) for v in points]
            else:uv=[(v[0]/scale,-v[1]/scale) for v in points]
        p.extend(points);n.extend([N]*k);t.extend(uv);c.extend([rgba(col)]*k)
        for j in range(1,k-1):idx.extend([base,base+j,base+j+1] if flip else [base,base+j+1,base+j])
    def box(self,x,y,z,w,h,d,m='paint',col='#ffffff',angle=0):
        if min(w,h,d)<.0001:return
        co,si=math.cos(angle),math.sin(angle)
        def v(i):
            a=(1 if i&1 else -1)*w*.5;b=(1 if i&4 else -1)*d*.5
            return (x+co*a+si*b,y+(1 if i&2 else -1)*h*.5,z-si*a+co*b)
        V=[v(i) for i in range(8)]
        for ids in [(4,5,7,6),(1,0,2,3),(0,4,6,2),(5,1,3,7),(6,7,3,2),(0,1,5,4)]:self.face(m,[V[i] for i in ids],col=col)
    def beam(self,a,b,w,d,m='timber',col='#ffffff'):
        a=np.array(a);b=np.array(b);axis=norm(b-a);base=(0,1,0) if abs(axis[1])<.96 else (1,0,0)
        x=norm(np.cross(axis,base))*w*.5;z=norm(np.cross(x,axis))*d*.5
        vs=[(b if i&2 else a)+(x if i&1 else -x)+(z if i&4 else -z) for i in range(8)]
        for ids in [(4,5,7,6),(1,0,2,3),(0,4,6,2),(5,1,3,7),(6,7,3,2),(0,1,5,4)]:self.face(m,[tuple(vs[i]) for i in ids],col=col)
    def post(self,x,y,z,r,h,m,col='#ffffff',sides=10,r2=None):
        r2=r if r2 is None else r2
        top=[];bot=[]
        for i in range(sides):
            a=2*math.pi*i/sides;b=2*math.pi*(i+1)/sides
            pts=[(x+r*math.sin(a),y,z+r*math.cos(a)),(x+r*math.sin(b),y,z+r*math.cos(b)),(x+r2*math.sin(b),y+h,z+r2*math.cos(b)),(x+r2*math.sin(a),y+h,z+r2*math.cos(a))]
            self.face(m,pts,col=col);top.append(pts[-1]);bot.append(pts[0])
        if r2>0:self.face(m,top,col=col,normal=(0,1,0))
        self.face(m,bot,col=col,normal=(0,-1,0))
    def array(self,m,p,n,uv,color,idx):
        P,N,U,C,I=self.part(m);offset=len(P);P.extend(p);N.extend(n);U.extend(uv);C.extend(color);I.extend(np.array(idx).reshape(-1)+offset)
    def save(self,path):
        path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
        with path.open('wb') as f:
            surfaces=[(m,s) for m,s in self.s.items() if len(s[0])]
            f.write(struct.pack('<II',0x4d485344,len(surfaces)))
            for m,(p,n,uv,c,idx) in surfaces:
                raw=m.encode();f.write(struct.pack('<I',len(raw))+raw+struct.pack('<II',len(p),len(idx)))
                for arr,dtype in [(p,'<f4'),(n,'<f4'),(uv,'<f4'),(c,'<f4'),(idx,'<i4')]:f.write(np.asarray(arr,dtype=dtype).tobytes())
def read_model(path,binfile=None):
    path=Path(path)
    if path.suffix=='.glb':
        raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=raw[28+n:]
    else:j=json.loads(path.read_text('utf8'));b=np.memmap(binfile or path.parent/j['buffers'][0]['uri'],mode='r',dtype='u1')
    def attr(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
        types={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}
        k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt=np.dtype(types[a['componentType']]);stride=v.get('byteStride',k*dt.itemsize)
        return np.ndarray((a['count'],k),dt,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(stride,dt.itemsize))
    return j,attr
def picture(src,target,side=1024,alpha=False):
    im=Image.open(src);im.thumbnail((side,side),Image.Resampling.LANCZOS)
    if alpha or str(target).endswith('.png'):im.save(target,optimize=True)
    else:im.convert('RGB').save(target,quality=90,optimize=True)
def texture_key(p):return 'res://textures/'+Path(p).name
