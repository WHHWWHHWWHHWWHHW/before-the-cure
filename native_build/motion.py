"""CMU BVH: sample source joint positions in a ground-aligned right/up/back frame."""
from meshkit import *
def rot(axis,t):
    t=np.array(t);r=np.tile(np.eye(3),(*t.shape,1,1))
    i=(axis+1)%3;j=(axis+2)%3;r[...,i,i]=r[...,j,j]=np.cos(t)
    r[...,i,j]=-np.sin(t);r[...,j,i]=np.sin(t);return r
def read(name):
    raw=(CACHE/'motion'/(name+'.bvh')).read_text()
    h,m=raw.split('MOTION')
    m=m.strip().splitlines()
    t=np.loadtxt(m[3:])
    stack=[];offsets={};parents={};idx=0;pos={};orientation={}
    for line in h.splitlines():
        s=line.split()
        if not s:continue
        if s[0] in ['ROOT','JOINT','End']:
            k=s[1] if s[0]!='End' else k+'End'
            parents[k]=stack[-1] if stack else None;stack.append(k)
        elif s[0]=='OFFSET':offsets[k]=np.array(s[1:],float)
        elif s[0]=='}':stack.pop()
        elif s[0]=='CHANNELS':
            par=parents[k]
            if par:pos[k]=pos[par]+orientation[par]@offsets[k];r=orientation[par]
            else:pos[k]=t[:,:3];idx+=3;r=np.eye(3)
            for a in s[-3:]:
                r=r@rot('XYZ'.index(a[0]),np.deg2rad(t[:,idx]));idx+=1
            orientation[k]=r
    speed=(pos['Hips'][-9]-pos['Hips'][9]);speed[1]=0
    back=-norm(speed);up=np.array([0,1,0]);right=np.cross(up,back)
    align=np.array([right,up,back]).T;scale=.765/(np.linalg.norm(offsets['LeftLeg'])+np.linalg.norm(offsets['LeftFoot']))
    P={k:v@align*scale for k,v in pos.items()}
    P['angles']=align.T@orientation['Hips']
    return P
def segments(show=True):
    j,attr=read_model(RESEARCH/'casual_jacket_standing.glb');pr=j['meshes'][0]['primitives'][0];p=attr(pr['attributes']['POSITION']);ix=attr(pr['indices']).reshape(-1,3)
    pp=list(range(len(p)))
    def root(i):
        while pp[i]!=i:i=pp[i]
        return i
    by_pos={}
    for i,pt in enumerate(p):
        k=tuple(pt.round(5))
        if k in by_pos:pp[i]=by_pos[k]
        else:by_pos[k]=i
    for a,b,c in ix:
        pp[root(a)]=root(b);pp[root(b)]=root(c)
    ids=np.array([root(i) for i in range(len(p))])
    for k,n in sorted(zip(*np.unique(ids,return_counts=True)),key=lambda v:-v[1])[:12]:
        q=p[ids==k]
        if show:print(k,n,q.min(0).round(2),q.max(0).round(2))
    return ids
if __name__=='__main__':
    segments()
    for name in ('07_01','09_01','16_08','16_35'):
        p=read(name);l=p['LeftFoot'];r=p['RightFoot'];q=(l-r)[:,2]
        peaks=1+np.where((q[:-2]<q[1:-1])&(q[2:]<q[1:-1]))[0];peaks=peaks[q[peaks]>.23]
        print(name,len(q),'m/s',round((p['Hips'][10,2]-p['Hips'][-10,2])*120/(len(q)-20),2),'peaks',peaks,'diff',q[peaks].round(2),'left min',l[:,1].min().round(2))
        if len(peaks):
            i=peaks[0];print('local',np.array([p[k][i]-p['Hips'][i] for k in ('LeftUpLeg','LeftLeg','LeftFoot','LeftToeBase','LeftArm','LeftForeArm','LeftHand','Neck1')]).round(2).flatten())
