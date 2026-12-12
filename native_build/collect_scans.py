from get_art import *
from concurrent.futures import ThreadPoolExecutor
SD=CACHE/'detail';SD.mkdir(exist_ok=True)
models=['grass_medium_01','grass_medium_02','grass_bermuda_01','fire_hydrant','trashbag','wooden_crate_01','Barrel_02','street_lamp_02','dry_branches_medium_01','weed_plant_02','hanging_industrial_lamp','plastic_crate_02','can_rusted','painted_wooden_bench','nettle_plant','planter_box_01','bark_debris_01','water_manhole_cover','concrete_road_barrier','wall_clock','rock_moss_set_01','vintage_suitcase','garden_hose_wall_mounted_01']
textures=['asphalt_05','asphalt_04','grass_ground','leafy_grass','forest_leaves_03','gravel_ground_01','old_wood_floor','dirty_concrete','concrete_floor_worn_02','concrete_pavement_03','denim_fabric','brown_leather','weathered_plank_siding','green_metal_rust','rusty_corrugated_iron','painted_metal_shutter','brick_wall_001','brick_wall_004','concrete_wall_006','plastered_wall_02']
skies=['kloofendal_38d_partly_cloudy_puresky','kloofendal_48d_partly_cloudy_puresky','overcast_soil_puresky','kloppenheim_06_puresky','qwantani_dusk_2_puresky','syferfontein_18d_clear_puresky']
def desc(key):
    p=SD/(key+'.json')
    if not p.exists():fetch('https://api.polyhaven.com/files/'+key,p)
    return json.loads(p.read_bytes())
def meta(key):
    try:
        j=desc(key)
        if key in models:
            incl=j['gltf']['1k']['gltf']['include'];print(key,round(sum(a['size'] for a in incl.values())/1e6,1),'MB',','.join(j.keys())[:100],flush=True)
        elif key in skies:print(key,'sky',round(j['hdri']['4k']['hdr']['size']/1e6,2),flush=True)
        else:print(key,'surface',','.join(j.keys())[:100],flush=True)
    except Exception as ex:print('FAIL',key,str(ex)[:150],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(meta,models+textures+skies))
