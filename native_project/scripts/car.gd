extends Node3D

const TYPES={"sedan":["旅行轿车",33.0,5.3,2.80,.91],"hatch":["两厢车",28.0,5.9,2.58,.86],"crossover":["跨界车",30.0,4.9,2.89,1.0]}
var kind:String
var spec:Array
var wheel_data:Array
var wheels=[]
var lights=[]
var chassis:Node3D
var land
var game
var motor:AudioStreamPlayer3D
var speed=0.0
var steer=0.0
var spin=0.0
var lit=false
var active=false
var body
var cab
var wheel
var fuel=72.
var load_x=0.
var load_z=0.
var gear=1
var rpm=0.
var spring=0.
var bounce=0.
var brake_lights=[]
var length_m=4.6
var tyre=.34
var planar=Vector2.ZERO

func setup(lib,terrain,world,all_specs,row):
	kind=row[0];spec=TYPES[kind];land=terrain;game=world;wheel_data=all_specs[kind].wheels
	length_m=all_specs[kind].length;tyre=wheel_data[0][1]
	planar=Vector2(row[1],row[2]);rotation.y=row[3]
	chassis=Node3D.new();add_child(chassis)
	body=lib.instance(chassis,lib.model(kind+"_body"))
	var palette=[Color("#695846"),Color("#405c68"),Color("#515d4d"),Color("#854636"),Color("#d4cdb9"),Color("#363a42")]
	for i in body.mesh.get_surface_count():
		var mat=body.mesh.surface_get_material(i)
		if mat==lib.material("vehicle_"+kind+"_paint"):
			var paint=mat.duplicate();paint.albedo_color=palette[game.cars.size()%palette.size()]
			body.set_surface_override_material(i,paint)
	cab=lib.instance(chassis,lib.model("cab"));cab.hide()
	cab.scale=Vector3(.976 if kind=="hatch" else 1.,1.096 if kind=="crossover" else 1.,length_m/4.65)
	wheel=lib.instance(cab,lib.model("steering"),Vector3(-.352,.873,.041))
	for i in [-1,1]:
		var tail=OmniLight3D.new();tail.position=Vector3(.62*i,.63,length_m*.494)
		tail.light_color=Color("#ff2713");tail.light_energy=.88;tail.omni_range=1.83
		tail.hide();chassis.add_child(tail);brake_lights.append(tail)
	for i in range(4):
		var a=wheel_data[i]
		var pivot=Node3D.new();pivot.position=Vector3(a[0],a[1],a[2]);chassis.add_child(pivot)
		wheels.append([pivot,lib.instance(pivot,lib.model(kind+"_wheel"+str(i)))])
	for side in [-1,1]:
		var lamp=SpotLight3D.new();lamp.position=Vector3(side*.70,.67,-length_m*.475)
		lamp.rotation.x=deg_to_rad(-5.);lamp.light_color=Color("#fff0c8");lamp.light_energy=3.8
		lamp.spot_angle=25;lamp.spot_range=44;lamp.spot_attenuation=.85;lamp.visible=false
		chassis.add_child(lamp);lights.append(lamp)
	motor=AudioStreamPlayer3D.new();motor.stream=load("res://audio/motor.wav");motor.max_distance=32
	motor.unit_size=2.3;motor.volume_db=-15;add_child(motor)
	place(1.,true)

func forward()->Vector2:
	return Vector2(-sin(rotation.y),-cos(rotation.y))

func side()->Vector2:
	return Vector2(cos(rotation.y),-sin(rotation.y))

func contains_point(p:Vector2,r:float)->bool:
	var rel=p-planar
	var x=maxf(0,absf(rel.dot(side()))-.9)
	var z=maxf(0,absf(rel.dot(forward()))-length_m*.485)
	return x*x+z*z<r*r

func set_occupied(value:bool):
	active=value
	if value:motor.play()
	else:motor.stop();speed=0.;steer=0.

	if not value:
		show_cabin(false);load_x=0.;load_z=0.;place(1.,true)
		for tail in brake_lights:tail.hide()

func show_cabin(first:bool):
	cab.visible=first;body.visible=not first
	for pair in wheels:pair[0].visible=not first

func headlights():
	lit=not lit
	for l in lights:l.visible=lit

func place(dt:float,snap=false):
	var front=forward();var across=side();var h=[]
	for a in wheel_data:h.append(land.ground(planar+across*a[0]-front*a[2]))
	var cy=(h[0]+h[1]+h[2]+h[3])*.25+.016
	var pitch=atan2((h[0]+h[1]-h[2]-h[3])*.5,spec[3])
	var roll=atan2((h[1]+h[3]-h[0]-h[2])*.5,absf(wheel_data[1][0]-wheel_data[0][0]))
	pitch+=load_x;roll+=load_z
	if snap:spring=0.;bounce=0.
	else:
		bounce+=(-spring*168.-bounce*14.)*dt;spring+=bounce*dt
	chassis.position.y=spring
	position=Vector3(planar.x,cy if snap else lerpf(position.y,cy,1.-exp(-dt*17.)),planar.y)
	chassis.rotation.x=pitch if snap else lerp_angle(chassis.rotation.x,pitch,1.-exp(-dt*10.))
	chassis.rotation.z=roll if snap else lerp_angle(chassis.rotation.z,roll,1.-exp(-dt*10.))
	for i in range(4):
		wheels[i][0].position.y=wheel_data[i][1]+clampf(h[i]+.016-cy+wheel_data[i][2]*sin(chassis.rotation.x)-wheel_data[i][0]*sin(chassis.rotation.z)-spring,-.119,.119)
		wheels[i][0].rotation.y=steer if i<2 else 0.
		wheels[i][1].rotation.x=spin

func drive(dt:float,throttle:float,turn:float,brake:bool,boost=false):
	var before=speed
	var wet=game.weather.wet
	if fuel<=0.:throttle=0.;boost=false
	elif active:fuel=maxf(0.,fuel-dt*(.004+absf(throttle)*(.142 if boost else .069)))
	var drag=1.-wet*.18
	var on_road=land.road(planar)[0]<1.
	var cap=spec[1]*(1. if on_road else .62*spec[4]);var accel=spec[2]*(1. if on_road else .77)
	if boost:accel*=1.33;cap*=1.14
	accel*=drag
	if brake:
		speed=move_toward(speed,0.,dt*13.5*drag)
	elif throttle!=0.:
		var reversing=(speed*throttle<-.20)
		var goal=cap if throttle>0 else -6.2
		speed=move_toward(speed,goal,dt*(10.2 if reversing else accel*(.98-.52*minf(absf(speed)/cap,1.))))
	else:speed=move_toward(speed,0.,dt*(1.+absf(speed)*.048))
	if not brake and absf(speed)>.16:speed-=sin(chassis.rotation.x)*6.8*dt
	var max_steer=lerpf(.57,.19,minf(absf(speed)/23.,1.))
	steer=move_toward(steer,turn*max_steer,dt*1.75)
	var yaw=rotation.y+speed/spec[3]*tan(steer)*dt*drag*(1.22 if brake else 1.)
	var dir=Vector2(-sin(yaw),-cos(yaw));var dest=planar+dir*speed*dt
	if game.car_clear(self,dest,yaw):
		rotation.y=yaw;planar=dest
		spin=fmod(spin-speed*dt/tyre,TAU)
	else:
		if absf(speed)>10. and active:
			game.health=maxf(1.,game.health-minf(35.,(absf(speed)-8.)*1.55))
			game.hud.message("碰撞受伤　·　可在背包中恢复生命")
			bounce=1.3
		speed=0.
	for tail in brake_lights:tail.visible=brake or speed*throttle<-.12
	var spring_mix=1.-exp(-8.2*dt)
	load_x=lerpf(load_x,clampf((speed-before)/dt*.0045,-.07,.041),spring_mix)
	load_z=lerpf(load_z,clampf(steer*speed*absf(speed)*.0014,-.074,.074),spring_mix)
	if not on_road:bounce+=sin(spin*2.7)*absf(speed)*dt*.42
	place(dt)
	wheel.rotation=Vector3(-.285,0,steer*4.3)
	gear=-1 if speed<-.01 else clampi(1+int(speed/7.1),1,5)
	rpm=lerpf(rpm,clampf((absf(speed)-maxi(0,gear-1)*7.1)/8.5+.13*absf(throttle),0.,1.),spring_mix)
	motor.pitch_scale=.76+rpm*.86+absf(speed)*.012
	motor.volume_db=linear_to_db(maxf(.00001,game.opt.values.engine*.01))-15.+rpm*5.
