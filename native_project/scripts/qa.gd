extends RefCounted

var game
var results={}
var output=""
var pictures=false
func note(key,val):
	results[key]=val
	var f=FileAccess.open(output.path_join("report.json"),FileAccess.WRITE);f.store_string(JSON.stringify(results,"  "));f.close()
	print("CHECK ",key," ",val)
func photo(id:int,title:String):
	if not pictures:return
	game.update_camera(1,true);game.hud.tick(.3)
	for i in 3:await game.get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img=game.get_viewport().get_texture().get_image()
	img.save_jpg(output.path_join("%02d-%s.jpg"%[id,title]),.94)
func near_lot(l,q):
	game.reset_foot(game.stations.world_p(l,q));game.heading=l.yaw;game.person.rotation.y=game.heading
	game.stations.update_places(game.p,true)
func along(l,q):
	var goal=game.stations.world_p(l,q)
	for i in range(360):
		var v=goal-game.p
		if v.length()<.04:break
		var old=game.p;game.step_foot(v.limit_length(.065))
		if old.distance_to(game.p)<.0001:break
	game.person.position=Vector3(game.p.x,game.altitude,game.p.y);game.under_roof=not game.stations.inside_at(game.p).is_empty()
	return goal.distance_to(game.p)
func populate():
	while game.land.jobs.size():game.land.load_next()
func key_event(code:Key,pressed:bool):
	var key=InputEventKey.new();key.keycode=code;key.physical_keycode=code;key.pressed=pressed;key.set_meta("trial_input",true)
	Input.parse_input_event(key)
	await game.get_tree().process_frame
	await game.get_tree().process_frame

func perf_sample(where:String):
	if not pictures:return
	for i in 8:await game.get_tree().process_frame
	var frames=PackedFloat32Array();var t=Time.get_ticks_usec()
	for i in 36:
		await game.get_tree().process_frame
		var now=Time.get_ticks_usec();frames.append((now-t)/1000.);t=now
	frames.sort()
	note("frame_"+where,{"median_ms":frames[18],"p90_ms":frames[32],"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)})

func native_input_test():
	var car=game.cars[0];var origin=car.planar;var angle=car.rotation.y;var initial=game.p;var heading=game.heading
	game.qa=false
	await key_event(KEY_F,true);await key_event(KEY_F,false)
	var entered=game.vehicle==car
	await key_event(KEY_W,true)
	for i in 20:await game.get_tree().physics_frame
	await key_event(KEY_W,false)
	var moved=car.planar.distance_to(origin)
	await key_event(KEY_SPACE,true)
	for i in 40:await game.get_tree().physics_frame
	await key_event(KEY_SPACE,false)
	await key_event(KEY_F,true);await key_event(KEY_F,false);var stepped_out=game.vehicle==null
	await key_event(KEY_M,true);await key_event(KEY_M,false);var atlas_open=game.hud.mode=="map"
	await key_event(KEY_M,true);await key_event(KEY_M,false)
	game.qa=true
	if game.vehicle:game.vehicle.set_occupied(false);game.vehicle=null
	car.planar=origin;car.rotation.y=angle;car.place(1.,true)
	game.reset_foot(initial);game.heading=heading;game.person.rotation.y=heading;game.update_camera(1,true)
	note("native_key_events",{"F_enter":entered,"W_motion_m":moved,"F_exit":stepped_out,"M_map":atlas_open})

func check_entrances():
	var blocked=[]
	var total=0
	for l in game.region.lots:
		if not l.has("preset"):continue
		var room=game.stations.specs[l.preset];var front=room.d*.5
		var old=float(game.stations.door_state.get(l.id,0.));game.stations.door_state[l.id]=1.54
		game.reset_foot(game.stations.world_p(l,Vector2(0,front+1.28)))
		if along(l,Vector2(0,front-.57))>.14:blocked.append(int(l.id))
		game.stations.door_state[l.id]=old;total+=1
	note("building_thresholds",{"tested":total,"failed_ids":blocked})

func tap(code:Key):
	await key_event(code,true);await key_event(code,false)

func click_button(id,f=.5,right=false):
	for i in 2:await game.get_tree().process_frame
	var hud=game.hud
	for target in hud.targets:
		if target[1]!=id:continue
		var rect=target[0]
		for pressed in [true,false]:
			var ev=InputEventMouseButton.new();ev.button_index=MOUSE_BUTTON_RIGHT if right else MOUSE_BUTTON_LEFT
			ev.position=rect.position+rect.size*Vector2(f,.5);ev.global_position=ev.position
			ev.pressed=pressed;ev.set_meta("trial_input",true);game.get_viewport().push_input(ev,true)
			await game.get_tree().process_frame
		return true
	note("missing_button_"+id,true)
	return false

func options_test():
	var hud=game.hud
	var w=game.weather
	var begin=w.minutes;var day=w.day
	w.advance(1200.)
	note("time_cycle",{"elapsed_days":w.day-day,"minute_error":absf(w.minutes-begin),"start_day":day})
	w.day=day
	await tap(KEY_ESCAPE)
	var paused=w.minutes
	for i in 5:await game.get_tree().process_frame
	note("clock_paused",w.minutes==paused)
	if pictures:
		await click_button("settings")
		await click_button("slide.fpp",.715)
		await click_button("on.invert")
		await click_button("tab.4")
		await click_button("bind.light")
		await tap(KEY_J)
		await photo(18,"bindings")
		await click_button("apply")
		var config=game.Settings.new(game.opt.path)
		game.first=true;game.elevation=0.;game.heading=0.
		game.mouse_look(Vector2(100,25))
		note("settings_click_save",{"reopened":config.loaded,"sensitivity":config.values.fpp,"invert":config.values.invert,"rebound_to_j":config.keys.light==KEY_J,"yaw":game.heading,"pitch":game.elevation})
		game.opt.reset();game.apply_options();game.first=false;game.hud.tab=0
		await tap(KEY_ESCAPE)
	await tap(KEY_ESCAPE)
	if hud.mode!="":hud.open_panel("")

func supplies_test():
	var l=game.stations.lot_by_id[int(game.region.places[0].site)];var room=game.stations.specs[l.preset];var front=room.d*.5
	game.travel(0)
	near_lot(l,Vector2(0,front+1.18))
	await tap(KEY_V)
	if float(game.stations.door_state.get(l.id,0))>.5:
		await tap(KEY_F)
		for i in 46:game.stations.tick(1./60.)
	near_lot(l,Vector2(0,front+.47));game.loot.refresh(true)
	var closed=game.loot.nearby().is_empty()
	await tap(KEY_F)
	for i in 46:game.stations.tick(1./60.)
	game.qa=false
	await key_event(KEY_W,true)
	for i in 135:
		await game.get_tree().physics_frame
		if game.stations.local_p(l,game.p).y<front-1.31:break
	await key_event(KEY_W,false)
	game.qa=true
	game.loot.refresh(true)
	var near=game.loot.nearby()
	var keys=[]
	for item in near:keys.append(item.key)
	var spot=game.p
	await tap(KEY_F)
	var got=game.loot.bag.size()
	await tap(KEY_TAB)
	var inv=game.hud.mode=="pack"
	for item in game.loot.nearby():
		if item.key in ["ammo","serum","wrap"]:
			if pictures:await click_button("get."+item.id)
			else:game.loot.take(item)
	var inventory=game.loot.bag.duplicate()
	if pictures:await click_button("use.ammo",.5,true)
	else:game.loot.drop("ammo")
	var dropped=not game.loot.bag.has("ammo") and game.loot.drops.size()==1
	await tap(KEY_TAB)
	game.travel(2);game.travel(0);game.reset_foot(spot);game.loot.refresh(true)
	await tap(KEY_F)
	var restored=game.loot.bag==inventory
	var total_before=game.loot.weight()
	game.loot.use("ammo")
	var used=game.matchplay.reserve==52 and game.loot.weight()<total_before
	game.health=50.;game.loot.use("wrap")
	var heal=game.health;game.health=100.
	note("scavenging",{"blocked_by_door":closed,"real_walk_in":game.stations.inside_at(spot).get("id")==l.id,"first":game.first,"items":keys,"F_pickup":got>0,"Tab":inv,"inventory":inventory,"dropped":dropped,"recovered":restored,"ammo":used,"healed":heal,"world_items":game.loot.records.size()})
	game.stance(2)
	for step in 23:game.walk(1./60.,Vector2.ZERO,false)
	var midway=game.posture_blend
	game.stance(0)
	game.walk(1./60.,Vector2.ZERO,false)
	var reversal=midway>1. and midway-game.posture_blend>0. and midway-game.posture_blend<.06
	for step in 44:game.walk(1./60.,Vector2.ZERO,false)
	note("stance_reversal",reversal and game.posture_blend==0.)
	await tap(KEY_C)
	for step in 24:game.walk(1./60.,Vector2.ZERO,false)
	game.update_camera(1,true);var low=game.cam.position.y-game.altitude
	await tap(KEY_Z)
	for step in 36:game.walk(1./60.,Vector2.ZERO,false)
	game.update_camera(1,true);var crawl=game.cam.position.y-game.altitude
	await tap(KEY_Z);await tap(KEY_V)
	for step in 60:game.walk(1./60.,Vector2.ZERO,false)
	note("stances",{"crouch":low,"prone":crawl,"stand":game.pose==0 and not game.first})
	game.weather.change(0,3);game.elevation=.06;game.travel(0);game.hud.secs=0.
	await tap(KEY_L);await photo(19,"night");await tap(KEY_L)
	game.weather.change(0,0)

func outer_test():
	var results_outer=[]
	for i in range(10,16):
		game.travel(i);var place=game.region.places[i]
		var lot=game.stations.lot_by_id[int(place.site)]
		var ok=game.valid_foot(game.p,game.altitude)
		results_outer.append([i,ok,game.p.distance_to(Vector2(place.x,place.z)),game.altitude,game.stations.objects.has(lot.id)])
		if i==10:game.hud.secs=0.;await photo(20,"outer")
	note("outer",results_outer)
	var a=Vector2(3104.6,2400.9);var b=Vector2(2812.4,2258.3);var vec=(b-a).normalized()
	var start=a.lerp(b,.06);var c=game.cars[0]
	game.land.recenter(start,true);game.stations.update_places(start,true);game.loot.refresh(true)
	c.planar=start;c.rotation.y=atan2(-vec.x,-vec.y);c.speed=0.;c.steer=0.;c.place(1.,true)
	game.reset_foot(start+c.side()*1.91)
	await tap(KEY_F);var entered=game.vehicle==c
	game.hud.secs=0.;game.elevation=.167;game.heading=c.rotation.y;game.distance=3.15
	var peak=0.;var pre_fuel=c.fuel
	for i in 1500:
		c.drive(1./60.,1.,0.,false,true)
		peak=maxf(peak,c.speed)
		if i%40==0:game.land.recenter(c.planar);game.stations.update_places(c.planar)
		if c.planar.distance_to(start)>234. or i>20 and c.speed==0.:break
	populate();await photo(21,"route530")
	for i in 240:c.drive(1./60.,0.,0.,true)
	await tap(KEY_F)
	note("old_boundary_drive",{"mounted":entered,"peak_kmh":peak*3.6,"fuel_burned":pre_fuel-c.fuel,"meters":c.planar.distance_to(start),"crossed":c.planar.x<game.region.ox and start.x>game.region.ox,"dismounted":not game.vehicle})

func simulate_click():
	var e=InputEventMouseButton.new()
	e.set_meta("trial_input",true);e.pressed=true;e.button_index=MOUSE_BUTTON_LEFT
	game.get_viewport().push_input(e,true)
	e.pressed=false;game.get_viewport().push_input(e,true)

func fresh_round():
	game.matchplay.queue_free();game.matchplay=load("res://scripts/outbreak.gd").new()
	game.add_child(game.matchplay);game.matchplay.setup(game)
	game.health=100.;game.stamina=100.;game.first=false
	game.pose=0;game.set_actor(false)
	game.hud.open_panel("lobby")

func set_target(b,a,meters):
	a.p=game.p-Vector2(sin(game.heading),cos(game.heading))*meters
	a.y=game.land.ground(a.p);a.yaw=game.heading+PI;a.cd=0.;a.target=0
	b.player.p=game.p;b.player.y=game.altitude;b.draw_agents(1.,true)

func bio_test():
	var b=game.matchplay
	game.weather.change(0,0);game.travel(9);populate()
	game.hud.open_panel("lobby")
	game.heading=PI*.5;game.person.rotation.y=game.heading;game.elevation=.085;game.update_camera(1,true)
	if pictures:
		await click_button("role.1");await click_button("begin")
		note("lobby_start",b.active and not game.infected())
	if not b.active:b.start(1,32,120.,802)
	var z=b.agents[1];var before=z.p
	game.qa=false
	await key_event(KEY_W,true)
	for i in 17:await game.get_tree().physics_frame
	await key_event(KEY_W,false)
	game.qa=true
	note("population",{"participants":b.people,"npc":b.npc_total,"humans":b.counts[0],"infected":b.counts[1],"age":b.age,"simulated_seconds":b.run_seconds,"ai_motion":z.p.distance_to(before)})
	await tap(KEY_V)
	set_target(b,z,6.6)
	game.elevation=.084;game.update_camera(1,true)
	await photo(23,"survivor")
	simulate_click()
	var hp=z.hp
	await tap(KEY_R);b.tick(1.6)
	note("defense",{"target_health":hp,"ammo":b.magazine,"reserve":b.reserve})
	await perf_sample("round")
	var l=game.stations.lot_by_id[int(game.region.places[0].site)]
	var front=game.stations.specs[l.preset].d*.5
	game.stations.door_state[l.id]=0.
	var door_blocks=not b.clear_path(game.stations.world_p(l,Vector2(0,front+.7)),game.stations.world_p(l,Vector2(0,front-.8)),l.pad+1.,l.pad+1.)
	z.cd=0.;b.player.inc=-1.;b.player.wounds=0
	var first_clean=not b.bite(z,b.player,.74)
	z.cd=0.;z.life=1.
	var second=b.bite(z,b.player,.99)
	var reset=z.life
	game.loot.use("wrap")
	var hidden=b.player.inc>0 and not b.wounded()
	b.player.suppression=60.;var left=b.player.inc;b.advance_agent(b.player,12.)
	var slowed=left-b.player.inc<.06
	game.travel(4)
	var med=game.stations.lot_by_id[int(game.region.places[4].site)]
	near_lot(med,Vector2(0,game.stations.specs[med.preset].d*.5-1.6))
	game.loot.bag["blood"]=1;game.loot.use("blood")
	var clean=b.player.inc<0.
	z.cd=0.;b.bite(z,b.player,.13)
	var latched=b.player.inc>0
	b.advance_agent(b.player,83.)
	var changed=game.infected() and game.loot.bag.is_empty()
	b.visual(.016)
	var model_changed=game.actor.scene_file_path.ends_with("infected.glb") and game.clips.has("rush") and not game.clips.has("run")
	var npc_view=z.obj!=null and z.obj.scene_file_path.ends_with("infected.glb")
	note("rig_swap",{"player":model_changed,"npc":npc_view,"gear_removed":not game.performer.kit.visible and not game.performer.world[0].visible,"infected_clips":game.clips.size()})
	note("infection",{"door":door_blocks,"first_clean":first_clean,"second_guaranteed":second,"life_reset":reset,"wound_treated_hidden":hidden,"suppressed":slowed,"blood":clean,"new_exposure":latched,"converted":changed})
	game.travel(9);game.heading=PI*.5;game.elevation=.067;game.hud.secs=0.
	var victim
	for a in b.agents:
		if a.id>0 and not a.zombie:victim=a;break
	set_target(b,victim,1.44);b.player.cd=0.;victim.wounds=1;victim.inc=-1.;b.player.life=2.
	await photo(24,"infected")
	simulate_click()
	var turns=b.player.turns
	var civilian=b.agents[b.people]
	civilian.wounds=1;b.player.life=2.;b.player.cd=0.;b.bite(b.player,civilian,.99)
	note("play_infected",{"click":victim.inc>0,"turns":turns,"npc_no_score":b.player.turns==turns,"npc_restored":b.player.life,"restrictions":game.context().is_empty() and game.loot.nearby().is_empty()})
	b.player.life=.0001;b.tick(.1)
	note("expiry",b.finished and game.hud.mode=="result")
	await photo(25,"round-end")
	fresh_round();b=game.matchplay;game.travel(0);game.hud.open_panel("lobby")
	if pictures:
		await click_button("role.2");await click_button("people.16");await click_button("duration.1");await click_button("begin")
	if not b.active:b.start(2,16,60.,805)
	note("infected_lobby",b.active and game.infected() and b.day()==4 and b.people==16 and b.day_length==60.)
	for a in b.agents:
		if not a.zombie and not a.npc:a.inc=.5
	b.recount();note("infected_win",b.finished and b.result.contains("感染者"))
	fresh_round();b=game.matchplay;b.start(0,32,120.,803)
	var peace=b.day()==1 and b.counts[1]==0
	b.fire();var peaceful=b.magazine==12
	b.age=1.;b.fire();b.player.cd=0.;b.fire();b.player.cd=0.;b.fire()
	var jailed=b.jail
	b.age=2.99999;b.tick(.12)
	var outbreak=b.exploded and not b.jail
	b.age=30.;b.recount()
	note("season",{"peace":peace and peaceful,"detained":jailed,"outbreak":outbreak,"human_win":b.finished and b.result.contains("人类")})

func film():
	if not pictures:return
	var folder=output.path_join("motion")
	DirAccess.make_dir_recursive_absolute(folder)
	fresh_round()
	var b=game.matchplay
	b.start(1,16,120.,734)
	game.travel(9);populate()
	game.hud.hud_hidden=true;game.hud.mini.hide();game.hud.queue_redraw()
	game.weather.change(0,0)
	game.set_process(false)
	var path=game.region.air[0][1]
	var a=Vector2(path[0][0],path[0][1]);var z=Vector2(path[-1][0],path[-1][1])
	var dir=a.direction_to(z);var right=Vector2(-dir.y,dir.x)
	game.reset_foot(a.lerp(z,.38)+right*4.)
	game.heading=atan2(-dir.x,-dir.y);game.person.rotation.y=game.heading;game.elevation=.022
	game.anim.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	game.pose=0;game.posture_blend=0.;game.velocity=Vector2.ZERO
	game.update_camera(1,true)
	game.weather.tick(.1,game.cam.position,false)
	var modifier=game.actor.find_children("*","SkeletonModifier3D",true,false)[0]
	var sample=[]
	var gap=0.
	var dt=1./60.
	for j in 480:
		if j==144:game.stance(1)
		if j==170:game.stance(2)
		if j==202:game.stance(0)
		if j==323:
			gap=modifier.max_gap
			b.turn(b.player)
			game.anim.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		if j in [89,261]:b.magazine=8;b.reload()
		if j in [403,451]:b.player.impact=.46
		game.first=(j>=236 and j<323) or j>=430
		game.aiming=(j>=65 and j<89) or (j>=241 and j<261) or (j>=313 and j<323)
		var moving=j<63 or (j>=154 and j<165) or (j>=184 and j<201) or (j>=361 and j<402) or (j>=431 and j<451)
		var running=(j>=18 and j<63) or j>=374
		for step in 2:
			game.walk(dt,Vector2(0,1 if moving else 0),running)
			game.anim.advance(dt)
			b.reload_left=maxf(0.,b.reload_left-dt);b.player.impact=maxf(0.,b.player.impact-dt)
			game.update_camera(dt)
			b.visual(dt)
		if not game.first:
			game.person.show()
			var center=.855-.224*smoothstep(0.,1.,game.posture_blend)-.34*game.performer.lift
			var focus=game.person.position+Vector3.UP*center
			var angle=-.62+.027*j
			var distance=2.72
			if j>=65 and j<144:
				distance=1.74;angle=1.66-.036*(j-65)
				focus=game.person.position+Vector3.UP*1.166
			elif j>=144 and j<236:angle=-1.06+.006*(j-144);distance=2.67-.47*game.performer.lift
			elif j>=323:
				angle=-.49+.021*(j-323);distance=1.89+.82*smoothstep(338.,366.,j)
				focus.y+=.26*(1.-smoothstep(341.,363.,j))
			var lateral=(right*sin(angle)+dir*cos(angle))*distance
			game.cam.fov=42.
			game.cam.position=focus+Vector3(lateral.x,.329+.19*game.performer.lift,lateral.y)
			game.cam.look_at(focus)
		if j in [32,78,108,159,179,192,213,255,280,342,381,407,457]:
			sample.append([j,game.anim.current_animation,game.first,game.infected(),snappedf(game.posture_blend,.01)])
		await RenderingServer.frame_post_draw
		var frame=game.get_viewport().get_texture().get_image()
		frame.resize(1152,648,Image.INTERPOLATE_LANCZOS)
		frame.save_jpg(folder.path_join("%04d.jpg"%j),.957)
	note("cast",{"samples":sample,"frames":480,"fps":30,"arm_gap_m":gap,"infected_clips":game.clips.size(),"converted":game.actor.scene_file_path.ends_with("infected.glb")})
	game.anim.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE
	game.first=false;game.aiming=false;game.hud.hud_hidden=false;game.set_process(true)
	fresh_round();game.travel(0);game.hud.open_panel("");game.update_camera(1,true)

func capture_motion():
	if not pictures:return
	var camera=game.cam
	var initial=game.p;var initial_yaw=game.heading;var before=game.hud.hud_hidden
	game.travel(9);populate()
	game.hud.hud_hidden=true;game.pose=0;game.elevation=.224;game.distance=2.79
	var list=["Idle","Walk","Jog","Run","Crouch","Creep","Prone","Crawl","Guard","Fold","Creep","Leap","SlideLeft","Reverse","PivotRight"]
	var rig=game.actor.find_children("*","Skeleton3D",true,false)[0]
	var samples=[]
	game.anim.speed_scale=0.
	var out=Image.create(340*5,374*list.size(),false,Image.FORMAT_RGB8)
	for j in list.size():
		var action=list[j]
		for i in 5:
			game.heading=1.40;game.person.rotation.y=0.;game.anim.play(action,0.)
			game.anim.seek(game.anim.get_animation(action).length*(.027+.2*i),true)
			game.update_camera(1,true)
			await game.get_tree().process_frame
			await RenderingServer.frame_post_draw
			var s=game.get_viewport().get_texture().get_image();s.convert(Image.FORMAT_RGB8)
			var tile=s.get_region(Rect2i(int(s.get_width()*.5)-600,0,814,810));tile.resize(340,374);out.blit_rect(tile,Rect2i(0,0,340,374),Vector2i(i*340,j*374))
			if i==3:samples.append(snappedf(rig.get_bone_global_pose(rig.find_bone("LeftAnkle")).origin.y,.01))
	out.save_jpg(output.path_join("motion.jpg"),.92)
	note("skeleton",{"bones":rig.get_bone_count(),"ankles":samples,"clips":game.clips.size()})
	game.hud.hud_hidden=before;game.anim.speed_scale=1.;game.pose=0;game.reset_foot(initial);game.heading=initial_yaw;game.person.rotation.y=initial_yaw;game.play_anim("idle")
	game.land.recenter(initial,true);game.stations.update_places(initial,true)
	game.distance=3.;game.elevation=.18;game.update_camera(1,true)

func run(world,dir):
	game=world;output=dir;DirAccess.make_dir_recursive_absolute(dir)
	pictures=DisplayServer.get_name()!="headless"
	note("previous_run_settings",{"loaded":game.opt.loaded,"fpp":game.opt.values.fpp,"invert":game.opt.values.invert,"rebound_to_j":game.opt.keys.light==KEY_J})
	game.opt.reset();game.apply_options()
	note("adapter",RenderingServer.get_video_adapter_name());note("runtime",Engine.get_version_info().string)
	note("resident_clips",game.clips);note("forest_entries",int(game.region.trees));note("lot_count",game.region.lots.size())
	var enterable=0
	for l in game.region.lots:
		if l.has("preset"):enterable+=1
	note("enterable",enterable)
	if "--cast" in OS.get_cmdline_user_args():
		await film()
		game.close_game()
		return
	populate();game.hud.secs=0.
	await photo(1,"arrival")
	game.hud.open_panel("lobby");await photo(22,"lobby");game.hud.open_panel("")
	await perf_sample("town")
	await key_event(KEY_V,true);await key_event(KEY_V,false)
	await photo(12,"fpp")
	await key_event(KEY_F,true);await key_event(KEY_F,false)
	game.elevation=.08
	await photo(13,"cockpit")
	note("cockpit",game.vehicle!=null and game.first and not game.person.visible)
	await key_event(KEY_F,true);await key_event(KEY_F,false)
	await key_event(KEY_V,true);await key_event(KEY_V,false)
	game.reset_foot(game.cars[0].planar+game.cars[0].side()*2.72-game.cars[0].forward()*1.18)
	game.hud.open_panel("settings")
	await photo(14,"settings")
	game.hud.open_panel("")
	game.hud.secs=0.
	await native_input_test()
	var pos=game.p;game.walk(.11,Vector2(0,1),false);note("walk_distance_m",game.p.distance_to(pos));game.reset_foot(pos)
	for index in 3:
		var car=game.cars[index];var before=car.planar;var yaw=car.rotation.y
		game.reset_foot(car.planar-car.side()*1.85);var enter=game.toggle_vehicle() and game.vehicle==car
		if not enter:
			note("drive_"+car.kind,{"enter":false});continue
		var top=0.
		for i in range(100):
			car.drive(1./60.,1.,.22 if i>25 else 0.,false);top=maxf(top,car.speed)
		var meters=car.planar.distance_to(before);var steer=absf(angle_difference(yaw,car.rotation.y))
		car.headlights();var lit=car.lit
		if index==0:
			game.heading=car.rotation.y+.64;game.elevation=.245
			await photo(2,"sedan")
		for i in range(130):car.drive(1./60.,0.,0.,true)
		for i in range(32):car.drive(1./60.,-1.,0.,false)
		var reverse=car.speed
		for i in range(80):car.drive(1./60.,0.,0.,true)
		var exit_ok=game.toggle_vehicle() and game.vehicle==null
		note("drive_"+car.kind,{"enter":enter,"meters":meters,"peak_mps":top,"turn_rad":steer,"reverse_mps":reverse,"lights":lit,"exit":exit_ok})
		car.planar=before;car.rotation.y=yaw;car.place(1,true);if car.lit:car.headlights()
	for ix in range(6):
		game.travel(ix);var l=game.stations.lot_by_id[int(game.region.places[ix].site)];var spec=game.stations.specs[l.preset]
		near_lot(l,Vector2(0,spec.d*.5+1.21));game.distance=2.65;game.elevation=.12
		var blocked=along(l,Vector2(0,spec.d*.5-.38))>.28
		game.interact();for j in range(45):game.stations.tick(1./60.)
		var open=float(game.stations.door_state.get(l.id,0.))>1.47
		var through=along(l,Vector2(0,spec.d*.5-.52))<.14
		note("door_"+l.preset,{"closed_blocks":blocked,"opens":open,"walked_inside":through})
		if ix==0:
			along(l,Vector2(0,spec.d*.5-3.));game.heading=l.yaw-.43
			game.hud.secs=0.;await photo(3,"general-store")
			game.toggle_view();game.elevation=.28;await photo(15,"inside")
			game.hud.open_panel("pack");await photo(16,"inventory");game.hud.open_panel("")
			game.toggle_view()
		if ix==1:
			var stair=spec.stairs
			near_lot(l,Vector2(stair[0],stair[2]+.20));var bottom=game.altitude
			var stair_reached=along(l,Vector2(stair[0],stair[3]-.29))
			note("upper_floor",{"rise_m":game.altitude-bottom,"endpoint_error_m":stair_reached})
			var bed_view=game.stations.world_p(l,Vector2(.85,.85));var bed=game.stations.world_p(l,Vector2(3.5,4.2))
			game.p=bed_view;game.person.position=Vector3(bed_view.x,game.altitude,bed_view.y)
			game.heading=atan2(bed_view.x-bed.x,bed_view.y-bed.y);game.person.rotation.y=game.heading;game.elevation=.16
			await photo(4,"upstairs")
			var ext=game.stations.world_p(l,Vector2(2.65,spec.d*.5+5.5))
			game.reset_foot(ext);var direction=l.center-ext;game.heading=atan2(-direction.x,-direction.y);game.person.rotation.y=game.heading
			game.elevation=-.11;game.distance=3.9;await photo(5,"timber-house")
		if ix==2:
			near_lot(l,Vector2(-1.2,3.8));game.heading=l.yaw-.45;game.elevation=.11
			await photo(6,"cafe")
	game.travel(6);game.distance=4.1;populate()
	note("bridge",{"on_deck":game.land.on_bridge(game.p),"supports":game.land.ground(game.p),"terrain":game.land.height_at(game.p.x,game.p.y)})
	game.heading=-.65;game.person.rotation.y=game.heading;game.elevation=.09;await photo(7,"river")
	game.travel(7);populate();game.heading=-.48;game.person.rotation.y=game.heading;game.elevation=.12;await photo(8,"trail")
	await perf_sample("forest")
	if pictures:
		game.change_quality();populate();await perf_sample("forest_standard");game.change_quality()
	game.travel(8);populate()
	note("slope",{"altitude":game.altitude+160,"local_trunk_cells":game.land.trunk_grid.size(),"streamed_woods":game.land.forest_nodes.size()})
	game.elevation=.08;await photo(9,"hillside")
	game.weather.change(3,2);game.weather.tick(.05,game.cam.position,false)
	note("weather",{"rain":game.weather.rain.visible,"wet":game.assets.ground.get_shader_parameter("wet")})
	await photo(10,"rain")
	game.hud.open_panel("map");game.hud.select_place(8)
	await photo(11,"atlas");note("atlas_open",game.hud.mode=="map");game.hud.open_panel("")
	await options_test();await supplies_test();await outer_test()
	game.travel(0);game.hud.secs=0.;game.hud.open_panel("menu");await photo(17,"menu");game.hud.open_panel("")
	check_entrances()
	await capture_motion()
	if "--film" in OS.get_cmdline_user_args():await film()
	await bio_test()
	fresh_round();var full=game.matchplay
	game.travel(0);game.hud.open_panel("lobby");full.start(1,128,120.,408)
	game.qa=false
	await perf_sample("128_town")
	game.qa=true
	note("crowd_test",{"total":full.agents.size(),"rendered":full.render_count,"infected":full.counts[1],"active":full.active})
	note("complete",true);game.close_game()
