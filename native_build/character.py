from meshkit import *
import sys
variant=sys.argv[1] if __name__=='__main__' and len(sys.argv)>1 else 'resident'
assert variant in ('resident','survivor','infected')
src=RESEARCH/'casual_jacket_standing.glb';j,attr=read_model(src)
raw=src.read_bytes();jsize=struct.unpack_from('<I',raw,12)[0];buf=bytearray(raw[28+jsize:]);pr=j['meshes'][0]['primitives'][0]
j['materials'][0].update(alphaMode='MASK',alphaCutoff=.44)
def buffer(data):
    while len(buf)%4:buf.append(0)
    v={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)};j['bufferViews'].append(v);buf.extend(data);return len(j['bufferViews'])-1
def acc(a,ctype,typ,stats=False):
    a=np.asarray(a);view=buffer(a.tobytes());ac={'bufferView':view,'componentType':ctype,'count':len(a),'type':typ}
    if stats:ac['min']=a.min(0).reshape(-1).tolist();ac['max']=a.max(0).reshape(-1).tolist()
    j['accessors'].append(ac);return len(j['accessors'])-1
for im in j['images']:
    tex=Image.open(RESEARCH/Path(im['uri']).name);tex.thumbnail((2048,2048));b=io.BytesIO()
    if im is j['images'][0]:tex.save(b,'PNG');mime='image/png'
    else:tex.convert('RGB').save(b,'JPEG',quality=90);mime='image/jpeg'
    im.clear();im.update(bufferView=buffer(b.getvalue()),mimeType=mime)
from rig import N as names,parents,xyz,skin,clips,pose
P=attr(pr['attributes']['POSITION'])
ids,weights=skin(P,attr(pr['indices']))
pr['attributes']['JOINTS_0']=acc(ids,5123,'VEC4');pr['attributes']['WEIGHTS_0']=acc(weights,5126,'VEC4')
from sequences import human,feral,sample
if variant!='resident':
    from avatars import dress
    dress(j,pr,attr,acc,variant=='infected',buffer)
    clips=feral if variant=='infected' else human
j['nodes']=[{'mesh':0,'skin':0,'name':variant.title()},{'name':'Rig','children':[2]}];inv=[]
for i,(n,par) in enumerate(zip(names,parents)):
    tr=xyz[i]-(xyz[par] if par>=0 else 0);j['nodes'].append({'name':n,'translation':tr.tolist()})
    if par>=0:j['nodes'][par+2].setdefault('children',[]).append(i+2)
    mat=np.eye(4,dtype='f4');mat[:3,3]=-xyz[i];inv.append(mat.T.flatten())
j['skins']=[{'name':'ResidentSkeleton','joints':list(range(2,len(names)+2)),'skeleton':2,'inverseBindMatrices':acc(np.array(inv,'f4'),5126,'MAT4')}]
j['scenes']=[{'nodes':[0,1]}];j['scene']=0;j['animations']=[]
for name,dur in clips.items():
    frames=41;times=np.linspace(0,dur,frames,dtype='f4');time=acc(times,5126,'SCALAR',True);sam=[];chan=[]
    def keyframes(bone,prop,values,typ):
        sam.append({'input':time,'output':acc(np.array(values,'f4'),5126,typ),'interpolation':'LINEAR'});chan.append({'sampler':len(sam)-1,'target':{'node':bone+2,'path':prop}})
    poses=[sample(name,i/(frames-1),variant) for i in range(frames)]
    coords=np.asarray([xyz[0]*[1.,0.,1.]+offset for offset,_ in poses])
    if name not in ['Leap','Recover','Fold','Bound','Catch','Rake']:coords[-1]=coords[0]
    print(name,coords[:,1].min().round(3),coords[:,1].max().round(3))
    keyframes(0,'translation',coords,'VEC3')
    for bone in range(len(names)):
        angles=np.array([q[bone] for _,q in poses])
        if name not in ['Leap','Recover','Fold','Bound','Catch','Rake']:angles[-1]=angles[0]
        for i in range(1,len(angles)):
            if angles[i]@angles[i-1]<0:angles[i]*=-1
        keyframes(bone,'rotation',angles,'VEC4')
    j['animations'].append({'name':name,'samplers':sam,'channels':chan})
j['buffers']=[{'byteLength':len(buf)}];s=json.dumps(j,separators=(',',':')).encode()
s+=b' '*((-len(s))%4);buf.extend(b'\0'*((-len(buf))%4))
(MODELS/(variant+'.glb')).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(s)+len(buf))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
print('animated',variant,len(buf))
