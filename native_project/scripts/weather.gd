extends Node3D

const MODES=["晴间多云","阴天","河谷薄雾","降雨"]
const HOURS=["08:30","14:20","18:45","21:10"]
var mode=0
var hour=0
var env=Environment.new()
var sky_mat=ShaderMaterial.new()
var sun=DirectionalLight3D.new()
var assets
var rain:MultiMeshInstance3D
var drops=[]
const DAY_SECONDS=1200.
var day=1
var minutes=510.
var wind_time=0.
var clock_time=0.
var cloud=0.2
var wet=0.
var rain_basis=Basis(Vector3.FORWARD,-.16)
var rain_basis_y=rain_basis.scaled(Vector3(.007,.43,.007))

func setup(lib):
	assets=lib
	sky_mat.shader=preload("res://shaders/sky.gdshader")
	sky_mat.set_shader_parameter("panorama",load("res://textures/valley_day.hdr"))
	sky_mat.set_shader_parameter("storm",load("res://textures/valley_storm.hdr"))
	sky_mat.set_shader_parameter("dusk",load("res://textures/valley_dusk.hdr"))
	var sky=Sky.new();sky.sky_material=sky_mat;sky.radiance_size=Sky.RADIANCE_SIZE_128
	sky.process_mode=Sky.PROCESS_MODE_INCREMENTAL
	env.background_mode=Environment.BG_SKY;env.sky=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	env.tonemap_exposure=.907
	env.adjustment_enabled=true;env.adjustment_saturation=.94;env.adjustment_contrast=1.027
	if RenderingServer.get_current_rendering_method()=="forward_plus":
		env.ssao_enabled=true;env.ssao_radius=.92;env.ssao_intensity=2.0
		env.ssao_power=1.45;env.ssao_detail=.55;env.ssao_light_affect=.23
	env.fog_enabled=true;env.fog_sky_affect=.10
	var world=WorldEnvironment.new();world.environment=env;add_child(world)
	add_child(sun);sun.shadow_enabled=true;sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance=105;sun.shadow_bias=.035;sun.shadow_normal_bias=1.2
	var mat=StandardMaterial3D.new();mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color=Color(.70,.80,.85,.41);mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	var beam=BoxMesh.new();beam.size=Vector3.ONE;beam.material=mat
	var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=beam;mm.instance_count=350
	mm.custom_aabb=AABB(Vector3(-12,-3,-12),Vector3(24,18,24))
	rain=MultiMeshInstance3D.new();rain.multimesh=mm;rain.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;add_child(rain)
	var rng=RandomNumberGenerator.new();rng.seed=902
	for i in mm.instance_count:drops.append(Vector3(rng.randf_range(-11,11),rng.randf()*12.,rng.randf_range(-11,11)))
	change(0,0)

func change(new_mode:int,new_hour:int):
	mode=posmod(new_mode,MODES.size());hour=posmod(new_hour,HOURS.size())
	minutes=[510.,860.,1125.,1270.][hour]
	set_weather(mode)

func set_weather(value:int):
	mode=posmod(value,MODES.size())
	cloud=[.079,.78,.50,.98][mode];wet=[.0,.12,.30,.93][mode]
	assets.ground.set_shader_parameter("wet",wet)
	for key in ["asphalt","pavement","court","shoulder"]:assets.material(key).set_shader_parameter("wet",wet)
	for key in ["concrete"]:
		var m=assets.material(key);m.roughness=lerpf(.98,.34,wet)
		var v=lerpf(1.,.71,wet);m.albedo_color=Color(v,v,v)
	rain.visible=mode==3
	light()

func time_text()->String:
	return "%02d:%02d"%[int(minutes/60.),int(minutes)%60]

func advance(dt:float):
	minutes+=dt*1440./DAY_SECONDS
	if minutes>=1440.:
		day+=int(minutes/1440.);minutes=fposmod(minutes,1440.)
	clock_time+=dt
	if clock_time>=.33:
		clock_time=0.;light()

func light():
	var phase=(minutes-762.)*TAU/1440.
	var height=cos(phase)*.93+.12
	var daymix=smoothstep(-.20,.18,height)
	var gold=1.-smoothstep(.03,.50,absf(height))
	var direct=smoothstep(.00,.30,height)
	var moon=1.-smoothstep(-.29,-.03,height)
	var haze=[.000098,.00021,.00116,.00051][mode]
	sun.rotation=Vector3(-maxf(.045,absf(height)*.98),-phase+(PI if height<0 else 0.),0)
	sun.light_color=Color("#b4d6fe").lerp(Color("#fff1d6").lerp(Color("#ffa567"),gold),daymix)
	sun.light_energy=(.125*moon+direct*(1.29+height*.36))*[1.,.39,.64,.22][mode]
	sky_mat.set_shader_parameter("sun_dir",sun.global_basis.z)
	sky_mat.set_shader_parameter("daylight",daymix)
	sky_mat.set_shader_parameter("sunset",gold)
	sky_mat.set_shader_parameter("cloud",cloud)
	sky_mat.set_shader_parameter("drift",fmod(wind_time*.00024,1.))
	env.ambient_light_color=Color("#819dc3").lerp(Color("#c3d2df").lerp(Color("#e6cfc3"),gold),daymix)
	env.ambient_light_energy=lerpf(.168,.431+cloud*.128,daymix)
	env.fog_density=haze*(1.+gold*.43)
	env.fog_light_color=Color("#384660").lerp(Color("#adc4d2").lerp(Color("#d9baa7"),gold),daymix)
	env.fog_light_energy=lerpf(.32,.91,daymix)

func tick(dt:float,eye:Vector3,sheltered:bool):
	wind_time+=dt;advance(dt)
	rain.visible=mode==3 and not sheltered
	if not rain.visible:return
	rain.position=eye
	for i in drops.size():
		var d=drops[i];var offset=fposmod(d.y-wind_time*(12.+float(i%5)*.76),12.)-2.
		rain.multimesh.set_instance_transform(i,Transform3D(rain_basis_y,Vector3(d.x+offset*.14,offset,d.z)))
