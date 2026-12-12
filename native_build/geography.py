from meshkit import *
from PIL import ImageDraw,ImageFilter,ImageFont
rng=np.random.default_rng(1029)
from outposts import add_outposts,sites
R=json.loads((CACHE/'regional.json').read_text('utf8'))
W,H=R['w'],R['h'];NX,NZ=2049,1537
OX,OZ=R['ox'],R['oz']
image=Image.open(CACHE/'regional-terrain.tiff').convert('F').resize((NX,NZ),Image.Resampling.BILINEAR);base=np.asarray(image,dtype='f4').copy()-160
def sample(a,x,z):
    w,h=a.shape[1]-1,a.shape[0]-1;xx=np.clip(np.asarray(x)/W*w,0,w-1e-6);zz=np.clip(np.asarray(z)/H*h,0,h-1e-6);i=xx.astype(int);j=zz.astype(int);u=xx-i;v=zz-j
    return (1-v)*((1-u)*a[j,i]+u*a[j,i+1])+v*((1-u)*a[j+1,i]+u*a[j+1,i+1])
def closed(p):return p+[p[0]]
def rectfit(poly):
    a=np.array(poly);best=None
    for i,d in enumerate(np.roll(a,-1,axis=0)-a):
        L=np.linalg.norm(d)
        if L<.1:continue
        ux=d/L;uz=np.array([-ux[1],ux[0]]);t=a@np.stack((ux,uz),axis=1);lo=t.min(0);hi=t.max(0);size=hi-lo;area=size.prod()
        if best is None or area<best[0]:
            c=(lo+hi)/2;best=(area,(c[0]*ux+c[1]*uz).tolist(),ux,uz,size)
    return best
roads=[]
for name,kind,w,line in R['roads']:
    for a,b in zip(line,line[1:]):
        if (a[0]-b[0])**2+(a[1]-b[1])**2>.05:roads.append((a,b,name,kind,w))
A=np.array([a for a,b,n,k,w in roads]);D=np.array([b for a,b,n,k,w in roads])-A;L=(D*D).sum(1)
def nearest(x,z,named=False):
    v=np.array([x,z])-A;t=np.clip((D*v).sum(1)/L,0,1);q=A+D*t[:,None];d=((q-[x,z])**2).sum(1)
    if named:d+=np.array([0 if r[2] else 1e5 for r in roads])
    i=np.argmin(d);return q[i],roads[i]
lots=[]
for id,(kind,poly) in enumerate(R['footprints']):
    fit=rectfit(poly)
    if fit is None:continue
    ar,c,ux,uz,size=fit;target,road=nearest(*c);diff=target-c
    axes=[(uz,size),(ux,size[::-1]),(-uz,size),(-ux,size[::-1])]
    forward,wh=max(axes,key=lambda t:np.dot(t[0],diff))
    # The eastern porch of this OSM footprint would open into its detached outbuilding.
    if id==259:forward=-forward
    yaw=math.atan2(forward[0],forward[1]);area=abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(poly,poly[1:]+[poly[0]])))/2
    lots.append({'id':id,'kind':kind,'x':round(c[0],3),'z':round(c[1],3),'yaw':round(yaw,5),'w':round(float(wh[0]),2),'d':round(float(wh[1]),2),'area':round(area,1),'fill':round(area/max(ar,1),2),'road':road[2],'pad':float(sample(base,*c)),'poly':poly})
bundle={'supply':[13.,15.],'cafe':[12.,14.],'garage':[14.,16.],'craft':[10.,12.],'gable':[11.,12.],'lodge':[13.,16.]}
used=set();featured={}
def assign(name,x,z):
    bw,bd=bundle[name]
    candidates=[l for l in lots if l['id'] not in used and l['w']>bw*.76 and l['d']>bd*.76 and l['fill']>.63 and l['area']<1250]
    q=min(candidates,key=lambda l:(l['x']-x)**2+(l['z']-z)**2+5*(abs(l['w']-bw)+abs(l['d']-bd))**2)
    q['preset']=name;used.add(q['id']);featured[name]=q
assign('supply',3290+OX,1900+OZ);hub=featured['supply']
assign('craft',hub['x']-26,hub['z']+28);assign('cafe',hub['x']+35,hub['z']+17);assign('garage',hub['x']-28,hub['z']-62);assign('lodge',2750+OX,1690+OZ);assign('gable',hub['x']-8,hub['z']+69)
for l in lots:
    if l['id'] in used:continue
    if 8.4<l['w']<21.5 and 9.1<l['d']<22 and l['fill']>.72 and l['id']%3!=0:
        l['preset']='gable' if l['id']%4<2 else 'craft'
for l in lots:
    if 'preset' in l:
        bw,bd=bundle[l['preset']];l['sx']=round(max(.78,min(1.28,l['w']*.92/bw)),4);l['sz']=round(max(.78,min(1.28,l['d']*.92/bd)),4)
        l['w']=l['sx']*bw;l['d']=l['sz']*bd
    l['pad']=round(l['pad'],3)
# Land masks at about two metres per pixel. Canopy source remains separate from the rendered ground.
outposts=add_outposts(lots,roads,sites,base,W,H)
MW,MH=4800,3646;kx,ky=MW/W,MH/H
def px(p):return [(round(x*kx),round(z*ky)) for x,z in p]
water=Image.new('L',(MW,MH));roads_mask=water.copy();lots_mask=water.copy();air_mask=water.copy();yards=water.copy()
dw=ImageDraw.Draw(water);dr=ImageDraw.Draw(roads_mask);dl=ImageDraw.Draw(lots_mask);da=ImageDraw.Draw(air_mask);dy=ImageDraw.Draw(yards)
for p in R['water']:dw.polygon(px(p),fill=255)
for n,k,w,p in R['roads']:
    dr.line(px(p),fill=255,width=max(2,round((w+1.4)*kx)),joint='curve')
    for v in [p[0],p[-1]]:
        a,b=px([v])[0];r=w*kx*.5;dr.ellipse((a-r,b-r,a+r,b+r),fill=255)
for l in lots:
    dl.polygon(px(l['poly']),fill=255);dl.line(px(closed(l['poly'])),fill=255,width=max(3,round(4*kx)))
    if 'preset' in l:
        a=l['yaw'];u=np.array([math.cos(a),-math.sin(a)]);v=np.array([math.sin(a),math.cos(a)])
        corners=[(np.array([l['x'],l['z']])+u*s*(l['w']/2+1.5)+v*t*(l['d']/2+3.0)).tolist() for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        dl.polygon(px(corners),fill=255)
for kind,p in R['air']:
    if kind=='apron':da.polygon(px(p),fill=255)
    else:da.line(px(p),fill=255,width=round((52 if kind=='runway' else 16)*kx),joint='curve')
for kind,p in R['land']:
    if kind in ['industrial','residential','recreation_ground']:dy.polygon(px(p),fill=255 if kind=='industrial' else 172)
cover=Image.open(CACHE/'regional-canopy.tiff').convert('L')
cap=np.array(cover,dtype='f4');cap[cap>100]=0
can=Image.fromarray(np.uint8(cap*2.55)).resize((MW,MH),Image.Resampling.BILINEAR)
roadmargin=np.asarray(roads_mask.filter(ImageFilter.MaxFilter(5)),dtype='f4')/255
roadcore=np.asarray(roads_mask,dtype='f4')/255
shore=np.asarray(water.resize((600,456)).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(3)).resize((MW,MH),Image.Resampling.BILINEAR),dtype='f4')/255
excl=(np.asarray(water)>0)|(np.asarray(roads_mask.filter(ImageFilter.MaxFilter(5)))>0)|(np.asarray(lots_mask)>0)|(np.asarray(air_mask)>0)
# Grade the housing pads, preserve measured valley slopes, and model roadside drainage on unbuilt ground.
Image.fromarray(np.uint8(~excl)*255).resize((4096,3111),Image.Resampling.NEAREST).save(DATA/'plantable.png')
def scaled(im):return np.asarray(im.resize((NX,NZ),Image.Resampling.BILINEAR),dtype='f4')/255
def noise(w,h):return np.asarray(Image.fromarray(rng.random((h,w),dtype='f4')).resize((NX,NZ),Image.Resampling.BICUBIC))-.5
wild=1-np.maximum.reduce([scaled(roads_mask.filter(ImageFilter.MaxFilter(9))),scaled(lots_mask),scaled(water),scaled(air_mask)])
height=base+(noise(310,222)*1.12+noise(925,710)*.36)*wild-scaled(roads_mask.filter(ImageFilter.MaxFilter(9)))*.24*(1-scaled(roads_mask))
for l in lots:
    if 'preset' not in l:continue
    X,Z=l['x'],l['z'];w=l['w']*.5+1.2;d=l['d']*.5+3.5;r=math.hypot(w,d)+7
    ix=np.arange(max(0,int((X-r)/W*(NX-1))),min(NX,int((X+r)/W*(NX-1))+2));iz=np.arange(max(0,int((Z-r)/H*(NZ-1))),min(NZ,int((Z+r)/H*(NZ-1))+2))
    xx,zz=np.meshgrid(ix*W/(NX-1)-X,iz*H/(NZ-1)-Z);co,si=math.cos(l['yaw']),math.sin(l['yaw'])
    dist=np.maximum(abs(xx*co-zz*si)-w,abs(xx*si+zz*co)-d);alpha=np.clip(1-dist/4.5,0,1);ind=np.ix_(iz,ix);height[ind]=height[ind]*(1-alpha)+l['pad']*alpha
height.astype('<f4').tofile(DATA/'height.bin');hor=np.asarray(Image.open(CACHE/'horizon.tiff').convert('F').resize((260,195),Image.Resampling.BILINEAR),dtype='f4')-160;hor.astype('<f4').tofile(DATA/'horizon.bin')
xx=np.asarray(can);yard=np.maximum(np.asarray(yards,dtype='f4')*.6,np.asarray(lots_mask.resize((600,456)).filter(ImageFilter.GaussianBlur(2)).resize((MW,MH),Image.Resampling.BILINEAR),dtype='f4'))
biome=Image.fromarray(np.stack([xx,np.uint8(shore*255),np.uint8(yard),np.full_like(xx,255)],axis=-1));biome.resize((2048,1556),Image.Resampling.LANCZOS).save(TEX/'habitat.png')
water.resize((3072,2333),Image.Resampling.LANCZOS).save(DATA/'watermask.png')
def tree_cover(x,z):
    i=np.clip((x*kx).astype(int),0,MW-1);j=np.clip((z*ky).astype(int),0,MH-1);return i,j,xx[j,i].astype('f4')/255
# Stochastic crown occupancy. The 7 m stratified grid prevents evenly spaced rows.
G=7.0;xv,zv=np.meshgrid(np.arange(G/2,W,G),np.arange(G/2,H,G));x=xv.ravel()+rng.uniform(-G*.46,G*.46,xv.size);z=zv.ravel()+rng.uniform(-G*.46,G*.46,zv.size);i,j,cc=tree_cover(x,z)
keep=(~excl[j,i])&(rng.random(len(x))<np.minimum(1,cc*1.12))
x=x[keep];z=z[keep];i=i[keep];j=j[keep];cc=cc[keep];rip=shore[j,i];urban=yard[j,i]/255
broad=rng.random(len(x))<(.11+rip*.63+urban*.30);h=np.where(broad,rng.uniform(10,19,len(x)),rng.uniform(13,26,len(x))+cc*8)
width=np.where(broad,rng.uniform(.82,1.23,len(x)),rng.uniform(1.03,1.65,len(x)))
seed=rng.integers(0,256,len(x));tile=(x//160).astype(int)+100*(z//160).astype(int);order=np.argsort(tile)
rec=np.zeros(len(x),dtype=[('x','<u2'),('z','<u2'),('h','<u2'),('w','u1'),('seed','u1'),('type','u1'),('pad','u1')]);rec['x']=np.uint16(x/W*65534);rec['z']=np.uint16(z/H*65534);rec['h']=np.uint16(h*100);rec['w']=np.uint8(width*100);rec['seed']=seed;rec['type']=broad;rec[order].tofile(DATA/'trees.bin')
uniq,start,num=np.unique(tile[order],return_index=True,return_counts=True)
# Physical navigation map, derived from contours, road widths and actual footprints.
im=Image.new('RGB',(4096,round(4096*H/W)));ww,hh=im.size
e=np.asarray(Image.fromarray(base).resize((ww,hh),Image.Resampling.BILINEAR));canopy=np.asarray(can.resize((ww,hh)),dtype=float)/255
gz,gx=np.gradient(e);shade=np.clip((gx*.54+gz*.70)*.034,-.35,.35);col=(1-canopy[:,:,None])*[128,139,115]+canopy[:,:,None]*[56,85,72];col*=1+shade[:,:,None]
cont=np.abs(e/30-np.round(e/30))<.032;col[cont]*=.78
im=Image.fromarray(np.uint8(np.clip(col,0,255)));draw=ImageDraw.Draw(im)
def mp(p):return [(round(x/W*ww),round(z/H*hh)) for x,z in p]
for pp in R['water']:draw.polygon(mp(pp),fill='#557e87',outline='#91aeaa')
for name,kind,w,line in R['roads']:draw.line(mp(line),fill='#d6b878' if kind=='highway' else '#c0c2a9' if kind!='path' else '#99a389',width=max(1,round((w+1)/W*ww)))
for l in lots:draw.polygon(mp(l['poly']),fill='#d4b58c' if 'preset' in l else '#a7ad9a')
for kind,line in R['air']:
    if kind=='runway':draw.line(mp(line),fill='#dacdae',width=5)
im.save(TEX/'atlas.jpg',quality=93)
for l in lots:
    if 'preset' not in l:l['pad']=round(float(np.max([sample(height,*pt) for pt in l['poly']])),3)
places=[]
labels={'supply':'山谷补给商店','craft':'双层木宅','cafe':'河谷咖啡馆','garage':'汽车维修站','lodge':'山麓旅舍','gable':'坡顶住宅'}
for k,l in featured.items():
    sn,cs=math.sin(l['yaw']),math.cos(l['yaw']);z=l['d']/2+4.8;places.append({'name':labels[k],'id':k,'site':l['id'],'x':round(l['x']+sn*z,2),'z':round(l['z']+cs*z,2)})
bridge=R['bridges'][0][1];places += [{'id':'bridge','name':'Sauk 河公路桥','x':(bridge[0][0]+bridge[-1][0])/2,'z':(bridge[0][1]+bridge[-1][1])/2},{'id':'trail','name':'白马步道林地','x':2973.8,'z':971.7},{'id':'slope','name':'东坡雪松林','x':5105,'z':2700},{'id':'air','name':'达灵顿机场','x':2800,'z':1618}]
out={'w':W,'h':H,'nx':NX,'nz':NZ,'hx':260,'hz':195,'far':{k:R['horizon'][k] for k in ['x','z','w','h']},'roads':R['roads'],'water':R['water'],'air':R['air'],'bridges':R['bridges'],'lots':lots,'places':places,'forest':[[int(k),int(a),int(b)] for k,a,b in zip(uniq,start,num)],'trees':len(x),'mean_canopy':round(float(cap.mean()),2),'extent':R['bounds'],'relief':[float(height.min()+160),float(height.max()+160)]}
for dest in places[-3:]:dest['x']+=OX;dest['z']+=OZ
places.extend(outposts)
out['ox']=OX;out['oz']=OZ
dump(DATA/'region.json',out)
print('native map:',len(lots),'footprints,',sum('preset' in l for l in lots),'enterable buildings,',len(x),'trees, cover',out['mean_canopy'],'%',out['relief'],places[:2])
