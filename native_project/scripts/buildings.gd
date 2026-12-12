extends Node3D

var assets
var land
var specs={}
var lots=[]
var lot_by_id={}
var cells={}
var objects={}
var door_state={}
var ruined={}
var moving_doors={}
var interior_name=""
const NAMES={"supply":"山谷补给商店","craft":"双层木宅","gable":"坡顶住宅","cafe":"河谷咖啡馆","garage":"汽车维修站","lodge":"临时医疗站"}
var last=Vector2(-9000,-9000)

func setup(lib,terrain,region):
	assets=lib;land=terrain;specs=assets.json_file("architecture");lots=region.lots
	for key in specs:
		var index={}
		for b in specs[key].boxes:
			var i0=floori((b[0]-b[3]*.5-.8)/2.);var j0=floori((b[2]-b[5]*.5-.8)/2.)
			for j in range(j0,floori((b[2]+b[5]*.5+.8)/2.)+1):
				for i in range(i0,floori((b[0]+b[3]*.5+.8)/2.)+1):
					var k=i+j*100
					if not index.has(k):index[k]=[]
					index[k].append(b)
		specs[key].index=index
	for l in lots:
		l.id=int(l.id);l.co=cos(l.yaw);l.si=sin(l.yaw);l.center=Vector2(l.x,l.z);lot_by_id[l.id]=l
		var poly=PackedVector2Array()
		for v in l.poly:poly.append(Vector2(v[0],v[1]))
		l.contour=poly
		var bounds=Rect2(poly[0],Vector2.ZERO)
		for v in poly:bounds=bounds.expand(v)
		bounds=bounds.grow(7.0)
		for j in range(floori(bounds.position.y/48),floori(bounds.end.y/48)+1):
			for i in range(floori(bounds.position.x/48),floori(bounds.end.x/48)+1):
				var k=i+j*320
				if not cells.has(k):cells[k]=[]
				cells[k].append(l)

func nearby(p:Vector2)->Array:
	return cells.get(floori(p.x/48)+floori(p.y/48)*320,[])

func local_p(l,p:Vector2)->Vector2:
	var dx=p.x-l.x;var dz=p.y-l.z
	return Vector2((dx*l.co-dz*l.si)/l.sx,(dx*l.si+dz*l.co)/l.sz)

func world_p(l,q:Vector2)->Vector2:
	var u=q.x*l.sx;var v=q.y*l.sz
	return l.center+Vector2(u*l.co+v*l.si,-u*l.si+v*l.co)

func inside_at(p:Vector2)->Dictionary:
	for l in nearby(p):
		if not l.has("preset"):continue
		var b=specs[l.preset];var q=local_p(l,p)
		if absf(q.x)<b.w*.5-.08 and absf(q.y)<b.d*.5-.08:return l
	return {}

func support(p:Vector2, previous_y:float)->float:
	var terrain=land.ground(p)
	for l in nearby(p):
		if not l.has("preset"):continue
		var b=specs[l.preset];var q=local_p(l,p)
		if absf(q.x)>b.w*.5+.1 or q.y< -b.d*.5-.1 or q.y>b.d*.5+b.porch+.45:continue
		if q.y>b.d*.5+.14 and b.story>0 and absf(q.x)>b.w*.38:continue
		var bottom=l.pad+b.floor
		if q.y>b.d*.5+b.porch:return maxf(terrain,bottom-.15)
		if b.story>0 and absf(q.y)<b.d*.5:
			var s=b.stairs
			if absf(q.x-s[0])<s[1]*.5+.07 and q.y<=s[2] and q.y>=s[3]:
				return bottom+b.story*(s[2]-q.y)/(s[2]-s[3])
			if previous_y>=bottom+b.story-.43:return bottom+b.story
		return maxf(terrain,bottom)
	return terrain

func blocked(p:Vector2,foot:float,head:float,radius:float,vehicle=false)->bool:
	for l in nearby(p):
		if not l.has("preset"):
			if foot>l.pad+10.:continue
			if Geometry2D.is_point_in_polygon(p,l.contour):return true
			for i in l.contour.size():
				var a=l.contour[i];var b=l.contour[(i+1)%l.contour.size()]
				if a.distance_squared_to(b)>.0001 and p.distance_squared_to(Geometry2D.get_closest_point_to_segment(p,a,b))<radius*radius:return true
			continue
		var q=local_p(l,p);var s=specs[l.preset];var r=radius/minf(l.sx,l.sz);var low=foot-l.pad;var high=head-l.pad
		if absf(q.x)>s.w*.5+3.0 or absf(q.y)>s.d*.5+3.0:continue
		if vehicle and absf(q.x)<s.w*.5+r and absf(q.y)<s.d*.5+r:return true
		var candidates=s.index.get(floori(q.x*.5)+floori(q.y*.5)*100,[])
		for b in candidates:
			if low+.025>=b[1]+b[4]*.5 or high-.01<=b[1]-b[4]*.5:continue
			var dx=maxf(0,absf(q.x-b[0])-b[3]*.5);var dz=maxf(0,absf(q.y-b[2])-b[5]*.5)
			if dx*dx+dz*dz<r*r:return true
		if low<s.floor+2.39 and high>s.floor:
			var d=s.doors[0];var hinge=Vector2(d[0],d[2]);var angle=float(door_state.get(l.id,0.))
			var end=hinge+Vector2(cos(angle),-sin(angle))*d[3]
			if q.distance_to(Geometry2D.get_closest_point_to_segment(q,hinge,end))<r+.05:return true
	return false

func nearest_door(p:Vector2)->Dictionary:
	var best={};var best_d=2.75
	for l in nearby(p):
		if not l.has("preset"):continue
		var s=specs[l.preset];var q=world_p(l,Vector2(0,s.d*.5));var d=p.distance_to(q)
		if d<best_d:best_d=d;best=l
	return best

func toggle_door(l):
	if ruined.has(l.id):return
	var a=float(door_state.get(l.id,0.))
	var target=0.0 if (moving_doors.get(l.id,a)>.7) else 1.54
	moving_doors[l.id]=target

func tick(dt:float):
	for id in moving_doors.keys():
		var a=move_toward(float(door_state.get(id,0.)),moving_doors[id],dt*2.4);door_state[id]=a
		if objects.has(id) and objects[id].has("door"):objects[id].door.rotation.y=a
		if is_equal_approx(a,moving_doors[id]):moving_doors.erase(id)

func update_places(p:Vector2,force=false):
	if not force and p.distance_squared_to(last)<6.*6.:return
	last=p
	for l in lots:
		if not l.has("preset"):continue
		var d=l.center.distance_to(p)
		if d>1100:
			if objects.has(l.id):objects[l.id].root.queue_free();objects.erase(l.id)
			continue
		var mode=2 if d<111 else 1
		if not objects.has(l.id):
			var root=Node3D.new();root.position=Vector3(l.x,l.pad,l.z);root.rotation.y=l.yaw;root.scale=Vector3(l.sx,1,l.sz);add_child(root)
			objects[l.id]={"root":root,"shell":assets.instance(root,assets.empty_mesh),"mode":0}
		var state=objects[l.id]
		if state.mode!=mode:
			state.shell.mesh=assets.model(l.preset+("_outside" if mode==2 else "_far"))
			state.shell.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if mode==2 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			state.mode=mode
			if mode==2 and not state.has("door"):
				var door=specs[l.preset].doors[0];state.door=assets.instance(state.root,assets.model("door"),Vector3(door[0],door[1],door[2]),float(door_state.get(l.id,0.)))
			if mode==1 and state.has("door"):state.door.queue_free();state.erase("door")
		var show_inside=d<31.0
		if show_inside and not state.has("interior"):
			var interior=Node3D.new();state.root.add_child(interior);state.interior=interior
			assets.instance(interior,assets.model(l.preset+"_inside"))
			for prop in specs[l.preset].props:
				var obj=assets.instance(interior,assets.model(prop[0]),Vector3(prop[1],prop[2],prop[3]),prop[4]);obj.scale=Vector3.ONE*prop[5]
			for pt in specs[l.preset].lights:
				var lamp=OmniLight3D.new();lamp.position=Vector3(pt[0],pt[1],pt[2]);lamp.light_color=Color("#ffdfb1")
				lamp.omni_range=5.9;lamp.light_energy=.72;lamp.omni_attenuation=1.42;interior.add_child(lamp)
		elif d>38 and state.has("interior"):state.interior.queue_free();state.erase("interior")
