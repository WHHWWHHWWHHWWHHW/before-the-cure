from meshkit import *
r=json.loads((DATA/'region.json').read_text('utf8'))
# Preserve approximately 60-metre distant relief while keeping the fully playable valley at 5.8 metres.
r['hx']=550;r['hz']=410
e=np.asarray(Image.open(CACHE/'horizon.tiff').convert('F').resize((r['hx'],r['hz']),Image.Resampling.BILINEAR),dtype='f4')-160.
e.astype('<f4').tofile(DATA/'horizon.bin');dump(DATA/'region.json',r)
