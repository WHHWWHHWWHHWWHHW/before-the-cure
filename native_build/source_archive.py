"""Create the runnable native Godot source archive with portable export settings."""
from pathlib import Path
import json,struct,zipfile,re
work=Path(__file__).resolve().parent.parent
project=work/'native_project';build=work/'native_build';research=work/'research';out=work.parent/'outputs'
sources=['architecture.py','art_more.py','branding.py','character.py','decor.py','export_notices.gd','finishing.py','forest_art.py','geography.py','get_art.py','get_shop.py','get_sources.py','hemlock.py','horizon.py','local_detail.py','masks.py','materials.py','meshkit.py','mipmap.py','optimize_plants.py','paving_mask.py','shop_models.py','sound.py','tangents.py','terrainmesh.py','worldmesh.py']
sources.extend(['collect_scans.py','get_detail.py','scanned_props.py','get_regional.py','tiles.py','expand_region.py','outposts.py','streets.py','gear.py','grasses.py','motion.py','rig.py','get_motion.py','check_drive.gd','verify_paving.py'])
sources.extend(['wardrobe.py','avatars.py','sequences.py','source_archive.py'])
out.mkdir(exist_ok=True)
archive=out/'Darrington-v0.3-source.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
    for f in sorted(project.rglob('*')):
        if not f.is_file() or '.godot' in f.relative_to(project).parts:continue
        rel=f.relative_to(work).as_posix()
        if f.name=='export_presets.cfg':
            t=f.read_text('utf8').replace('../native_build/engine/darrington_release_x86_64.exe','');z.writestr(rel,t)
        else:z.write(f,rel)
    def add(f):z.write(f,f.relative_to(work).as_posix())
    for name in sources:add(build/name)
    add(work/'darrington/data/geography.js')
    # Include OSM geometry and tags, omitting unnecessary per-edit account metadata.
    osm=(build/'cache'/'regional.osm').read_bytes()
    osm=re.sub(rb' (?:user|uid|changeset|timestamp)="[^"]*"',b'',osm)
    z.writestr('native_build/cache/regional.osm',osm)
    for name in ['regional.json','regional-canopy.tiff','regional-terrain.tiff','motion/READMEFIRST.txt']:add(build/'cache'/name)
    for f in (build/'cache'/'detail').glob('*.json'):add(f)
    for name in ['terrain.tiff','canopy.tiff','horizon.tiff','canopy-info.json','hatch.glb','crossover.glb']:
        add(build/'cache'/name)
    for f in (build/'cache').glob('*.json'):
        if f.name in ['canopy-info.json','godot-release.json','model-list.json']:continue
        try:
            data=json.loads(f.read_bytes())
            if 'gltf' in data or 'Diffuse' in data:add(f)
        except (ValueError,TypeError):pass
    for f in (build/'cache'/'surfaces').glob('*.jpg'):add(f)
    for f in (work/'research').glob('*'):
        if f.name in ['LICENSES.md','HUMAN_LICENSES.md','sedan.glb','casual_jacket_standing.glb','sky_partly_cloudy_1k.hdr','polyhaven_shrub_03_a_4view.png'] or f.name.endswith(('_nor.jpg','_diff.jpg')):add(f)
    tree=json.loads((research/'human-tree.json').read_text())['tree']
    z.writestr('research/human-tree.json',json.dumps({'tree':[f for f in tree if f['path'] in ['app/assets/scenery/population/hatch.glb','app/assets/scenery/population/crossover.glb']]}))
    glb=(research/'casual_jacket_standing.glb').read_bytes();n=struct.unpack_from('<I',glb,12)[0];g=json.loads(glb[20:20+n])
    for tex in g['images']:add(research/Path(tex['uri']).name)
    z.write(project/'data'/'Original-LICENSE.txt','LICENSE')
    z.writestr('README.md',(project/'README.md').read_text('utf8'))
    z.writestr('native_build/README.md',"""# 地图制作工具

直接编辑或运行时请打开上层 native_project/project.godot。所有成品网格与贴图都已附在游戏工程里。

## 修改建筑或地表

1. 使用 Python、NumPy 和 Pillow。建筑样式及室内布置在 architecture.py 和 decor.py 中按米写成。直接运行 architecture.py 会依照现有 props.json 重建六套建筑和碰撞。
2. 如需同步远景建筑，运行 finishing.py，再运行 local_detail.py、shop_models.py 并重新执行 architecture.py，以保留本版的精细材质与街具。
3. 修改或重建街道路面时使用 worldmesh.py 和 paving_mask.py。地形与植被重新采样使用 geography.py、horizon.py、terrainmesh.py；地形栅格与地图底图随包附上。
4. 重新制作原始照片模型时，依次运行 get_art.py、art_more.py、masks.py、get_shop.py 下载原始 Poly Haven 资料，再运行 materials.py、forest_art.py、finishing.py、local_detail.py、shop_models.py、architecture.py、hemlock.py、optimize_plants.py 和 tangents.py。程序使用现有资料的原始文件名与许可。树木源扫描体量较大，取材脚本支持按组件读取；上游服务的下载需要联网。游戏本身离线运行。
5. 本版地理文件为 cache/regional.json、regional-terrain.tiff 和 regional-canopy.tiff。重建时先处理 geography.py、horizon.py、terrainmesh.py，再运行 worldmesh.py 与 paving_mask.py。使用 collect_scans.py 和 get_detail.py 采集扫描材质，之后运行 scanned_props.py、streets.py、architecture.py、gear.py、grasses.py、sound.py、tangents.py。先前的 finishing.py 会改动基础材质与车辆，务必在新模型加工前运行。制作流程请在独立副本中执行。
6. 如需调整角色骨架和步态，运行 get_motion.py 获取三段原始 BVH，然后依次运行 character.py、character.py survivor、character.py infected、wardrobe.py 和 tangents.py。motion.py 读取 CMU 关节运动，rig.py 完成关节重定向、权重、循环和姿态设计。sequences.py 定义蹲趴过渡与感染者动作，avatars.py 和 wardrobe.py 负责服装、菌簇、手部及道具。游戏启动时直接加载工程内已生成的 GLB 与 MSH 文件。
7. 图形资产导入后可运行 mipmap.py，再在 Godot 中执行一次重新导入。导出成品时使用 Godot 4.5.1 官方 Windows x64 导出模板。

建筑彩色招牌的制作脚本使用 Windows 自带的字体。光影、HUD 和车辆调校通过 Godot 项目内脚本编辑。
""")
print(archive.name,archive.stat().st_size)
