"""Authored world-space layers. Store the resulting motion as local rotations in GLB."""
from rig import *
from math import sin,cos,pi
feral={'Spasm':3.74,'Stalk':.94,'Rush':.626,'Rake':.47,'Huddle':2.46,'Prowl':.68,
       'Coil':2.7,'Skitter':.95,'Bound':.73,'Catch':.32,'Fold':1.}
human={k:d for k,d in clips.items() if k not in ['Hunt','Lurch','Bite']}
human['Fold']=1.
def world(name,t):
    o,q=pose(name,t)
    r=[]
    for i,(x,y,z,w) in enumerate(q):
        a=np.eye(3)+2*np.array([[-y*y-z*z,x*y-w*z,x*z+w*y],[x*y+w*z,-x*x-z*z,y*z-w*x],[x*z-w*y,y*z+w*x,-x*x-y*y]])
        r.append(a if not i else r[parents[i]]@a)
    return o,r

def local(o,r):
    return o,np.array([quaternion(a if not i else r[parents[i]].T@a) for i,a in enumerate(r)])

def feral_motion(name,t):
    source=dict(zip(feral,('Idle','Walk','Run','Bite','Crouch','Creep','Prone','Crawl','Leap','Recover')))
    o,r=world(source[name],t)
    a=t*2*pi
    twitch=sin(3*a+.5)*max(0.,cos(2*a-.41))**6
    slump={'Spasm':.61,'Stalk':.52,'Rush':.39,'Huddle':.41,'Prowl':.39,'Bound':.28,'Catch':.26,'Rake':.21}.get(name,.07)
    reach=sin(pi*min(1.,t*1.3))**2 if name=='Rake' else 0.
    lurch=sin(a-.48)
    if name in ['Stalk','Rush']:
        o[0]+=.042*lurch
        r[2]=r[2]@Y(.23*sin(a-.47))
    if name=='Spasm':
        o[1]-=.032+.017*sin(2*a)
        for j in [5,13]:
            r[j]=X(.298+.068*sin(2*a))
            r[j+1]=X(-.31-.065*sin(2*a))
    if name=='Rake':
        o[2]+=.078*sin(a)-.082*reach
    r[1]=r[1]@X(-slump*.62+.034*sin(2*a))@Z(.073+.047*lurch)
    r[2]=r[2]@X(-slump+.046*sin(2*a+.75))@Z(.134+.082*lurch)@Y(.125*sin(a+.5)+.43*reach)
    r[3]=r[3]@X(-slump*.37)@Z(-.114-.09*twitch)
    r[4]=r[4]@Z(-.25+.127*lurch+.267*twitch)@Y(-.103+.25*sin(a+.83)+.12*twitch)@X(-.12+.071*sin(2*a))
    for s,j in [(-1,5),(1,13)]:
        r[j+4]=r[2]@Y(.17*s)@Z(-.11*s)
        if name in ['Coil','Skitter']:
            r[j+5]=r[j+5]@Z(.084*s)
            r[j+6]=r[j+6]@Y(-.123*s)
            r[j+7]=r[j+6]@X(-.28+.223*sin(a)*s)
            continue
        swing=s*sin(a+.4*s)
        run=name in ['Rush','Bound','Prowl']
        raised=s<0
        upper=(.51 if raised else .061)+(.89 if run else .25)*swing
        fore=upper+(.61 if raised else .31)+.25*cos(a+.76)*s
        if name in ('Huddle','Prowl'):upper+=.65;fore+=.77
        if name=='Rake':
            upper+=reach*(1.46 if raised else .94)-.46*sin(a)
            fore+=reach*(.81 if raised else 1.26)
        if name=='Bound':upper+=.77*sin(pi*t);fore+=.66*sin(pi*t)
        r[j+5]=Y(.14*s)@X(upper)@Z(s*(.418+.18*sin(a-.44)+.32*reach))
        r[j+6]=Y(s*(.34+.26*swing+.38*reach))@X(fore)@Z(-s*.14)
        r[j+7]=r[j+6]@X(-.371+.21*cos(a-.412)+.076*twitch)@Y(-.24*s)
    return o,r

def folded(t,mutant):
    def get(i):
        return feral_motion(['Spasm','Huddle','Coil'][i],0.) if mutant else world(['Idle','Crouch','Prone'][i],0.)
    # Change direction at any point by sampling the same path backwards.
    x=2*t
    o,r=get(0 if x<1. else 1)
    p,b=get(1 if x<1. else 2)
    x=min(1.,x if x<1. else x-1.)
    def ramp(lo,hi):
        u=max(0.,min(1.,(x-lo)/(hi-lo)))
        return u*u*(3-2*u)
    u=ramp(0,1)
    bend=sin(pi*x)**2
    if t>=.5:
        # Lead leg takes the weight. Lag the rear foot until the chest is down.
        knee=[v.copy() for v in r]
        knee[0]=X(-.81);knee[1]=X(-1.21);knee[2]=X(-1.48)@Z(-.16);knee[3]=X(-.97);knee[4]=X(-.23)
        for s,j in [(-1,5),(1,13)]:
            knee[j]=X(-.49 if s<0 else -.71)@Z(s*.25)
            knee[j+1]=X(-1.71);knee[j+2]=X(-1.328);knee[j+3]=X(-.32)
            knee[j+4]=knee[2]
            knee[j+5]=X(.17 if s<0 else .64)@Z(s*.43)
            knee[j+6]=X(.54 if s<0 else 1.36)@Z(-s*.15)
            knee[j+7]=X(1.43)
        for j in range(len(r)):
            mid=.50 if j in range(5,9) else .455 if j>=9 else .55
            r[j]=mix(r[j],knee[j],ramp(0,mid)) if x<mid else mix(knee[j],b[j],ramp(mid,1))
        o=o*(1-u)+p*u+np.array([-.051,-.092,.036])*bend
    else:
        r=[mix(a,c,u) for a,c in zip(r,b)]
        r[2]=r[2]@X(-.118*bend)
        o=o*(1-u)+p*u
    pos=[np.zeros(3)]
    for i in range(1,len(r)):
        parent=parents[i]
        pos.append(pos[parent]+r[parent]@(xyz[i]-xyz[parent]))
    h=[]
    for j in [5,13]:
        h.extend([pos[j+1][1]-.081,(pos[j+2]+r[j+2]@[0,-.074,.062])[1],(pos[j+3]+r[j+3]@[0,-.038,-.079])[1]])
    o[1]=max(o[1],-min(h))
    return local(o,r)
def sample(name,t,variant):
    if name=='Fold':return folded(t,variant=='infected')
    if variant=='infected':return local(*feral_motion(name,t))
    return pose(name,t)
