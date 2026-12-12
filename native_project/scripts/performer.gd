extends RefCounted
# Camera and body use the same timed gestures. Only the camera-space framing differs.
var game
var world=[]
var near=[]
var sleeves=[]
var claws=[]
var torn=[]
var kit
var supply
var foreground=Node3D.new()
var item
var cell
var ready=false
var stride=0.
var sprint=0.
var drift=Vector2.ZERO
var previous=Vector2.ZERO
var breath=0.
var lift=0.
var pull=0.
var change=0.
var release=0.
var pickup=0.
var exchange=0.
var plant=0.
var focus=0.
var kick=0.
var sway=Vector3.ZERO
var rotation=Vector3.ZERO
var lean=0.

func flex_mesh(key:String)->ArrayMesh:
	var opened=game.assets.model(key+"_open")
	var bent=game.assets.model(key+"_curl")
	var mesh=ArrayMesh.new()
	mesh.add_blend_shape("Flex")
	mesh.blend_shape_mode=Mesh.BLEND_SHAPE_MODE_NORMALIZED
	for i in opened.get_surface_count():
		var a=opened.surface_get_arrays(i)
		var b=bent.surface_get_arrays(i)
		var shape=[]
		shape.resize(Mesh.ARRAY_MAX)
		for channel in [Mesh.ARRAY_VERTEX,Mesh.ARRAY_NORMAL,Mesh.ARRAY_TANGENT]:
			shape[channel]=b[channel]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[shape])
		mesh.surface_set_material(i,opened.surface_get_material(i))
	return mesh

func camera_mesh(mesh):
	var part=game.assets.instance(foreground,mesh)
	part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	part.ignore_occlusion_culling=true
	part.extra_cull_margin=1.
	return part

func setup(g):
	game=g
	previous=Vector2(game.heading,game.elevation)
	game.cam.add_child(foreground)
	foreground.hide()
	for side in ["l","r"]:
		var glove=flex_mesh("patrol_"+side)
		world.append(game.assets.instance(game.person,glove))
		near.append(camera_mesh(glove))
		sleeves.append(camera_mesh(game.assets.model("patrol_"+side+"_sleeve")))
		claws.append(camera_mesh(flex_mesh("blight_"+side)))
		torn.append(camera_mesh(game.assets.model("blight_"+side+"_sleeve")))
	var shell=game.assets.model("field_prop")
	var token=game.assets.model("supply_cell")
	kit=game.assets.instance(game.person,shell)
	supply=game.assets.instance(game.person,token)
	item=camera_mesh(shell);cell=camera_mesh(token)
	kit.hide();supply.hide()

func update(dt:float):
	var b=game.matchplay
	var mutant=game.infected()
	var fpp=b.active and game.first and not game.vehicle
	ready=b.active and not mutant and not game.vehicle and b.day()>1 and not b.jail
	foreground.visible=fpp
	kit.visible=ready
	item.visible=ready
	if game.hud.mode!="":dt=0.
	var now=Vector2(game.heading,game.elevation)
	var diff=Vector2(angle_difference(previous.x,now.x),now.y-previous.y)
	previous=now
	drift=drift.lerp((diff/maxf(.001,dt)).limit_length(4.),1.-exp(-dt*9.))
	breath+=dt*2.1
	stride=lerpf(stride,clampf(game.step_speed/2.9,0.,1.) if game.grounded else 0.,1.-exp(-dt*10.))
	sprint=lerpf(sprint,1. if game.moving_fast and game.grounded and game.step_speed>2. else 0.,1.-exp(-dt*9.))
	var t=clampf(1.-b.reload_left/1.52,0.,1.)
	change=smoothstep(0.,.187,t)*(1.-smoothstep(.729,1.,t))
	release=smoothstep(.115,.355,t)*(1.-smoothstep(.492,.724,t))
	pickup=smoothstep(.29,.426,t)*(1.-smoothstep(.69,.783,t))
	exchange=smoothstep(.14,.229,t)*(1.-smoothstep(.716,.877,t))
	plant=smoothstep(1.2,1.56,game.posture_blend)*(1.-smoothstep(1.81,2.,game.posture_blend))
	if not game.aiming and game.posture_blend>=1.81:
		plant=maxf(plant,stride*(1.-change)*3.15*(.57+.39*sin(game.strides*1.19)))
	focus=game.zoom*(1.-change)
	kick=clampf(b.flash/.086,0.,1.)
	lift=smoothstep(1.,2.,game.posture_blend)
	pull=sin(PI*clampf(b.player.impact/.46,0.,1.))
	var amp=stride*(1.-.88*focus)*(.6+.45*sprint)*(1.-.55*change)
	var a=game.strides*.5
	lean=sin(a+.41)*amp
	sway=Vector3(.019*lean+.0034*sin(breath),-.014*cos(a*2.-.42)*amp+.0042*sin(breath+.56),.013*sin(2.*a)*amp)
	rotation=Vector3(.056*sin(2.*a-.34)*amp+.007*sin(breath),-.043*lean,.057*cos(a)*amp)
	cell.visible=ready and pickup>.024
	supply.visible=cell.visible
	for i in 2:
		world[i].visible=not mutant
		near[i].visible=not mutant;sleeves[i].visible=not mutant
		claws[i].visible=mutant;torn[i].visible=mutant
	if fpp:frame_camera(mutant,a)

func gesture()->Basis:
	return Basis.from_euler(rotation+Vector3(-.46*sprint-.22*(1.-focus)+.35*change+.19*kick,.68*sprint+.17*(1.-focus)-.26*change,-.34*sprint-.61*change-.15*plant))

func grip(base:Transform3D,i:int,free:Vector3,brace:Vector3)->Transform3D:
	var s=1. if i else -1.
	var hand_basis=base.basis*Basis(Vector3.BACK,-s*1.44)
	var pos=base*Vector3(.038 if i else -.049,-.057 if i else -.078,.088 if i else .053)
	if i==0:
		pos+=base.basis*Vector3(-.051,-.042,.007)*exchange
		pos=pos.lerp(free,release)
		hand_basis=hand_basis.slerp(Basis.from_euler(Vector3(-.71,-.16,.52)),release)
		pos=pos.lerp(brace,plant)
		hand_basis=hand_basis.slerp(Basis.IDENTITY,plant)
	return Transform3D(hand_basis,pos)

func flex(i:int)->float:
	if not ready:return clampf(.24+.103*sin(breath+i)+.35*sprint+.15*stride,0.,1.)
	return 1. if i else clampf(.79-.56*exchange+.57*pickup-.8*plant,.02,.98)

func token_at(left:Transform3D)->Transform3D:
	return Transform3D(left.basis*Basis(Vector3.BACK,-1.27),left*Vector3(-.036,-.053,-.086)).scaled_local(Vector3.ONE*maxf(.01,pickup))

func frame_camera(mutant:bool,a:float):
	# Compress the depth of the view model at walls, and adapt its framing to FOV.
	var frame=clampf(tan(deg_to_rad(game.cam.fov*.5))/.57,.46,1.3)
	foreground.scale=Vector3(.47*frame,.47*frame,.47)
	var motion=Vector3(.009*drift.x,.007*drift.y,0)*(1.-focus*.87)
	var rest=Vector3(.136,-.114,-.405).lerp(Vector3(.079,-.124,-.393),sprint)
	var pos=rest.lerp(Vector3(.001,-.048,-.428),focus)+sway+motion
	pos+=Vector3(-.046,.085,-.023)*change+Vector3(0,.009,.048)*kick+Vector3(0,-.043,.045)*plant
	var r=rotation+Vector3(.088+.18*kick-.16*sprint+-.016*change,.116*(1.-focus)+.63*sprint+.45*change,-.42*sprint-.65*change)
	item.transform=Transform3D(Basis.from_euler(r),pos)
	for i in 2:
		var s=1. if i else -1.
		var hand=claws[i] if mutant else near[i]
		var sleeve=torn[i] if mutant else sleeves[i]
		var amount=flex(i)
		var elbow=Vector3(s*.31,-.33,-.015)
		if mutant:
			var lash=pull*(1. if i==0 else .49)
			var sweep=s*sin(a+.39)*stride
			var loc=Vector3(s*(.25-.118*lash),-.158+.114*lash+.041*sweep+.011*sin(breath+s),-.356-.201*lash-.062*sweep)
			hand.transform=Transform3D(Basis.from_euler(Vector3(.238+.19*sweep-.13*lash,s*(.326+.46*lash),-s*.66)),loc+motion)
			amount=clampf(.34+.185*sin(breath+s)+.096*sweep+.48*lash,0.,1.)
			elbow.x*=1.33
		elif ready:
			hand.transform=grip(item.transform,i,Vector3(-.148,-.135,-.356),Vector3(-.214,-.288,-.402))
			if i==0:cell.transform=token_at(hand.transform)
		else:
			var swing=s*sin(a)*stride
			var loc=Vector3(.22*s,-.312+.112*sprint+.072*swing,-.261-.114*swing)
			hand.transform=Transform3D(Basis.from_euler(Vector3(.36+.32*swing,.23*s,-1.18*s)),loc+sway)
		hand.set_blend_shape_value(0,amount)
		var to_elbow=elbow-hand.position
		var turn=Basis(Quaternion(Vector3.BACK,to_elbow.normalized()))
		sleeve.transform=Transform3D(turn.scaled_local(Vector3(1.,1.,to_elbow.length()/.379)),hand.position)
