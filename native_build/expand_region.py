"""Compile the larger OpenStreetMap extract in the same metre projection as the town survey."""
from meshkit import *
from collections import Counter
import xml.etree.ElementTree as ET
from get_regional import bbox
west,south,east,north=map(float,bbox.split(','))
mx=111320*math.cos(math.radians((north+south)/2));mz=111185
W,H=round((east-west)*mx,1),round((north-south)*mz,1)
def project(lon,lat):return [round((lon-west)*mx,2),round((north-lat)*mz,2)]
def tags(n):return {i.get('k'):i.get('v') for i in n.findall('tag')}
osm=ET.parse(CACHE/'regional.osm')
nodes={n.get('id'):project(float(n.get('lon')),float(n.get('lat'))) for n in osm.findall('node')}
ways={w.get('id'):([n.get('ref') for n in w.findall('nd')],tags(w)) for w in osm.findall('way')}

def clipring(ring):
    p=ring[:]
    for axis,lim,sign in [(0,0,1),(0,W,-1),(1,0,1),(1,H,-1)]:
        if not p:return []
        q=[];a=p[-1]
        for b in p:
            ia=(a[axis]-lim)*sign>=0;ib=(b[axis]-lim)*sign>=0
            if ia!=ib:
                f=(lim-a[axis])/(b[axis]-a[axis])
                q.append([round(a[i]+(b[i]-a[i])*f,1) for i in (0,1)])
            if ib:q.append(b)
            a=b
        p=q
    return p
def lineclip(a,b):
    l,h=0.,1.
    for i,limit in [(0,W),(1,H)]:
        d=b[i]-a[i]
        if abs(d)<.00001:
            if not 0<=a[i]<=limit:return
        else:
            p,q=sorted(((-a[i])/d,(limit-a[i])/d));l=max(l,p);h=min(h,q)
            if l>=h:return
    return [[round(a[k]+(b[k]-a[k])*t,1) for k in (0,1)] for t in (l,h)]
def simplify(points,tol):
    if len(points)<3:return points
    a,b=points[0],points[-1];dx,dz=b[0]-a[0],b[1]-a[1];D=dx*dx+dz*dz or 1
    best=tol*tol;i0=None
    for i,p in enumerate(points[1:-1],1):
        k=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/D))
        d=(p[0]-a[0]-k*dx)**2+(p[1]-a[1]-k*dz)**2
        if d>best:best=d;i0=i
    return simplify(points[:i0+1],tol)[:-1]+simplify(points[i0:],tol) if i0 else [a,b]
roads=[];houses=[];waters=[];land=[];air=[];counts=Counter()
for refs,t in ways.values():
    if 'highway' in t:counts.update(set(refs))
for wid,(refs,t) in ways.items():
    pts=[nodes[n] for n in refs if n in nodes]
    if len(pts)<2:continue
    if 'highway' in t:
        k=t['highway'];kind='highway' if k in ['secondary','primary','trunk','secondary_link'] else 'main' if k in ['tertiary','unclassified'] else 'path' if k in ['footway','path','track','cycleway'] else 'service' if k=='service' else 'res'
        width={'highway':10.2,'main':8.2,'path':2.8,'service':4.2,'res':6.6}[kind]
        line=[];anchor=0;short=[]
        for i in range(1,len(pts)):
            if i==len(pts)-1 or counts[refs[i]]>1:
                short+=simplify(pts[anchor:i+1],1.25)[:-1];anchor=i
        short.append(pts[-1])
        for a,b in zip(short,short[1:]):
            seg=lineclip(a,b)
            if not seg or seg[0]==seg[1]:continue
            if line and line[-1]!=seg[0]:
                roads.append([t.get('name',''),kind,width,line]);line=[]
            if not line:line.append(seg[0])
            line.append(seg[1])
        if len(line)>1:roads.append([t.get('name',''),kind,width,line])
    if 'building' in t and refs[0]==refs[-1]:
        p=clipring(pts[:-1])
        if len(p)>=3: houses.append([t['building'],p])
    if t.get('natural')=='water':
        p=clipring(pts[:-1])
        if len(p)>=3:waters.append(p)
    if t.get('landuse') in ['forest','industrial','grass','meadow','farmland','recreation_ground','residential'] or t.get('natural')=='wood':
        p=clipring(pts[:-1])
        if len(p)>=3:land.append([t.get('landuse','forest'),p])
    if t.get('aeroway') in ['runway','taxiway','apron']:
        air.append([t['aeroway'],pts])
for rel in osm.findall('relation'):
    if tags(rel).get('water')=='river':
        for m in rel.findall('member'):
            if m.get('role')=='outer' and m.get('ref') in ways:
                refs=ways[m.get('ref')][0];p=clipring([nodes[n] for n in refs if n in nodes])
                if len(p)>2:waters.append(p)
old=json.loads((ROOT.parent/'darrington/data/geography.js').read_text('utf8').split('const REGION = ')[1].split(';')[0])
ox,oz=project(old['bounds'][0],old['bounds'][3])
def shifted(poly):return [[round(x+ox,3),round(z+oz,3)] for x,z in poly]
footprints=[[k,shifted(p)] for k,p in old['footprints']]
for kind,poly in houses:
    x,z=np.mean(poly,axis=0)
    if ox-6<x<ox+old['w']+6 and oz-6<z<oz+old['h']+6:continue
    if min(x,z,W-x,H-z)<9:continue
    footprints.append([kind,poly])
bridges=[]
for refs,t in ways.values():
    if t.get('highway') and t.get('bridge')=='yes':
        points=[nodes[n] for n in refs if n in nodes]
        if len(points)>1:bridges.append([t.get('name',''),points])
bridges.sort(key=lambda v:-math.dist(v[1][0],v[1][-1]))
origin=project(-121.85,48.365)
far={**dict(zip(['x','z'],origin)),'w':old['horizon']['w'],'h':old['horizon']['h']}
info={'bounds':[west,south,east,north],'w':W,'h':H,'ox':ox,'oz':oz,'roads':roads,'footprints':footprints,'water':waters,'land':land,'air':air,'horizon':far,'bridges':bridges}
dump(CACHE/'regional.json',info)
print('metres',W,H,ox,oz,'roads',len(roads),'footprints',len(footprints),'waters',len(waters),'bridges',len(bridges),bridges[0])
