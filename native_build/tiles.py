from get_regional import *
from PIL import Image
bb=[-121.6875,-121.6085,-121.5295];lat=[48.293,48.253,48.213]
def tile(ij):
    i,j=ij;p=CACHE/f'west-dem-{i}-{j}.tif'
    if not p.exists():
        bounds=','.join(map(str,[bb[i],lat[j+1],bb[i+1],lat[j]]))
        try:fetch(image_url(elev,bounds,'1465,1113','F32'),p,timeout=90)
        except RuntimeError:fetch(image_url(elev,bounds,'1098,834','F32'),p,timeout=90)
    im=Image.open(p);im.load();return (i,j),im
if __name__=='__main__':
    dem=Image.new('F',(2928,2224))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for (i,j),im in pool.map(tile,[(i,j) for i in range(2) for j in range(2)]):
            dem.paste(im.resize((1464,1112),Image.Resampling.BILINEAR),(i*1464,j*1112))
    print(dem.getextrema());dem.save(CACHE/'regional-terrain.tiff',compression='tiff_deflate')
