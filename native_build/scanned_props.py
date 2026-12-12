"""Prepare the CC0 scan set in metres. Pack roughness, AO and metal into the glTF channel order."""
from meshkit import *
from PIL import ImageOps
SD=CACHE/'detail'
mats=json.loads((DATA/'materials.json').read_text())
sizes=json.loads((DATA/'props.json').read_text())
def get_img(path,side):
    im=Image.open(path).convert('RGB');im.thumbnail((side,side),Image.Resampling.LANCZOS);return im
def scan_material(k,src,size=1024,col='#ffffff'):
    rec={'color':col,'rough':.87}
    for slot,suffix,name in [('Diffuse','_c','tex'),('nor_gl','_n','normal'),('arm','_arm','arm')]:
        p=SD/(src+'_'+slot+'.jpg')
        if p.exists():
            target='pbr_'+k+suffix+'.jpg';t=get_img(p,size if name=='tex' else min(1024,size))
            t.save(TEX/target,quality=92);rec[name]=target
    mats[k]=rec
    return rec
for k,src,size in [('asphalt','asphalt_05',2048),('court','concrete_floor_worn_02',1024),('shoulder','gravel_ground_01',1024),('pavement','concrete_pavement_03',1024),('floorboard','old_wood_floor',2048),('canvas','denim_fabric',512),('leather','brown_leather',512),('siding','weathered_plank_siding',2048),('brick','brick_wall_001',2048),('concrete','dirty_concrete',1024),('panel','rusty_corrugated_iron',1024),('industrial','green_metal_rust',1024),('plaster','plastered_wall_02',1024),('grassland','leafy_grass',2048),('trail','forest_leaves_03',1024),('stucco','concrete_wall_006',1024)]:scan_material(k,src,size)
mats['timber']={**mats['floorboard'],'color':'#e3d6bb'}
mats['untreated']={**mats['concrete'],'color':'#d4d1c5'}
for k,src in [('canvas','denim_fabric'),('leather','brown_leather')]:
    p=TEX/mats[k]['tex'];im=Image.open(p);im=ImageOps.autocontrast(im.convert('L'),cutoff=.8)
    im.point(lambda v:126+v*.47).convert('RGB').save(p,quality=94)
for src,key in [('kloppenheim_06_puresky','day'),('overcast_soil_puresky','storm'),('qwantani_dusk_2_puresky','dusk')]:
    shutil.copyfile(SD/(src+'.hdr'),TEX/('valley_'+key+'.hdr'))
def convert(src,key,size,axis=1,selection=None,limit=768):
    folder=CACHE/'models'/src;j,attr=read_model(folder/(src+'.gltf'));primitives=[]
    for index,node in enumerate(j['nodes']):
        if 'mesh' not in node or selection is not None and index not in selection:continue
        for sub in j['meshes'][node['mesh']]['primitives']:
            a=sub['attributes'];p=attr(a['POSITION'])*np.array(node.get('scale',[1.,1.,1.]));n=attr(a['NORMAL'])
            if 'rotation' in node:
                v=np.array(node['rotation']);v3=v[:3]
                def rotate(vectors):return vectors+2*np.cross(v3,np.cross(v3,vectors)+v[3]*vectors)
                p=rotate(p);n=rotate(n)
            p+=np.array(node.get('translation',[0.,0.,0.]))
            primitives.append((sub['material'],p,n,attr(a['TEXCOORD_0']),attr(sub['indices']).reshape(-1,3)))
    points=np.vstack([s[1] for s in primitives]);lo=points.min(0);hi=points.max(0);offset=(lo+hi)*.5;offset[1]=lo[1];scale=size/(hi[axis]-lo[axis])
    mesh=Mesh()
    for mi,p,n,uv,idx in primitives:
        m=j['materials'][mi];pm=m.get('pbrMetallicRoughness',{});mid='scan_'+src.lower()+'_'+str(mi)
        data={'color':'#ffffff','rough':.87}
        for slot,ref,suffix in [('tex',pm.get('baseColorTexture'),'_c'),('normal',m.get('normalTexture'),'_n'),('arm',pm.get('metallicRoughnessTexture'),'_arm')]:
            if not ref:continue
            source=folder/j['images'][j['textures'][ref['index']]['source']]['uri']
            alpha=CACHE/(src+'_alpha.png');masked=slot=='tex' and alpha.exists()
            im=get_img(source,limit if slot=='tex' else min(limit,512));target=mid+suffix+('.png' if masked else '.jpg')
            if masked:
                im.putalpha(Image.open(alpha).convert('L').resize(im.size,Image.Resampling.LANCZOS));data['alpha']='cut'
            im.save(TEX/target,quality=91);data[slot]=target
        if 'glass' in m['name']:data['alpha']='glass'
        if 'bulb' in m['name']:data['em']=.8
        if src.startswith('grass_') or src in ['nettle_plant','weed_plant_02']:data['alpha']='meadow'
        mats[mid]=data
        verts=(p-offset)*scale
        if key=='manhole':verts[:,1]*=.25
        color=np.ones((len(p),4),'f4')
        if data.get('alpha')=='meadow':
            color[:,0]=np.clip((verts[:,1]/size),0.,1.)
        mesh.array(mid,verts,n,uv,color,idx[:,[0,2,1]])
    mesh.save(MODELS/(key+'.msh'));sizes[key]=np.round((hi-lo)*scale,4).tolist()
    print(key,sizes[key],flush=True)
for spec in [
 ('grass_bermuda_01','yard_sprig',.255,1,[8],768),('grass_bermuda_01','dry_sprig',.20,1,[0],768),('grass_medium_01','wild_rye',.48,1,[4],768),('grass_medium_02','rushes',.45,1,[0],768),('nettle_plant','nettle',.52,1,[3],512),('weed_plant_02','herbs',.39,1,[2],512),
 ('fire_hydrant','hydrant',.92,1,[5,6,7,8,9]),('wooden_crate_01','field_crate',.73,0),('Barrel_02','drum',.88),('street_lamp_02','streetlight',5.65),('water_manhole_cover','manhole',.72,0),('concrete_road_barrier','barrier',.86),('vintage_suitcase','suitcase',.67,0,[0,1,2,3]),('trashbag','waste',.66),('plastic_crate_02','milkcrate',.50,0),('can_rusted','rusty_can',.16),('painted_wooden_bench','bench',1.85,0),('garden_hose_wall_mounted_01','hose',.72),('dry_branches_medium_01','branches',1.1,0,[0],512),('hanging_industrial_lamp','ceilinglamp',.63),('wall_clock','clock',.44),('planter_box_01','planter',1.05,0)]:
    convert(*spec)
dump(DATA/'materials.json',mats);dump(DATA/'props.json',sizes)
