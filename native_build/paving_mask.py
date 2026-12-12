from meshkit import *
from PIL import ImageDraw
r=json.loads((DATA/'region.json').read_text('utf8'));im=Image.open(DATA/'plantable.png').convert('L');d=ImageDraw.Draw(im);sx=im.width/r['w'];sz=im.height/r['h']
def pix(p):return (p[0]*sx,p[1]*sz)
for name,kind,width,line in r['roads']:
    if kind in ['service','path']:continue
    for a,b in zip(line,line[1:]):
        x=(a[0]+b[0])*.5;z=(a[1]+b[1])*.5
        if 2900<x-r['ox']<3690 and 1680<z-r['oz']<2160:d.line([pix(a),pix(b)],width=max(2,round((width+7.5)*sx)),fill=0)
for l in r['lots']:
    if l.get('preset') not in ['cafe','supply','garage','lodge']:continue
    s,c=math.sin(l['yaw']),math.cos(l['yaw']);front=np.array([l['x'],l['z']])+np.array([s,c])*l['d']/2
    u=np.array([c,-s]);v=np.array([s,c]);d.polygon([pix(front+u*(l['w']+2.4)*a+v*6.2*b) for a,b in [(-.5,0),(.5,0),(.5,1),(-.5,1)]],fill=0)
    if l['preset'] in ['cafe','supply','garage']:d.polygon([pix(front+u*(l['w']+6.8)*a+v*b) for a,b in [(-.5,2.5),(.5,2.5),(.5,12.3),(-.5,12.3)]],fill=0)
im.save(DATA/'plantable.png')
