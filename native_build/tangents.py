"""Bake tangent frames for PBR normal maps. The high index-count bit marks an optional float4 stream."""
from meshkit import *
mats=json.loads((DATA/'materials.json').read_text());tag=1<<31
paths=list(MODELS.glob('*.msh'))+list((DATA/'world').glob('*.msh'))
for file in paths:
    old=file.read_bytes();header,ns=struct.unpack_from('<II',old);out=bytearray(old[:8]);off=8;changed=False
    for si in range(ns):
        length=struct.unpack_from('<I',old,off)[0];start=off;off+=4;key=old[off:off+length].decode();off+=length
        n,ni=struct.unpack_from('<II',old,off);off+=8;had=bool(ni&tag);ni&=~tag
        begin=off;last=off+48*n+ni*4
        if had or not mats.get(key,{}).get('normal'):
            off=last+(16*n if had else 0);out.extend(old[start:off]);continue
        p=np.frombuffer(old,'<f4',3*n,begin).reshape(n,3);normal=np.frombuffer(old,'<f4',3*n,begin+12*n).reshape(n,3);uv=np.frombuffer(old,'<f4',2*n,begin+24*n).reshape(n,2)
        ix=np.frombuffer(old,'<i4',ni,begin+48*n).reshape(-1,3)
        a=p[ix[:,1]]-p[ix[:,0]];b=p[ix[:,2]]-p[ix[:,0]];u=uv[ix[:,1]]-uv[ix[:,0]];v=uv[ix[:,2]]-uv[ix[:,0]]
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0];inv=np.divide(1,det,out=np.zeros_like(det),where=np.abs(det)>1.e-8)[:,None]
        tan=(a*v[:,1,None]-b*u[:,1,None])*inv;bit=(b*u[:,0,None]-a*v[:,0,None])*inv
        tv=np.zeros((n,3),'f4');bv=np.zeros_like(tv)
        for i in range(3):np.add.at(tv,ix[:,i],tan);np.add.at(bv,ix[:,i],bit)
        tv-=normal*(tv*normal).sum(1)[:,None];l=np.linalg.norm(tv,axis=1);mask=l<1.e-6
        if mask.any():
            alt=np.cross(normal[mask],np.array([0,0,1]));alt[np.linalg.norm(alt,axis=1)<.015]=[1,0,0];tv[mask]=alt
        tv/=np.maximum(np.linalg.norm(tv,axis=1,keepdims=True),1.e-6)
        w=np.where((np.cross(normal,tv)*bv).sum(1)<0,-1.,1.)
        out.extend(old[start:begin-4]);out.extend(struct.pack('<I',ni|tag));out.extend(old[begin:last]);out.extend(np.column_stack([tv,w]).astype('<f4').tobytes())
        off=last;changed=True
    if changed:file.write_bytes(out)
