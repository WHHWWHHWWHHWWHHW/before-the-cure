extends SceneTree

func _init():
	test.call_deferred()

func test():
	var game=load("res://main.tscn").instantiate();root.add_child(game);game.qa=true
	await process_frame
	var car=game.cars[0]
	var rows=[["bridge",game.land.bridge_a,game.land.bridge_b]]
	for runway in game.region.air:
		if runway[0]=="runway":
			var pts=runway[1]
			rows.append(["runway",Vector2(pts[0][0],pts[0][1]),Vector2(pts[-1][0],pts[-1][1])]);break
	var passed=true
	for row in rows:
		var dir=(row[2]-row[1]).normalized();var start=row[1].lerp(row[2],.07)
		car.planar=start;car.rotation.y=atan2(-dir.x,-dir.y);car.speed=0.;car.steer=0.;car.place(1.,true)
		game.land.recenter(start,true);game.stations.update_places(start,true)
		game.reset_foot(car.planar+car.side()*1.85)
		var mounted=game.toggle_vehicle();var goal=row[1].distance_to(row[2])*.83;var peak=0.
		for k in 5700:
			car.drive(1./60.,1.,0.,false)
			peak=maxf(peak,car.speed)
			if k%120==0:game.land.recenter(car.planar)
			if car.planar.distance_to(start)>=goal or (k>10 and car.speed==0.):break
		var actual=start.distance_to(car.planar)
		for k in 220:car.drive(1./60.,0.,0.,true)
		var dismounted=game.toggle_vehicle()
		passed=passed and mounted and dismounted and actual>=goal-.02
		print("LONG_DRIVE ",row[0]," distance=",actual," of=",goal," peak_kph=",peak*3.6," exit=",dismounted)
	print("SOURCE_COLD_START ",passed)
	for audio in [game.wind,game.rain,game.footsteps,game.fx,game.matchplay.heart]:audio.stop()
	for vehicle in game.cars:vehicle.motor.stop()
	await create_timer(.25).timeout
	quit(0 if passed else 1)
