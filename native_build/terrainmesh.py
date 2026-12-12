from meshkit import *
r=json.loads((DATA/'region.json').read_text());W,H=r['w'],r['h'];nx,nz=r['nx'],r['nz'];hei=np.fromfile(DATA/'height.bin','<f4').reshape(nz,nx)
def write_grid(path,xx,zz,hh,nn,indices,mat):
    pos=np.stack((xx,hh,zz),-1).reshape(-1,3).astype('<f4');uv=np.stack((xx/W,zz/H),-1).reshape(-1,2).astype('<f4');n=len(pos);k=mat.encode()
    nn=nn.reshape(-1,3);indices=indices.reshape(-1,3)
    if mat=='terrain' and xx.shape==(65,65):
        idx=np.arange(n).reshape(65,65)
        edge=np.r_[idx[0,:-1],idx[:-1,-1],idx[-1,:0:-1],idx[:0:-1,0]]
        other=np.roll(edge,-1);a=np.arange(len(edge))+n;b=np.roll(a,-1)
        pos=np.vstack([pos,pos[edge]-np.array([0.,34.,0.],'<f4')]);nn=np.vstack([nn,nn[edge]]);uv=np.vstack([uv,uv[edge]])
        # Each tile closes its border at the distant LOD seam.
        indices=np.vstack([indices,np.stack([edge,other,a],1),np.stack([a,other,b],1),np.stack([a,other,edge],1),np.stack([b,other,a],1)])
        n=len(pos)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('wb') as f:
        f.write(struct.pack('<III',0x4d485344,1,len(k))+k+struct.pack('<II',n,indices.size))
        for a in [pos,nn.reshape(-1,3).astype('<f4'),uv,np.ones((n,4),'<f4'),indices.reshape(-1).astype('<i4')]:f.write(a.tobytes())
def gridNormals(h,dx,dz):
    z,x=np.gradient(h,dz,dx);n=np.stack((-x,np.ones_like(x),-z),-1);return n/np.linalg.norm(n,axis=2)[:,:,None]
def ind(c,r):
    a=(np.arange(r-1)[:,None]*c+np.arange(c-1)[None,:]);return np.stack([a,a+1,a+c,a+1,a+1+c,a+c],-1)
normals=gridNormals(hei,W/(nx-1),H/(nz-1))
for iz in range((nz-1)//64):
    for ix in range((nx-1)//64):
        for step in [1,4]:
            xs=np.arange(ix*64,ix*64+65,step);zs=np.arange(iz*64,iz*64+65,step);xx,zz=np.meshgrid(xs*W/(nx-1),zs*H/(nz-1));h=hei[np.ix_(zs,xs)];nn=normals[np.ix_(zs,xs)]
            write_grid(DATA/f'terrain/{ix}.{iz}.{step}.msh',xx,zz,h,nn,ind(len(xs),len(zs)),'terrain')
a=np.fromfile(DATA/'horizon.bin','<f4').reshape(r['hz'],r['hx']);far=r['far'];xx,zz=np.meshgrid(np.linspace(far['x'],far['x']+far['w'],r['hx']),np.linspace(far['z'],far['z']+far['h'],r['hz']))
# Overlap outer terrain beneath the detailed mesh, blending the elevation at the join.
edge=np.maximum.reduce([-xx,xx-W,-zz,zz-H]);x=np.clip(xx/W*(nx-1),0,nx-1).astype(int);z=np.clip(zz/H*(nz-1),0,nz-1).astype(int)
k=np.clip(edge/240,0,1);a=a*k+hei[z,x]*(1-k)-np.clip(1-edge/120,0,1)*2
nn=gridNormals(a,far['w']/(r['hx']-1),far['h']/(r['hz']-1));inds=ind(r['hx'],r['hz']);inds=inds[(xx[:-1,:-1]<140)|(xx[:-1,:-1]>W-270)|(zz[:-1,:-1]<145)|(zz[:-1,:-1]>H-270)]
write_grid(DATA/'horizon.msh',xx,zz,a,nn,inds,'terrain')
print('terrain baked',nx*nz)
