"""Project irregular conifer whorls to a four-view atlas using colours from the scanned fir twigs."""
from meshkit import *
from PIL import ImageDraw,ImageFilter
rng=np.random.default_rng(69)
# Branch geometry for a variable-width, shade-tolerant conifer. Project hanging sprays with depth order.
sprays=[]
for level in range(24):
    y=1.9+level*.78
    t=level/23
    rad=(1-t)**.74*(3.9+.42*math.sin(2.4*level))+.035
    count=max(4,round(13-7*t))
    for j in range(count):
        a=j*math.tau/count+level*2.399+rng.uniform(-.15,.15);length=rad*rng.uniform(.75,1.20)
        for step in np.linspace(.16,1,9):
            cen=np.array([math.cos(a)*length*step,y+.20-step*.53*(1-t)+.18*step**3,math.sin(a)*length*step])
            half=(.16+.42*(1-step)**.65)*(1.07-.56*t)+.03
            for sg in [-1,1]:
                v=np.array([math.cos(a+.89*sg),0,math.sin(a+.89*sg)])*half
                start=cen;end=cen+v*1.65+np.array([0,-half*.66,0])
                sprays.append((start,end,max(.049,half*.80),(.62+.38*step)*(.88+.12*t)*rng.uniform(.83,1.11)))
im=Image.open(TEX/'fir_far.png').convert('RGBA');arr=np.array(im);colors=arr[:,:,:3][arr[:,:,3]>220];base=np.median(colors,axis=0)*[.80,.86,.86]
out=Image.new('RGBA',(1024,768))
for k in range(4):
    a=k*math.pi/4+.21;co,si=math.cos(a),math.sin(a)
    pic=Image.new('RGBA',(256,768));dr=ImageDraw.Draw(pic)
    def project(p):return np.array([128+(p[0]*co-p[2]*si)*25.3,765-p[1]*36.5])
    dr.polygon([(123,766),(134,766),(129,120),(127,35)],fill=(75,69,52,255))
    for st,en,w,lum in sorted(sprays,key=lambda x:x[0][0]*si+x[0][2]*co):
        p=project(st);q=project(en);t=(q-p);n=np.array([-t[1],t[0]])/(np.linalg.norm(t)+1.e-6)
        el=w*21;across=math.sin(st[0]*.44-st[2]*.23);color=tuple(np.uint8(np.clip(base*(lum+.10*across)+[5,7,4],0,255)))+(255,)
        dr.polygon([tuple(p-n*el*.13),tuple(p*.69+q*.31-n*el*.42),tuple(q),tuple(p*.45+q*.55+n*el*.58),tuple(p+n*el*.64)],fill=color)
        dr.line([tuple(p),tuple(q)],fill=tuple(min(255,int(v*1.09+2)) for v in color[:3])+(225,),width=1)
    out.paste(pic,(k*256,0))
out.save(TEX/'hemlock_far.png',optimize=True)
