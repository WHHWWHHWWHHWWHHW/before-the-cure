"""Retarget captured motion to a rest-pose rig, including shoulders, spine, hands and toes."""
from motion import *
N=['Pelvis','Spine','Chest','Neck','Head']
parents=[-1,0,1,2,3]
xyz=[[0,.84,.019],[0,.925,.02],[0,1.111,.025],[0,1.354,.017],[0,1.45,.006]]
for sign,side in [(-1,'Left'),(1,'Right')]:
    i=len(N);N.extend(side+name for name in ('Thigh','Shin','Ankle','Toe','Shoulder','Arm','Forearm','Hand'))
    parents.extend([0,i,i+1,i+2,2,i+4,i+5,i+6])
    xyz.extend([(sign*.106,.82,.022),(sign*.142,.433,.007),(sign*.176,.078,.016),(sign*.18,.04,-.082),(sign*.086,1.293,.027),(sign*.19,1.297,.034),(sign*.237,1.05,.069),(sign*.222,.826,.009)])
xyz=np.array(xyz)
X,Y,Z=[lambda t,i=i:rot(i,t) for i in range(3)]
def skin(p,ix):
    ids=segments(False);limbs=ids[abs(p[:,0])>.211];coat=int(np.bincount(limbs).argmax())
    # Separate the sleeves from the jacket hem by connectivity below the armpits.
    groups={};adj=[set() for _ in p]
    for i,v in enumerate(p):
        k=tuple(v.round(5));q=groups.setdefault(k,i);adj[q].add(i);adj[i].add(q)
    for tri in ix.reshape(-1,3):
        for v in tri:adj[v].update(tri)
    sleeve=set(np.where((ids==coat)&(np.abs(p[:,0])>.235)&(p[:,1]<1.04))[0]);queue=list(sleeve)
    while queue:
        i=queue.pop()
        for v in adj[i]:
            if v not in sleeve and p[v,1]<1.176 and abs(p[v,0])>.121:
                sleeve.add(v);queue.append(v)
    joints=np.zeros((len(p),4),'u2');weights=np.zeros((len(p),4),'f4')
    def smooth(lo,hi,x):
        t=max(0.,min(1.,(x-lo)/(hi-lo)));return t*t*(3.-2*t)
    def chain(row,y):
        n=row[0]
        for hh,r,nn in row[1:]:
            if y<=hh+r:
                f=smooth(hh-r,hh+r,y);return {n:1.-f,nn:f}
            n=nn
        return {n:1.}
    for i,(x,y,z) in enumerate(p):
        j=5 if x<0 else 13
        if ids[i] in (1209,1625):
            infl={j+7:1.}
        elif ids[i] in (3025,3443,3716,3944) or y<.68:
            if y<.106:
                f=smooth(.065,.115,-z);infl={j+2:1.-f,j+3:f}
            else:infl=chain([j+2,(.126,.056,j+1),(.431,.096,j),(.814,.108,0)],y)
        elif i in sleeve or (ids[i]==coat and y>=1.175 and abs(x)>.119):
            core=smooth(.119,.212,abs(x))*smooth(1.403,1.285,y) if i not in sleeve else 1.
            infl=chain([j+7,(.853,.039,j+6),(1.056,.079,j+5),(1.321,.068,j+4)],y)
            infl={k:v*core for k,v in infl.items()};infl[2]=1.-core
        else:
            infl=chain([0,(.922,.119,1),(1.126,.126,2),(1.364,.066,3),(1.436,.049,4)],y)
        for col,(k,w) in enumerate(infl.items()):joints[i,col]=k;weights[i,col]=w
    return joints,weights
def quaternion(R):
    # stable symmetric eigensolve for a proper rotation
    a,b,c,d,e,f,g,h,i=R.ravel()
    K=[[a-e-i,b+d,c+g,h-f],[b+d,e-a-i,f+h,c-g],[c+g,h+f,i-a-e,d-b],[h-f,c-g,d-b,a+e+i]]
    q=np.linalg.eigh(np.array(K))[1][:,-1]
    return q if q[3]>0 else -q
def align(a,b):
    u=norm(a);v=norm(b);x,y,z=np.cross(u,v);k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+k+k@k/max(.0001,1+u@v)
def mix(A,B,t):
    a,b=quaternion(A),quaternion(B)
    q=norm(a*(1-t)+b*(t if np.dot(a,b)>=0 else -t))
    x,y,z,w=q
    return np.eye(3)+2*np.array([[-y*y-z*z,x*y-w*z,x*z+w*y],[x*y+w*z,-x*x-z*z,y*z-w*x],[x*z-w*y,y*z+w*x,-x*x-y*y]])
def loop_data(file,a,b):
    raw=read(file);out={}
    for k,v in raw.items():
        if k=='angles':continue
        pts=v[a:b+1]-raw['Hips'][a:b+1]
        if k=='Hips':
            pts=raw[k][a:b+1].copy()
            pts[:,0]-=np.linspace(pts[0,0],pts[-1,0],len(pts));pts[:,0]-=pts[:,0].mean()
            pts[:,1]-=pts[:,1].mean();pts[:,2]-=np.linspace(pts[0,2],pts[-1,2],len(pts))
        pts=pts-np.linspace(-.5,.5,len(pts))[:,None]*(pts[-1]-pts[0])
        pts=pts[:-1];out[k]=sum(np.roll(pts,s,axis=0) for s in [-2,-1,0,1,2])/5
    def sample(t):
        n=(t%1.)*(b-a);f=n%1;idx=int(n)%(b-a)
        return {k:v[idx]*(1.-f)+v[(idx+1)%(b-a)]*f for k,v in out.items()}
    return sample
walk=loop_data('07_01',129,255)
jog=loop_data('16_35',46,143)
run=loop_data('09_01',34,123)
clips={'Idle':3.8,'Walk':1.03,'Jog':.737,'Run':.631,'Crouch':2.66,'Creep':.82,'Prone':3.08,'Crawl':1.37,'Lurch':2.05,'Hunt':.7,'Bite':.46,'Guard':2.71,'Strafe':.78,'Reverse':.93,'SlideLeft':.81,'SlideRight':.81,'Leap':.73,'Recover':.31,'PivotLeft':.47,'PivotRight':.47}
def pose(name,t):
    a=t*math.tau;sn,cs=math.sin,math.cos
    R=np.tile(np.eye(3),(len(N),1,1))
    offset=np.zeros(3);height=.84;side_shift=0
    crawl=name in ['Prone','Crawl']
    crouch=name in ['Crouch','Creep']
    attack=name=='Bite'
    aiming=name in ('Guard','Strafe','SlideLeft','SlideRight','Reverse')
    moving=name in ('Walk','Jog','Run','Hunt','Reverse','Strafe','SlideLeft','SlideRight')
    fast=name in ('Run','Hunt')
    sideways=name in ('SlideLeft','SlideRight')
    d=1 if name=='SlideRight' else -1
    if moving:
        source=run if fast else walk if name in ('Walk','Reverse','SlideLeft','SlideRight') else jog
        F=source(-t if name=='Reverse' else t)
        pelvis=F['RightUpLeg']-F['LeftUpLeg'];chest=F['RightArm']-F['LeftArm']
        lean=F['Neck1']-.5*(F['RightUpLeg']+F['LeftUpLeg'])
        yaw=-math.atan2(pelvis[2],pelvis[0]);tilt=math.atan2(pelvis[1],pelvis[0])
        yaw2=-math.atan2(chest[2],chest[0]);tilt2=math.atan2(chest[1],chest[0])
        pitch=np.clip(math.atan2(lean[2],lean[1]),-.36,.04)
        pitch-=.065 if fast else .032
        if name=='Hunt':pitch-=.16
        R[0]=Y(yaw*.84)@Z(tilt*.8)
        R[1]=Y((yaw+yaw2)*.46)@Z((tilt+tilt2)*.44)@X(pitch*.66)
        R[2]=Y(yaw2*(.37 if aiming else 1.0))@Z(tilt2*.86)@X(pitch)
        R[3]=Y(yaw2*.5)@X(pitch*.5);R[4]=Y(yaw2*.23)@Z(tilt2*.28)@X(pitch*.12)
        offset=F['Hips']*np.array([.91,1.,.53])
        if sideways:offset=Y(-d*1.57)@offset
    else:
        breath=sn(a-.4);transfer=sn(a+.64)
        offset[0]=.014*transfer;offset[2]=.008*cs(a)
        R[0]=Y(.038*transfer)@Z(.019*sn(a));R[1]=X(-.042+.026*breath)@Y(-.016*transfer)
        R[2]=X(-.046+.041*breath)@Y(-.063*transfer)@Z(-.025*sn(a))
        R[3]=Y(-.051*transfer)@X(.039*breath);R[4]=Y(-.134*transfer)@X(.037*sn(a+.9))
        if name=='Lurch':
            R[1]=X(-.175+.048*sn(2*a));R[2]=X(-.31+.059*sn(2*a))@Z(-.08*cs(a))
            R[4]=Z(.2+.072*sn(a))@Y(.33*sn(a))@X(-.13)
        if attack:
            lunge=sn(t*math.pi)**2
            offset[2]=-.207*lunge
            R[1]=X(-.17-.16*lunge);R[2]=X(-.24-.26*lunge)@Y(.20*sn(a))
            R[4]=X(-.12-.23*sn(a-.3))@Z(.16*sn(a+.1))
        if crouch:
            R[1]=X(-.33);R[2]=X(-.41)@Y(.115*sn(a));R[4]=X(-.026);offset[2]=.113
        if crawl:
            R[0]=X(-1.56)@Z(.05*sn(a));R[1]=X(-1.46)
            R[2]=X(-1.38)@Z(.103*sn(a));R[3]=X(-1.16);R[4]=X(-.622+.045*cs(a))
        if name=='Leap':R[1]=X(-.14);R[2]=X(-.22)
        if name=='Recover':R[1]=X(-.21);R[2]=X(-.238*sn(math.pi*t)-.08)
    for side,j,sign in [('Left',5,-1),('Right',13,1)]:
        s=sign*sn(a);c=sign*cs(a)
        if moving:
            thigh=F[side+'Leg']-F[side+'UpLeg'];shin=F[side+'Foot']-F[side+'Leg']
            toe=F[side+'ToeBase']-F[side+'Foot']
            upper=F[side+'ForeArm']-F[side+'Arm'];fore=F[side+'Hand']-F[side+'ForeArm']
            if sideways:
                for v in [thigh,shin]:
                    v[0]=-d*v[2]*.83+sign*.026;v[2]=-.073 if v is thigh else .073
            if fast:thigh[2]*=1.32;shin[2]*=1.22
            R[j]=align(xyz[j+1]-xyz[j],thigh)
            R[j+1]=align(xyz[j+2]-xyz[j+1],shin)
            roll=math.atan2(toe[1],-toe[2])+.242
            R[j+2]=X(roll*.36 if sideways else roll)@Y(-sign*.068)
            R[j+3]=X(roll*(.24 if roll<0 else .81))
            R[j+4]=mix(R[2],Y(yaw2*.77)@Z(tilt2),.41)
            upper[0]=sign*max(.035,min(.094,upper[0]*sign))
            R[j+5]=align(xyz[j+6]-xyz[j+5],upper)
            R[j+6]=align(xyz[j+7]-xyz[j+6],fore)
            R[j+7]=R[j+6]@X(.08*cs(a+sign))
        else:
            R[j]=X(.081+.052*sign+.034*s)@Z(-.035*sn(a))
            R[j+1]=X(-.083+.028*sign+.019*s)@Z(.046*sn(a))
            R[j+4]=R[2]@Z(sign*.034*sn(a+.18))
            R[j+5]=X(.046*sn(a+.42)+sign*.04)@Z(sign*.049)
            R[j+6]=X(.17+.068*sn(a-.33)+sign*.055)@Z(sign*.073)
            R[j+7]=R[j+6]@X(.07*cs(a))@Z(.045*s)
        if crouch:
            f=1. if name=='Creep' else .08
            # Pelvis to ankle IK. The loaded foot travels linearly backwards while the free knee lifts.
            phase=(t+(.5 if sign>0 else 0))%1.
            stride=phase/.55 if phase<=.55 else .5+.5*cs((phase-.55)/.45*math.pi)
            lift=max(0.,sn((phase-.55)*math.pi/.45))**2 if phase>.55 else 0.
            foot_z=.056+(.56*stride-.28)*f
            drop=.519-(.106*lift+.016*sn(2*a))*f
            flex=math.acos(np.clip(math.hypot(drop,foot_z)/.736,-1.,1.))
            tilt=math.atan2(foot_z,drop)
            R[j]=X(flex-tilt)@Z(sign*.119);R[j+1]=X(-flex-tilt)
            R[j+2]=X(-.31*lift*f);R[j+3]=X(.03*s)
            R[j+4]=R[2];R[j+5]=X(.321-.31*s*f)@Z(.128*sign)
            R[j+6]=X(1.12-.24*s*f);R[j+7]=R[j+6]
        if crawl:
            f=1. if name=='Crawl' else .07
            R[j]=Y(sign*(.09+.81*max(0.,s)*f))@X(-1.417+.082*s*f)
            R[j+1]=Y(-sign*(.12+.69*max(0.,s)*f))@X(-1.71-.25*max(0.,s)*f)
            R[j+2]=R[j+1];R[j+3]=R[j+1];R[j+4]=R[2]
            drive=sn(a+.45)*sign*f
            R[j+4]=R[2]@Y(.24*sign*drive)
            R[j+5]=X(.36-.63*drive)@Z(sign*.56)
            R[j+6]=X(1.45+s*.29*f)@Y(sign*(.38+.22*drive));R[j+7]=X(1.39)@Y(sign*.29)
        if name=='Leap':
            f=sn(math.pi*t)
            R[j]=X(.128+f*(.64+.35*sign));R[j+1]=X(-.15-f*(.76-.28*sign))
            R[j+2]=X(-.38*f);R[j+3]=R[j+2];R[j+5]=X(.37-sign*f*.67)@Z(sign*.28);R[j+6]=R[j+5]@X(.38);R[j+7]=R[j+6]
        if name=='Recover':
            f=sn(math.pi*t)
            R[j]=X(.15+.634*f);R[j+1]=X(-.133-.61*f)
            R[j+5]=X(.36*f)@Z(sign*.24*f);R[j+6]=R[j+5]@X(.4);R[j+7]=R[j+6]
        if name.startswith('Pivot'):
            u=(1 if name=='PivotRight' else -1)*sign
            f=max(0.,u*sn(a));R[j]=X(.1+.481*f);R[j+1]=X(-.1-.37*f);R[j+2]=Y(-u*.34*sn(a))
            R[1]=Y(.18*u*s);R[2]=Y(.24*u*s)
        if name in ['Hunt','Lurch','Bite']:
            wind=sn(a*2+.4*sign);snap=sn(math.pi*t)**2 if attack else 0.
            R[j+4]=R[2]@Y(-.11*sign)
            R[j+5]=X((.65 if name=='Lurch' else .945)+.31*c+.81*snap)@Z(sign*(.239+.108*wind))
            R[j+6]=X((1.01 if name=='Lurch' else 1.325)+.22*sign*sn(a+1.)+.49*snap)@Z(-sign*.192)
            R[j+7]=R[j+6]@X(-.29+.113*wind)
        if aiming:
            f=.03 if name=='Guard' else .081
            R[j+5]=X((1.18 if sign>0 else .76)+f*s)@Z(sign*.12)
            R[j+6]=Y(sign*(.36 if sign>0 else .66))@X((1.818 if sign>0 else 1.904)+f*c)
            R[j+7]=X(1.48+f*c)
    # Reconstruct each sole against the support plane. Preserve the airborne interval of a sprint.
    points=[np.zeros(3)]
    local=[]
    for i,parent in enumerate(parents):
        if i:points.append(points[parent]+R[parent]@(xyz[i]-xyz[parent]))
        local.append((R[parent].T@R[i]) if i else R[i])
    feet=[]
    for j in [5,13]:
        heel=points[j+2]+R[j+2]@[0,-.074,.062];toe=points[j+3]+R[j+3]@[0,-.038,-.079]
        feet.extend([heel[1],toe[1]])
    elevation=-min(feet)
    if moving:
        air=min(F['LeftFoot'][1],F['RightFoot'][1])
        if name in ['Run','Jog','Hunt','Strafe']:elevation+=max(.0,offset[1]-.002)*.73
    if crawl:elevation=.159+.009*cs(a*2);offset[0]=.034*sn(a);offset[2]=.041*cs(a*2)
    if name=='Leap':elevation=.809+.026*cs(a)
    offset[1]=elevation
    return offset,np.array([quaternion(m) for m in local])
