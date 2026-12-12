"""Roadside layers: appliances, fences, road markings, litter and service yards."""
from meshkit import *
from PIL import ImageDraw,ImageFont
import random
r=json.loads((DATA/'region.json').read_text('utf8'));OX,OZ=r['ox'],r['oz'];W,H=r['w'],r['h'];nx,nz=r['nx'],r['nz']
a=np.fromfile(DATA/'height.bin','<f4').reshape(nz,nx)
def height(x,z):
    fx=max(0,min(nx-1.0001,x/W*(nx-1)));fz=max(0,min(nz-1.0001,z/H*(nz-1)))
    i=int(fx);j=int(fz);u=fx-i;v=fz-j
    aa,bb,cc,dd=a[j,i],a[j,i+1],a[j+1,i],a[j+1,i+1]
    return float(aa+(bb-aa)*u+(cc-aa)*v if u+v<=1 else dd+(cc-dd)*(1-u)+(bb-dd)*(1-v))
M=json.loads((DATA/'materials.json').read_text());parked=json.loads((DATA/'parked.json').read_text())
def print_sign(key,txt,sub,bg,fg):
    im=Image.new('RGB',(768,296),bg);d=ImageDraw.Draw(im)
    d.rounded_rectangle((9,9,758,286),radius=16,outline=fg,width=6)
    d.text((384,110),txt,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',75),anchor='mm',fill=fg)
    d.text((384,213),sub,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',40),anchor='mm',fill=fg)
    im.save(TEX/(key+'.jpg'),quality=94);M[key]={'tex':key+'.jpg','rough':.53}
print_sign('trailhead','DARRINGTON','NORTH  CASCADES','#364d44','#e1e5cc')
print_sign('local_sign','GENERAL STORE','FOOD  /  DRINKS  /  SUPPLIES','#694736','#e4d6af')
print_sign('route_sign','SLOW','RESIDENTIAL AREA','#c0ac73','#302e25')
for mat in ['trailhead','local_sign','route_sign']:
    m=Mesh();width=2.3 if mat=='trailhead' else 1.68;top=2.23
    for sg in [-1,1]:m.post(sg*width*.33,0,0,.063,top+.21,'metal','#a39f8d',8)
    m.box(0,top,0,width,.88,.09,'metal','#716e61')
    m.face(mat,[(-width/2,top-.42,.048),(width/2,top-.42,.048),(width/2,top+.42,.048),(-width/2,top+.42,.048)],[(0,1),(1,1),(1,0),(0,0)],normal=(0,0,1))
    m.save(MODELS/(mat+'.msh'))
m=Mesh()
for k in range(2):
    m.box(0,.33+k*.48,0,2.47,.125,.065,'siding','#c1bd9d')
    for x in [-1.12,1.12]:m.box(x,.33+k*.48,.044,.027,.027,.03,'metal','#827568')
m.box(-1.215,.55,0,.135,1.24,.143,'timber','#948267');m.save(MODELS/'split_rail.msh')
rng=random.Random(3004);out=[];used=set()
def item(key,x,z,yaw=0.,s=1.,offset=.0,rad=0.):
    if min(x,z,W-x,H-z)<1:return
    if any((x-c[1])**2+(z-c[2])**2<14 for c in parked) and rad>0:return
    k=(round(x*2),round(z*2))
    if k in used:return
    used.add(k);out.append([key,round(float(x),3),round(height(x,z)+offset,3),round(float(z),3),round(yaw,4),round(s,3),rad])
for n,k,w,line in r['roads']:
    if k in ['path','service']:continue
    carry=10.;tick=0
    for start,end in zip(line,line[1:]):
        length=math.dist(start,end)
        if length<.03:continue
        u=np.subtract(end,start)/length;v=np.array([-u[1],u[0]])
        while carry<length:
            center=start+u*carry;cx,cz=center;side=(-1 if tick%2 else 1)
            urban=abs(cx-OX-3220)<500 and abs(cz-OZ-1910)<340
            angle=math.atan2(-v[0]*side,-v[1]*side)
            if urban:
                for offset,asset,rad,scale in [(w*.5+3.47,'streetlight',.16,1.),(w*.5+2.38,'hydrant' if tick%3==0 else 'waste',.2,.92)]:
                    x,z=center+v*side*offset+u*(4.9 if asset!='streetlight' else 0)
                    if asset=='waste' and rng.random()<.71:continue
                    item(asset,x,z,angle,scale,.06,rad)
                if tick%3==0:item('manhole',*(center+v*.81),angle,1.,.119)
                if tick%4==0:item('route_sign',*(center-v*side*(w*.5+3.85)),angle+math.pi/2,.65,0.,.21)
            if k in ['highway','main'] and tick%8==0:
                item('trailhead',*(center+v*side*(w*.5+4.4)),math.atan2(-u[0],-u[1]),.9,.0,.21)
            carry+=rng.uniform(31,41) if urban else rng.uniform(84,128);tick+=1
        carry-=length
for l in r['lots']:
    preset=l.get('preset')
    if not preset:continue
    pos=np.array([l['x'],l['z']]);sn=math.sin(l['yaw']);cs=math.cos(l['yaw']);u=np.array([cs,-sn]);v=np.array([sn,cs]);front=pos+v*l['d']*.5
    def at(key,x,z,yaw=0,s=1,offset=.0,rad=0):item(key,*(front+u*x+v*z),l['yaw']+yaw,s,offset,rad)
    half=l['w']*.5
    if preset in ('supply','cafe','garage','lodge'):
        at('local_sign' if preset=='supply' else 'trailhead',-half-.75,3.0,-.32,.86,0,.17)
        at('drum',-half-.73,.24,.32,1,0,.26);at('waste',-half-1.2,-1.26,.38,1)
        at('hydrant',half+1.73,3.2,.12,.97,.035,.19)
        at('field_crate',half+.72,1.44,.21,1,.015,.35);at('milkcrate',half+.91,.74,.27,1,.02,.23)
        at('streetlight',half+1.68,6.22,-1.22,1.2,.03,.16)
        at('bench',-half-1.14,5.15,1.45,.66,.085,.43)
        at('rusty_can',-half-.53,5.65,1,1,.107)
        for i in range(4):at('barrier',half+2.,-3.1-i*1.85,1.57,1.,.03,.46)
        for i in range(3):at('waste',half+1.04,-2.-i*.52,rng.random()*3,.68+rng.random()*.36,.0,.18)
    else:
        if l['id']%3:at('planter',half*.56,1.7,.0,.88,.082,.22)
        if l['id']%4:at('hose',-half+.88,.28,.0,.79,1.04)
        if l['id']%5==0:at('bench',half+.86,-2.3,1.57,.67,0,.39)
        if l['id']%4 in [0,2]:
            for i in range(4):at('split_rail',-half-1.25,-1.8-i*2.46,math.pi*.5,1,.0,.20)
        if l['id']%4==1:at('milkcrate',half-.63,1.55,.3,1,.045)
dump(DATA/'street_props.json',out);dump(DATA/'materials.json',M)
print('Street props:',len(out))
