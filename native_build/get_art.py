from get_sources import *
def verified(record,p):
    if p.exists() and p.stat().st_size==record['size']:return p
    for domain in ['dl.polyhaven.org','dl.polyhaven.com']:
        try:
            fetch(record['url'].replace('dl.polyhaven.org',domain),p,timeout=140)
            assert p.stat().st_size==record['size']
            if record.get('md5'):assert hashlib.md5(p.read_bytes()).hexdigest()==record['md5']
            return p
        except Exception as e:err=e
    raise err
def model_jobs(key,full=True):
    f=json.loads((CACHE/(key+'.json')).read_text())['gltf']['1k']['gltf'];folder=CACHE/'models'/key
    a=[(verified,(f,folder/(key+'.gltf')))]
    for name,item in f['include'].items():
        if name.endswith('.bin') and not full:continue
        if not full and not ('twig_diff' in name or 'bark_diff' in name or 'trunk_a_diff' in name):continue
        a.append((verified,(item,folder/name)))
    return a
if __name__=='__main__':
    jobs=[(fetch,('https://api.polyhaven.com/assets?t=models',CACHE/'model-list.json'))]
    for key in ['fir_tree_01','fern_02','shrub_03','wooden_table_02','painted_wooden_cabinet']:jobs+=model_jobs(key,key!='fir_tree_01')
    for key in ['forest_ground_04','grass_path_2','aerial_rocks_02','roof_slates_02']:
        f=json.loads((CACHE/(key+'.json')).read_text())
        for kind in ['Diffuse','nor_gl','Rough']:
            if kind in f:jobs.append((verified,(f[kind]['1k']['jpg'],CACHE/'surfaces'/(key+'_'+kind+'.jpg'))))
    batch(jobs,10)
