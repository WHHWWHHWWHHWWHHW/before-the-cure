from collect_scans import *
def download():
    queue=[]
    for key in models:
        f=desc(key);record=f['gltf']['1k']['gltf'];folder=CACHE/'models'/key
        queue.append((verified,(record,folder/(key+'.gltf'))))
        for name,item in record['include'].items():queue.append((verified,(item,folder/name)))
        if 'Alpha' in f:
            m=f['Alpha']['1k'];queue.append((verified,(m.get('png') or m['jpg'],CACHE/(key+'_alpha.png'))))
    for key in textures:
        if key=='brick_wall_004':continue
        f=desc(key)
        for slot in ['Diffuse','nor_gl','arm']:
            scale='2k' if key in ['asphalt_05','leafy_grass','old_wood_floor','brick_wall_001','concrete_floor_worn_02','weathered_plank_siding','forest_leaves_03'] else '1k'
            if slot not in f:continue
            m=f[slot][scale];item=m.get('jpg') or m.get('png')
            if item:queue.append((verified,(item,SD/(key+'_'+slot+'.jpg'))))
    for k,n in [('kloppenheim_06_puresky','4k'),('qwantani_dusk_2_puresky','2k'),('overcast_soil_puresky','2k')]:
        queue.append((verified,(desc(k)['hdri'][n]['hdr'],SD/(k+'.hdr'))))
    batch(queue,9)
if __name__=='__main__':download()
