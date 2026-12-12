from pathlib import Path
import subprocess,json,base64,hashlib,struct,zipfile,io
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parent; CACHE=ROOT/'cache'; CACHE.mkdir(exist_ok=True)
BASE=ROOT.parent
UA='BeforeTheCure-Darrington-native-prototype/1.0 (offline asset preparation)'
def fetch(url,path,extra=(),timeout=120):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_name(p.name+'.part')
    cmd=['curl.exe','--compressed','-fLsS','--connect-timeout','15','--max-time',str(timeout),'-A',UA,*extra,url,'-o',str(temp)]
    res=subprocess.run(cmd,capture_output=True)
    if res.returncode:raise RuntimeError(url+' '+res.stderr.decode(errors='replace')[:180])
    temp.replace(p);return p
def batch(jobs,n=8):
    with ThreadPoolExecutor(max_workers=n) as pool:
        futs={pool.submit(fun,*args):str(args[-1])[-65:] for fun,args in jobs}
        for f in as_completed(futs):
            try:result=f.result();print('OK',futs[f],str(result)[-125:],flush=True)
            except Exception as e:print('FAIL',futs[f],str(e)[:360],flush=True)
def gh_blob(name):
    tree=json.loads((BASE/'research'/'human-tree.json').read_text())['tree']
    record=next(a for a in tree if a['path']=='app/assets/scenery/population/'+name)
    api=CACHE/(Path(name).name+'.api')
    fetch('https://api.github.com/repos/bultodepapas/OpenRCsimulator/git/blobs/'+record['sha'],api)
    blob=base64.b64decode(json.loads(api.read_text())['content']);assert len(blob)==record['size']
    (CACHE/Path(name).name).write_bytes(blob);return len(blob)
def image_url(service,bounds,size,ptype):
    return service+'/exportImage?'+urlencode({'bbox':bounds,'bboxSR':4326,'imageSR':4326,'size':size,'adjustAspectRatio':'false','renderingRule':'{"rasterFunction":"None"}','pixelType':ptype,'format':'tiff','interpolation':'RSP_BilinearInterpolation','f':'image'})
if __name__=='__main__':
    elev='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer'
    tcc='https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/USFS_EDW_NLCD_TCC_CONUS/ImageServer'
    bbox='-121.648,48.233,-121.569,48.273'
    jobs=[(fetch,('https://api.github.com/repos/godotengine/godot-builds/releases/tags/4.5.1-stable',CACHE/'godot-release.json')),
          (fetch,(image_url(elev,bbox,'1465,1113','F32'),CACHE/'terrain.tiff')),
          (fetch,(image_url(elev,'-121.85,48.13,-121.39,48.365','830,620','F32'),CACHE/'horizon.tiff')),
          (fetch,(image_url(tcc,bbox,'240,182','U8'),CACHE/'canopy.tiff')),
          (fetch,(tcc+'?f=json',CACHE/'canopy-info.json')),
          (gh_blob,('hatch.glb',)),(gh_blob,('crossover.glb',))]
    for key in ['pine_tree_01','fir_tree_01','sofa_01','wooden_table_02','arm_chair_01','wooden_chair','painted_wooden_cabinet','forest_floor','forest_ground_04','grass_path_2','aerial_rocks_02','roof_slates_02','fern_02','pine_bark','shrub_03','wood_planks_old']:
        jobs.append((fetch,('https://api.polyhaven.com/files/'+key,CACHE/(key+'.json'))))
    batch(jobs)
