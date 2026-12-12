from get_art import *
def grab(key):
    file=CACHE/(key+'.json');fetch('https://api.polyhaven.com/files/'+key,file)
    jobs=model_jobs(key)
    total=sum(arg[0]['size'] for _,arg in jobs)
    if total>65000000:return 'oversize '+str(total)
    for fun,args in jobs:fun(*args)
    return total
def fir():
    d=CACHE/'models'/'fir_tree_01';j=json.loads((d/'fir_tree_01.gltf').read_text());m=j['meshes'][0]
    views=[j['bufferViews'][j['accessors'][a]['bufferView']] for prim in m['primitives'] for a in [prim['indices'],*prim['attributes'].values()]]
    # The exporter groups accessors by type. Fetch only spans needed for the first tree variant.
    ranges=sorted(set((v.get('byteOffset',0),v.get('byteOffset',0)+v['byteLength']-1) for v in views))
    groups=[]
    for a,b in ranges:
        if groups and a<=groups[-1][1]+16000:groups[-1]=(groups[-1][0],max(b,groups[-1][1]))
        else:groups.append((a,b))
    record=json.loads((CACHE/'fir_tree_01.json').read_text())['gltf']['1k']['gltf']['include']['fir_tree_01.bin']
    file=d/'only-a.bin'
    def piece(pair):
        lo,hi=pair;data=fetch(record['url']+'?subset='+str(lo),CACHE/('firpart-'+str(lo)),extra=('-r',f'{lo}-{hi}','--max-filesize',str(hi-lo+10)),timeout=190).read_bytes()
        assert len(data)==hi-lo+1;return lo,data
    with file.open('wb') as fp,ThreadPoolExecutor(max_workers=4) as pool:
        for lo,data in pool.map(piece,groups):fp.seek(lo);fp.write(data)
    return ('first fir',sum(b-a+1 for a,b in groups))
if __name__=='__main__':
    keys=['Sofa_01','WoodenChair_01','ArmChair_01','desk_lamp_arm_01','potted_plant_01','boulder_01','tree_stump_02','industrial_wall_lamp']
    jobs=[(grab,(k,)) for k in keys]
    with ThreadPoolExecutor(max_workers=2) as p:
        f=p.submit(fir);batch(jobs,7)
        try:print(f.result())
        except Exception as e:print('fir subset:',e)
