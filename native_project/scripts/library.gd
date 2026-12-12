extends RefCounted

var materials: Dictionary = {}
var meshes: Dictionary = {}
var empty_mesh := ArrayMesh.new()
var ground: ShaderMaterial
var water: ShaderMaterial
var defs: Dictionary

func json_file(file: String):
	return JSON.parse_string(FileAccess.get_file_as_string("res://data/"+file+".json"))

func _init() -> void:
	defs = json_file("materials")
	ground = ShaderMaterial.new()
	ground.shader = preload("res://shaders/ground.gdshader")
	for entry in [["grass_tex","meadow"],["duff_tex","duff"],["stone_tex","scree"],["grass_n","meadow_n"],["duff_n","duff_n"],["stone_n","scree_n"],["leafy","pbr_grassland_c"],["leafy_n","pbr_grassland_n"],["trail","pbr_trail_c"]]:
		ground.set_shader_parameter(entry[0],load("res://textures/"+entry[1]+".jpg"))
	ground.set_shader_parameter("habitat",load("res://textures/habitat.png"))
	water = ShaderMaterial.new()
	water.shader = preload("res://shaders/water.gdshader")
	materials["terrain"]=ground
	materials["water"]=water

func material(key: String) -> Material:
	if materials.has(key): return materials[key]
	var cfg: Dictionary = defs.get(key,{})
	if key=="blades":
		var blades=ShaderMaterial.new();blades.shader=preload("res://shaders/blades.gdshader")
		materials[key]=blades;return blades
	if key in ["asphalt","court","pavement","shoulder"]:
		var road=ShaderMaterial.new();road.shader=preload("res://shaders/road.gdshader")
		for pair in [["road_color","tex"],["road_normal","normal"],["arm","arm"]]:
			road.set_shader_parameter(pair[0],load("res://textures/"+cfg[pair[1]]))
		road.set_shader_parameter("strength",.91 if key=="asphalt" else .96 if key=="court" else 1.2)
		materials[key]=road;return road
	if cfg.get("alpha","") in ["foliage","meadow"]:
		var leaves=ShaderMaterial.new();leaves.shader=preload("res://shaders/meadow.gdshader") if cfg.alpha=="meadow" else preload("res://shaders/foliage.gdshader")
		leaves.set_shader_parameter("leaf_map",load("res://textures/"+cfg.tex))
		materials[key]=leaves;return leaves
	var mat := StandardMaterial3D.new()
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.vertex_color_use_as_albedo=true
	mat.vertex_color_is_srgb=true
	mat.albedo_color=Color(cfg.get("color","#ffffff"))
	mat.roughness=cfg.get("rough",0.85)
	mat.metallic=cfg.get("metal",0.0)
	mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if cfg.has("tex"): mat.albedo_texture=load("res://textures/"+cfg.tex)
	if cfg.has("arm"):
		var packed=load("res://textures/"+cfg.arm)
		mat.ao_enabled=true;mat.ao_texture=packed;mat.ao_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
		mat.roughness_texture=packed;mat.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		mat.metallic_texture=packed;mat.metallic_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_BLUE
		mat.metallic=1.;mat.roughness=.98
	if cfg.has("normal"):
		mat.normal_enabled=true
		mat.normal_texture=load("res://textures/"+cfg.normal)
		mat.normal_scale=.69
	if cfg.get("alpha","") in ["foliage","cut"]:
		mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		mat.alpha_scissor_threshold=.31
		mat.backlight_enabled=true
		mat.backlight=Color(.25,.30,.18)
	if cfg.get("alpha","")=="glass":
		mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color.a=.23
		mat.render_priority=1
	if cfg.has("em"):
		mat.emission_enabled=true
		mat.emission=mat.albedo_color
		mat.emission_energy_multiplier=cfg.em
	if key.begins_with("vehicle_") and key.ends_with("_paint"):
		mat.clearcoat_enabled=true;mat.clearcoat=.34;mat.clearcoat_roughness=.35
		mat.metallic=.42;mat.roughness=.31
	if key.begins_with("vehicle_") and key.ends_with("_glass"):
		mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color=Color(.24,.33,.35,.63);mat.roughness=.13;mat.metallic=.19
	materials[key]=mat
	return mat

func read_mesh(path: String, cache: bool = true) -> ArrayMesh:
	if meshes.has(path):return meshes[path]
	var f=FileAccess.open(path,FileAccess.READ)
	if not f or f.get_32()!=0x4d485344:
		push_error("无法读取场景网格 "+path)
		return empty_mesh
	var result=ArrayMesh.new()
	for s in f.get_32():
		var mat_name=f.get_buffer(f.get_32()).get_string_from_utf8()
		var n=f.get_32();var ni=f.get_32()
		var has_tangent=(ni&0x80000000)!=0
		ni=ni&0x7fffffff
		var a=[];a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX]=f.get_buffer(n*12).to_vector3_array()
		a[Mesh.ARRAY_NORMAL]=f.get_buffer(n*12).to_vector3_array()
		a[Mesh.ARRAY_TEX_UV]=f.get_buffer(n*8).to_vector2_array()
		a[Mesh.ARRAY_COLOR]=f.get_buffer(n*16).to_color_array()
		a[Mesh.ARRAY_INDEX]=f.get_buffer(ni*4).to_int32_array()
		if has_tangent:a[Mesh.ARRAY_TANGENT]=f.get_buffer(n*16).to_float32_array()
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		result.surface_set_material(s,material(mat_name))
	if cache:meshes[path]=result
	return result

func model(name: String) -> ArrayMesh:
	return read_mesh("res://models/"+name+".msh")

func instance(parent: Node3D, mesh: Mesh, pos: Vector3 = Vector3.ZERO, yaw: float=0.0) -> MeshInstance3D:
	var o=MeshInstance3D.new()
	o.mesh=mesh;o.position=pos;o.rotation.y=yaw;parent.add_child(o)
	return o

func instanced(parent: Node3D, mesh: Mesh, transforms: Array, shadows=true) -> MultiMeshInstance3D:
	var multi=MultiMesh.new();multi.transform_format=MultiMesh.TRANSFORM_3D
	multi.mesh=mesh;multi.instance_count=transforms.size()
	for i in transforms.size():multi.set_instance_transform(i,transforms[i])
	var obj=MultiMeshInstance3D.new();obj.multimesh=multi
	if not shadows:obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(obj);return obj
