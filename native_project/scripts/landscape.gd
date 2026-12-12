extends Node3D

var assets
var region: Dictionary
var width:float
var depth:float
var nx:int
var nz:int
var heights:PackedFloat32Array
var tree_bytes:PackedByteArray
var plantable:Image
var water_mask:Image
var habitat:Image
var road_cells={}
var aprons={}
var forest_desc={}
var chunk_desc={}
var chunks={}
var forest_nodes={}
var terrain_nodes={}
var high_terrain={}
var jobs=[]
var trunk_grid={}
var greenery:Node3D
var last_point=Vector2(-99999,-99999)
var focus=Vector2.ZERO
var bridge_a:Vector2
var bridge_b:Vector2
var spans=[]
var street_props={}
var visible_props={}
var roadside_cells={}
var quality=true
var world_ready=false

func setup(lib, data:Dictionary) -> void:
	assets=lib;region=data;width=data.w;depth=data.h;nx=int(data.nx);nz=int(data.nz)
	heights=FileAccess.get_file_as_bytes("res://data/height.bin").to_float32_array()
	tree_bytes=FileAccess.get_file_as_bytes("res://data/trees.bin")
	plantable=get_image("res://data/plantable.png");water_mask=get_image("res://data/watermask.png");habitat=get_image("res://textures/habitat.png")
	var endpoints=data.bridges[0][1];bridge_a=Vector2(endpoints[0][0],endpoints[0][1]);bridge_b=Vector2(endpoints[-1][0],endpoints[-1][1])
	for crossing in data.bridges:
		var endpoints2=crossing[1]
		var start=Vector2(endpoints2[0][0],endpoints2[0][1]);var end=Vector2(endpoints2[-1][0],endpoints2[-1][1])
		var length=start.distance_to(end)
		spans.append([Rect2(start,Vector2.ZERO).expand(end).grow(9.),start,(end-start)/length,length,5.14 if crossing[0] else 2.25,height_at(start.x,start.y),height_at(end.x,end.y),minf(2.3,length*.017)])
	for prop in lib.json_file("street_props"):
		var pt=Vector2(prop[1],prop[3]);var sector=Vector2i(pt/80.)
		if not street_props.has(sector):street_props[sector]=[]
		street_props[sector].append(prop)
		if prop[6]>.05:
			var key=int(pt.x/12.)+int(pt.y/12.)*1200
			if not roadside_cells.has(key):roadside_cells[key]=[]
			roadside_cells[key].append(Vector3(pt.x,prop[6],pt.y))
	for d in data.forest:forest_desc[int(d[0])]=[int(d[1]),int(d[2])]
	for row in lib.json_file("chunks"):chunk_desc[Vector2i(int(row[0]),int(row[1]))]=row[2]
	for l in data.lots:
		if not l.get("preset","") in ["supply","cafe","garage","lodge"]:continue
		var v=Vector2(sin(l.yaw),cos(l.yaw));var front=Vector2(l.x,l.z)+v*l.d*.5;var center=Vector2i(front/80.)
		for i in range(-1,2):
			for j in range(-1,2):
				var slot=center.x+i+200*(center.y+j)
				if not aprons.has(slot):aprons[slot]=[]
				aprons[slot].append([front,v,l.w*.5,l.preset!="lodge"])
	var road_list=data.roads.duplicate()
	for air in data.air:
		if air[0]!="apron":road_list.append(["机场",air[0],20. if air[0]=="runway" else 6.,air[1]])
	for street in road_list:
		var line=street[3]
		for i in range(1,line.size()):
			var a=Vector2(line[i-1][0],line[i-1][1]);var b=Vector2(line[i][0],line[i][1])
			var raw=[a,b,float(street[2])*.5,street[0],street[1]]
			var lo=Vector2i((a.min(b)-Vector2.ONE*12)/80);var hi=Vector2i((a.max(b)+Vector2.ONE*12)/80)
			for j in range(lo.y,hi.y+1):
				for k in range(lo.x,hi.x+1):
					var key=k+j*200
					if not road_cells.has(key):road_cells[key]=[]
					road_cells[key].append(raw)
	var far=assets.instance(self,assets.read_mesh("res://data/horizon.msh"));far.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for iz in range((nz-1)/64):
		for ix in range((nx-1)/64):
			var key=Vector2i(ix,iz);var lo=assets.read_mesh(terrain_path(key,4),false);var obj=assets.instance(self,lo)
			obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;obj.set_meta("coarse",lo);terrain_nodes[key]=obj
	world_ready=true

func get_image(path:String)->Image:
	var img:Image=load(path).get_image()
	if img.is_compressed():img.decompress()
	return img

func terrain_path(v:Vector2i, step:int)->String:
	return "res://data/terrain/%d.%d.%d.msh"%[v.x,v.y,step]

func height_at(x:float,z:float)->float:
	var s=clampf(x/width*(nx-1),0.,nx-1.0001);var t=clampf(z/depth*(nz-1),0.,nz-1.0001)
	var i=int(s);var j=int(t);var a=j*nx+i;var u=s-i;var v=t-j
	if u+v<=1.:return heights[a]+(heights[a+1]-heights[a])*u+(heights[a+nx]-heights[a])*v
	return heights[a+nx+1]+(heights[a+nx]-heights[a+nx+1])*(1-u)+(heights[a+1]-heights[a+nx+1])*(1-v)

func road(p:Vector2)->Array:
	var b=99999.;var out=[b,"",""]
	for e in road_cells.get(int(p.x/80)+int(p.y/80)*200,[]):
		var q=Geometry2D.get_closest_point_to_segment(p,e[0],e[1]);var gap=q.distance_to(p)-e[2]
		if gap<b:b=gap;out=[b,e[3],e[4]]
	return out

func span(p:Vector2)->Vector2:
	var dir=bridge_b-bridge_a
	return Vector2((p-bridge_a).dot(dir)/dir.length_squared(),(p-bridge_a).cross(dir)/dir.length())

func deck_at(p:Vector2,margin=0.0)->Array:
	for s in spans:
		if not s[0].has_point(p):continue
		var local=p-s[1];var at=local.dot(s[2]);var side=absf(local.cross(s[2]))
		if at>=-.08 and at<=s[3]+.08 and side<=s[4]+margin:
			var t=clampf(at/s[3],0.,1.)
			return [lerpf(s[5],s[6],t)+s[7]*sin(PI*t)+.14,s[4]-side]
	return []

func on_bridge(p:Vector2)->bool:return not deck_at(p).is_empty()

func ground(p:Vector2)->float:
	var crossing=deck_at(p)
	if crossing.size():return crossing[0]
	var key=int(p.x/80)+int(p.y/80)*200
	var rise=.015
	for e in road_cells.get(key,[]):
		var at=Geometry2D.get_closest_point_to_segment(p,e[0],e[1])
		var gap=at.distance_to(p)-e[2]
		if e[4] in ["runway","taxiway"]:
			if gap<.11:rise=maxf(rise,.176)
		elif gap<.10:rise=maxf(rise,.136)
		elif p.x-region.ox>2900. and p.x-region.ox<3690. and p.y-region.oz>1680. and p.y-region.oz<2160. and e[4] not in ["service","path"] and gap<3.44:
			rise=maxf(rise,.115 if gap<1.82 else .158)
		elif gap<.72:rise=maxf(rise,.059)
	for apron in aprons.get(key,[]):
		var rel=p-apron[0];var depth=rel.dot(apron[1]);var lateral=absf(rel.cross(apron[1]))
		if depth>0. and depth<6.2 and lateral<apron[2]+1.2:rise=maxf(rise,.095)
		if apron[3] and depth>2.5 and depth<12.3 and lateral<apron[2]+3.4:rise=maxf(rise,.124)
	return height_at(p.x,p.y)+rise

func map_pixel(img:Image,p:Vector2)->Color:
	return img.get_pixel(clampi(int(p.x/width*img.get_width()),0,img.get_width()-1),clampi(int(p.y/depth*img.get_height()),0,img.get_height()-1))

func limits(p:Vector2,r:float)->bool:
	if p.x<r+1 or p.y<r+1 or p.x>width-1-r or p.y>depth-1-r:return true
	var cross=deck_at(p,r+.13)
	if cross.size():return cross[1]<r+.13
	if map_pixel(water_mask,p).r>.64:return true
	var c=Vector2i(p/12)
	for dz in range(-1,2):
		for dx in range(-1,2):
			var cell=c.x+dx+(c.y+dz)*1200
			for obj in roadside_cells.get(cell,[]):
				if p.distance_squared_to(Vector2(obj.x,obj.z))<(obj.y+r)*(obj.y+r):return true
			for trunk in trunk_grid.get(cell,[]):
				if p.distance_squared_to(Vector2(trunk.x,trunk.z))<(trunk.y+r)*(trunk.y+r):return true
	return false

func decode_tree(i:int)->Vector4:
	var k=i*10
	return Vector4(tree_bytes.decode_u16(k)*width/65534.,tree_bytes.decode_u16(k+2)*depth/65534.,tree_bytes.decode_u16(k+4)*.01,tree_bytes[k+6]*.01)

func recenter(p:Vector2, force=false)->void:
	focus=p
	if not force and p.distance_squared_to(last_point)<21*21:return
	last_point=p;jobs.clear()
	for k in terrain_nodes:
		var ctr=Vector2((k.x+.5)*64.*width/(nx-1),(k.y+.5)*64.*depth/(nz-1));var dd=ctr.distance_to(p)
		if dd<595 and not high_terrain.has(k):jobs.append([dd*.7,"terrain",k])
		elif dd>680 and high_terrain.has(k):
			terrain_nodes[k].mesh=terrain_nodes[k].get_meta("coarse");high_terrain.erase(k)
	for k in chunk_desc:
		var dd=(Vector2(k)*256.+Vector2.ONE*128.).distance_to(p)
		if dd<(1550 if quality else 1070) and not chunks.has(k):jobs.append([dd,"chunk",k])
		elif dd>(1660 if quality else 1180) and chunks.has(k):chunks[k].queue_free();chunks.erase(k)
	var forest_range=2280 if quality else 1250
	for k in forest_desc:
		var ctr=Vector2(k%100+.5,int(k/100)+.5)*160.;var dd=ctr.distance_to(p)
		if dd<forest_range:
			var detail=2 if dd<153 else (1 if dd<710 else (0 if dd<1350 else -1))
			if not forest_nodes.has(k) or forest_nodes[k].get_meta("lod")!=detail or detail==2:jobs.append([dd*1.08,"trees",k,detail])
		elif forest_nodes.has(k):forest_nodes[k].queue_free();forest_nodes.erase(k)
	jobs.sort_custom(func(a,b):return a[0]<b[0])
	update_street(p)
	rebuild_understory(p)
	if force:
		while jobs.size() and jobs[0][0]<230:load_next()

func update_street(p:Vector2):
	var center=Vector2i(p/80.)
	var radius=2 if quality else 1
	for sector in visible_props.keys():
		if abs(sector.x-center.x)>radius or abs(sector.y-center.y)>radius:
			visible_props[sector].queue_free();visible_props.erase(sector)
	for x in range(center.x-radius,center.x+radius+1):
		for y in range(center.y-radius,center.y+radius+1):
			var cell=Vector2i(x,y)
			if visible_props.has(cell) or not street_props.has(cell):continue
			var root=Node3D.new();add_child(root);visible_props[cell]=root
			var batches={}
			for item in street_props[cell]:
				var key=item[0]
				if not batches.has(key):batches[key]=[]
				var t=Transform3D(Basis(Vector3.UP,item[4]).scaled(Vector3.ONE*item[5]),Vector3(item[1],item[2],item[3]))
				batches[key].append(t)
			for key in batches:
				var obj=assets.instanced(root,assets.model(key),batches[key])
				obj.visibility_range_end=196. if key=="streetlight" else 108.

func tick_stream()->void:
	var until=Time.get_ticks_usec()+4200
	while jobs.size() and Time.get_ticks_usec()<until:load_next()

func load_next():
	var job=jobs.pop_front();var k=job[2]
	match job[1]:
		"terrain":
			terrain_nodes[k].mesh=assets.read_mesh(terrain_path(k,1),false);high_terrain[k]=true
		"chunk":
			var m=assets.read_mesh("res://data/"+chunk_desc[k],false)
			chunks[k]=assets.instance(self,m)
		"trees":create_forest(k,job[3])

func create_forest(k:int,level:int):
	var arr=[[],[],[],[],[],[]];var desc=forest_desc[k]
	var step=9 if level<0 else (3 if level==0 else 1)
	for i in range(desc[0],desc[0]+desc[1],step):
		var d=decode_tree(i);var p=Vector2(d.x,d.y);var ty=tree_bytes[i*10+8];var seedval=tree_bytes[i*10+7]
		var hi=level==2 and p.distance_squared_to(focus)<(28.*28. if quality else 18.*18.)
		var variety=1 if ty==1 else (2 if seedval%7<4 else 0)
		var s=d.z/[19.,15.5,21.][variety];var ws=s*d.w*(1.32 if level<0 else (1.13 if level==0 else 1.))
		var bs=Basis(Vector3.UP,seedval*.137).scaled(Vector3(ws,s,ws))
		arr[variety+(3 if hi else 0)].append(Transform3D(bs,Vector3(d.x,height_at(d.x,d.y)-.09,d.y)))
	var obj=Node3D.new();obj.set_meta("lod",level);add_child(obj)
	var models=["fir_far","alder_far","hemlock_far","fir_near","alder_near","hemlock_near"]
	for j in 6:
		if arr[j].size():assets.instanced(obj,assets.model(models[j]),arr[j],level==2)
	if forest_nodes.has(k):forest_nodes[k].queue_free()
	forest_nodes[k]=obj

func rebuild_understory(p:Vector2):
	trunk_grid.clear()
	var tile=Vector2i(p/160)
	for z in range(tile.y-1,tile.y+2):
		for x in range(tile.x-1,tile.x+2):
			var desc=forest_desc.get(x+z*100,[])
			if desc.is_empty():continue
			for i in range(desc[0],desc[0]+desc[1]):
				var d=decode_tree(i);var q=Vector2(d.x,d.y)
				if q.distance_squared_to(p)>130.*130.:continue
				var k=int(d.x/12)+int(d.y/12)*1200
				if not trunk_grid.has(k):trunk_grid[k]=[]
				trunk_grid[k].append(Vector3(d.x,clampf(d.z*.014,.13,.54),d.y))
	var groups={"field":[],"meadow_low":[],"pasture":[],"dry_sprig":[],"yard_sprig":[],"wild_rye":[],"rushes":[],"nettle":[],"herbs":[],"branches":[]}
	var s=.93 if quality else 1.38;var c=Vector2i(p/s);var radius=46 if quality else 28;var rng=RandomNumberGenerator.new()
	for j in range(c.y-radius,c.y+radius+1):
		for i in range(c.x-radius,c.x+radius+1):
			rng.seed=(i*73856093)^(j*19349663)
			var xx=(i+rng.randf())*s;var zz=(j+rng.randf())*s;var q=Vector2(xx,zz)
			if q.distance_squared_to(p)>s*s*radius*radius or map_pixel(plantable,q).r<.62:continue
			var hab=map_pixel(habitat,q);var draw=rng.randf();var key="dry_sprig";var size=rng.randf_range(.70,1.42)
			var range_m=q.distance_to(p)
			if draw<.0025 and hab.r>.52:key="tree_stump_02";size*=.63
			elif draw<.006 and (hab.r>.35 or hab.g>.22):key="boulder_01";size*=.60
			elif draw<.016 and hab.r>.42:key="shrub_03"
			elif draw<.055 and hab.r>.46:key="fern_02"
			elif draw<.061 and hab.r>.5 and range_m<21.:key="branches";size*=.34
			elif draw<.084 and range_m<24.:key="nettle" if hab.r>.49 else "herbs";size*=.63
			elif draw<.125 and range_m<29.:key="rushes" if hab.g>.31 else "wild_rye"
			elif hab.r>.65 and draw>.43:continue
			elif draw>.976:key="yard_sprig";size*=.83
			elif draw>.944:key="dry_sprig";size*=.36
			elif range_m>23.:key="meadow_low";size*=1.55
			elif draw<.39 and hab.r<.6:key="pasture";size*=1.24
			else:key="field";size*=1.27
			if key in ["tree_stump_02","boulder_01","fern_02","shrub_03"]:
				if range_m>28.:key+="_far"
				elif range_m>7.8:key+="_mid"
				if not groups.has(key):groups[key]=[]
			var basis=Basis(Vector3.UP,rng.randf()*TAU).scaled(Vector3.ONE*size)
			groups[key].append(Transform3D(basis,Vector3(xx,height_at(xx,zz)+.023,zz)))
	var obj=Node3D.new();add_child(obj)
	for key in groups:
		var casts=key.begins_with("shrub") or key.begins_with("boulder") or key.begins_with("tree_stump")
		if groups[key].size():assets.instanced(obj,assets.model(key),groups[key],casts)
	if is_instance_valid(greenery):greenery.queue_free()
	greenery=obj
