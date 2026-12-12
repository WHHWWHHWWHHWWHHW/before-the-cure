from get_sources import *
bbox='-121.6875,48.213,-121.5295,48.293'
elev='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer'
tcc='https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/USFS_EDW_NLCD_TCC_CONUS/ImageServer'
jobs=[('https://api.openstreetmap.org/api/0.6/map?bbox='+bbox,'regional.osm'),(image_url(elev,bbox,'2928,2224','F32'),'regional-terrain.tiff'),(image_url(tcc,bbox,'480,364','U8'),'regional-canopy.tiff')]
if __name__=='__main__':batch([(fetch,(u,CACHE/k)) for u,k in jobs if not (CACHE/k).exists()],3)
