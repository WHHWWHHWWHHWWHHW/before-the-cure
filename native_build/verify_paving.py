from meshkit import *
from PIL import ImageDraw
import sys
source=Path(sys.argv[1])/'data' if len(sys.argv)>1 else DATA
def verify(a,b,width):
    a,b=np.array(a),np.array(b);v=norm(b-a);u=np.array([-v[1],v[0]])
    w=math.dist(a,b)
    im=Image.new('L',(round(w*18),round(width*18)),0);d=ImageDraw.Draw(im)
    for x in range(math.floor((min(a[0],b[0])-20)/256),math.floor((max(a[0],b[0])+20)/256)+1):
        for z in range(math.floor((min(a[1],b[1])-20)/256),math.floor((max(a[1],b[1])+20)/256)+1):
            f=source/'world'/f'{x}_{z}.msh'
            if not f.exists():continue
            br=io.BytesIO(f.read_bytes());num=lambda:struct.unpack('<I',br.read(4))[0]
            num()
            for i in range(num()):
                key=br.read(num()).decode();n=num();cnt=num();ni=cnt&0x7fffffff
                pos=np.frombuffer(br.read(12*n),'<f4').reshape(-1,3)[:,[0,2]]
                br.seek(36*n,1);ix=np.frombuffer(br.read(ni*4),'<i4').reshape(-1,3)
                if cnt!=ni:br.seek(n*16,1)
                if key!='asphalt':continue
                loc=((pos-a)@np.array([v,u]).T+[0,width*.5])*18
                for t in loc[ix]:
                    d.polygon([tuple(q) for q in t],255)
    m=np.asarray(im)[10:-10,52:-52]
    print(f'{w:.1f}m strip, uncovered {np.count_nonzero(m==0)/324:.3f} m2 out of {m.size/324:.1f}m2')
r=json.loads((source/'region.json').read_text('utf8'))
air=r['air'][0][1]
verify(air[1],air[2],20)
verify(air[2],air[3],20)
verify([3104.6,2400.9],[2812.4,2258.3],10.2)
