from meshkit import *
from PIL import ImageDraw,ImageFont,ImageEnhance
import re
M={}
def mat(name,col='#ffffff',tex=None,norm=None,rough=.88,metal=0,alpha='',em=0):
    M[name]={'color':col,'rough':rough,'metal':metal}
    for k,v in [('tex',tex),('normal',norm),('alpha',alpha),('em',em)]:
        if v:M[name][k]=v
def source_tex(name,src,normal=None,col='#ffffff',size=1024,rough=.88):
    picture(src,TEX/(name+'.jpg'),size)
    if normal:picture(normal,TEX/(name+'_n.jpg'),size)
    mat(name,col,name+'.jpg',name+'_n.jpg' if normal else None,rough)
def basic():
    for k,col,r,m in [('paint','#ffffff',.74,0),('metal','#ffffff',.38,.64),('trim','#ffffff',.59,.06),('rubber','#373b3a',.97,0),('chrome','#c3c6c6',.24,.88),('cloth','#ffffff',.98,0),('mark','#cfbd88',.82,0),('whitepaint','#e2dcc4',.8,0)]:
        mat(k,col,rough=r,metal=m)
    mat('glass','#aacac8',rough=.15,metal=.24,alpha='glass')
    mat('distantglass','#708b8e',rough=.24,metal=.46)
    mat('lamp','#ffddb0',rough=.58,em=1.3);mat('redlens','#a32d26',rough=.23,em=.23)
    mat('water','#658e89',rough=.18)
    for k,f in [('brick','brick_wall_001'),('siding','weathered_plank_siding'),('concrete','concrete_wall_008'),('stucco','white_stucco'),('asphalt','asphalt_02')]:
        source_tex(k,RESEARCH/(f+'_diff.jpg'),RESEARCH/(f+'_nor.jpg'),size=1024,rough=.91 if k!='asphalt' else .80)
    for k,f in [('duff','forest_ground_04'),('meadow','grass_path_2'),('scree','aerial_rocks_02'),('roof','roof_slates_02')]:
        source_tex(k,CACHE/'surfaces'/(f+'_Diffuse.jpg'),CACHE/'surfaces'/(f+'_nor_gl.jpg'),size=1024)
    source_tex('bark',CACHE/'models/fir_tree_01/textures/fir_tree_01_bark_diff_1k.jpg')
    # Build finished wood with varying board lengths and joints from the scanned wood material.
    im=Image.open(RESEARCH/'weathered_plank_siding_diff.jpg').convert('L').resize((768,768))
    a=np.asarray(im,dtype=float);a=(a-np.percentile(a,2))/max(1,np.percentile(a,98)-np.percentile(a,2));rgb=np.clip(a[:,:,None]*np.array([120,95,68])+[81,58,39],0,255).astype('u1')
    board=Image.fromarray(rgb);d=ImageDraw.Draw(board)
    for j in range(12):
        d.line((0,j*64,768,j*64),fill=(74,61,45),width=2);x=(j*251)%768;d.line((x,j*64,x,j*64+63),fill=(79,64,47),width=2)
    board.save(TEX/'floorboard.jpg',quality=93);mat('floorboard','#ffffff','floorboard.jpg',rough=.55)
    mat('timber','#f5e7cd','floorboard.jpg',rough=.78);mat('counter','#a8a69d','concrete.jpg','concrete_n.jpg',.53)
    img=Image.new('RGB',(512,512),(222,218,203));d=ImageDraw.Draw(img)
    for y in range(0,512,64):
        for x in range(-128,512,128):
            k=(y//64)%2*64;d.rounded_rectangle((x+k+2,y+2,x+k+127,y+61),4,fill=(178+(x//128%3)*4,190+(y//64%3)*3,180),outline=(212,215,197),width=2)
    img.save(TEX/'tiles.jpg');mat('tile','#ffffff','tiles.jpg',rough=.30)
    for n,title,caption,bg in [('supply','CEDAR & FIR','FIELD SUPPLY    /    DARRINGTON, WA','#33483e'),('cafe','SAUK VALLEY','COFFEE     •     BREAKFAST','#6c4838'),('garage','NORTH CASCADE','MOTOR SERVICE    /    EST. 1978','#475762'),('lodge','WHITEHORSE','TRAIL LODGE','#494c3c')]:
        im=Image.new('RGB',(1024,256),bg);d=ImageDraw.Draw(im);d.rectangle((10,10,1013,245),outline='#c1b799',width=3)
        d.text((512,103),title,font=ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf',88),fill='#eee6d1',anchor='mm',stroke_width=0)
        d.text((512,192),caption,font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',29),fill='#dcd6b9',anchor='mm')
        im.save(TEX/(n+'_sign.jpg'),quality=93);mat(n+'_sign',tex=n+'_sign.jpg',rough=.79)
    shutil.copyfile(RESEARCH/'sky_partly_cloudy_1k.hdr',TEX/'sky.hdr')
def art_model(key,metres=None,axis=1):
    folder=CACHE/'models'/key;j,attr=read_model(folder/(key+'.gltf'));parts=[]
    nodes=j['nodes'][:1] if key in ['fern_02','shrub_03','boulder_01','tree_stump_02'] else j['nodes']
    if key=='metal_trash_can':nodes=[node for node in nodes if 'rust' not in node.get('name','')]
    for node in nodes:
        if 'mesh' not in node:continue
        for prim in j['meshes'][node['mesh']]['primitives']:
            at=prim['attributes'];p=attr(at['POSITION']).astype('f4')*np.array(node.get('scale',[1,1,1]),dtype='f4')
            n=attr(at['NORMAL']);q=np.array(node.get('rotation',[0,0,0,1]),dtype='f4')
            if 'rotation' in node:
                p=p+2*np.cross(q[:3],np.cross(q[:3],p)+q[3]*p)
                n=n+2*np.cross(q[:3],np.cross(q[:3],n)+q[3]*n)
            p+=np.array(node.get('translation',[0,0,0]),dtype='f4')
            if key=='WoodenChair_01':p*=np.array([1.48,1,1.40],dtype='f4')
            uv=attr(at['TEXCOORD_0']);idx=attr(prim['indices']).reshape(-1,3)
            parts.append((prim.get('material',0),p,n,uv,idx))
    pts=np.concatenate([a[1] for a in parts]);lo,hi=pts.min(0),pts.max(0);off=(lo+hi)*.5;off[1]=lo[1]
    scale=metres/(hi[axis]-lo[axis]) if metres else 1;mesh=Mesh()
    for mi,p,n,uv,ix in parts:
        keymat='asset_'+key.lower()+'_'+str(mi);m=j['materials'][mi];pm=m.get('pbrMetallicRoughness',{})
        def tex(t,suffix,alpha=False):
            if not t:return None
            uri=j['images'][j['textures'][t['index']]['source']]['uri'];src=folder/uri;name=keymat+suffix+('.png' if alpha else '.jpg')
            im=Image.open(src).convert('RGBA' if alpha else 'RGB');im.thumbnail((768,768),Image.Resampling.LANCZOS)
            if alpha and im.getchannel('A').getextrema()==(255,255):
                mask=CACHE/(key+'_alpha.png')
                if mask.exists():im.putalpha(Image.open(mask).convert('L').resize(im.size,Image.Resampling.LANCZOS))
                else:
                    arr=np.asarray(im);lum=arr[:,:,:3].max(2);im.putalpha(Image.fromarray(np.uint8(np.clip((lum.astype(float)-8)*20,0,255))))
            im.save(TEX/name);return name
        alpha=m.get('alphaMode')=='MASK'
        mat(keymat,tex=tex(pm.get('baseColorTexture'),'_c',alpha),norm=tex(m.get('normalTexture'),'_n'),rough=.84,alpha='cut' if alpha else '')
        mesh.array(keymat,(p-off)*scale,n,uv,np.ones((len(p),4),'f4'),ix[:,[0,2,1]])
    mesh.save(MODELS/(key.lower()+'.msh'))
    return ((hi-lo)*scale).tolist()
def cars():
    info={}
    for key,src in [('sedan',RESEARCH/'sedan.glb'),('hatch',CACHE/'hatch.glb'),('crossover',CACHE/'crossover.glb')]:
        j,attr=read_model(src);meshes=[Mesh() for i in range(5)]
        prims=j['meshes'][0]['primitives'];mats=j['materials']
        rubber=next(p for p in prims if 'rubber' in mats[p['material']]['name']);tire=attr(rubber['attributes']['POSITION'])
        rear=next(p for p in prims if 'redlens' in mats[p['material']]['name']);reverse=attr(rear['attributes']['POSITION'])[:,2].mean()<0
        mirror=np.array([-1,1,-1] if reverse else [1,1,1],dtype='f4');tire=tire*mirror
        wheels=[]
        for front in [True,False]:
            for left in [True,False]:
                part=tire[((tire[:,2]<0)==front)&((tire[:,0]<0)==left)];wheels.append((part.min(0)+part.max(0))/2)
        colors={'chrome':'#bfc4c1','steel':'#868d8c','rubber':'#282a29','interior':'#4e5049','black':'#353b39','paint':{'sedan':'#bdc1b8','hatch':'#8298a6','crossover':'#83907a'}[key],'clearlens':'#dddac7','redlens':'#ad3a32','white':'#cccfbf','glass':'#5e7479'}
        for pr in prims:
            nm=mats[pr['material']]['name'].split('.')[0];c=colors.get(nm,'#888782')
            at=pr['attributes'];pos=attr(at['POSITION'])*mirror;n=attr(at['NORMAL'])*mirror;uv=attr(at['TEXCOORD_0']);ind=attr(pr['indices']).reshape(-1,3);cent=pos[ind].mean(axis=1)
            which=np.zeros(len(ind),int)
            if nm in ['chrome','steel','rubber','black']:
                for i,v in enumerate(wheels):
                    rad=abs(v[1])+.021
                    mask=((cent[:,2]-v[2])**2+(cent[:,1]-v[1])**2<(rad*1.04)**2)&(abs(cent[:,0]-v[0])<.18)
                    if nm=='rubber':mask=((cent[:,2]<0)==(v[2]<0))&((cent[:,0]<0)==(v[0]<0))
                    which[mask]=i+1
            material='vehicle_'+key+'_'+nm;mat(material,c,rough=.23 if nm in ['glass','paint','chrome','clearlens'] else .71,metal=.60 if nm in ['chrome','steel','paint','glass'] else .06,em=.20 if nm in ['redlens','clearlens'] else 0)
            for k in np.unique(which):
                ix=ind[which==k][:,[0,2,1]];ids,reindex=np.unique(ix.reshape(-1),return_inverse=True)
                meshes[k].array(material,pos[ids]-(wheels[k-1] if k else 0),n[ids],uv[ids],np.ones((len(ids),4),'f4'),reindex)
        for i,mesh in enumerate(meshes):mesh.save(MODELS/(key+('_body' if not i else '_wheel'+str(i-1))+'.msh'))
        info[key]={'wheels':[a.tolist() for a in wheels],'length':float(np.max([attr(p['attributes']['POSITION'])[:,2].max()-attr(p['attributes']['POSITION'])[:,2].min() for p in prims]))}
    dump(DATA/'vehicles.json',info)
if __name__=='__main__':
    basic();cars()
    sizes={}
    for k,s,axis in [('Sofa_01',2.25,0),('ArmChair_01',.86,1),('WoodenChair_01',.93,1),('wooden_table_02',.79,1),('painted_wooden_cabinet',1.26,1),('desk_lamp_arm_01',.46,1),('industrial_wall_lamp',.43,1),('potted_plant_01',.62,1),('fern_02',.75,1),('shrub_03',1.22,1),('boulder_01',1.32,1),('tree_stump_02',.85,1)]:
        sizes[k.lower()]=art_model(k,s,axis)
    dump(DATA/'materials.json',M);dump(DATA/'props.json',sizes);print(sizes)
