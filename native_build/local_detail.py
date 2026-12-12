"""Build close architectural props and two PNW tree silhouettes. Runtime dimensions are metres."""
from meshkit import *
from PIL import ImageDraw,ImageFilter,ImageFont,ImageOps
import random
mats=json.loads((DATA/'materials.json').read_text('utf8'))
def bitmap(key,im):
    out=key+('.png' if im.mode=='RGBA' else '.jpg'); im.save(TEX/out)
    mats[key]={'color':'#ffffff','rough':.84,'tex':out}
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('georgiab.ttf' if bold else 'georgia.ttf'),size)
def sans(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',size)
# Local trail print drawn from the sampled Whitehorse-area mountain profiles.
h=np.asarray(Image.open(CACHE/'horizon.tiff').convert('F'));im=Image.new('RGB',(640,440),'#ddd3b7');draw=ImageDraw.Draw(im)
draw.rectangle((24,22,616,325),fill='#9db8b6')
for k,(row,col) in enumerate([(450,'#879d9c'),(420,'#758d88'),(388,'#657c71'),(345,'#466456'),(315,'#344f43')]):
    profile=np.percentile(h[row:row+12,270:520],75,axis=0);xx=np.linspace(25,615,len(profile));e=(profile-profile.min())/(profile.max()-profile.min()+1)
    pts=list(zip(xx,146+k*32-e*(87-k*6)));draw.polygon([(25,324),*pts,(615,324)],fill=col)
draw.text((320,342),'NORTH CASCADES',font=font(32,True),anchor='mt',fill='#364c40');draw.text((320,388),'SAUK RIVER VALLEY  /  WASHINGTON',font=sans(14),anchor='mt',fill='#62685b');bitmap('trail_print',im)
im=Image.new('RGB',(512,384),'#35423a');d=ImageDraw.Draw(im);d.rectangle((10,10,501,373),outline='#c4baa4',width=2)
d.text((256,46),'SAUK VALLEY',font=font(42,True),anchor='mt',fill='#e7ddc6');d.text((256,107),'COFFEE  &  BREAKFAST',font=sans(22),anchor='mt',fill='#c6bd9b')
for i,(n,v) in enumerate([('Drip Coffee','3.50'),('Double Espresso','4.00'),('Buttermilk Biscuits','6.00'),('Berry Hand Pie','5.00')]):
    yy=167+i*42;d.text((43,yy),n,font=font(22),fill='#ddd8c5');d.text((464,yy),v,font=font(22),anchor='rt',fill='#ddd8c5')
bitmap('cafe_menu',im)
im=Image.new('RGB',(512,288),'#e3d7bd');d=ImageDraw.Draw(im);d.rectangle((9,9,501,277),outline='#8a5039',width=7);d.text((256,43),'MOTOR SERVICE',font=font(39,True),fill='#6c4d3e',anchor='mt');d.text((256,127),'LUBRICATION',font=sans(34),fill='#5b6358',anchor='mt');d.text((256,184),'TIRES    •    BATTERIES    •    BRAKES',font=sans(22),fill='#5b6358',anchor='mt');bitmap('service_sign',im)
# Ribbed steel and opaque dusty shop glazing, with gradients and individual glass reflections.
im=Image.new('RGB',(512,512));a=np.zeros((512,512,3));yy,xx=np.mgrid[:512,:512];rng=np.random.default_rng(14)
grain=rng.normal(0,2.3,(512,512));ribs=10*np.sin(2*np.pi*xx/48)+4*np.sin(2*np.pi*xx/24)+2*np.cos(yy*.018)
a[:]=[128,140,134];a+=np.expand_dims(ribs+grain,2);bitmap('ribbed',Image.fromarray(np.uint8(np.clip(a,0,255))))
im=Image.new('RGB',(512,256));a=np.zeros((256,512,3));yy,xx=np.mgrid[:256,:512];t=(yy/255)[:,:,None];a[:]=(1-t)*[99,123,130]+t*[49,68,67]
r=rng.normal(0,.7,(256,512))+3*np.sin(xx*.011)+4*np.sin((xx+yy)*.032)+np.maximum(0,1-abs((xx+.47*yy)%195-75)/20)*12
a+=r[:,:,None];bitmap('shop_glazing',Image.fromarray(np.uint8(a)))
# Handwoven cotton rug with a border and reversible patterned weave.
im=Image.new('RGB',(384,512),'#927858');d=ImageDraw.Draw(im)
for i,col in [(3,'#484b3e'),(9,'#c0ab83'),(14,'#694d3e'),(21,'#a68560'),(28,'#4d584a')]:d.rectangle((i,i,383-i,511-i),outline=col,width=4)
for j in range(6):
 for k in range(4):
    x=63+k*85+(j%2)*9;y=63+j*77;d.polygon([(x,y-17),(x+20,y),(x,y+17),(x-20,y)],outline='#534d40',width=3);d.polygon([(x,y-7),(x+9,y),(x,y+7),(x-9,y)],fill='#ae986f')
a=np.asarray(im).astype(float);a*=np.random.default_rng(4).uniform(.90,1.06,(*a.shape[:2],1));bitmap('rug',Image.fromarray(np.uint8(np.clip(a,0,255))))
# Broadleaf branch photographed foliage is sparse in the source shrub. Model alder spray with individually serrated leaves.
R=random.Random(201);tile=Image.new('RGBA',(512,512));dr=ImageDraw.Draw(tile)
def branch(x,y,ang,length,depth):
    endx=x+math.sin(ang)*length;endy=y-math.cos(ang)*length
    dr.line((x,y,endx,endy),fill=(91,80+depth*3,56,255),width=max(1,depth*2))
    if depth:
        for pos,sign in [(.42,-1),(.61,1),(.86,-1),(1.,1)]:
            branch(x+(endx-x)*pos,y+(endy-y)*pos,ang+sign*R.uniform(.32,.94),length*R.uniform(.49,.63),depth-1)
    else:
        for f,s in [(.3,-1),(.49,1),(.67,-1),(.84,1),(1.,0)]:
            ox=x+(endx-x)*f;oy=y+(endy-y)*f;aa=ang+s*R.uniform(.45,1.0);le=R.uniform(16,27);wd=le*R.uniform(.25,.33)
            u=np.array([math.sin(aa),-math.cos(aa)]);v=np.array([-u[1],u[0]]);origin=np.array([ox,oy]);pts=[]
            for sign in [1,-1]:
                for ki in (range(12) if sign==1 else range(11,-1,-1)):
                    t=ki/11;pos=origin+u*le*t+v*sign*wd*math.sin(t*math.pi)**.80*(.84 if ki%2 else 1);pts.append(tuple(pos))
            c=R.uniform(.60,1.14);dr.polygon(pts,fill=(int(78*c),int(103*c),int(56*c),255));dr.line((ox,oy,*(origin+u*le*.92)),fill=(int(93*c),int(119*c),int(69*c),255),width=1)
for i in range(12):branch(253+R.uniform(-21,21),455+R.uniform(-10,10),-.99+2*i/11,R.uniform(120,182),3)
tile.save(TEX/'alder_spray.png');mats['alder_spray']={'color':'#ffffff','tex':'alder_spray.png','alpha':'foliage','rough':.94}
def card(m,material,center,side,up,uv=(0,0,1,1),c='#ffffff'):
    center=np.array(center);side=np.array(side)*.5;up=np.array(up)*.5;l,t,r,b=uv
    m.face(material,[center-side-up,center+side-up,center+side+up,center-side+up],[(l,b),(r,b),(r,t),(l,t)],col=c)
# Build full silhouettes and matching close meshes for two additional crown profiles.
def broadleaf():
    m=Mesh();parts=[]
    for i in range(3):
        ang=i*2.4;end=np.array([math.cos(ang)*(1.1 if i else .2),9.5+i*.75,math.sin(ang)*1.3])
        m.beam((0,.05,0),end,.25-i*.034,.27-i*.033,'bark','#c2bdac')
    for i in range(86):
        ang=i*2.399963+R.uniform(-.23,.23);y=4.6+(i%14)*.64+R.random()*.6
        radius=math.sqrt(max(.07,1-((y-9.)/6.6)**2))*R.uniform(2.,4.25)
        x,z=math.cos(ang)*radius,math.sin(ang)*radius;w=R.uniform(2.1,3.4);ht=R.uniform(2.6,4.0)
        if i%3==0:m.beam((x*.16,y-2.35,z*.16),(x,y+.16,z),.113,.105,'bark','#a4a28c')
        for cross in [0,1]:card(m,'alder_spray',(x,y+.35,z),(math.cos(ang+cross*1.55)*w,0,-math.sin(ang+cross*1.55)*w),(.23*math.cos(ang),ht,.23*math.sin(ang)),c=['#e5ebd8','#e7ecd9','#c6d3bc'][i%3])
        parts.append((x,y+.35,z,w,ht))
    m.save(MODELS/'alder_near.msh')
    atlas=Image.new('RGBA',(1024,512))
    for i in range(4):
        ang=i*.78;img=Image.new('RGBA',(256,512));d=ImageDraw.Draw(img);d.polygon([(125,510),(132,510),(133,185),(128,125)],fill=(91,89,74,255))
        for x,y,z,w,ht in sorted(parts,key=lambda e:e[0]*math.sin(ang)+e[2]*math.cos(ang)):
            u=x*math.cos(ang)-z*math.sin(ang);size=(max(1,int(w*24)),max(1,int(ht*32)))
            spray=tile.resize(size,Image.Resampling.LANCZOS);img.alpha_composite(spray,(int(128+u*24-size[0]/2),int(512-y*32-size[1]/2)))
        atlas.paste(img,(i*256,0))
    atlas.save(TEX/'alder_far.png')
broadleaf()
# Reuse photographed fir crown in tapered layers of different width and orientation for western-hemlock-like silhouettes.
fir=Image.open(TEX/'fir_far.png').convert('RGBA')
source=fir.crop((0,0,256,1024));a=np.array(source)
crop=source.crop((0,40,256,790))
overlay=Image.new('RGBA',(1024,800))
for i in range(4):
    img=Image.new('RGBA',(256,800));d=ImageDraw.Draw(img);d.polygon([(125,798),(134,798),(129,86)],fill='#524c41')
    for k in range(13):
        yy=k/12;w=round(44+202*yy**.83);hh=round(122+146*yy)
        leaf=crop.crop((15,130+(k%3)*65,242,500+(k%2)*86));leaf=leaf.resize((w,hh),Image.Resampling.LANCZOS)
        c=np.array(leaf);c[:,:,:3]=np.uint8(np.clip(c[:,:,:3]*np.array([.80,.88,.91])*(.94+.05*(1-yy)),0,255))
        img.alpha_composite(Image.fromarray(c),(round(128-w/2+math.sin(k+i)*4),int(8+yy*517)))
    overlay.paste(img,(256*i,0))
overlay.save(TEX/'hemlock_far.png');mats['hemlock_far']={'color':'#ffffff','tex':'hemlock_far.png','alpha':'foliage','rough':.93}
m=Mesh()
for i,ang in enumerate([0,math.pi/2]):card(m,'hemlock_far',(0,10.5,0),(math.cos(ang)*9.1,0,-math.sin(ang)*9.1),(0,21,0),(i*.25,0,(i+1)*.25,1))
m.save(MODELS/'hemlock_far.msh')
# Close conifers use the captured branch volume of the existing fir, with outward-flaring lower boughs and a narrow crown.
import struct
data=bytearray((MODELS/'fir_near.msh').read_bytes());ns=struct.unpack_from('<I',data,4)[0];ofs=8
for _ in range(ns):
    k=struct.unpack_from('<I',data,ofs)[0];ofs+=4;key=bytes(data[ofs:ofs+k]).decode();ofs+=k;n,ni=struct.unpack_from('<II',data,ofs);ofs+=8
    xyz=np.frombuffer(data,dtype='<f4',count=n*3,offset=ofs).reshape(-1,3)
    if key=='fir_branch':
        s=np.clip(2.15-xyz[:,1]*.087,.47,1.9);xyz[:,0]*=s;xyz[:,2]*=s
    xyz[:,1]*=1.105
    ofs+=n*48+ni*4
(MODELS/'hemlock_near.msh').write_bytes(data)
dump(DATA/'materials.json',mats)
