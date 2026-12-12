"""Surface-of-revolution, tapered loft and garment details for the Darrington cast."""
from meshkit import *
from math import cos,sin,pi,tau
DARK='#252626'
OLIVE='#595c49'
EDGE='#99845d'
def unit(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-10)
def signed(v,power):return np.sign(v)*np.abs(v)**power
def turn(x=0,y=0,z=0):
    sx,cx=sin(x),cos(x);sy,cy=sin(y),cos(y);sz,cz=sin(z),cos(z)
    return np.array([[cy*cz,-cy*sz,sy],[cx*sz+sx*sy*cz,cx*cz-sx*sy*sz,-sx*cy],[sx*sz-cx*sy*cz,sx*cz+cx*sy*sz,cx*cy]])
eye=np.eye(3)
def ell(m,mat,c,size,col,r=eye,pow=.87,steps=12,wave=0.):
    u=steps;v=max(4,int(u*.56))
    a,b=np.meshgrid(np.linspace(0,tau,u+1),np.linspace(-pi*.5,pi*.5,v+1))
    a=np.stack((np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)),-1)
    n=unit(signed(a,2-pow)/np.maximum(.00001,np.array(size)))
    p=signed(a,pow)*np.array(size)*.5
    if wave:p*=1+(wave*np.sin(p[...,0]*199+p[...,1]*171)*np.sin(p[...,2]*201))[...,None]
    p=p@r.T+np.array(c);n=n@r.T
    grid(m,mat,p,n,col)
def grid(m,mat,p,n,col,swap=False):
    h,w=p.shape[:2]
    k=(np.arange(h-1)[:,None]*w+np.arange(w-1)[None,:]).reshape(-1)
    idx=np.stack([k,k+w,k+1,k+1,k+w,k+w+1],1).reshape(-1,3)
    s,t=np.meshgrid(np.linspace(.0,.67,w),np.linspace(.0,.49,h))
    uv=np.stack([s,t],-1)
    c=np.array(rgba(col))
    if c.ndim==1:c=np.tile(c,(h*w,1))
    m.array(mat,p.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),c.reshape(-1,4),idx[:,::-1] if swap else idx)
def pipe(m,mat,pts,radii,col,res=8,aspect=1.,ref=None):
    pts=np.array(pts,float)
    a=np.linspace(0,tau,res+1)
    tang=unit(np.gradient(pts,axis=0))
    if ref is None:ref=[1.,0.,0.] if abs(tang[0,0])<.86 else [0.,0.,1.]
    xs=[];zs=[]
    for d in tang:
        x=norm(ref-np.dot(d,ref)*d);xs.append(x);zs.append(np.cross(x,d));ref=x
    n=np.array(xs)[:,None,:]*np.sin(a)[None,:,None]+np.array(zs)[:,None,:]*np.cos(a)[None,:,None]*aspect
    p=pts[:,None,:]+n*np.asarray(radii).reshape(-1,1,1)
    n=unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
    grid(m,mat,p,n,col)
def cord(m,mat,line,w,col,res=6):
    pipe(m,mat,line,[w]*len(line),col,res)
def sleeve(m,s,infected):
    # Wrist origin, positive Z runs towards the elbow.
    mat='canvas' if not infected else 'leather'
    pts=[(0,0,t) for t in [-.005,.003,.008,.019,.023,.036,.041,.066,.101,.103,.117,.124,.126,.144,.169,.181,.191,.214,.253,.307,.379]]
    pipe(m,mat,pts,[.026,.036,.04,.04,.036,.037,.046,.048,.047,.052,.054,.049,.051,.057,.061,.063,.059,.064,.068,.078,.082], '#646956' if not infected else '#644a34',20)
    for z in [.005,.027,.042,.048,.054]:
        pipe(m,'leather',[(0,0,z),(0,0,z+.0025)],[.041 if z<.04 else .048]*2,'#272929',18)
    if infected:
        for i in range(5):
            a=i*1.16;x=.048*cos(a);y=.048*sin(a)
            pipe(m,'leather',[(x,y,.10),(x*1.21,y*1.21,.121),(x*1.56,y*1.56,.17)], [.019,.012,.001],['#673627','#a75e2f','#80462e'][i%3])
        for j in range(4):
            a=j*1.97
            cord(m,'trim',[(cos(a+i*.1)*(.036+.0013*i),sin(a+i*.1)*(.036+.0013*i),i*.007) for i in range(18)],.0028,'#9e7161')
    elif s<0:
        pipe(m,'leather',[(0,0,.047),(0,0,.051),(0,0,.076),(0,0,.08)],[.047,.052,.053,.047],DARK,32)
        for z in [.049,.078]:pipe(m,'trim',[(0,0,z),(0,0,z+.0015)],[.053,.053],EDGE,32)
        for h,w,k in [(.048,.025,'#464b42'),(.056,.022,'#9c957e'),(.059,.020,'#152426')]:
            m.post(0,h,.064,w,.004,'metal',k,32)
        for i in range(12):
            a=i*pi/6
            m.beam((.018*sin(a),.064,.064+.018*cos(a)),(.014*sin(a),.064,.064+.014*cos(a)),.0013,.0009,'trim','#ebe8ca')
        m.beam((0,.064,.064),(.012,.064,.057),.0017,.0009,'trim','#f1f0cb')
        m.beam((0,.064,.064),(-.007,.064,.053),.001,.001,'trim','#d48537')
def hand(m,s,infection=False,curl=False,quality=1):
    # A common topology for the extended hand and the curled morph target.
    skin='leather' if infection else 'canvas'
    dark='#432c24' if infection else '#252821'
    main='#a39678' if infection else '#645f4b'
    count=14 if quality else 8
    ell(m,skin,(0,0,-.039),(.094,.046,.114),main,pow=.72,steps=count+4,wave=.027)
    ell(m,skin,(0,-.001,.003),(.073,.052,.061),dark,pow=.68,steps=count)
    if not infection:
        ell(m,'leather',(0,.019,-.052),(.079,.021,.064),'#353731',turn(.07),.62,count)
        ell(m,'leather',(0,.026,-.073),(.076,.017,.025),'#302f27',pow=.72,steps=count)
        for i in range(4):ell(m,'trim',((i-1.5)*.018,.032,-.072),(.014,.009,.016),'#57564a',pow=.65,steps=8)
        cord(m,'canvas',[(-.034,.021,-.029),(-.02,.028,-.055),(0,.029,-.059),(.02,.028,-.055),(.034,.021,-.029)],.0016,'#a19672')
        for i in range(5):
            m.box(.0,.031,-.028+i*.0031,.036-i*.004,.002,.0015,'trim','#918164')
    for i in range(5):
        thumb=i==4
        base=np.array([s*(i-1.5)*.0215,0,-.078+(.006 if i==3 else 0.)]) if not thumb else np.array([-s*.029,-.007,-.025])
        length=[.081,.088,.081,.066,.068][i]*(1.46 if infection else 1.)
        bend=([.14,.93,1.39] if i==0 else [.44,1.64,2.56]) if curl else [.045,.18,.36]
        if infection:bend=([.38,1.32,1.98] if curl else [-.31,.26,1.14])
        if thumb:bend=([.57,.73,.68] if curl else [.19,.22,.31])
        path=[base]
        for j in range(3):
            a=bend[j];l=[.441,.319,.24][j]*length
            spread=(i-1.45)*(.021 if curl else .236 if infection else .121)
            if thumb:spread=([-.23,.96,1.34] if curl else [-.77,-.53,-.39])[j]
            step=np.array([s*sin(spread)*cos(a),-sin(a),-cos(spread)*cos(a)])*l
            path.append(path[-1]+step)
        r=.0122 if thumb else .0101 if i==3 else .011
        if infection:r*=.84
        spline=[path[0]];width=[r*1.22]
        for j in range(3):
            rr=r*(1.-.088*j)
            for u,w in [(.14,1.04),(.67,.941),(.81,1.025),(1.,1.02 if j<2 else .60)]:
                spline.append((1-u)*path[j]+u*path[j+1]);width.append(rr*w)
        spline.append(path[-1]+step*.18);width.append(.00007)
        pipe(m,skin,spline,width,main if infection else dark,count)
        for j in [1,2]:
            k=path[j]
            if infection:
                ell(m,'leather',k,(r*2.42,r*2.28,r*2.42),'#784636',steps=8)
            else:
                v=norm(path[j]-path[j-1])
                ell(m,'leather',k-np.array([0,-v[2],v[1]])*-.004,(r*2.16,r*1.87,r*2.08),'#5e5847',steps=8)
        if infection:
            pipe(m,'trim',[path[3],path[3]+step*.42,path[3]+step*.71+[0,-.015,0]],[r*.79,r*.54,.00012],'#432c29',8)
            cord(m,'trim',[(.011*s*(i-1.5),.024,-.01),(.015*s*(i-1.5),.023,-.046),path[0]+[0,.013,0]],.0028,'#775048')
        if not infection and not thumb:
            ell(m,'leather',base+np.array([0,.009,-.006]),(.019,.014,.028),'#726b50',steps=8)
def prop():
    # One original, nonfunctional, fictional field prop. No real-world internals.
    m=Mesh()
    for c,size,col,power in [
        ((0,-.045,.001),(.052,.134,.071),'#252c2d',.38),
        ((0,-.013,-.055),(.064,.04,.197),'#333c3a',.31),
        ((0,.015,-.055),(.055,.042,.225),'#434946',.22),
        ((0,.012,.052),(.051,.043,.019),'#242a2a',.48)]:
        ell(m,'metal',c,size,col,pow=power,steps=20)
    for s in [-1,1]:
        ell(m,'leather',(.023*s,-.059,.003),(.012,.086,.058),'#454837',pow=.45,steps=14)
        ell(m,'trim',(.026*s,.016,-.081),(.005,.022,.121),'#75603d',pow=.46,steps=16)
        for j in range(7):
            m.box(.026*s,.014,.037-.006*j,.003,.026,.003,'trim','#292e2d')
        for j in range(3):
            m.box(.018*s,.032,.04-j*.017,.004,.011,.013,'trim','#232e30')
        m.box(.016*s,.037,.042,.013,.014,.022,'trim','#191e1f')
        m.box(.017*s,.039,.054,.003,.003,.003,'lamp','#b8d095')
        for z in [.024,-.115]:
            ell(m,'metal',(.03*s,-.009,z),(.006,.007,.007),'#949383',steps=10)
    m.box(0,.012,.063,.036,.022,.004,'trim','#181b1a')
    m.box(0,.015,.065,.023,.003,.002,'metal','#93794f')
    for j in range(5):m.box(.008-j*.004,.008,.066,.002,.003,.002,'trim','#a2aa9b')
    m.box(0,.035,-.157,.008,.014,.011,'trim','#242925')
    m.box(0,.039,-.151,.003,.005,.002,'lamp','#f8c984')
    m.save(MODELS/'field_prop.msh')
    m=Mesh()
    ell(m,'metal',(0,0,0),(.055,.097,.05),'#383d39',pow=.32,steps=16)
    for i in range(3):m.box(0,.021-.009*i,.025,.021,.004,.004,'trim','#ce9348')
    m.save(MODELS/'supply_cell.msh')
if __name__=='__main__':
    prop()
    for s,side in [(-1,'l'),(1,'r')]:
        for z in [False,True]:
            key=('blight_' if z else 'patrol_')+side
            m=Mesh();sleeve(m,s,z);m.save(MODELS/(key+'_sleeve.msh'))
            for flex in [False,True]:
                m=Mesh();hand(m,s,z,flex)
                m.save(MODELS/(key+('_curl' if flex else '_open')+'.msh'))
