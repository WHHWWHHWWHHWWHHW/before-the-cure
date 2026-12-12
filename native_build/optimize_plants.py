"""Vertex clustering preserves each surface and its UV chart. Create distance meshes from the scanned originals."""
from meshkit import *
def read_mesh(p):
    raw=p.read_bytes();ns=struct.unpack_from('<I',raw,4)[0];off=8;surfs=[]
    for _ in range(ns):
        k=struct.unpack_from('<I',raw,off)[0];off+=4;key=raw[off:off+k].decode();off+=k;n,tag=struct.unpack_from('<II',raw,off);off+=8;ni=tag&0x7fffffff
        arrays=[]
        for size in [3,3,2,4]:
            arrays.append(np.frombuffer(raw,'<f4',n*size,off).reshape(n,size));off+=n*size*4
        ix=np.frombuffer(raw,'<i4',ni,off).reshape(-1,3);off+=ni*4+(n*16 if tag>>31 else 0)
        surfs.append((key,*arrays,ix))
    return surfs
def simplify(surface,step,uv_seams):
    key,p,n,uv,c,ix=surface
    cell=np.floor(p/step).astype('i4');uv_group=(np.floor(uv*uv_seams).astype('i4') if uv_seams>0 else np.zeros((len(uv),1),'i4'))
    group=np.column_stack([cell,uv_group]);_,inv=np.unique(group,axis=0,return_inverse=True);inv=inv.ravel()
    count=np.bincount(inv).astype('f4');ii=inv[ix];ok=(ii[:,0]!=ii[:,1])&(ii[:,0]!=ii[:,2])&(ii[:,1]!=ii[:,2]);ii=ii[ok]
    _,unique=np.unique(np.sort(ii,axis=1),axis=0,return_index=True);ii=ii[unique]
    ids,ii=np.unique(ii,return_inverse=True)
    def average(q):
        return np.column_stack([np.bincount(inv,weights=a)/count for a in q.T])[ids].astype('f4')
    normal=average(n);normal/=np.maximum(.0001,np.linalg.norm(normal,axis=1,keepdims=True))
    return (key,average(p),normal,average(uv),average(c),ii.reshape(-1,3))
specs={'boulder_01':[(.070,6),(.158,3)],'tree_stump_02':[(.066,5),(.15,2)],'fern_02':[(.124,4),(.27,2)],'shrub_03':[(.072,4),(.126,2)]}
for key,steps in specs.items():
    original=read_mesh(MODELS/(key+'.msh'))
    for level,(step,uv) in zip(['mid','far'],steps):
        m=Mesh()
        for part in original:
            reduced=simplify(part,step,uv)
            if len(reduced[-1]):m.array(*reduced)
        m.save(MODELS/(key+'_'+level+'.msh'))
        print(key,level,sum(len(row[4])//3 for row in m.s.values()))
