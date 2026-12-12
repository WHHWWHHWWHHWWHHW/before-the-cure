extends Node3D

const Resident=preload("res://models/resident.glb")
const Infected=preload("res://models/infected.glb")
const JOBS=["医生","护士","药剂师","警察","退伍军人","猎人","消防员","电气工程师","机修工","木匠","农夫","厨师","渔夫"]
const SKINS=["#bb7653","#7b9d90","#b3a67d","#7189a3","#9c937c","#808371","#beaf9b"]
var game
var player={}
var agents=[]
var rng=RandomNumberGenerator.new()
var active=false
var finished=false
var result=""
var day_length=120.
var age=0.
var started_at=0.
var exploded=false
var people=32
var npc_total=38
var counts=[0,0,0,0]
var player_turns=0
var kills=0
var satiety=100.
var strikes=0
var jail=false
var funds=1000
var job="医生"
var ai_step=0.
var hit_time=0.
var flash=0.
var hurt=0.
var reload_left=0.
var magazine=12
var reserve=36
var muzzle=OmniLight3D.new()
var door_hp={}
var target_timer=0.
var heart=AudioStreamPlayer.new()
var ambience_time=0.
var run_seconds=0.
var render_count=0
var selection=0

func setup(world):
	game=world
	rng.randomize()
	player=agent(0,game.p,false)
	game.cam.add_child(muzzle);muzzle.position=Vector3(.09,-.1,-.55);muzzle.light_color=Color("#ffc179");muzzle.omni_range=3.;muzzle.hide()
	add_child(heart);heart.stream=load("res://audio/pulse.wav")

func agent(id:int,p:Vector2,npc:bool)->Dictionary:
	return {"id":id,"p":p,"y":game.land.ground(p),"npc":npc,"zombie":false,"alive":true,"life":7.,"inc":-1.,"wounds":0,"suppression":0.,"hp":100.,"cd":0.,"target":-1,"anchor":p,"goal":p,"next":0.,"v":Vector2.ZERO,"obj":null,"anim":null,"mesh":null,"stuck":0.,"impact":0.,"turns":0,"yaw":rng.randf_range(-PI,PI),"until":0.,"home":-1,"route":Vector2.ZERO,"remember":-1.,"tint":null}
func day()->int:return clampi(int(age)+1,1,30)
func phase()->String:return ["和平期","法治期","恐慌期","爆发期"][mini(day()-1,3)]
func clock(seconds:float)->String:
	var n=maxi(0,ceili(seconds));return "%02d:%02d"%[int(n/60),n%60]
func wounded()->bool:return player.wounds>0
func clinic()->bool:
	var l=game.stations.inside_at(game.p)
	return l.get("preset","")=="lodge"
func treat(cure:bool):
	player.wounds=0
	if cure:player.inc=-1.;player.suppression=0.
func nourish():satiety=minf(100.,satiety+(80 if job=="厨师" else 40))
func power()->float:return clampf(player.life/7.,0.,1.)
func choose_spawn(anchor:Vector2,r1,r2)->Vector2:
	for i in range(65):
		var p=anchor+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(r1,r2)
		if game.land.limits(p,.32) or game.stations.inside_at(p):continue
		if game.valid_foot(p,game.land.ground(p)):return p
	return anchor
func start(mode:int,total:int,seconds:float,seed_value=-1):
	if active or finished:return
	if seed_value>=0:rng.seed=seed_value
	day_length=seconds;people=total;npc_total=roundi(people*1.2)
	age=0. if mode==0 else 3.;started_at=age
	job=JOBS[rng.randi_range(0,JOBS.size()-1)];funds=rng.randi_range(800,1200)
	player=agent(0,game.p,false);agents=[player]
	for i in range(1,people+npc_total):
		var npc=i>=people
		var pt=game.region.places[0]
		var near=i<=mini(7,people-1) or (npc and i<people+5)
		if not near:
			var k=[0,1,2,3,4,5,9,0,1,2,3,4,5,9,0,1,2,3,4,5,10,11,12,13,14,15][i%26]
			if not npc and k>=10:k=i%6
			pt=game.region.places[k]
		var pos=choose_spawn(Vector2(pt.x,pt.z),6 if near else 4,53 if near else 87)
		if i==1 or i==2:
			var ahead=Vector2(-sin(game.heading),-cos(game.heading))
			pos=choose_spawn(game.p+ahead.rotated(.57 if i==1 else -.64)*(21 if i==1 else 31),0.,7.)
		var a=agent(i,pos,npc)
		if pt.has("site"):a.home=int(pt.site)
		agents.append(a)
	selection=mode;active=true
	game.loot.bag={"wrap":2,"beans":2,"drink":1}
	if age>=3.:outbreak(mode)
	game.hud.open_panel("");game.hud.secs=0.
	think();draw_agents(.1,true);recount()
func outbreak(mode:int):
	if exploded:return
	exploded=true
	var ids=[]
	for i in people:
		if agents[i].alive and (i!=0 or mode!=1):ids.append(i)
	for i in range(ids.size()-1,0,-1):
		var j=rng.randi_range(0,i);var temp=ids[i];ids[i]=ids[j];ids[j]=temp
	if mode==1:ids.erase(1);ids.push_front(1)
	elif mode==2:ids.erase(0);ids.push_front(0)
	for i in mini(ids.size(),maxi(1,roundi(people*.1))):turn(agents[ids[i]])
	jail=false

func turn(a):
	if a.zombie or not a.alive:return
	a.zombie=true;a.life=7.;a.inc=-1.;a.wounds=0;a.hp=100.;a.suppression=0.;a.cd=.55;a.target=-1
	if a.id==0:
		game.health=100.;game.boost=0.;game.auto_run=false;game.pose=0;game.torch.hide()
		if game.vehicle:
			game.vehicle.speed=0.
			if not game.toggle_vehicle():
				var old=game.vehicle;old.set_occupied(false);game.vehicle=null
				game.reset_foot(choose_spawn(old.planar,2.7,6.))
		game.loot.bag.clear();game.aiming=false;reload_left=0.;game.hud.message("已转化为感染者",3.)
		game.set_actor(true)
	elif a.obj:
		a.obj.hide();a.obj.queue_free()
		a.obj=null;a.mesh=null;a.anim=null
func bite(src,victim,roll=-1.):
	if not src.alive or not src.zombie or not victim.alive or victim.zombie or src.cd>0:return false
	if victim.id==0 and game.vehicle:return false
	src.cd=1.56;src.impact=.44;victim.wounds+=1
	if victim.id==0:
		hurt=.53;game.hud.message("被咬伤　　打开背包处理伤口");game.cue("snarl")
	if src.id==0:
		hit_time=.27;game.cue("snarl")
	if roll<0:roll=rng.randf()
	if victim.inc<0 and (victim.wounds>=2 or roll<.50):
		victim.inc=.5
		if not (src.npc and victim.npc):src.life=7.
		if not victim.npc:src.turns+=1
		if src.id==0:player_turns=src.turns
		return true
	return false

func damage(a,amount,who):
	if not a.alive:return
	a.hp-=amount
	if a.id==0:
		game.health=maxf(0.,game.health-amount);a.hp=game.health;hurt=.33
	if who==0:hit_time=.23
	if a.hp<=0:
		a.alive=false;a.until=age
		if a.obj:a.obj.queue_free();a.obj=null
		if who==0:kills+=1
		if a.id==0:end_round("你已出局")
func advance_agent(a,dt):
	if not a.alive:return
	var rate=dt/day_length
	a.cd=maxf(0.,a.cd-dt);a.impact=maxf(0.,a.impact-dt)
	if a.zombie:
		a.life-=rate
		if a.life<=0:damage(a,999.,-1)
	elif a.inc>=0:
		a.inc-=rate*(1.30 if a.v.length()>4. else .80 if a.v.length()<.3 else 1.)*(.42 if a.suppression>0 else 1.)
		if a.inc<=0.:turn(a)
	a.suppression=maxf(0.,a.suppression-dt)
func recount():
	counts=[0,0,0,0];var exposed=0
	for a in agents:
		if not a.alive:continue
		counts[int(a.zombie)+int(a.npc)*2]+=1
		if not a.npc and a.inc>=0:exposed+=1
	if counts[0]<=exposed:end_round("感染者获胜")
	elif age>=30.:end_round("解药问世　人类获胜")
	elif exploded and counts[1]+counts[3]==0:
		for a in agents:
			if a.alive and a.inc>=0:return
		end_round("感染消退　人类获胜")
func end_round(reason):
	if finished:return
	finished=true;active=false;result=reason
	if game.vehicle:game.vehicle.set_occupied(false)
	game.hud.secs=0.;game.hud.open_panel("result")
func tick(dt):
	if not active:return
	age+=dt/day_length;run_seconds+=dt
	if not exploded and age>=3.:outbreak(0)
	player.p=game.focus_point();player.y=game.focus_height();player.v=game.velocity;player.hp=game.health
	if not player.zombie:
		satiety=maxf(0.,satiety-dt/day_length*20.)
		if satiety<=0:game.health=maxf(0.,game.health-dt/day_length*25.)
		if game.health<=0.:damage(player,1000,-1);return
	hit_time=maxf(0.,hit_time-dt);hurt=maxf(0.,hurt-dt);flash=maxf(0.,flash-dt)
	if reload_left>0:
		reload_left-=dt
		if reload_left<=0:
			var add=mini(12-magazine,reserve);reserve-=add;magazine+=add
	for a in agents:advance_agent(a,dt)
	if not active:return
	target_timer-=dt;ai_step+=dt
	if target_timer<=0:
		target_timer=.36;think();recount()
		if not active:return
	if ai_step>=.097:
		simulate(ai_step);ai_step=0.
	draw_agents(dt)
	ambience_time-=dt
	if ambience_time<=0:
		ambience_time=1.1
		if not player.zombie:
			for a in agents:
				if a.zombie and a.alive and a.p.distance_squared_to(player.p)<106.:
					if not heart.playing:heart.volume_db=game.fx.volume_db-1.;heart.play()
					break

func clear_path(a:Vector2,b:Vector2,ay:float,by:float,check_cars=true)->bool:
	var n=ceili(a.distance_to(b)/.24)
	for i in range(1,n):
		var t=float(i)/n;var p=a.lerp(b,t);var h=lerpf(ay,by,t)
		if h<game.land.height_at(p.x,p.y) or game.stations.blocked(p,h-.035,h+.035,.074):return false
		if check_cars and i%2==1:
			for c in game.cars:
				if p.distance_squared_to(c.planar)<8.5 and h<c.position.y+1.53 and c.contains_point(p,.11):return false
		for trunk in game.land.trunk_grid.get(int(p.x/12)+int(p.y/12)*1200,[]):
			if p.distance_squared_to(Vector2(trunk.x,trunk.z))<trunk.y*trunk.y:return false
	return true
func think():
	var grid={}
	for a in agents:
		if not a.alive:continue
		var cell=Vector2i(a.p/60)
		if not grid.has(cell):grid[cell]=[]
		grid[cell].append(a)
	for a in agents:
		if a.id==0 or not a.alive:continue
		a.target=-1
		if not exploded:continue
		var cell=Vector2i(a.p/60)
		var best=3100. if a.zombie else 650.
		for x in range(-1,2):
			for z in range(-1,2):
				for b in grid.get(cell+Vector2i(x,z),[]):
					if a.zombie==b.zombie or (b.id==0 and game.vehicle):continue
					if b.inc>=0 and b.id!=0:continue
					var d=a.p.distance_squared_to(b.p)
					if b.id==0:d*=.60 if a.zombie else 1.18
					if d<best:best=d;a.target=b.id
func move_agent(a,dir,speed,dt):
	var dist=dt*speed
	var old=a.p;var near=old.distance_squared_to(player.p)<10000.
	var side=1. if a.id%2==0 else -1.
	if a.stuck>0.:dir=a.route;a.stuck-=dt
	for angle in [0.,.72*side,-.72*side,1.46*side,-1.46*side,2.8*side]:
		var v=dir.rotated(angle)
		var p=old+v*dist
		if game.land.limits(p,.24):continue
		var y=game.stations.support(p,a.y)
		if absf(y-a.y)>.69:continue
		if game.stations.blocked(p,y+.06,y+1.63,.27):continue
		if dist>.26:
			var q=old.lerp(p,.5)
			if game.stations.blocked(q,y+.06,y+1.6,.23):continue
		if near:
			var occupied=false
			for c in game.cars:
				if c.planar.distance_squared_to(p)<10. and c.contains_point(p,.28):occupied=true;break
			if occupied:continue
		a.p=p;a.y=y;a.yaw=atan2(-v.x,-v.y)
		if absf(angle)>1. and a.stuck<=0.:a.stuck=.45;a.route=v
		break
	a.v=(a.p-old)/dt
func simulate(dt):
	for a in agents:
		if not a.alive or a.id==0:continue
		var near=a.p.distance_squared_to(player.p)<140.*140.
		a.v=Vector2.ZERO
		if a.target>=0:
			var b=agents[a.target]
			if not b.alive or a.zombie==b.zombie or (b.id==0 and game.vehicle):continue
			var delta=b.p-a.p;var dist=delta.length();var dir=delta.normalized()
			a.yaw=atan2(-dir.x,-dir.y)
			if a.zombie:
				if dist<1.64 and absf(a.y-b.y)<1.16 and clear_path(a.p,b.p,a.y+1.,b.y+1.,near):
					if a.cd<=0.:bite(a,b)
					continue
				var room=game.stations.inside_at(b.p)
				if room and game.stations.inside_at(a.p).get("id")!=room.id:
					var spec=game.stations.specs[room.preset]
					var door=game.stations.world_p(room,Vector2(0,spec.d*.5))
					var gap=door.distance_to(a.p)
					if gap<1.64 and float(game.stations.door_state.get(room.id,0.))<.78:
						if a.cd<=0.:
							a.cd=1.58;bash(room)
							if near and player.p.distance_to(door)<14:game.cue("thud")
						continue
					var goal=game.stations.world_p(room,Vector2(0,spec.d*.5+(1. if gap>1.59 else -.8)))
					dir=a.p.direction_to(goal)
				move_agent(a,dir,3.01+a.life*.332 if not a.npc else 2.82+a.life*.24,dt)
			else:
				if not a.npc and a.cd<=0. and dist<15. and age>=3. and clear_path(a.p,b.p,a.y+1.29,b.y+1.,near):
					a.cd=rng.randf_range(1.4,2.5);a.impact=.20
					if rng.randf()<.37:damage(b,16.,a.id)
					if near and a.p.distance_to(player.p)<32.:game.cue("distant")
				if dist<19:move_agent(a,(-dir).rotated(.25*sin(run_seconds+a.id)),3.02 if a.npc else 4.06,dt)
		else:
			if exploded and a.npc and not a.zombie and a.home>=0:
				var home=game.stations.lot_by_id[a.home];var spec=game.stations.specs[home.preset]
				var door=game.stations.world_p(home,Vector2(0,spec.d*.5))
				if game.stations.inside_at(a.p):continue
				if a.p.distance_to(door)<1.65:
					if game.stations.door_state.get(home.id,0.)<.6 and not game.stations.moving_doors.has(home.id):game.stations.toggle_door(home)
					a.goal=game.stations.world_p(home,Vector2(0,spec.d*.5-1.85))
				else:a.goal=door
			elif a.next<=run_seconds:
				a.next=run_seconds+rng.randf_range(4.,11.)
				a.goal=a.anchor+Vector2.from_angle(rng.randf()*TAU)*rng.randf_range(3.,112. if a.zombie else 34.)
			if a.p.distance_squared_to(a.goal)>1.:move_agent(a,a.p.direction_to(a.goal),2.36 if a.zombie else 1.25,dt)

func skin(a):
	if not a.zombie:
		a.tint=a.mesh.get_active_material(0).duplicate()
		a.tint.albedo_color=Color(SKINS[a.id%SKINS.size()])
		a.mesh.set_surface_override_material(0,a.tint)
	a.obj.scale=Vector3.ONE*(.966+.013*float(a.id%8))

func draw_agents(dt,snap=false):
	render_count=0
	for a in agents:
		if a.id==0 or not a.alive:continue
		var d=a.p.distance_squared_to(player.p)
		if d>152.*152.:
			if a.obj:a.obj.queue_free();a.obj=null;a.mesh=null;a.anim=null
			continue
		var create=a.obj==null
		if create:
			a.obj=(Infected if a.zombie else Resident).instantiate();add_child(a.obj)
			a.mesh=a.obj.find_children("*","MeshInstance3D",true,false)[0]
			a.anim=a.obj.find_children("*","AnimationPlayer",true,false)[0]
			for key in a.anim.get_animation_list():
				a.anim.get_animation(key).loop_mode=Animation.LOOP_NONE if key in ["Rake","Fold","Bound","Catch","Leap","Recover"] else Animation.LOOP_LINEAR
			skin(a)
		var next=Vector3(a.p.x,a.y,a.p.y);var blend=1. if create or snap else 1.-exp(-dt*23.)
		a.obj.position=a.obj.position.lerp(next,blend);a.obj.rotation.y=lerp_angle(a.obj.rotation.y,a.yaw,blend)
		var action="Idle" if a.v.length()<.09 else "Walk" if a.v.length()<2.1 else "Run"
		if a.zombie:action="Rake" if a.impact>0 else "Rush" if a.v.length()>2.64 else "Stalk" if a.v.length()>.1 else "Spasm"
		elif a.impact>0:action="Guard"
		if action=="Run" and not a.zombie and a.v.length()<4.5:action="Jog"
		if a.anim.current_animation!=action:
			a.anim.play(action,.063 if action=="Rake" else .16)
			if action!="Rake":a.anim.seek(fmod(float(a.id)*.377,1.)*a.anim.get_animation(action).length,false)
		a.anim.speed_scale=clampf(a.v.length()/{"Walk":1.32,"Run":4.16,"Rush":4.41,"Stalk":1.74,"Jog":2.60}.get(action,1.),.65,1.45) if action in ["Run","Walk","Jog","Rush","Stalk"] else 1.
		render_count+=1

func bash(l):
	if not l or game.stations.door_state.get(l.id,0.)>.72:return
	door_hp[l.id]=door_hp.get(l.id,3)-1
	if door_hp[l.id]<=0:
		game.stations.moving_doors[l.id]=1.54
		game.stations.ruined[l.id]=true
func reload():
	if not active or player.zombie or game.vehicle or reserve<=0 or magazine==12 or reload_left>0:return
	reload_left=1.52;game.cue("take")
func fire():
	if not active or game.vehicle or player.cd>0 or reload_left>0 or jail:return
	if day()==1:game.hud.message("和平期内无法攻击");return
	if player.zombie:
		var forward=Vector2(-sin(game.heading),-cos(game.heading))
		var target=null;var reach=2.15
		for a in agents:
			if not a.alive or a.zombie or absf(a.y-player.y)>1.38:continue
			var v=a.p-game.p
			if v.length()<reach and (v.normalized().dot(forward)>.49 or v.length()<.67) and clear_path(player.p,a.p,player.y+1.,a.y+1.):
				target=a;reach=v.length()
		if target:bite(player,target)
		else:
			var l=game.door_near()
			if l:bash(l)
			game.cue("thud");player.impact=.46;player.cd=.67
		return
	if magazine==0:reload();return
	if day()==2:
		strikes+=1
		if strikes>=3:
			jail=true;funds=maxi(0,funds-300);game.travel(5)
			var lot=game.stations.lot_by_id[int(game.region.places[5].site)]
			game.reset_foot(game.stations.world_p(lot,Vector2(0,game.stations.specs[lot.preset].d*.5-1.45)))
			game.stations.door_state[lot.id]=0.;game.stations.moving_doors[lot.id]=0.
			game.hud.message("已被拘留　　可保释或等待爆发",4.)
			return
	magazine-=1;player.cd=.23;flash=.086;game.cue("shot")
	var start=game.cam.global_position;var dir=-game.cam.global_basis.z
	var best=100.;var target=null;var height=1.
	for a in agents:
		if a.id==0 or not a.alive:continue
		var center=Vector3(a.p.x,a.y+.94,a.p.y)
		var depth=(center-start).dot(dir)
		if depth<=.2 or depth>best:continue
		var impact=start+dir*depth;var flat=Vector2(impact.x,impact.z)
		if impact.y<a.y-.05 or impact.y>a.y+1.78 or flat.distance_to(a.p)>.39:continue
		if not clear_path(player.p,a.p,player.y+game.eye_height,impact.y):continue
		if not clear_path(Vector2(start.x,start.z),a.p,start.y,impact.y):continue
		target=a;best=depth;height=impact.y-a.y
	if target:
		damage(target,(46. if job=="退伍军人" else 39.)*(1.3 if height>1.405 else 1.),0)
func visual(dt):
	game.performer.update(dt)
	muzzle.visible=flash>.038 and not player.zombie and not game.vehicle

func _exit_tree():
	if is_instance_valid(muzzle):muzzle.queue_free()
