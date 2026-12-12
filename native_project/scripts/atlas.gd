extends Control
var game
var mini=false
var paper=preload("res://textures/atlas.jpg")
var font:Font
var selected=0
var bounds=Rect2()
const AMBER=Color("#e9bc55")
func _draw():
	if not is_instance_valid(game) or size.x<1:return
	var extent=Vector2(game.region.w,game.region.h);var pixels=Vector2(paper.get_size())
	var p=game.focus_point();var origin=Vector2.ZERO;var span=extent
	bounds=Rect2(Vector2.ZERO,size)
	if mini:
		span=Vector2.ONE*(398. if game.vehicle else 226.)
		origin=(p-span*.5).clamp(Vector2.ZERO,extent-span)
	else:
		bounds.size=extent*minf(size.x/extent.x,size.y/extent.y);bounds.position=(size-bounds.size)*.5
	var sc=bounds.size/span;var px=bounds.position-origin*sc
	draw_texture_rect_region(paper,bounds,Rect2(origin/extent*pixels,span/extent*pixels),Color("#b7bbb4"))
	if mini:
		var list={}
		for j in range(int(origin.y/80),int((origin.y+span.y)/80)+1):
			for k in range(int(origin.x/80),int((origin.x+span.x)/80)+1):
				for e in game.land.road_cells.get(k+j*200,[]):
					if list.has(e):continue
					list[e]=true;var a=px+e[0]*sc;var b=px+e[1]*sc
					draw_line(a,b,Color("#bdb8a4"),maxf(1.3,e[2]*1.53*sc.x),true)
		for l in game.stations.objects.values():
			var pos=l.root.position;var q=px+Vector2(pos.x,pos.z)*sc
			if not bounds.grow(18).has_point(q):continue
			draw_set_transform(q,-l.root.rotation.y)
			draw_rect(Rect2(-5*sc.x,-6*sc.y,10*sc.x,12*sc.y),Color("#463d32"))
			draw_rect(Rect2(-4*sc.x,-5*sc.y,8*sc.x,10*sc.y),Color("#b08c64"))
			draw_set_transform(Vector2.ZERO)
	var grid=100. if mini else 1000.
	for i in range(ceili(origin.x/grid),ceili((origin.x+span.x)/grid)):
		var x=px.x+i*grid*sc.x
		draw_line(Vector2(x,bounds.position.y),Vector2(x,bounds.end.y),Color(1,1,1,.22))
	for i in range(ceili(origin.y/grid),ceili((origin.y+span.y)/grid)):
		var y=px.y+i*grid*sc.y
		draw_line(Vector2(bounds.position.x,y),Vector2(bounds.end.x,y),Color(1,1,1,.22))
	for i in game.region.places.size():
		var pt=game.region.places[i];var q=px+Vector2(pt.x,pt.z)*sc
		if not bounds.grow(-3).has_point(q):continue
		if not mini and i==selected:continue
		draw_circle(q,4 if not mini else 2.5,Color("#20201c"));draw_circle(q,2.5 if not mini else 1.75,AMBER)
	if not mini:
		var pt=game.region.places[selected];var q=px+Vector2(pt.x,pt.z)*sc
		draw_circle(q,5,AMBER);draw_arc(q,10,0,TAU,32,AMBER,2.,true)
		label(q+Vector2(14 if q.x<bounds.end.x-155 else -138,-10),pt.name,16)
	if game.marker.x>=0:
		var goal=px+game.marker*sc
		if mini:goal=goal.clamp(Vector2.ONE*8,size-Vector2.ONE*8)
		draw_line(px+p*sc,goal,Color(1,.78,.26,.59),1.15,true)
		draw_circle(goal,5,Color("#26271e"));draw_circle(goal,3.8,AMBER)
		draw_line(goal,goal+Vector2.UP*12,AMBER,2.)
	var at=px+p*sc;var angle=game.look_yaw()
	var dir=Vector2(-sin(angle),-cos(angle));var side=Vector2(-dir.y,dir.x)
	draw_colored_polygon(PackedVector2Array([at,at+dir*31+side*19,at+dir*31-side*19]),Color(1,1,1,.18))
	draw_circle(at,8,Color("#191d1e"));draw_colored_polygon(PackedVector2Array([at+dir*8.5,at-dir*5+side*5,at-dir*3,at-dir*5-side*5]),Color.WHITE)
	draw_rect(bounds,Color(1,1,1,.52),false,1.)
	label(bounds.position+Vector2(9,18),"N",14)
	var meters=50 if mini else 1000
	var corner=bounds.position+Vector2(9,bounds.size.y-9)
	draw_line(corner,corner+Vector2.RIGHT*meters*sc.x,Color.WHITE,2.)
	label(corner-Vector2(0,4),str(meters)+" m",11)
func label(q,t,fs):
	draw_string_outline(font,q,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,4,Color("#1a201f"))
	draw_string(font,q,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,Color.WHITE)
func _gui_input(e):
	if mini or not e is InputEventMouseButton or not e.pressed or not bounds.has_point(e.position):return
	var q=(e.position-bounds.position)/bounds.size*Vector2(game.region.w,game.region.h)
	if e.button_index==MOUSE_BUTTON_RIGHT:
		game.marker=q if game.marker.distance_to(q)>130. else Vector2(-1,-1)
		queue_redraw();return
	var nearest=INF;var best=0
	for i in game.region.places.size():
		var pt=game.region.places[i];var dist=q.distance_to(Vector2(pt.x,pt.z))
		if dist<nearest:nearest=dist;best=i
	if nearest<300:game.hud.select_place(best)
