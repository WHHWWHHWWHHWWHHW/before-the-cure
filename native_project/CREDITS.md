# 达灵顿地图的素材与许可

## 源码

本项目原创的 Godot 脚本、着色器、Python 制作工具和自制角色配件按 MIT 许可开源。原案及本项目代码的许可文本见 `data/Original-LICENSE.txt`。第三方数据、美术、动作和引擎保留各自许可，下列说明适用于源码和 Windows 发行包。

## 地理

- 地图使用达灵顿公开的街道、水域、桥梁、机场和建筑轮廓，边界为西经 121.6875° 至 121.5295°、北纬 48.213° 至 48.293°。© OpenStreetMap contributors。工程内 `data/region.json`、`data/trees.bin` 及从 OSM 整理的地理数据按 ODbL 1.0 提供。来源工程归档内的 `native_build/cache/regional.osm` 和 `regional.json` 保留公开地理底图和处理结果。外围六个补给点为虚构场景。[OpenStreetMap](https://www.openstreetmap.org/copyright) · [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/)
- 美国地质调查局的 3DEP 高程覆盖可玩区及远山。可玩地表为 2,049 × 1,537 采样点，在原高程上叠加经平整的房屋地基、路肩和微地形。区域海拔约 129 至 2,007 米。[USGS 3DEP](https://www.usgs.gov/3d-elevation-program) · [原始影像服务](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer)
- USDA Forest Service 的 NLCD Tree Canopy Cover 栅格用来估计每处的树冠密度。林冠密度、河岸带及道路退距共同决定树木布置。单株位置、树龄与树种是游戏估算。[树冠数据](https://data.fs.usda.gov/geodata/rastergateway/treecanopycover/) · [栅格服务](https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/USFS_EDW_NLCD_TCC_CONUS/ImageServer)

## 现成模型

- Innerscene 提供了三个独立的无品牌车辆模型，均为 CC0。车体重新设定材质、车轮拆分为转向和滚动部件。压缩包附上上游许可记录。[四门轿车](https://www.innerscene.com/tools/library/3d-parts/white-four-door-sedan-1f271353) · [五门两厢车](https://www.innerscene.com/tools/library/3d-parts/silver-five-door-compact-hatchback-6bf4a878) · [跨界车](https://www.innerscene.com/tools/library/3d-parts/sage-five-door-crossover-suv-1db314ad) · [转存版本](https://github.com/bultodepapas/OpenRCsimulator/tree/94f48a9f0299fddedfe1f39de80d8d8fb01fb16a/app/assets/scenery/population)
- 角色衣着、身体和贴图来自 MakeHuman CC0 资源及 OpenRCsimulator 的 casual_jacket_standing。当前工程重建了 21 关节骨架和权重，分别制作步行、跑步、转身、蹲伏、爬行、落地、攻击等片段。[MakeHuman](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) · [人物来源与许可](https://github.com/bultodepapas/OpenRCsimulator/blob/94f48a9f0299fddedfe1f39de80d8d8fb01fb16a/assets/scenery/population/HUMAN_LICENSES.md)
- Poly Haven 的可复用模型、贴图和 HDRI 采用 CC0 1.0。全部游戏资源存放于项目内。[素材许可](https://polyhaven.com/license) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/)
- 自然模型取自 [Fir Tree 01](https://polyhaven.com/a/fir_tree_01)、[Fern 02](https://polyhaven.com/a/fern_02)、[Shrub 03](https://polyhaven.com/a/shrub_03)、[Boulder 01](https://polyhaven.com/a/boulder_01) 和 [Tree Stump 02](https://polyhaven.com/a/tree_stump_02)。针叶树重新制作为近、中、远景模型。混交林另有按当地外观制作的阔叶树及尖塔形针叶树。
- 室内和街边使用 [Wooden Table 02](https://polyhaven.com/a/wooden_table_02)、[WoodenChair 01](https://polyhaven.com/a/WoodenChair_01)、[Sofa 01](https://polyhaven.com/a/Sofa_01)、[ArmChair 01](https://polyhaven.com/a/ArmChair_01)、[Painted Wooden Cabinet](https://polyhaven.com/a/painted_wooden_cabinet)、[Desk Lamp Arm 01](https://polyhaven.com/a/desk_lamp_arm_01)、[Potted Plant 01](https://polyhaven.com/a/potted_plant_01)、[Cash Register 01](https://polyhaven.com/a/CashRegister_01) 和 [Metal Trash Can](https://polyhaven.com/a/metal_trash_can)。

## 材质与自建部分

- 草土、林下腐殖层、河岸碎石及屋面使用实物材质的颜色、法线等通道。[Grass Path 2](https://polyhaven.com/a/grass_path_2) · [Forest Ground 04](https://polyhaven.com/a/forest_ground_04) · [Aerial Rocks 02](https://polyhaven.com/a/aerial_rocks_02) · [Roof Slates 02](https://polyhaven.com/a/roof_slates_02)
- 道路、墙面和服装等采用 Poly Haven 的 asphalt_05、concrete_floor_worn_02、gravel_ground_01、concrete_pavement_03、old_wood_floor、denim_fabric、brown_leather、weathered_plank_siding、brick_wall_001、dirty_concrete、rusty_corrugated_iron、green_metal_rust、plastered_wall_02、leafy_grass、forest_leaves_03、concrete_wall_006。
- 新增的 HDRI 来自 [Kloppenheim 06](https://polyhaven.com/a/kloppenheim_06_puresky)、[Overcast Soil](https://polyhaven.com/a/overcast_soil_puresky) 与 [Qwantani Dusk 2](https://polyhaven.com/a/qwantani_dusk_2_puresky)。
- 其他 Poly Haven CC0 扫描模型有 grass_bermuda_01、grass_medium_01、grass_medium_02、nettle_plant、weed_plant_02、fire_hydrant、wooden_crate_01、Barrel_02、street_lamp_02、water_manhole_cover、concrete_road_barrier、vintage_suitcase、trashbag、plastic_crate_02、can_rusted、painted_wooden_bench、garden_hose_wall_mounted_01、dry_branches_medium_01、hanging_industrial_lamp、wall_clock 和 planter_box_01。扫描模型按游戏实际单位重新定标并调整材质。原始记录见工程归档内的 native_build/cache/detail。
- 六套主要建筑、其他建筑外壳、连续路面、桥面与护栏、远景草木层级、室内施工部件、商号、当地山景海报、橱柜、货架、生活摆件和发动机声音均为本作制作。房间布局、商号和可开车辆的位置为游戏设计。

## 角色运动

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

步态重定向自 [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) 的 07_01、16_35、09_01。采用 Bruce Hahne 的 BVH 转换和 [una-dinosauria 镜像](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871)，人物身材、步态周期、支撑面贴合、上身持物和非人类姿态由本作重新求解。游戏只加载已重定向的角色动画。两套主角使用同一 CC0 人体基础。幸存者的防护配件、分指手套和虚构道具，以及感染者的面部变形、菌簇、撕裂工装和专用动作均由本项目制作。

## 原案与引擎

- Before the Cure 原案采用 MIT 许可，原文随 `data/Original-LICENSE.txt` 提供。[原仓库](https://github.com/WHHWWHHWWHHWWHHW/before-the-cure)
- Godot Engine 4.5.1 采用 MIT 许可，完整引擎及第三方许可来自所用官方引擎，保存在 `data/Engine-Licenses.txt`。[Godot 许可](https://godotengine.org/license/)

