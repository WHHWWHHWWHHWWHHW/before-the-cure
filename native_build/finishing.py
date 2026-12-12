from meshkit import *
from PIL import ImageDraw
r=json.loads((DATA/'region.json').read_text('utf8'));arch=json.loads((DATA/'architecture.json').read_text());mats=json.loads((DATA/'materials.json').read_text())
for k in ['fir_far','alder_far','fir_branch','crown_cluster']:
    mats[k]={'color':'#ffffff','tex':k+'.png','alpha':'foliage','rough':.91}
# Full-height simplified silhouettes for streaming distances; detailed shells are kept close to the camera.
for k,shape in arch.items():
    w,d,H=shape['w'],shape['d'],shape['height'];m=Mesh();color={'supply':'#c2b49e','cafe':'#d1be9f','garage':'#bbc1b6','lodge':'#baad91','craft':'#c1bba7','gable':'#bbc8c3'}[k]
    m.box(0,H*.5,0,w,H,d,'siding' if shape['story'] else 'stucco',color)
    if shape['story']:
        for s in [-1,1]:
            m.face('roof',[(s*(w*.5+.45),H,-d*.5-.4),(s*(w*.5+.45),H,d*.5+.4),(0,H+2.3,d*.5+.4),(0,H+2.3,-d*.5-.4)],col='#c3c1b8',normal=(s,1,0))
            m.face('siding',[(-w*.5,H,s*d*.5),(w*.5,H,s*d*.5),(0,H+2.3,s*d*.5)],col=color,normal=(0,0,s))
    else:m.box(0,H+.12,0,w+.4,.26,d+.4,'roof','#b7b8ac')
    for s in [-1,1]:
        for y in ([1.8,5] if shape['story'] else [1.75]):
            for q in [-.32,0,.32]:m.box(q*w,y,s*(d*.5+.02),1.5,1.4,.06,'distantglass','#bdc2b9');m.box(s*(w*.5+.02),y,q*d,.06,1.4,1.5,'distantglass','#bdc2b9')
    m.save(MODELS/(k+'_far.msh'))
# Local grass blades. Each clump has a bent silhouette and a physically varied height.
rng=np.random.default_rng(551)
for habitat in ['grass','sedge']:
    m=Mesh()
    for i in range(27):
        x,z=rng.uniform(-.34,.34,2);y=rng.uniform(.18,.49)*(1.5 if habitat=='sedge' else 1);ang=rng.random()*math.tau;w=rng.uniform(.012,.029);a=math.cos(ang)*w;b=math.sin(ang)*w;dx,dz=rng.uniform(-.16,.16,2)
        c=['#8c9861','#a1a46e','#92955b','#a6ac73','#758552'][i%5] if habitat=='grass' else ['#69915d','#779968','#9fa16c'][i%3]
        m.face('blades',[(x-a,0,z-b),(x+a,0,z+b),(x+dx*.35+a*.7,y*.54,z+dz*.35+b*.7),(x+dx*.35-a*.7,y*.54,z+dz*.35-b*.7)],col=c)
        m.face('blades',[(x+dx*.35-a*.7,y*.54,z+dz*.35-b*.7),(x+dx*.35+a*.7,y*.54,z+dz*.35+b*.7),(x+dx,y,z+dz)],col=c)
    m.save(MODELS/(habitat+'.msh'))
mats['blades']={'color':'#ffffff','rough':1.0}
dump(DATA/'materials.json',mats)
# Select unoccupied parking spots by the real road and building polygons. Every parked vehicle uses the same driving controller.
def within(x,z,poly):
    inside=False
    for a,b in zip(poly,poly[1:]+[poly[0]]):
        if (a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside
def blocked(x,z):
    for l in r['lots']:
        if abs(x-l['x'])+abs(z-l['z'])>max(l['w'],l['d'])*1.7+6:continue
        if 'preset' in l:
            co=math.cos(l['yaw']);si=math.sin(l['yaw']);xx=x-l['x'];zz=z-l['z'];u=xx*co-zz*si;v=xx*si+zz*co
            if abs(u)<l['w']*.5+1.1 and -l['d']*.5-1.1<v<l['d']*.5+2.6:return True
        elif within(x,z,l['poly']):return True
    return False
cars=[];types=['sedan','hatch','crossover'];origin=r['places'][0]
for i,place in enumerate([origin,origin,origin,*r['places'][1:6],r['places'][9],r['places'][7],*r['places'][10:]]):
    opts=[];x0,z0=place['x'],place['z']
    for name,kind,w,line in r['roads']:
        if kind=='path' and i<10:continue
        for a,b in zip(line,line[1:]):
            dx=b[0]-a[0];dz=b[1]-a[1];L=math.hypot(dx,dz)
            if L<1:continue
            frac=max(0,min(1,((x0-a[0])*dx+(z0-a[1])*dz)/L**2))
            for delta in [-11,0,10]:
                t=max(.02,min(.98,frac+delta/L));ang=math.atan2(-dx,-dz)
                for side in [-1,1]:
                    x=a[0]+dx*t-dz/L*(w*.5+1.22)*side;z=a[1]+dz*t+dx/L*(w*.5+1.22)*side
                    dist=math.hypot(x-x0,z-z0)
                    if dist>115:continue
                    if any(math.hypot(x-c[1],z-c[2])<7 for c in cars):continue
                    opts.append((dist,x,z,ang+(math.pi if side==1 else 0)))
    for dd,x,z,ang in sorted(opts):
        sn,cs=math.sin(ang),math.cos(ang)
        if any(blocked(x+u*cs+v*sn,z-u*sn+v*cs) for u in [-1.05,1.05] for v in [-2.3,0,2.3]):continue
        cars.append([types[i%3],round(x,3),round(z,3),round(ang,5)]);break
dump(DATA/'parked.json',cars)
print('driveable vehicles',len(cars),cars[:3])
