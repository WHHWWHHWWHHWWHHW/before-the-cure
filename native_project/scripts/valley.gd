extends Node3D

var assets
var land
var stations
var weather
var hud
var region={}
var cars=[]
var vehicle=null
var person:Node3D
var actor:Node3D
var anim:AnimationPlayer
var clips={}
var cam=Camera3D.new()
var heading=-.53
var elevation=.18
var distance=3.6
var p=Vector2.ZERO
var altitude=0.
var support_y=0.
var jump_v=0.
var grounded=true
var velocity=Vector2.ZERO
var cam_pos=Vector3.ZERO
var look_idle=0.
var mouse_drag=false
var ready_for_play=false
var under_roof=false
var qa=false
var qa_path=""
var opt
var loot
var first=false
var pose=0
var eye_height=1.55
var stamina=100.
var health=100.
var boost=0.
var exhausted=false
var lean=0.
var shoulder=1.
var zoom=0.
var aiming=false
var free_yaw=0.
var free_pitch=0.
var auto_run=false
var toggle_run=false
var strides=0.
var travel_step=0.
var torch=SpotLight3D.new()
var marker=Vector2(-1,-1)
var wind=AudioStreamPlayer.new()
var rain=AudioStreamPlayer.new()
var fx=AudioStreamPlayer.new()
var footsteps=AudioStreamPlayer.new()
var matchplay
var testing=false
var camera_arm=3.
var posture_blend=0.
var moving_fast=false
var performer=preload("res://scripts/performer.gd").new()
var was_first=false
var settle=0.
var turn_timer=0.
var planted=0.
var step_speed=0.
var played_pose=0
const Settings=preload("res://scripts/options.gd")

var shutting=false
func _ready():
	get_tree().auto_accept_quit=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--qa-dir="):
			qa=true;qa_path=arg.trim_prefix("--qa-dir=")
	opt=Settings.new(qa_path.path_join("playtest.cfg") if qa else "user://settings-v2.cfg")
	assets=preload("res://scripts/library.gd").new();region=assets.json_file("region")
	land=preload("res://scripts/landscape.gd").new();add_child(land);land.setup(assets,region)
	stations=preload("res://scripts/buildings.gd").new();add_child(stations);stations.setup(assets,land,region)
	weather=preload("res://scripts/weather.gd").new();add_child(weather);weather.setup(assets)
	var fleet=assets.json_file("vehicles")
	for row in assets.json_file("parked"):
		var c=preload("res://scripts/car.gd").new();add_child(c);c.setup(assets,land,self,fleet,row);cars.append(c)
	loot=preload("res://scripts/supplies.gd").new();add_child(loot);loot.setup(self)
	person=Node3D.new();add_child(person);set_actor(false)
	cam.fov=68;cam.near=.043;cam.far=28000.;add_child(cam);cam.current=true
	cam.add_child(torch);torch.position=Vector3(.08,-.09,-.04);torch.light_color=Color("#fff0d4")
	torch.light_energy=4.7;torch.spot_angle=28;torch.spot_range=33;torch.spot_attenuation=.78;torch.visible=false
	for bus in [wind,rain,fx,footsteps]:add_child(bus)
	wind.stream=load("res://audio/wind.wav");rain.stream=load("res://audio/rain.wav")
	wind.play();rain.play()
	apply_options()
	p=cars[0].planar+cars[0].side()*2.72-cars[0].forward()*1.18
	var site=region.places[0]
	var view=stations.lot_by_id[int(site.site)].center-p;heading=atan2(-view.x,-view.y)
	reset_foot(p);person.rotation.y=heading
	land.recenter(p,true);stations.update_places(p,true)
	region.places[4].name="临时医疗站"
	region.places[5].name="镇区拘留所"
	performer.setup(self)
	matchplay=preload("res://scripts/outbreak.gd").new();add_child(matchplay);matchplay.setup(self)
	hud=preload("res://scripts/interface.gd").new();add_child(hud);hud.setup(self)
	loot.refresh(true)
	testing=qa
	update_camera(1,true);play_anim("idle")
	ready_for_play=true
	if qa:run_checks.call_deferred(qa_path)
	else:hud.open_panel("lobby")
	print("DARRINGTON_READY ",RenderingServer.get_video_adapter_name()," ",int(region.trees)," trees, ",cars.size()," vehicles, animations ",clips)

func set_actor(mutant:bool):
	if actor:
		person.remove_child(actor)
		actor.queue_free()
	clips.clear()
	actor=(preload("res://models/infected.glb") if mutant else preload("res://models/survivor.glb")).instantiate()
	person.add_child(actor)
	var skeleton=actor.find_children("*","Skeleton3D",true,false)[0]
	if not mutant:
		for slot in [["Chest","ruck"],["Head","cap"]]:
			var mount=BoneAttachment3D.new()
			skeleton.add_child(mount);mount.bone_name=slot[0]
			assets.instance(mount,assets.model(slot[1]),Vector3(0,-1.111,-.025) if slot[1]=="ruck" else Vector3.ZERO)
	var modifier=preload("res://scripts/posture.gd").new()
	skeleton.add_child(modifier);modifier.game=self
	anim=actor.find_children("*","AnimationPlayer",true,false)[0]
	for key in anim.get_animation_list():
		var action=str(key).to_lower()
		clips[action]=key
		anim.get_animation(key).loop_mode=Animation.LOOP_NONE if action in ["rake","bound","catch","leap","recover","fold"] else Animation.LOOP_LINEAR
	posture_blend=pose
	played_pose=pose
	play_anim("spasm" if mutant else "idle")

func infected()->bool:return matchplay!=null and matchplay.player.get("zombie",false)
func focus_point()->Vector2:return vehicle.planar if vehicle else p
func focus_height()->float:return vehicle.position.y if vehicle else altitude
func area_name(q:Vector2)->String:
	if land.on_bridge(q):return "Sauk 河公路桥"
	for i in range(10,region.places.size()):
		var pt=region.places[i]
		if q.distance_to(Vector2(pt.x,pt.z))<360.:return pt.name
	q-=Vector2(region.ox,region.oz)
	if q.x>4430:return "东侧林坡"
	if q.y<1060:return "河谷林地"
	if q.x>2340 and q.x<3180 and q.y>1470 and q.y<1670:return "达灵顿机场"
	if q.distance_to(Vector2(3225,1890))<1050:return "达灵顿镇区"
	return "喀斯喀特山麓"

func play_anim(key:String):
	if not anim or not clips.has(key):return
	var prev=str(anim.current_animation).to_lower()
	var speed={"walk":1.32,"jog":2.60,"run":4.16,"rush":4.93,"stalk":2.04,"prowl":2.22,"skitter":1.41,"creep":1.26,"crawl":.77,"strafe":2.61,"reverse":1.46,"slideleft":1.39,"slideright":1.39}
	if prev!=key:
		var gait=0.
		if speed.has(prev):gait=anim.current_animation_position/anim.current_animation_length
		var blend=.073 if key in ["leap","recover","rake","bound","catch"] else .17
		if prev=="fold":blend=.106
		if played_pose!=pose:blend=.38 if 2 in [pose,played_pose] else .24
		played_pose=pose;anim.play(clips[key],blend)
		if speed.has(key) and speed.has(prev):anim.seek(gait*anim.get_animation(clips[key]).length,false)
	anim.speed_scale=clampf(step_speed/speed[key],.58,1.57) if speed.has(key) else 1.

func door_near()->Dictionary:
	if vehicle:return {}
	var d=stations.nearest_door(p)
	return {} if d.is_empty() or absf(altitude-d.pad)>1.6 else d

func nearest_car():
	if vehicle:return vehicle
	var best=null;var near=3.9
	for c in cars:
		var dd=c.planar.distance_to(p)
		if dd<near and absf(c.position.y-altitude)<1.6:best=c;near=dd
	return best

func reset_foot(q:Vector2):
	p=q;support_y=stations.support(q,land.ground(q));altitude=support_y;jump_v=0.;grounded=true
	velocity=Vector2.ZERO;person.position=Vector3(p.x,altitude,p.y);under_roof=not stations.inside_at(p).is_empty()

func valid_foot(q:Vector2,old_y:float,ignore=null)->bool:
	if land.limits(q,.25):return false
	if matchplay and matchplay.jail and stations.inside_at(q).get("id")!=int(region.places[5].site):return false
	var floor_y=stations.support(q,old_y)
	if floor_y-old_y>(.85 if infected() else .47):return false
	# Reserve clearance until the visible head has actually descended.
	var height=lerpf(lerpf(1.70,1.38,smoothstep(0.,1.,posture_blend)),.60,smoothstep(1.25,2.,posture_blend))
	if stations.blocked(q,maxf(floor_y,old_y)+.06,maxf(floor_y,old_y)+maxf(height,[1.70,1.38,.60][pose]),.25):return false
	for c in cars:
		if c!=ignore and c.contains_point(q,.25):return false
	return true

func step_foot(offset:Vector2):
	var dest=p+offset
	if valid_foot(dest,altitude):p=dest
	elif valid_foot(Vector2(dest.x,p.y),altitude):p.x=dest.x
	elif valid_foot(Vector2(p.x,dest.y),altitude):p.y=dest.y
	support_y=stations.support(p,altitude)
	if grounded:
		if altitude-support_y>.58:grounded=false
		else:altitude=support_y

func walk(dt:float,move:Vector2,running:bool):
	var f=Vector2(-sin(heading),-cos(heading));var side=Vector2(cos(heading),-sin(heading))
	var wish=(f*move.y+side*move.x).limit_length(1.)
	if exhausted and stamina>24.:exhausted=false
	running=running and posture_blend<.14 and pose==0 and not aiming and not exhausted and not down("slow") and move.y>.1
	moving_fast=running
	if not is_equal_approx(posture_blend,float(pose)):
		var downwards=pose>posture_blend
		var lower=posture_blend>=1. if downwards else posture_blend>1.
		var duration=(.48 if downwards else .55) if lower else (.255 if downwards else .31)
		posture_blend=move_toward(posture_blend,pose,dt/duration)
	var max_speed:float=[5.33 if running else 1.47 if aiming or down("slow") else 1.82 if move.y<-.2 or absf(move.x)>.7 else 2.94,1.36,.76][pose]
	if infected():max_speed=(4.28 if not running else 5.34+matchplay.power()*1.94)*[1.,.69,.4][pose]
	if not is_equal_approx(posture_blend,float(pose)):
		max_speed=minf(max_speed,1.22 if posture_blend<.99 else .46)
	velocity=velocity.move_toward(wish*max_speed,dt*(18. if grounded else 5.))
	var before=p
	if velocity.length_squared()>.0001:step_foot(velocity*dt)
	if not grounded:
		jump_v-=dt*12.;altitude+=jump_v*dt
		if altitude<=support_y:
			if jump_v< -2.:settle=.274
			if jump_v< -8.8:health=maxf(1.,health-(-jump_v-8.8)*6.)
			grounded=true;altitude=support_y;jump_v=0.
	var meters=p.distance_to(before);var moving=meters>.0001
	if moving and grounded:
		strides+=meters*(3.55 if running else 4.42);travel_step+=meters
		if travel_step>(1.05 if running else .74):
			travel_step=0.;cue("wood" if under_roof else "gravel" if land.road(p)[0]<0 else "earth")
	if moving and running and not infected():stamina=maxf(0.,stamina-dt*(1.4 if boost>0. else 5.1))
	else:stamina=minf(100.,stamina+dt*7.25)
	if stamina<=0.:exhausted=true
	step_speed=lerpf(step_speed,meters/maxf(.0001,dt),1.-exp(-dt*16.))
	var strafe=not running and pose==0 and (move.y<-.33 or absf(move.x)>.55)
	var target_angle=heading if first or aiming or not moving or strafe else atan2(-velocity.x,-velocity.y)
	var spin=angle_difference(person.rotation.y,target_angle)
	turn_timer=maxf(0.,turn_timer-dt)
	if not moving and absf(spin)>.29 and turn_timer<=0.:
		turn_timer=.43;planted=signf(spin)
	person.rotation.y=lerp_angle(person.rotation.y,target_angle,1.-exp(-dt*(15. if moving or aiming else 8.)))
	var action=(["run" if running else "walk" if step_speed<1.84 else "jog","creep","crawl"] if moving else ["idle","crouch","prone"])[pose]
	settle=maxf(0.,settle-dt)
	if infected():
		action=(["rush" if step_speed>2.61 else "stalk","prowl","skitter"] if moving else ["spasm","huddle","coil"])[pose]
		if matchplay.player.impact>0. and pose==0:action="rake"
	elif pose==0 and matchplay.active and matchplay.day()>1 and (aiming or matchplay.flash>0.):action="strafe" if moving else "guard"
	if not grounded:action="bound" if infected() else "leap"
	elif settle>0 and pose==0:action="catch" if infected() else "recover"
	elif strafe and moving and not infected():
		action="reverse" if move.y<-.33 else "slideleft" if move.x<0 else "slideright"
	elif not infected() and turn_timer>0 and pose==0 and not moving and not aiming and matchplay.player.impact<=0.:action="pivotright" if planted<0 else "pivotleft"
	if not is_equal_approx(posture_blend,float(pose)):
		if anim.current_animation!=clips.fold:anim.play(clips.fold,0.)
		anim.speed_scale=0.
		anim.seek(posture_blend*.5,true)
		played_pose=pose
	else:
		play_anim(action)
	person.position=Vector3(p.x,altitude,p.y)
	under_roof=not stations.inside_at(p).is_empty()

func stance(value:int):
	if vehicle or not grounded:return
	var old=pose;pose=value
	if pose<old and not valid_foot(p,altitude):
		pose=old;hud.message("空间不足")
	if pose>0:auto_run=false;toggle_run=false

func attempt_jump():
	if pose!=0:stance(0);return
	if posture_blend<.06 and grounded and not vehicle and not under_roof and stamina>8.:
		jump_v=4.8+matchplay.power()*2.26 if infected() else 4.3;grounded=false;stamina-=8.

func car_clear(c,dest:Vector2,yaw:float)->bool:
	var f=Vector2(-sin(yaw),-cos(yaw));var center_y=land.ground(dest)
	if absf(center_y-c.position.y)>1.15:return false
	for off in [-1.,0.,1.]:
		var point=dest+f*off*(c.length_m*.5-.79)
		if land.limits(point,.85):return false
		var y=land.ground(point)
		if absf(y-center_y)>1.10 or stations.blocked(point,y+.18,y+1.90,.84,true):return false
		for other in cars:
			if c!=other and other.contains_point(point,.85):return false
	return true

func toggle_vehicle()->bool:
	if vehicle:
		if absf(vehicle.speed)>2.2:
			hud.message("先减速停车，再按 F 下车");return false
		for off in [Vector2(-1.65,.18),Vector2(1.65,.18),Vector2(-1.98,-.65),Vector2(1.98,-.65),Vector2(0,-3.18)]:
			var q=vehicle.planar+vehicle.side()*off.x+vehicle.forward()*off.y
			if valid_foot(q,land.ground(q),vehicle):
				vehicle.set_occupied(false);vehicle=null;reset_foot(q);person.show();person.rotation.y=heading
				update_camera(1,true);return true
		hud.message("车门旁空间不足");return false
	var c=nearest_car()
	if not c:return false
	pose=0;posture_blend=0.;moving_fast=false;auto_run=false;toggle_run=false;aiming=false;torch.hide();free_yaw=0.;elevation=.125
	vehicle=c;vehicle.set_occupied(true);person.hide();look_idle=0.;heading=c.rotation.y;under_roof=false
	update_camera(1,true);return true

func context()->Array:
	if vehicle:return ["exit","下车",null]
	if matchplay.jail:return ["bail","保释  $500",null]
	if infected():return []
	var d=door_near()
	if not d.is_empty() and stations.ruined.has(d.id):d={}
	if not d.is_empty() and float(stations.door_state.get(d.id,0.))<.75:return ["door","开门",d]
	var found=loot.nearby()
	if found.size():return ["take","拾取  "+loot.ITEMS[found[0].key][0],found[0]]
	var c=nearest_car()
	if c:return ["enter","驾驶  "+c.spec[0],c]
	if not d.is_empty():return ["door","关门",d]
	return []
func interact():
	var ctx=context()
	if not ctx:return
	match ctx[0]:
		"enter","exit":toggle_vehicle()
		"take":loot.take(ctx[2])
		"bail":
			if matchplay.funds>=500:matchplay.funds-=500;matchplay.jail=false;hud.message("已保释")
			else:hud.message("余额不足，爆发时解除拘留")
		"door":
			var l=ctx[2];var q=stations.local_p(l,p);var b=stations.specs[l.preset]
			if absf(q.x)<1. and absf(q.y-b.d*.5)<.34 and float(stations.door_state.get(l.id,0.))>.75:
				hud.message("请离开门框后再关门");return
			stations.toggle_door(l)
func change_weather():
	weather.set_weather(weather.mode+1);hud.sync_options();hud.message(weather.MODES[weather.mode])
func change_time():
	weather.change(weather.mode,weather.hour+1);hud.sync_options();hud.message(weather.HOURS[weather.hour])
func change_quality():
	opt.values.quality=not opt.values.quality;apply_options()
func apply_options():
	var v=opt.values;var changed=land.quality!=v.quality
	land.quality=v.quality;distance=v.distance*.1
	weather.sun.directional_shadow_max_distance=107. if land.quality else 58.
	get_viewport().scaling_3d_scale=v.scale*.01
	get_viewport().msaa_3d=Viewport.MSAA_2X if v.aa else Viewport.MSAA_DISABLED
	if RenderingServer.get_current_rendering_method()=="forward_plus":weather.env.ssao_enabled=v.ao and v.quality
	if changed and ready_for_play:land.recenter(focus_point(),true)
	Engine.max_fps=v.limit
	if not qa and DisplayServer.get_name()!="headless":
		var fs=DisplayServer.window_get_mode()==DisplayServer.WINDOW_MODE_FULLSCREEN
		if fs!=v.fullscreen:DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if v.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if v.vsync else DisplayServer.VSYNC_DISABLED)
	AudioServer.set_bus_volume_db(0,linear_to_db(maxf(.00001,v.master*.01)))
	fx.volume_db=linear_to_db(maxf(.00001,v.effects*.01))-7.;footsteps.volume_db=fx.volume_db-4.
func cue(sound:String):
	var bus=footsteps if sound in ["gravel","earth","wood"] else fx
	bus.stream=load("res://audio/"+sound+".wav");bus.pitch_scale=randf_range(.92,1.075);bus.play()
func travel(i:int):
	if i<0 or i>=region.places.size():return
	if vehicle:vehicle.set_occupied(false);vehicle=null;person.show()
	var dest=region.places[i];var q=Vector2(dest.x,dest.z)
	land.recenter(q,true);stations.update_places(q,true)
	var found=false
	for radius in [0.,.8,1.8,3.,5.,8.,12.]:
		for a in 12:
			var candidate=q+Vector2.from_angle(a*TAU/12.)*radius
			if valid_foot(candidate,land.ground(candidate)):
				q=candidate;found=true;break
		if found:break
	if dest.has("site"):
		var lot=stations.lot_by_id[int(dest.site)]
		var dir=lot.center-q;heading=atan2(-dir.x,-dir.y)
	elif dest.id=="bridge":heading=1.44
	elif dest.id=="air":heading=-1.20
	elif dest.id=="slope":heading=1.1
	else:heading=-.69
	auto_run=false;toggle_run=false;pose=0;posture_blend=0.;moving_fast=false;aiming=false;free_yaw=0.;free_pitch=0.
	elevation=.135;reset_foot(q);person.rotation.y=heading;update_camera(1,true)
	loot.refresh(true)
	hud.message("已抵达　"+dest.name)

func down(k:String)->bool:return Input.is_physical_key_pressed(opt.keys[k])
func axis(plus:String,minus:String)->float:return float(down(plus))-float(down(minus))
func _physics_process(dt):
	if not ready_for_play or hud.mode!="":return
	if not qa:
		var turn=float(Input.is_physical_key_pressed(KEY_LEFT))-float(Input.is_physical_key_pressed(KEY_RIGHT))
		heading+=turn*1.65*dt
		if not down("free"):
			free_yaw=lerpf(free_yaw,0.,1.-exp(-dt*17.));free_pitch=lerpf(free_pitch,0.,1.-exp(-dt*17.))
		if vehicle:
			var prev_yaw=vehicle.rotation.y
			vehicle.drive(dt,axis("up","down"),axis("left","right"),down("jump"),down("run"))
			look_idle=maxf(0.,look_idle-dt)
			if first:heading+=angle_difference(prev_yaw,vehicle.rotation.y)
			if not down("free") and absf(vehicle.speed)>1.3 and look_idle<=0. and turn==0:
				heading=lerp_angle(heading,vehicle.rotation.y,1.-exp(-dt*2.8))
				elevation=lerpf(elevation,.055 if first else .18,1.-exp(-dt*2.))
			stamina=minf(100.,stamina+dt*9.)
		else:
			var move=Vector2(-axis("left","right"),1. if auto_run else axis("up","down"))
			walk(dt,move,auto_run or (toggle_run if opt.values.sprint else down("run")))
	boost=maxf(0.,boost-dt)
	land.recenter(focus_point());stations.update_places(focus_point());stations.tick(dt);loot.refresh()
	if matchplay.active and not qa:matchplay.tick(dt)

func look_yaw()->float:return heading+free_yaw
func clear_eye(v:Vector3)->bool:
	var q=Vector2(v.x,v.z)
	for trunk in land.trunk_grid.get(int(q.x/12.)+int(q.y/12.)*1200,[]):
		if q.distance_squared_to(Vector2(trunk.x,trunk.z))<pow(trunk.y+.11,2):return false
	return v.y>land.ground(q)+.085 and not stations.blocked(q,v.y-.06,v.y+.06,.106)
func update_camera(dt:float,snap=false):
	var smooth=1. if snap else 1.-exp(-dt*14.)
	var v=opt.values
	zoom=lerpf(zoom,1. if aiming and not vehicle and matchplay.reload_left<=.13 and not infected() else 0.,smooth)
	var crouch=smoothstep(0.,1.,posture_blend)
	var prone=smoothstep(1.,2.,posture_blend)
	var eyes=lerpf(lerpf(1.55-.092*sin(settle*PI/.274),1.24,crouch),.345,prone) +.082*sin(PI*prone)
	if infected():eyes-=.123*(1.-prone)
	eye_height=lerpf(eye_height,eyes,smooth)
	var yaw=look_yaw()
	if vehicle and first:yaw=vehicle.rotation.y+clampf(angle_difference(vehicle.rotation.y,yaw),-1.38,1.38)
	var pitch=clampf(elevation+free_pitch,-1.32,1.38)
	var right=Vector3(cos(yaw),0,-sin(yaw));var forward=Vector3(-sin(yaw),0,-cos(yaw))
	var dir=forward*cos(pitch)-Vector3.UP*sin(pitch)
	var aspect=get_viewport().get_visible_rect().size.aspect()
	var horizontal=lerpf(v.fov,54.,zoom)
	if vehicle:horizontal=clampf(v.fov+(8. if first else 1.)+absf(vehicle.speed)*.19,86.,117.)
	cam.fov=rad_to_deg(2.*atan(tan(deg_to_rad(horizontal*.5))/aspect))
	if vehicle and vehicle.cab.visible!=first:vehicle.show_cabin(first)
	var desire_lean=0. if vehicle or hud.mode!="" else axis("lean_r","lean_l")
	lean=lerpf(lean,desire_lean,smooth)
	var eye=person.position+Vector3.UP*eye_height
	if vehicle:eye=vehicle.position+Vector3.UP*1.51
	else:
		var lateral=right*lean*.29
		if clear_eye(eye+lateral):eye+=lateral
		else:lean=0.
	if first:
		if vehicle:
			cam_pos=vehicle.cab.to_global(Vector3(-.352,1.24,.454))
			dir=vehicle.chassis.global_basis*Vector3(-sin(yaw-vehicle.rotation.y)*cos(pitch),-sin(pitch),-cos(yaw-vehicle.rotation.y)*cos(pitch))
		else:
			var bob=sin(strides)*v.bob*.00041*minf(velocity.length()*.33,1.)*(1.-zoom)
			cam_pos=eye+Vector3.UP*bob
		cam.global_position=cam_pos
		cam.look_at(cam_pos+dir,vehicle.chassis.global_basis.y if vehicle else Vector3.UP)
		cam.rotate_object_local(Vector3.BACK,-lean*.096)
		person.hide();was_first=true;return
	var indoors=under_roof and not vehicle
	var dist=(distance+3.35+absf(vehicle.speed)*.056 if vehicle else minf(distance,1.86) if indoors else distance)
	dist=lerpf(dist,1.34,zoom)
	var offset=right*(.08 if vehicle else shoulder*(.44+.09*zoom))
	if not vehicle and (not clear_eye(eye+offset) or not clear_eye(eye+offset*.5)):offset=Vector3.ZERO
	var pivot=eye+offset
	var room=stations.inside_at(focus_point()) if indoors else {}
	var allowed=dist;var steps=ceili(dist/.16)
	for i in range(1,steps+1):
		var q=pivot-dir*dist*float(i)/steps;var flat=Vector2(q.x,q.z)
		var blocked=not clear_eye(q)
		if not vehicle:
			for c in cars:
				if flat.distance_squared_to(c.planar)<11. and q.y<c.position.y+1.77 and c.contains_point(flat,.106):blocked=true;break
		if not room.is_empty():
			var local=stations.local_p(room,flat);var spec=stations.specs[room.preset]
			blocked=blocked or absf(local.x)>spec.w*.5-.15 or absf(local.y)>spec.d*.5-.15
			if spec.story>0 and eye.y<room.pad+spec.story and q.y>room.pad+spec.story:blocked=true
		if blocked:
			allowed=maxf(.019,dist*float(i-1)/steps);break
	camera_arm=allowed if snap or was_first else minf(allowed,lerpf(camera_arm,allowed,1.-exp(-dt*9.)))
	cam_pos=pivot-dir*camera_arm
	cam.global_position=cam_pos;cam.look_at(cam_pos+dir);cam.rotate_object_local(Vector3.BACK,-lean*.045)
	person.visible=not vehicle and camera_arm>.84
	was_first=false

func _process(dt):
	if not ready_for_play:return
	land.tick_stream()
	if hud.mode=="":
		update_camera(dt);weather.tick(dt,cam.position,under_roof)
	var base=linear_to_db(maxf(.00001,opt.values.nature*.01))-(10. if under_roof or vehicle else 2.)-(10. if hud.mode!="" else 0.)
	wind.volume_db=base-6.;rain.volume_db=base if weather.rain.visible else -80.
	matchplay.visual(dt)
	hud.tick(dt)
func toggle_view():
	first=not first
	if vehicle:
		heading=vehicle.rotation.y;elevation=.052 if first else .175
	update_camera(1,true)
func mouse_look(delta:Vector2):
	var v=opt.values;var free=down("free")
	var sensitivity=v.free if free else v.drive if vehicle else v.aim if aiming else v.fpp if first else v.tpp
	var s=.00265*pow(2.,(sensitivity-50.)/24.)
	var dy=delta.y*s*v.vertical*.01*(-1. if v.invert else 1.)
	if free:
		free_yaw=clampf(free_yaw-delta.x*s,-2.55,2.55);free_pitch=clampf(free_pitch+dy,-1.12,1.12)
	else:
		heading-=delta.x*s
		if vehicle and first:heading=vehicle.rotation.y+clampf(angle_difference(vehicle.rotation.y,heading),-1.38,1.38)
		elevation=clampf(elevation+dy,-1.24 if not vehicle else -.56,1.29 if not vehicle else .76)
		look_idle=1.54
func _input(e):
	if not ready_for_play:return
	if testing and not e.has_meta("trial_input"):return
	if e is InputEventKey and e.pressed and not e.echo:
		var code=e.physical_keycode if e.physical_keycode else e.keycode
		get_viewport().set_input_as_handled()
		if hud.capture!="":
			if code!=KEY_ESCAPE:opt.rebind(hud.capture,code);hud.dirty=true
			hud.capture="";hud.queue_redraw();return
		if code==KEY_F10 and hud.mode=="":hud.hud_hidden=not hud.hud_hidden;return
		if code==KEY_ESCAPE:
			hud.back();return
		if hud.mode in ["lobby","result"]:return
		var action=opt.keys.find_key(code)
		if hud.mode=="settings" or hud.mode=="help" or hud.mode=="credits":return
		if action in ["map","pack"]:hud.open_panel("" if hud.mode==action else action);return
		if hud.mode!="":return
		match action:
			"use":interact()
			"view":toggle_view()
			"light":
				if vehicle:vehicle.headlights()
				elif not infected():torch.visible=not torch.visible
			"reload":matchplay.reload()
			"jump":attempt_jump()
			"crouch":stance(0 if pose==1 else 1)
			"prone":stance(0 if pose==2 else 2)
			"run":
				if opt.values.sprint:toggle_run=not toggle_run
			"auto":
				if not vehicle:auto_run=not auto_run
			"up","down":auto_run=false
			"shoulder":shoulder=-shoulder
			"climate":change_weather()
			"clock":change_time()
		return
	if hud.mode!="":return
	if e is InputEventMouseButton:
		if e.button_index==MOUSE_BUTTON_RIGHT and not vehicle and not infected():
			if not opt.values.toggle:aiming=e.pressed
			elif e.pressed:aiming=not aiming
		if e.pressed:
			if e.button_index==MOUSE_BUTTON_LEFT:
				if not testing:Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
				matchplay.fire()
			if not first and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
				opt.values.distance=clampi(opt.values.distance+(-3 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 3),16,60)
				distance=opt.values.distance*.1
	if e is InputEventMouseMotion and (Input.mouse_mode==Input.MOUSE_MODE_CAPTURED or qa):mouse_look(e.screen_relative)
func close_game(restart=false):
	if shutting:return
	shutting=true
	if hud and hud.dirty and not testing:hud.commit()
	ready_for_play=false
	for audio in [fx,footsteps,wind,rain,matchplay.heart]:audio.stop()
	for c in cars:c.motor.stop()
	await get_tree().create_timer(.14).timeout
	if restart:get_tree().reload_current_scene()
	else:get_tree().quit()

func _notification(what):
	if what==NOTIFICATION_WM_CLOSE_REQUEST and ready_for_play:close_game()
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT and ready_for_play and not testing and hud.mode=="":
		hud.open_panel("menu")

func run_checks(output:String):
	var harness=load("res://scripts/qa.gd").new()
	await harness.run(self,output)
