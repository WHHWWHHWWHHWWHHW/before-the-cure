from meshkit import *
import random
from PIL import ImageDraw,ImageFont
from collections import defaultdict
r=json.loads((DATA/'region.json').read_text('utf8'));W,H=r['w'],r['h'];nx,nz=r['nx'],r['nz'];hmap=np.fromfile(DATA/'height.bin','<f4').reshape(nz,nx)
def terr(x,z):
    fx=max(0,min(nx-1.00001,x/W*(nx-1)));fz=max(0,min(nz-1.00001,z/H*(nz-1)));i=int(fx);j=int(fz);fx-=i;fz-=j
    a,b,c,d=hmap[j,i],hmap[j,i+1],hmap[j+1,i],hmap[j+1,i+1]
    return float(a+(b-a)*fx+(c-a)*fz if fx+fz<1 else d+(c-d)*(1-fx)+(b-d)*(1-fz))
def near(x,z,line):
    best=None;ds=1e30
    for a,b in zip(line,line[1:]):
        dx=b[0]-a[0];dz=b[1]-a[1];dd=dx*dx+dz*dz
        if dd<.000001:continue
        t=max(0,min(1,((x-a[0])*dx+(z-a[1])*dz)/dd));xx=a[0]+t*dx;zz=a[1]+t*dz;dist=(xx-x)**2+(zz-z)**2
        if dist<ds:best=(xx,zz,math.atan2(dx,dz),dist);ds=dist
    return best
A,B=r['bridges'][0][1][0],r['bridges'][0][1][-1];dx=B[0]-A[0];dz=B[1]-A[1];bl=math.hypot(dx,dz);east=terr(*A);west=terr(*B)
OX,OZ=r['ox'],r['oz']
spans=[]
for name,pts in r['bridges']:
    a,b=pts[0],pts[-1];vx,vz=b[0]-a[0],b[1]-a[1];L=math.hypot(vx,vz)
    half=5.14 if name else 2.25
    spans.append((a,b,vx,vz,L,terr(*a),terr(*b),half,min(2.30,L*.017)))
def deck(x,z):
    for a,b,vx,vz,L,ya,yb,half,rise in spans:
        if abs(x-a[0])>L+7 or abs(z-a[1])>L+7:continue
        t=((x-a[0])*vx+(z-a[1])*vz)/(L*L);side=((x-a[0])*vz-(z-a[1])*vx)/L
        if 0<=t<=1 and abs(side)<half+.7:return ya*(1-t)+yb*t+rise*math.sin(math.pi*t)
def roadheight(x,z):
    y=deck(x,z)
    return terr(x,z) if y is None else y
BATCH=defaultdict(list);blocks=defaultdict(list)
def group(x,z):return int(x//256),int(z//256)
def add(x,z,func,*args):BATCH[group(x,z)].append((func,args))
def roadpart(m,aa,bb,wa,wb,material,color,yoff,uvsize,ua=0,ub=1):
    coords=[aa,bb,wb,wa]
    uv=[(0,ua/uvsize),(0,ub/uvsize),(math.dist(bb,wb)/uvsize,ub/uvsize),(math.dist(aa,wa)/uvsize,ua/uvsize)]
    ax=(nx-1)/W;az=(nz-1)/H
    pieces=[[(float(p[0]),float(p[1]),u,v) for p,(u,v) in zip(coords,uv)]]
    # Split ribbons along each plane of the heightfield, including its diagonals.
    for sx,sz in [(ax,0),(0,az),(ax,az)]:
        values=[x*sx+z*sz for x,z in coords]
        for k in range(math.floor(min(values))+1,math.ceil(max(values))):
            new=[]
            for poly in pieces:
                side=[a[0]*sx+a[1]*sz-k for a in poly]
                side=[0. if abs(t)<1.e-9 else t for t in side]
                if min(side)>-1.e-7 or max(side)<1.e-7:new.append(poly);continue
                sides=([],[])
                for i,t in enumerate(side):
                    if side[i-1]*t<0.:
                        f=t/(t-side[i-1]);pt=tuple(x*(1-f)+y*f for x,y in zip(poly[i],poly[i-1]))
                        for s in sides:s.append(pt)
                    sides[int(t>=0)].append(poly[i])
                    if t==0:sides[0].append(poly[i])
                new.extend(p for p in sides if len(p)>=3)
            pieces=new
    for poly in pieces:
        # A clipped diagonal may meet an existing grid corner. Keep each corner once.
        poly=[v for i,v in enumerate(poly) if abs(v[0]-poly[i-1][0])+abs(v[1]-poly[i-1][1])>.00001]
        if len(poly)<3:continue
        if len(poly)>3:
            a,b,c=poly[:3]
            if abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))<.00001:poly=poly[1:]+poly[:1]
        pts=[(x,roadheight(x,z)+yoff,z) for x,z,u,v in poly]
        m.face(material,pts,[(u,v) for x,z,u,v in poly],color,(0,1,0))
def ribbon(line,width,material,color,yoff,offset=0):
    pts=np.array(line,dtype=float);seg=np.diff(pts,axis=0);length=np.linalg.norm(seg,axis=1);seg/=np.maximum(length[:,None],.001)
    side=np.stack((-seg[:,1],seg[:,0]),axis=1);M=[side[0]]
    for a,b in zip(side,side[1:]):
        v=norm(a+b);M.append(v/min(1,max(.55,float(v@b))))
    M.append(side[-1]);dist=0
    for i,dd in enumerate(length):
        n=max(1,int(math.ceil(dd/5.6)));prev=None
        for k in range(n+1):
            t=k/n;v=pts[i]+(pts[i+1]-pts[i])*t;b=M[i]*(1-t)+M[i+1]*t
            a1=v+b*(offset-width*.5);a2=v+b*(offset+width*.5);lengthpos=dist+t*dd
            if prev:add(*v,roadpart,prev[0],a1,prev[1],a2,material,color,yoff,4,prev[2],lengthpos)
            prev=(a1,a2,lengthpos)
        dist+=dd
def pole(m,x,z,ang,k):
    y=terr(x,z);m.post(x,y,z,.16,9.8,'bark','#b9a58b',9,.12);m.box(x,y+8.97,z,2.8,.16,.17,'timber','#ac977e',ang)
    for s in [-1,1]:
        xx=x+math.cos(ang)*1.12*s;zz=z-math.sin(ang)*1.12*s;m.post(xx,y+9.04,zz,.074,.25,'paint','#9ba99b',8,.06)
    if k%4==0:m.post(x+.19,y+7.37,z,.21,.56,'metal','#939e90',12)
def wire(m,x,y,z,xx,yy,zz):m.beam((x,y,z),(xx,yy,zz),.028,.028,'rubber')
def marker(m,x,z,a,index):
    y=roadheight(x,z);m.post(x,y,z,.045,2.35,'metal','#a9aca0',8);m.box(x,y+2.06,z,.71,.53,.05,'metal','#a9ada1',a)
    if index%2:m.box(x,y+2.06,z,.65,.47,.065,'paint','#9e6a38',a)
for name,kind,w,line in r['roads']:
    path=kind=='path';major=kind in ['highway','main']
    ribbon(line,w+(2.3 if major else 1.2),'shoulder','#d7ceb9',.052)
    ribbon(line,w,'trail' if path else 'asphalt','#d2b991' if path else '#deddd7',.125)
    if not path and kind!='service':
        for a,b in zip(line,line[1:]):
            mx=(a[0]+b[0])*.5;mz=(a[1]+b[1])*.5
            if not (2900<mx-OX<3690 and 1680<mz-OZ<2160):continue
            for side in [-1,1]:
                ribbon([a,b],1.92,'asphalt','#adaca1',.106,side*(w*.5+.91))
                ribbon([a,b],1.52,'pavement','#d5d2c7',.143,side*(w*.5+2.64))
                ribbon([a,b],.16,'concrete','#b2b6a8',.166,side*(w*.5+1.89))
    if major:
        for s in [-1,1]:ribbon(line,.10,'mark','#f2dc9f',.17,s*.13)
    if kind=='highway':
        for s in [-1,1]:ribbon(line,.12,'whitepaint','#edece2',.169,s*(w*.5-.21))
    if path or kind=='service':continue
    prev=None;gap=19
    for a,b in zip(line,line[1:]):
        dx1=b[0]-a[0];dz1=b[1]-a[1];L=math.hypot(dx1,dz1)
        if L<.01:continue
        while gap<L:
            x=a[0]+dx1*gap/L-dz1/L*(w*.5+1.52);z=a[1]+dz1*gap/L+dx1/L*(w*.5+1.52)
            if (major or (1450<x-OX<4400 and 950<z-OZ<3440)) and deck(x,z) is None:
                angle=math.atan2(dx1,dz1);add(x,z,pole,x,z,angle,int(x));Y=terr(x,z)+9.32
                if prev:
                    X,Z,old,an=prev
                    for sg in [-1,1]:
                        u=X+math.cos(an)*sg;v=Z-math.sin(an)*sg;uu=x+math.cos(angle)*sg;vv=z-math.sin(angle)*sg
                        mx=(u+uu)/2;mz=(v+vv)/2;my=(Y+old)/2-1.17
                        add(mx,mz,wire,u,old,v,mx,my,mz);add(mx,mz,wire,mx,my,mz,uu,Y,vv)
                prev=(x,z,Y,angle)
            gap+=48 if major else 66
        gap-=L
for kind,points in r['air']:
    if kind!='apron':ribbon(points,20 if kind=='runway' else 6,'asphalt','#c0c1b7',.165)
    if kind=='runway':
        for s in [-1,1]:ribbon(points,.19,'whitepaint','#e2e0ce',.205,s*9.24)
        a=np.array(points[0]);v=np.array(points[-1])-a;ln=np.linalg.norm(v);v/=ln
        for d in np.arange(20,ln-20,32):ribbon([a+d*v,a+(d+13)*v],.42,'whitepaint','#e2dfc7',.21)
def bridge(m):
    for i in range(37):
        t0=i/37;t1=(i+1)/37;t=(t0+t1)/2;a=np.array(A);dir=np.array([dx,dz]);normal=np.array([-dz,dx])/bl;p=a+t*dir;y=roadheight(*p)
        m.box(p[0],y-.43,p[1],10.7,.79,bl/37+.18,'concrete','#b1ac98',math.atan2(dx,dz))
        for sg in [-1,1]:
            u=a+t0*dir+normal*(sg*5.12);v=a+t1*dir+normal*(sg*5.12)
            m.box(u[0],roadheight(*u)+.52,u[1],.14,1.08,.15,'metal','#98a8a1')
            for dh in [.53,1.03]:m.beam((u[0],roadheight(*u)+dh,u[1]),(v[0],roadheight(*v)+dh,v[1]),.12,.085,'metal','#bcc4b8')
        if i in [8,18,28]:
            for sg in [-1,1]:
                u=p+normal*sg*3.2;m.post(u[0],y-8,u[1],.59,7.63,'concrete','#9b9b8f',10)
add((A[0]+B[0])/2,(A[1]+B[1])/2,bridge)
def crossing(m,span):
    a,b,vx,vz,L,ya,yb,half,rise=span
    n=max(5,math.ceil(L/3.2));yaw=math.atan2(vx,vz)
    for i in range(n):
        f=(i+.5)/n;x,z=a[0]+vx*f,a[1]+vz*f
        m.box(x,roadheight(x,z)-.30,z,half*2.07,.65,L/n+.08,'concrete','#908977',yaw)
        for s in [-1,1]:
            x1=x+s*half*vz/L;z1=z-s*half*vx/L;y1=roadheight(x1,z1)
            m.box(x1,y1+.59,z1,.13,1.12,.15,'metal','#99978f',yaw)
            m.box(x1,y1+.96,z1,.18,.21,L/n+.10,'metal','#b7b6a9',yaw)
for span in spans[1:]:
    a,b=span[:2];add((a[0]+b[0])*.5,(a[1]+b[1])*.5,crossing,span)
def shell(m,l):
    poly=l['poly'];home=l['area']<265 and l['kind'] not in ['industrial','warehouse'];low=l['area']<45;id=l['id'];y=l['pad']
    eave=y+(3.15+id%3*.31 if low else (5.50+id%4*.37 if home else 5.9+id%5*.63))
    wall=['#d6d5c4','#adae99','#ccd4d0','#c0a992','#bac5af','#c4bdab'][id%6];mat='siding' if home else ('stucco' if id%3 else 'brick')
    angle=l['yaw'];co,si=math.cos(angle),math.sin(angle);ux,uz=(co,-si) if l['w']<l['d'] else (si,co)
    vals=[a[0]*ux+a[1]*uz for a in poly];lo=min(vals);hi=max(vals);mid=(lo+hi)/2;rise=min(3.1 if home else 1.8,(hi-lo)*(.31 if home else .14))
    axis=lambda p:p[0]*ux+p[1]*uz
    def roof(p):return eave+rise*(1-min(1,abs(axis(p)-mid)/max(.01,(hi-lo)/2)))
    for j,a in enumerate(poly):
        b=poly[(j+1)%len(poly)];dx1=b[0]-a[0];dz1=b[1]-a[1];d=math.hypot(dx1,dz1)
        if d<.1:continue
        u=dx1/d;v=dz1/d;N=np.array([v,-u])
        center=(np.array(a)+b)/2
        if (center-[l['x'],l['z']])@N<0:N=-N
        bottom=min(terr(*a),terr(*b),y)-.28
        poly4=[(a[0],bottom,a[1]),(b[0],bottom,b[1]),(b[0],eave,b[1]),(a[0],eave,a[1])]
        m.face(mat,poly4,[(0,(eave-bottom)/2),(d/2,(eave-bottom)/2),(d/2,0),(0,0)],wall,(N[0],0,N[1]))
        if home and not low and d>3.1:
            n=min(6,max(1,int(d/3.7)))
            for k in range(n):
                x=a[0]+(k+.53)*dx1/n+N[0]*.04;z=a[1]+(k+.53)*dz1/n+N[1]*.04
                for level in ([0,1] if eave-y>5.9 else [0]):
                    h=y+1.65+2.78*level;ww=min(1.55,d/n*.56);yaw=math.atan2(N[0],N[1])
                    m.box(x,h,z,ww+.16,1.46,.12,'trim','#cecfbf',yaw);m.box(x+N[0]*.076,h,z+N[1]*.076,ww,1.32,.04,'distantglass','#a1a9a4',yaw)
                    m.box(x+N[0]*.10,h,z+N[1]*.10,.046,1.34,.046,'trim','#d0cfbf',yaw)
        elif not home and d>4.7:
            yaw=math.atan2(N[0],N[1]);count=max(1,int(d//7.8))
            def facepart(f,level,offset,width,height,depth,material,color):
                at=np.array(a)+np.array([dx1,dz1])*f+N*offset
                m.box(at[0],y+level,at[1],width,height,depth,material,color,yaw)
            facepart(.5,.31,.035,d+.04,.59,.09,'concrete','#8c8980')
            facepart(.5,eave-y-.22,.055,d+.14,.26,.19,'ribbed','#7f8b83')
            facepart(.018,(eave-y)*.50,.066,.15,eave-y,.18,'metal','#727970')
            for k in range(count):
                f=(k+.5)/count;bw=min(4.1,d/count*.69);loading=(l['kind'] in ['industrial','warehouse'] or (k+id+j)%4==0)
                if loading:
                    facepart(f,1.83,.086,bw+.25,3.69,.18,'timber','#6f7269')
                    facepart(f,1.82,.189,bw,3.54,.055,'ribbed','#c0c4b7')
                    for ny in range(6):facepart(f,.39+ny*.53,.224,bw,.033,.054,'metal','#78817a')
                    for off in [-.26,0,.26]:facepart(f+off*bw/d,2.27,.25,bw*.19,.31,.04,'shop_glazing','#c4cdca')
                    facepart(f,3.71,.23,bw+.40,.13,.48,'metal','#788077')
                else:
                    facepart(f,1.95,.062,bw+.24,2.03,.21,'trim','#686f65')
                    facepart(f,1.96,.186,bw,1.83,.081,'shop_glazing','#d2d6c8')
                    facepart(f,2.32,.25,bw+.02,.066,.08,'metal','#69766e')
                    for off in [-.23,.23]:facepart(f+bw*off/d,1.97,.24,.083,1.87,.079,'metal','#61716a')
                    facepart(f,.96,.18,bw+.39,.15,.46,'concrete','#b2ad99')
                    if (id+k+j)%3==0:
                        facepart(f,3.13,.29,bw+.59,.10,.78,'metal','#747e73')
                if (id+k)%3==0:facepart(f-bw*.61/d,3.12,.18,.22,.28,.22,'lamp','#a7a791')
        cut=[a]
        if (axis(a)-mid)*(axis(b)-mid)<0:
            f=(mid-axis(a))/(axis(b)-axis(a));cut.append([a[0]+f*dx1,a[1]+f*dz1])
        cut.append(b)
        for q,p in zip(cut,cut[1:]):
            m.face(mat,[(q[0],eave-.03,q[1]),(p[0],eave-.03,p[1]),(p[0],roof(p),p[1]),(q[0],roof(q),q[1])],col=wall,normal=(N[0],0,N[1]))
    # Clip the roof across its ridge and triangulate the actual footprint with ear clipping.
    def roofside(sign):
        out=[];a=poly[-1]
        for b in poly:
            va=(axis(a)-mid)*sign;vb=(axis(b)-mid)*sign
            if (va<0)!=(vb<0):
                f=va/(va-vb);out.append([a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])])
            if vb>=0:out.append(b)
            a=b
        return out
    for sg in [-1,1]:
        q=roofside(sg)
        for a,b,c in triangulate(q):
            m.face('roof',[(p[0],roof(p)+.035,p[1]) for p in [a,b,c]],[(p[0]/2.5,p[1]/2.5) for p in [a,b,c]],['#b8bbb6','#baa894','#9da5a1','#a1a29f'][id%4],(0,1,0))
    if home and not low:
        sn,cs=math.sin(angle),math.cos(angle);x=l['x']+sn*l['d']*.5;z=l['z']+cs*l['d']*.5
        m.box(x,y+1.2,z,1.13,2.35,.28,'timber','#887c62',angle);m.box(x+sn*.79,y+2.53,z+cs*.79,2.44,.16,1.9,'roof','#aaafa1',angle)
        if id%3==0:m.box(l['x'],eave+1.16,l['z']+.7,.61,2.6,.68,'brick','#cdac93')
def triangulate(poly):
    pts=[]
    for p in poly:
        if not pts or math.dist(pts[-1],p)>.01:pts.append(p)
    if len(pts)>1 and math.dist(pts[0],pts[-1])<.01:pts.pop()
    if len(pts)<3:return []
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts.reverse()
    out=[];idx=list(range(len(pts)))
    while len(idx)>3:
        cut=False
        for j,i in enumerate(idx):
            ia=idx[j-1];ib=idx[(j+1)%len(idx)];a,b,c=pts[ia],pts[i],pts[ib]
            if cross(a,b,c)<.0001:continue
            if any(cross(a,b,pts[k])>.0001 and cross(b,c,pts[k])>.0001 and cross(c,a,pts[k])>.0001 for k in idx if k not in [i,ia,ib]):continue
            out.append((a,b,c));idx.pop(j);cut=True;break
        if not cut:break
    if len(idx)==3:out.append(tuple(pts[i] for i in idx))
    return out
for l in r['lots']:
    if 'preset' not in l:add(l['x'],l['z'],shell,l)
    else:
        yaw=l['yaw'];dx1,dz1=math.sin(yaw),math.cos(yaw);v=np.array([dx1,dz1]);u=np.array([dz1,-dx1]);front=np.array([l['x'],l['z']])+v*(l['d']/2)
        nearest=min((near(*front,line) for name,typ,ww,line in r['roads']),key=lambda q:q[3] if q else 1e30)
        if nearest and nearest[3]<42**2:
            q=np.array(nearest[:2]);a=front+v*.8;mid=front+v*max(2,min(5,math.sqrt(nearest[3])*.25))
            ribbon([a,mid,q],1.68 if l['preset'] in ['craft','gable'] else 3.2,'pavement','#c8c5b9',.102)
        if l['preset'] in ['supply','cafe','garage','lodge']:
            def apron(m,fr,axis,side,w,dep):
                for i in range(6):
                    for j in range(3):
                        pts=[fr+axis*w*s+side*dep*t for s,t in [(i/6-.5,j/3),((i+1)/6-.5,j/3),((i+1)/6-.5,(j+1)/3),(i/6-.5,(j+1)/3)]]
                        m.face('concrete',[(x,terr(x,z)+.085,z) for x,z in pts],[(x/3,z/3) for x,z in pts],'#bcb9ac',(0,1,0))
            add(*front,apron,front,u,v,l['w']+2.4,6.2)
            if l['preset'] in ['supply','cafe','garage']:
                def parking(m,fr,u,v,w):
                    # The parking court is lower than the public street and the entry sidewalk.
                    def quad(x0,x1,z0,z1,mat,col,dy):
                        qs=[fr+u*x+v*z for x,z in [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]]
                        m.face(mat,[(x,terr(x,z)+dy,z) for x,z in qs],[(x/3.2,z/3.2) for x,z in qs],col,(0,1,0))
                    for i in range(9):
                        for j in range(4):
                            quad((i/9-.5)*w,((i+1)/9-.5)*w,2.5+j*2.45,2.5+(j+1)*2.45,'court','#b8b9b0',.115)
                    for sg in [-1,1]:
                        for t in [3.4,6.1]:
                            if t>w*.5-.5:continue
                            quad(sg*t-.037,sg*t+.037,3,7.45,'whitepaint','#bbbbaa',.126)
                add(*front,parking,front,u,v,l['w']+6.8)
# Real river outline, with longitudinal levels from 3DEP. Bank triangles are subdivided for smooth grading.
for idx,poly in enumerate(r['water']):
    if len(poly)<3:continue
    zmin=min(p[1] for p in poly);zmax=max(p[1] for p in poly)
    def watercy(z,p=poly):
        inter=[]
        for a,b in zip(p,p[1:]+[p[0]]):
            if (a[1]>z)!=(b[1]>z):inter.append(a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]))
        inter.sort();return inter
    rows=np.linspace(zmin+.01,zmax-.01,max(4,int((zmax-zmin)/9)+1));levels=[]
    for z in rows:
        cuts=watercy(z);vals=[terr(a+(b-a)*f,z) for a,b in zip(cuts[::2],cuts[1::2]) for f in [.23,.5,.77]]
        levels.append(float(np.percentile(vals,49))+.24 if vals else terr(*poly[0])+.24)
    # Ribbon bands follow the measured channel; adjacent strips share levels across their width.
    for j in range(len(rows)-1):
        za,zb=rows[j:j+2];pa,pb=watercy(za),watercy(zb)
        if len(pa)!=len(pb):continue
        for k in range(0,len(pa)-1,2):
            coords=[(pa[k],levels[j],za),(pb[k],levels[j+1],zb),(pb[k+1],levels[j+1],zb),(pa[k+1],levels[j],za)]
            def wface(m,p):m.face('water',p,[(a[0]*.13,a[2]*.13) for a in p],normal=(0,1,0))
            add((pa[k]+pa[k+1])*.5,za,wface,coords)
manifest=[]
for (ix,iz),tasks in BATCH.items():
    m=Mesh()
    for fun,args in tasks:fun(m,*args)
    name=f'world/{ix}_{iz}.msh';m.save(DATA/name);manifest.append([ix,iz,name])
dump(DATA/'chunks.json',manifest)
print('world geometry',len(manifest),'chunks')
