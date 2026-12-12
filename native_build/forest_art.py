from meshkit import *
from PIL import ImageDraw,ImageFilter,ImageEnhance
rng=np.random.default_rng(4307)
folder=CACHE/'models/fir_tree_01';j,attr=read_model(folder/'fir_tree_01.gltf',folder/'only-a.bin')
prims=j['meshes'][0]['primitives'];leaf=prims[2]
P=attr(leaf['attributes']['POSITION'])[::3].copy();N=attr(leaf['attributes']['NORMAL'])[::3]
uv=attr(leaf['attributes']['TEXCOORD_0'])[::3]
tex=np.asarray(Image.open(folder/'textures/fir_tree_01_twig_diff_1k.jpg').convert('RGB'));tx=(uv[:,0]%1*(tex.shape[1]-1)).astype(int);ty=(uv[:,1]%1*(tex.shape[0]-1)).astype(int)
radius=np.linalg.norm(P[:,[0,2]],axis=1);light=np.clip(.82+.11*N[:,1]+.05*N[:,0]+.19*np.minimum(radius/2.3,1),.65,1.1)
C=np.uint8(np.clip(tex[ty,tx].astype(float)*light[:,None]*[.87,1.0,.91]+[7,11,7],0,255))
treeH=19.;treeW=7.4
def photo(points,colors,angle,box,w,h):
    col=np.zeros((h,w,4),'u1');co,si=math.cos(angle),math.sin(angle)
    u=points[:,0]*co-points[:,2]*si;dep=points[:,0]*si+points[:,2]*co
    x=np.clip(((u-box[0])/(box[1]-box[0])*w).astype(int),0,w-1);y=np.clip(((box[3]-points[:,1])/(box[3]-box[2])*h).astype(int),0,h-1)
    order=np.argsort(dep);x=x[order];y=y[order]
    col[y,x,:3]=colors[order];col[y,x,3]=255
    return Image.fromarray(col,'RGBA')
far=Image.new('RGBA',(1024,1024))
for i in range(4):
    im=photo(P,C,i*.82,(-treeW/2,treeW/2,-.1,treeH),256,1024)
    trunk=Image.new('RGBA',im.size);d=ImageDraw.Draw(trunk);d.polygon([(123,1023),(132,1023),(128,85)],fill=(87,79,61,255));trunk.alpha_composite(im);far.paste(trunk,(i*256,0))
far.save(TEX/'fir_far.png',optimize=True)
model=Mesh()
for prim in [prims[0],prims[1],prims[3]]:
    p=attr(prim['attributes']['POSITION']);n=attr(prim['attributes']['NORMAL']);u=attr(prim['attributes']['TEXCOORD_0'])
    key=np.floor(p/[.085,.14,.085]).astype('i4');_,ids,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
    ix=inv[attr(prim['indices']).reshape(-1,3)];ix=ix[(ix[:,0]!=ix[:,1])&(ix[:,1]!=ix[:,2])&(ix[:,0]!=ix[:,2])];ix=np.unique(ix,axis=0)
    model.array('bark',p[ids],n[ids],u[ids],np.ones((len(ids),4),'f4'),ix[:,[0,2,1]])
atlas=Image.new('RGBA',(2048,2048));A=np.arctan2(P[:,0],P[:,2])%(2*math.pi)
band=np.clip(((P[:,1]-3.2)/1.05).astype(int),0,15);sector=(A/(math.pi/4)).astype(int)
for h in range(16):
    for s in range(8):
        mask=(band==h)&(sector==s)
        if mask.sum()<30:continue
        p=P[mask];colors=C[mask];theta=(s+.5)*math.pi/4
        for view in [0,1]:
            ang=theta+view*math.pi/2;co,si=math.cos(ang),math.sin(ang)
            u=p[:,0]*co-p[:,2]*si;depth=np.median(p[:,0]*si+p[:,2]*co)
            bounds=(float(u.min())-.03,float(u.max())+.03,float(p[:,1].min())-.03,float(p[:,1].max())+.03)
            im=photo(p,colors,ang,bounds,126,126);tile=h*16+s*2+view;px=tile%16*128+1;py=tile//16*128+1;atlas.paste(im,(px,py))
            pts=[(co*x+si*depth,y,-si*x+co*depth) for x,y in [(bounds[0],bounds[2]),(bounds[1],bounds[2]),(bounds[1],bounds[3]),(bounds[0],bounds[3])]]
            model.face('fir_branch',pts,[(px/2048,(py+126)/2048),((px+126)/2048,(py+126)/2048),((px+126)/2048,py/2048),(px/2048,py/2048)],normal=(si,.15,co))
atlas.save(TEX/'fir_branch.png',optimize=True);model.save(MODELS/'fir_near.msh')
sh=Image.open(RESEARCH/'polyhaven_shrub_03_a_4view.png').convert('RGBA');sh=sh.crop((0,0,sh.width//4,sh.height));sh.save(TEX/'crown_cluster.png')
def card(mesh,mat,x,y,z,w,h,a,uv=(0,0,1,1),color='#ffffff'):
    co,si=math.cos(a)*w/2,math.sin(a)*w/2;u,v,uu,vv=uv
    mesh.face(mat,[(x-co,y,z+si),(x+co,y,z-si),(x+co,y+h,z-si),(x-co,y+h,z+si)],[(u,vv),(uu,vv),(uu,v),(u,v)],color)
for kind,w,height in [('fir',treeW,treeH),('alder',10.8,15.5)]:
    mesh=Mesh()
    for i,a in enumerate([0,math.pi*.5]):card(mesh,kind+'_far',0,0,0,w,height,a,(i*.25,0,(i+1)*.25,1))
    mesh.save(MODELS/(kind+'_far.msh'))
alder=Mesh();canopy=[];alder.post(0,0,0,.23,10.1,'bark','#c8c9ac',10,.08)
for i in range(38):
    a=i*2.3999;y=4.0+(i%11)*.79;rad=(1-(abs(y-7.2)/11)**1.3)*(1.7+rng.random()*1.4)
    x,z=math.cos(a)*rad,math.sin(a)*rad;h=2.7+rng.random()*1.8;w=h*(.95+rng.random()*.32)
    alder.beam((0,max(1,y-2.6),0),(x,y+.9,z),.15,.13,'bark','#babda5')
    for k in [0,1]:card(alder,'crown_cluster',x,y-.5,z,w,h,a+k*math.pi/2,color=['#aabc86','#9eb786','#bcc79a'][i%3])
    canopy.append((x,y,z,w,h,a))
alder.save(MODELS/'alder_near.msh')
big=Image.new('RGBA',(1024,576))
for i in range(4):
    img=Image.new('RGBA',(256,576));d=ImageDraw.Draw(img);d.polygon([(125,575),(133,575),(129,185)],fill=(105,108,88,255))
    theta=i*.83
    for x,y,z,w,h,a in sorted(canopy,key=lambda c:c[0]*math.sin(theta)+c[2]*math.cos(theta)):
        xx=x*math.cos(theta)-z*math.sin(theta);cw=max(1,int(w/10.8*256));ch=max(1,int(h/15.5*576));s=sh.resize((cw,ch),Image.Resampling.LANCZOS)
        dx=int(128+xx/10.8*256-cw/2);dy=int(576-(y+h-.5)/15.5*576);img.alpha_composite(s,(dx,dy))
    big.paste(img,(i*256,0))
big.save(TEX/'alder_far.png',optimize=True)
print('captured original fir vertices',len(P),'near triangles',sum(len(v[4])//3 for v in model.s.values()),flush=True)
