extends Node3D
const ITEMS={
 "aid":["急救包",1.2,"恢复 60 点生命","#cb6643"],
 "drink":["饮用水",.5,"恢复体力，短时减缓冲刺消耗","#6ba8bf"],
 "beans":["豆罐头",.7,"恢复 18 点生命与 45 点体力","#dca954"],
 "wrap":["绷带",.2,"恢复 20 点生命","#b8ac94"],
 "serum":["抑制剂",.2,"延缓潜伏进度，不能清除感染","#8bbfb3"],
 "blood":["血袋",.8,"在医疗站内使用，解除潜伏感染","#b85750"],
 "ammo":["弹药盒",.46,"补充 16 发备用弹药","#b69d66"],
 "fuel":["备用油桶",4.0,"在车辆旁补充 45% 燃油","#b55337"]}
const CAPACITY=16.
var game
var records={}
var visible_loot={}
var slots={}
var bag={}
var missing={}
var drops=[]
var last=Vector2(-1000,-1000)
func setup(g):
	game=g;var sts=g.stations
	for l in sts.lots:
		if not l.has("preset"):continue
		var spec=sts.specs[l.preset];var front=spec.d*.5;var y=l.pad+spec.floor
		var contents={"supply":["aid","drink","beans","wrap"],"garage":["fuel","wrap","drink","beans"],"cafe":["beans","drink","wrap","beans"]}.get(l.preset,["wrap","beans","drink","aid"]).duplicate()
		if l.id!=int(g.region.places[0].site) and l.preset not in ["garage","supply"]:
			for j in range(l.id%3):contents.append(contents.pop_front())
		if l.preset=="supply":
			contents=["wrap","ammo","serum","blood"]
		elif l.preset=="garage":contents[2]="ammo"
		elif l.preset=="lodge":contents=["blood","aid","wrap","serum"]
		elif l.preset in ["craft","gable"] and l.id%4==0:contents[2]="ammo"
		var offsets=[Vector2(.53,front-1.30),Vector2(.62,front-2.02),Vector2(-.33,front-2.39),Vector2(.68,front-3.61)]
		for i in offsets.size():
			var pos=sts.world_p(l,offsets[i]);var level=y+(spec.story if i==3 and spec.story>0 else 0.)
			if sts.blocked(pos,level+.07,level+.39,.18):continue
			register("%d.%d"%[l.id,i],contents[i],pos,level+.012,l.yaw+.41*i)
	for i in g.cars.size():
		var c=g.cars[i];var pos=c.planar-c.forward()*(c.length_m*.5+1.)
		if not g.land.limits(pos,.2) and not sts.blocked(pos,g.land.ground(pos),g.land.ground(pos)+.5,.2):
			register("boot"+str(i),"fuel" if i%2 else "drink",pos,g.land.ground(pos)+.015,c.rotation.y)

func register(id,kind,pos,y,yaw):
	var item={"id":id,"key":kind,"p":pos,"height":y,"yaw":yaw}
	records[id]=item
	var k=Vector2i(pos/48.)
	if not slots.has(k):slots[k]=[]
	slots[k].append(item)
func refresh(force=false):
	var p=game.focus_point()
	if not force and p.distance_squared_to(last)<36.:return
	last=p
	for id in visible_loot.keys():
		if missing.has(id) or p.distance_squared_to(records[id].p)>38.*38.:
			visible_loot[id].queue_free();visible_loot.erase(id)
	var c=Vector2i(p/48.)
	for j in range(-1,2):
		for i in range(-1,2):
			for item in slots.get(c+Vector2i(i,j),[]):
				if visible_loot.has(item.id) or missing.has(item.id) or p.distance_squared_to(item.p)>35.*35.:continue
				visible_loot[item.id]=game.assets.instance(self,game.assets.model(item.key),Vector3(item.p.x,item.height,item.p.y),item.yaw)

func nearby()->Array:
	var found=[]
	if game.vehicle or game.infected():return found
	for id in visible_loot:
		var item=records[id];var gap=game.p.distance_to(item.p)
		if gap>2.35 or absf(game.altitude-item.height)>.88:continue
		var clear=true
		for i in range(1,ceil(gap/.12)):
			var test=game.p.lerp(item.p,minf(i*.12/gap,1.))
			if game.stations.blocked(test,item.height+.16,item.height+.48,.07):clear=false;break
		if clear:found.append(item)
	found.sort_custom(func(a,b):return game.p.distance_squared_to(a.p)<game.p.distance_squared_to(b.p))
	return found
func weight()->float:
	var mass=0.
	for key in bag:mass+=ITEMS[key][1]*bag[key]
	return mass
func take(item):
	if game.infected() or not item or missing.has(item.id) or not visible_loot.has(item.id):return
	if weight()+ITEMS[item.key][1]>CAPACITY+.001:game.hud.message("背包已满");return
	bag[item.key]=bag.get(item.key,0)+1
	missing[item.id]=true;refresh(true);game.cue("take")
	game.hud.message("拾取　"+ITEMS[item.key][0],1.4)
func remove_one(key):
	bag[key]-=1
	if bag[key]<=0:bag.erase(key)
func drop(key):
	if not bag.has(key) or game.vehicle:return
	var pos=game.p
	for a in [0.,-.61,.61,1.3,-1.3]:
		var q=game.p-Vector2(sin(game.heading+a),cos(game.heading+a))*.78
		if game.valid_foot(q,game.altitude) and absf(game.stations.support(q,game.altitude)-game.altitude)<.25:
			pos=q;break
	var y=game.stations.support(pos,game.altitude)+.018
	register("d"+str(drops.size()),key,pos,y,game.heading)
	drops.append([key,pos.x,pos.y,y,game.heading]);remove_one(key);refresh(true)
	game.cue("take");game.hud.message("丢下　"+ITEMS[key][0])
func use(key):
	if not bag.has(key) or game.infected():return
	match key:
		"ammo":game.matchplay.reserve+=16
		"serum":
			if not game.matchplay.wounded():game.hud.message("没有咬伤");return
			game.matchplay.player.suppression=game.matchplay.day_length*.38
		"blood":
			if not game.matchplay.clinic():game.hud.message("需在医疗站内使用");return
			game.matchplay.treat(true)
		"drink":game.stamina=100.;game.boost=35.
		"beans":
			if game.health>=100. and game.stamina>=100. and game.matchplay.satiety>=100.:game.hud.message("生命和体力已满");return
			game.health=minf(100.,game.health+18);game.stamina=minf(100.,game.stamina+45);game.matchplay.nourish()
		"wrap","aid":
			if game.health>=100. and not game.matchplay.wounded():game.hud.message("生命已满");return
			game.matchplay.treat(false)
			game.health=minf(100.,game.health+(20 if key=="wrap" else 60))
		"fuel":
			var c=game.nearest_car()
			if not c:game.hud.message("靠近车辆后可以加油");return
			if c.fuel>=99.9:game.hud.message("油箱已满");return
			c.fuel=minf(100.,c.fuel+45.)
	remove_one(key);game.cue("take");game.hud.message("使用　"+ITEMS[key][0])
