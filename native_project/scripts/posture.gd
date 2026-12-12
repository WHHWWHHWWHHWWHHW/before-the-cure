extends SkeletonModifier3D
var game
var bend=0.
var twist=0.
var roll=0.
var bias=0.
var previous={}
var applied={}
var joints={}
var max_gap=0.

func joint(sk,key):
	if not joints.has(key):joints[key]=sk.find_bone(key)
	return joints[key]

func orient(sk,i,basis):
	var parent=sk.get_bone_global_pose(sk.get_bone_parent(i))
	var local=(parent.basis.inverse()*basis).orthonormalized().get_rotation_quaternion()
	sk.set_bone_pose_rotation(i,local.normalized())

func solve(sk,arm,fore,wrist,goal:Transform3D,pole:Vector3):
	# Resolve the elbow circle in rig space. Maintain the captured leg and pelvis tracks.
	var start=sk.get_bone_global_pose(arm).origin
	var upper=sk.get_bone_rest(fore).origin
	var lower=sk.get_bone_rest(wrist).origin
	var line=goal.origin-start
	var d=clampf(line.length(),.061,upper.length()+lower.length()-.003)
	var axis=line.normalized()
	var mid=(d*d+upper.length_squared()-lower.length_squared())/(2.*d)
	var out=pole.slide(axis).normalized()
	var elbow=axis*mid+out*sqrt(maxf(0.,upper.length_squared()-mid*mid))
	orient(sk,arm,Basis(Quaternion(upper.normalized(),elbow.normalized())))
	orient(sk,fore,Basis(Quaternion(lower.normalized(),(axis*d-elbow).normalized())))
	orient(sk,wrist,goal.basis)
	var p=sk.get_bone_global_pose(wrist).origin
	max_gap=maxf(max_gap,p.distance_to(goal.origin))
	return Transform3D(goal.basis,p)

func _process_modification():
	if not game or not game.ready_for_play or not game.person.visible:return
	var sk=get_skeleton()
	var perf=game.performer
	var smoothing=1.-exp(-minf(.08,get_process_delta_time())*13.)
	var prone=perf.lift
	bend=lerpf(bend,clampf(-game.elevation,-.56,.59)*(1.-.76*prone),smoothing)
	twist=lerpf(twist,clampf(angle_difference(game.person.rotation.y,game.heading+game.free_yaw),-.71,.71),smoothing)
	roll=lerpf(roll,-game.lean*.33,smoothing)
	bias=lerpf(bias,clampf(game.velocity.dot(Vector2(cos(game.person.rotation.y),-sin(game.person.rotation.y)))*-.036,-.14,.14),smoothing)
	var c=perf.change if perf.ready else 0.
	var lead=perf.sprint*.081 if perf.ready else 0.
	for key in ["Spine","Chest","Head"]:
		var i=joint(sk,key)
		var rot=sk.get_bone_pose_rotation(i)
		if applied.has(i) and rot.is_equal_approx(applied[i]):rot=previous[i]
		previous[i]=rot
		var angles=Vector3.ZERO
		match key:
			"Spine":angles=Vector3(bend*.19-lead-.043*c,twist*.23+.073*c,roll*.66+bias)
			"Chest":angles=Vector3(bend*.29+.045*perf.kick-.053*c,twist*.28-.12*perf.focus+.12*c,roll*.34-.057*c)
			"Head":angles=Vector3(bend*.49-.17*c+lead,twist*.45-.17*c+.07*perf.focus,-bias*.6+.051*c)
		applied[i]=(Quaternion.from_euler(angles)*rot).normalized()
		sk.set_bone_pose_rotation(i,applied[i])
	if game.infected():return
	var left=sk.get_bone_global_pose(joint(sk,"LeftArm")).origin
	var right=sk.get_bone_global_pose(joint(sk,"RightArm")).origin
	var center=(left+right)*.5
	var f=perf.focus
	var action=perf.sprint
	var pose=Vector3(.108,-.083,-.389).lerp(Vector3(.137,-.155,-.287),action)
	pose=pose.lerp(Vector3(.091,.131,-.461),f)
	pose=pose.lerp(Vector3(.141,-.047,-.316),c)
	pose=pose.lerp(Vector3(.134,.065+.048*f,-.369),prone)
	var yaw=clampf(angle_difference(game.person.rotation.y,game.heading),-.53,.53)
	var pivot=Basis.from_euler(Vector3(bend*(.54+.46*f),yaw,roll*.66))
	var offset=pivot*(pose+perf.sway+Vector3(0.,.026,.037)*perf.kick)
	var aim=pivot*perf.gesture()
	perf.kit.transform=Transform3D(aim,center+offset)
	var goals=[]
	var correction=Vector3.ZERO
	for i in 2:
		var brace=Vector3(-.246,maxf(.052,center.y-.429),center.z-.156)
		var free=center+Vector3(-.181,-.33*(1.-prone)-.092,.011-.161*prone)
		var goal=perf.grip(perf.kit.transform,i,free,brace)
		goals.append(goal)
		var axis=goal.origin-(right if i else left)
		if axis.length()>.472:
			correction-=axis.normalized()*(axis.length()-.472)
	# Project both grips into the intersection of the two reach spheres.
	for pass_index in 3:
		for i in 2:
			var delta=goals[i].origin+correction-(right if i else left)
			correction+=delta.limit_length(.476)-delta
	if perf.ready:
		perf.kit.position+=correction
	for i in 2:
		var side="Right" if i else "Left"
		var s=1. if i else -1.
		var arm=joint(sk,side+"Arm")
		var fore=joint(sk,side+"Forearm")
		var wrist=joint(sk,side+"Hand")
		var hand=perf.world[i]
		if perf.ready:
			var goal=goals[i]
			goal.origin+=correction
			if i==0 and perf.plant>.001:goal.origin.y=maxf(.044,goal.origin.y)
			var pole=Vector3(s*(.61+.74*prone),-1.+.56*prone,.35+action*.14)
			hand.transform=solve(sk,arm,fore,wrist,goal,pole)
			if i==0:perf.supply.transform=perf.token_at(hand.transform)
		else:
			var bone=sk.get_bone_global_pose(wrist)
			hand.transform=Transform3D(bone.basis*Basis(Vector3.RIGHT,-1.53)*Basis(Vector3.BACK,-s*1.13),bone.origin)
		hand.set_blend_shape_value(0,perf.flex(i))
