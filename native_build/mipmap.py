from pathlib import Path
p=Path(__file__).resolve().parents[1]/'native_project'/'textures'
for f in p.glob('*.import'):
    if f.name in ('atlas.jpg.import','habitat.png.import'):continue
    data=f.read_text('utf8')
    if 'mipmaps/generate=false' in data:
        f.write_text(data.replace('mipmaps/generate=false','mipmaps/generate=true'),'utf8')
