extends Control

const Atlas=preload("res://scripts/atlas.gd")
const WHITE=Color("#f0f1ef")
const MID=Color("#afb5b7")
const AMBER=Color("#f0b83e")
const SHADOW=Color(.035,.041,.046,.87)
const WASH=Color(1,1,1,.07)
const HAIR=Color(1,1,1,.19)
var game
var opt
var font=SystemFont.new()
var latin=SystemFont.new()
var heavy=SystemFont.new()
var mini
var large
var mode=""
var hud_hidden=false
var chosen=0
var secs=0.
var toast=""
var tab=0
var dirty=false
var capture=""
var targets=[]
var drag=""
var hover=""
var page=0
var ctx=[]
var refresh=0.
var mx=0.
var my=0.
var ox=0.
var oy=0.
var credits=[]
var mouse=Vector2.ZERO
var last_focus=""
var last_seen=[]
var tip=""

var population=32
var minutes_per=2
var start_mode=1
var parent_menu="menu"
var header=""
func back():
	if mode in ["lobby","result"]:return
	if mode in ["settings","help","credits"]:open_panel(parent_menu)
	else:open_panel("menu" if mode=="" else "")
func lobby():
	var left=Color(.016,.023,.029,.96);var mid=Color(.016,.023,.029,.81);var edge=Color(.016,.023,.029,.08)
	var split=size.x*.392
	draw_polygon(PackedVector2Array([Vector2.ZERO,Vector2(split,0),Vector2(split,size.y),Vector2(0,size.y)]),PackedColorArray([left,mid,mid,left]))
	draw_polygon(PackedVector2Array([Vector2(split,0),Vector2(size.x,0),size,Vector2(split,size.y)]),PackedColorArray([mid,edge,edge,mid]))
	box(ox+842,oy,388,51,Color(.04,.05,.06,.47))
	var x=ox+8;var y=oy+28
	box(x,y,45,4,AMBER)
	txt(x,y+63,"BEFORE THE CURE",57,WHITE,latin)
	txt(x+2,y+104,"解 药 之 前",27,WHITE,heavy)
	txt(x+2,y+165,"单机对局",18,AMBER,heavy)
	txt(x+110,y+165,"达灵顿    /    华盛顿州",15,MID)
	line(x,y+182,516)
	for i in 3:
		button(x+i*173,y+201,166,48,["随机 · 潜伏期","人类","感染者"][i],"role."+str(i),start_mode==i)
	txt(x+2,y+290,["从第 1 天开始。第 4 天，约一成玩家会突然转化。","从第 4 天开始。保持未感染状态，活到解药问世。","从第 4 天开始。感染人类，恢复寿命与行动能力。"][start_mode],16,WHITE)
	txt(x+2,y+328,["开局身份保密。第二天受管制，第三天解除管制。","被咬后尽快处理伤口。血袋可在医疗站清除潜伏感染。","左键撕咬或撞门。感染平民可以续命，不计入战绩。"][start_mode],14,MID)
	txt(x+2,y+392,"参赛人数",15)
	txt(x+2,y+449,"赛季日时长",15)
	for i in 4:
		var n=[16,32,64,128][i];var t=[1,2,4,6][i]
		button(x+123+i*99,y+365,93,39,str(n),"people."+str(n),population==n)
		button(x+123+i*99,y+422,93,39,str(t)+" 分钟","duration."+str(t),minutes_per==t)
	txt(x+2,y+498,"包括你、%d 名 AI 对手，另有 %d 名平民。"%[population-1,roundi(population*1.2)],14,MID)
	button(x,y+536,519,60,"开始游戏","begin",false,true,22)
	button(ox+848,oy+6,112,39,"设置","settings")
	button(ox+971,oy+6,129,39,"操作指南","help")
	button(ox+1112,oy+6,112,39,"退出","quit")
	txt(ox+893,oy+640,"DARRINGTON      /      WA      48° 15'  N",18,WHITE,latin,false,true)
func result_screen():
	var b=game.matchplay
	var x=mx-342.;var y=my-212.
	line(x,y,684,AMBER)
	txt(x,y+65,b.result,40,WHITE,heavy)
	txt(x,y+107,"第 %d 天    /    %s    /    本局 %s"%[b.day(),"感染者" if game.infected() else "人类",b.clock(b.run_seconds)],17,MID)
	line(x,y+142,684)
	for i in 3:
		txt(x+226*i,y+197,["感染参赛者","击倒人数","未转化人类"][i],16,MID)
		txt(x+226*i,y+259,str([b.player_turns,b.kills,b.counts[0]][i]),45,WHITE,latin)
	button(x,y+329,452,61,"返回大厅","again",false,true,20)
	button(x+464,y+329,220,61,"退出游戏","quit")
func bio_hud():
	var b=game.matchplay
	if not b.active:return
	var red=Color("#e77d51")
	var y=63. if opt.values.fps else 35.
	var z=game.infected()
	txt(26,y,"第 %02d 天"%b.day(),16,WHITE,heavy,false,true)
	txt(123,y,b.phase(),14,MID,font,false,true)
	line(27,y+10,151,Color(1,1,1,.47))
	txt(27,y+33,"感染者" if z else "人类",15,red if z else WHITE,heavy,false,true)
	txt(117,y+33,b.job if not z else "传染 "+str(b.player_turns),14,MID,font,false,true)
	if not z and b.day()==2:txt(27,y+58,"违规攻击   %d / 3"%b.strikes,14,MID,font,false,true)
	if b.hurt>0:
		for i in 24:
			var alpha=b.hurt*.62*pow(1.-i/24.,2)
			draw_rect(Rect2(0,0,size.x,size.y).grow(-3*i),Color(.67,.07,.012,alpha),false,6.)
	if z:
		for a in b.agents:
			if a.id==0 or not a.zombie or not a.alive:continue
			var delta=a.p-game.p;var diff=wrapf(atan2(delta.x,-delta.y)+game.look_yaw(),-PI,PI)
			if absf(diff)<1. and opt.values.compass:
				draw_circle(Vector2(mx+diff*275.,53),3.,red)
		if b.player.impact>0:
			draw_arc(Vector2(mx,my),22.,-.75,2.29,16,red,2.,true)
		txt(mx,size.y-64,"剩余寿命   "+b.clock(b.player.life*b.day_length),17,red,heavy,true,true)
	elif not game.vehicle:
		if b.wounded():txt(mx,size.y-93,"咬伤未处理",16,red,heavy,true,true)
		if b.satiety<25.:txt(mx,size.y-119,"饥饿",16,AMBER,heavy,true,true)
		if b.day()>1 and not b.jail:
			txt(mx-19,size.y-65,"%02d"%b.magazine,32,WHITE,latin,true,true)
			txt(mx+4,size.y-67,"/   %d"%b.reserve,19,MID,latin,false,true)
			if b.reload_left>0.:txt(mx,my+67,"换弹中",14,WHITE,font,true,true)
			elif b.magazine==0:txt(mx,my+67,opt.name_of("reload")+"  换弹",14,AMBER,font,true,true)
		if b.jail:txt(mx,size.y-69,"拘留中",16,AMBER,font,true,true)
	if b.hit_time>0:
		for i in range(4):
			var v=Vector2.from_angle(PI*.25+i*PI*.5)
			draw_line(Vector2(mx,my)+v*8.,Vector2(mx,my)+v*15.,AMBER,2.,true)
func bio_inventory(a,y):
	var b=game.matchplay
	txt(a,y,"当前状态",22,WHITE,heavy);line(a,y+15,375)
	txt(a,y+58,"感染者" if game.infected() else "人类    /    "+b.job,19,AMBER,heavy)
	txt(a,y+101,"第 %d 天    %s"%[b.day(),b.phase()],16,WHITE)
	if game.infected():
		txt(a,y+144,"剩余寿命     "+b.clock(b.player.life*b.day_length),16,WHITE)
		txt(a,y+186,"感染参赛者     "+str(b.player_turns),16,WHITE)
		txt(a,y+228,"感染者无法使用人类物品。",15,MID)
	else:
		txt(a,y+144,"饱食度    %d%%"%ceili(b.satiety),16,WHITE)
		txt(a,y+186,"咬伤未处理" if b.wounded() else "没有开放伤口",16,AMBER if b.wounded() else WHITE)
		if b.player.suppression>0:txt(a,y+222,"抑制效果    "+b.clock(b.player.suppression),15,MID)
		txt(a,y+261,"位于医疗站" if b.clinic() else "医疗站内可以使用血袋",14,MID)

func setup(world):
	game=world;opt=game.opt;set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	font.font_names=PackedStringArray(["Microsoft YaHei UI","Microsoft YaHei","Noto Sans CJK SC","Segoe UI"])
	heavy.font_names=font.font_names;heavy.font_weight=700
	latin.font_names=PackedStringArray(["Bahnschrift","Segoe UI"]);latin.font_weight=600
	mini=Atlas.new();large=Atlas.new()
	for obj in [mini,large]:
		obj.game=game;obj.font=font;obj.hide();obj.clip_contents=true;add_child(obj)
	mini.mini=true;mini.mouse_filter=MOUSE_FILTER_IGNORE
	for line in FileAccess.get_file_as_string("res://CREDITS.md").split("\n"):
		if not line.strip_edges().is_empty():credits.append(line.trim_prefix("#").trim_prefix("#").strip_edges())
	tick(0.)
func sync_options():queue_redraw()
func message(text:String,duration=2.35):
	toast=text;secs=duration
func select_place(idx):
	chosen=idx;large.selected=idx;large.queue_redraw();queue_redraw()
func open_panel(which:String):
	if mode=="settings" and dirty:commit()
	if mode in ["lobby","menu"]:parent_menu=mode
	mode=which;capture="";drag="";page=0;targets.clear();tip=""
	game.aiming=false;game.auto_run=false;game.toggle_run=false
	if game.anim:
		game.anim.speed_scale=1. if which=="" else 0.
	if not game.qa:
		Input.mouse_mode=Input.MOUSE_MODE_CAPTURED if which=="" else Input.MOUSE_MODE_VISIBLE
	if which=="map":select_place(chosen)
	if which=="pack":game.loot.refresh(true)
	tick(.13);queue_redraw()
func commit():
	game.apply_options()
	if opt.save():dirty=false;message("设置已保存",1.5)
	else:message("无法写入本机设置")
func tick(dt):
	if not game:return
	secs=maxf(0.,secs-dt);refresh-=dt
	mx=size.x*.5;my=size.y*.5;ox=mx-615.;oy=my-335.
	mini.visible=mode=="" and not hud_hidden and opt.values.mini
	large.visible=mode=="map"
	if mini.visible:
		mini.size=Vector2.ONE*round(184.*opt.values.size*.01)
		mini.position=size-mini.size-Vector2(25,28)
	if large.visible:large.size=Vector2(843,588);large.position=Vector2(ox+359,oy+65)
	if refresh<=0:
		refresh=.085;ctx=game.context()
		if mini.visible:mini.queue_redraw()
		if mode=="pack":last_seen=game.loot.nearby()
	if mode=="lobby" or mode=="" or secs>0 or mode=="pack":queue_redraw()
func box(x,y,w,h,color):
	draw_rect(Rect2(x,y,w,h),color)
func line(x,y,w,col=HAIR):box(x,y,w,1,col)
func txt(x,y,t,fs=16,c=WHITE,f=null,center=false,outline=false):
	if not f:f=font
	t=str(t)
	if center:x-=f.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x*.5
	var at=Vector2(round(x),round(y))
	if outline:draw_string_outline(f,at,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,4,Color(0,0,0,.63))
	draw_string(f,at,t,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,c)
func cap(x,y,label):
	var w=maxf(25.,latin.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,15).x+14)
	box(x,y,w,24,Color("#e7e8e4"))
	txt(x+w*.5,y+18,label,15,Color("#181d20"),latin,true)
	return w
func hit(x,y,w,h,id):
	var r=Rect2(x,y,w,h);targets.append([r,id])
	return r.has_point(mouse)
func button(x,y,w,h,t,id,picked=false,main=false,fs=16):
	var hot=hit(x,y,w,h,id)
	box(x,y,w,h,(Color("#ffce60") if hot else AMBER) if main else (Color(1,1,1,.19) if hot else Color(1,1,1,.12) if picked else WASH))
	if picked and not main:box(x,y,3,h,AMBER)
	txt(x+w*.5,y+h*.5+fs*.36,t,fs,SHADOW if main else AMBER if picked else WHITE,heavy if main else font,true)
func _draw():
	if not game:return
	targets.clear()
	if mode=="":
		if hud_hidden:return
		hud();bio_hud()
	elif mode=="lobby":lobby()
	else:
		box(0,0,size.x,size.y,Color(.021,.028,.033,.85 if mode!="menu" else .66))
		match mode:
			"menu":pause_menu()
			"result":result_screen()
			"map":map_panel()
			"settings":settings()
			"pack":inventory()
			"help":help()
			"credits":acknowledgments()
	if secs>0. and toast!="" and not hud_hidden:
		var y=size.y-137 if mode=="" else size.y-31
		txt(mx,y,toast,16,Color(1,1,1,clampf(secs*4,0,1)),heavy,true,true)

func hud():
	var v=opt.values;var r=game.weather
	if v.compass:
		var bearing=fposmod(-rad_to_deg(game.look_yaw()),360.)
		var mid=roundi(bearing)
		var directions=["N","NE","E","SE","S","SW","W","NW"]
		for delta in range(-53,54):
			var tick=mid+delta
			if tick%5!=0:continue
			var x=mx+(tick-bearing)*5.49
			var alpha=1.-smoothstep(32.,54.,absf(tick-bearing))
			var h=9 if tick%15==0 else 5
			box(x-1,37,3,h+1,Color(0,0,0,alpha*.35));box(x,37,1,h,Color(1,1,1,alpha*.89))
			if tick%15==0 and absf(tick-bearing)>4.2:
				var n=posmod(tick,360)
				txt(x,31,directions[int(n/45)] if tick%45==0 else str(n),17 if tick%45==0 else 13,Color(1,1,1,alpha),latin,true,true)
		box(mx-21,11,42,25,Color(0,0,0,.49));txt(mx,30,"%03d"%posmod(mid,360),19,WHITE,latin,true)
		draw_colored_polygon(PackedVector2Array([Vector2(mx-4,49),Vector2(mx+4,49),Vector2(mx,43)]),AMBER)
		if game.marker.x>=0:
			var heading=game.marker-game.focus_point()
			var diff=wrapf(rad_to_deg(atan2(heading.x,-heading.y))-bearing,-180.,180.)
			var xpos=mx+clampf(diff,-52.,52.)*5.49
			draw_circle(Vector2(xpos,55),4.,AMBER);txt(xpos,74,"%d m"%int(heading.length()),14,AMBER,latin,true,true)
	if v.reticle and not game.vehicle:
		draw_circle(Vector2(mx,my),2.7,Color(0,0,0,.49))
		draw_circle(Vector2(mx,my),1.65,AMBER if v.contrast else Color.WHITE)
		if game.aiming:
			for i in range(4):
				var d=Vector2.from_angle(i*PI*.5)
				draw_line(Vector2(mx,my)+d*6,Vector2(mx,my)+d*12,WHITE,1.4)
	if v.hints and ctx and not game.vehicle:
		var x=mx+32;var y=my+27;var name=opt.name_of("use")
		var len=font.get_string_size(ctx[1],HORIZONTAL_ALIGNMENT_LEFT,-1,16).x
		box(x-5,y-5,len+maxf(25.,name.length()*9.+14.)+23,34,Color(.02,.023,.025,.69))
		var keyw=cap(x,y,name);txt(x+keyw+10,y+18,ctx[1],16,WHITE,heavy)
	if v.clock:
		txt(size.x-143,35,r.time_text(),23,WHITE,latin,true,true)
		txt(size.x-99,34,r.MODES[r.mode],14,WHITE,font,false,true)
	if v.fps:txt(27,32,str(Engine.get_frames_per_second())+" FPS",16,WHITE,latin,false,true)
	if mini.visible:
		var x=mini.position.x;var y=mini.position.y
		box(x-2,y-2,mini.size.x+4,mini.size.y+4,Color(0,0,0,.57))
		txt(x,y-10,game.area_name(game.focus_point()),15,WHITE,heavy,false,true)
		txt(size.x-38,y-10,opt.name_of("map"),14,WHITE,latin,true,true)
	var y=size.y-42;var x=mx-150
	box(x-2,y-2,304,15,Color(0,0,0,.62));box(x,y,300,11,Color(1,1,1,.22))
	box(x,y,game.health*3.,11,WHITE if game.health>35. else Color("#e35e46"))
	box(x,y-6,300,3,Color(0,0,0,.46));box(x,y-6,game.stamina*3.,3,AMBER if game.boost>0 or game.stamina<40 else Color("#c9d1c9"))
	txt(x-26,y+11,str(ceili(game.health)),17,WHITE,latin,true,true)
	txt(x+175+150,y+11,"FPP" if game.first else "TPP",14,WHITE,latin,true,true)
	if game.vehicle:
		var c=game.vehicle
		txt(40,size.y-56,"%03d"%roundi(absf(c.speed)*3.6),48,WHITE,latin,false,true)
		txt(130,size.y-58,"KM/H",15,MID,latin,false,true)
		txt(47,size.y-108,"R" if c.gear<0 else "D"+str(c.gear),23,AMBER,latin,false,true)
		txt(87,size.y-110,c.spec[0],14,WHITE,font,false,true)
		box(42,size.y-42,145,6,Color(0,0,0,.68));box(42,size.y-42,c.fuel*1.45,6,AMBER)
		txt(198,size.y-34,"%d%%"%int(c.fuel),14,WHITE,latin,false,true)
		if v.hints and absf(c.speed)<1.5:txt(mx,size.y-69,opt.name_of("use")+"  下车",15,WHITE,font,true,true)
	elif not game.matchplay.active and (game.pose>0 or game.auto_run or game.torch.visible):
		txt(mx,size.y-65,("自动奔跑" if game.auto_run else ["","蹲姿","卧姿"][game.pose])+("  手电" if game.torch.visible else ""),14,WHITE,heavy,true,true)
func title(text,sub):
	txt(ox,oy+33,text,32,WHITE,heavy);txt(ox+175,oy+31,sub,15,MID)
	line(ox,oy+52,1230)
	button(ox+1115,oy+4,114,34,"返回   Esc","back",false,false,14)
func pause_menu():
	var x=ox+56;var y=oy+48
	box(x-36,y-31,390,625,Color(.044,.054,.06,.88))
	txt(x,y+26,"BEFORE THE CURE",33,WHITE,latin)
	txt(x,y+55,"解药之前     /     达灵顿",16,AMBER,heavy)
	for i in range(8):
		var name=["继续游戏","背包","地区地图","设置","操作指南","制作与授权","返回大厅","退出游戏"][i]
		var action=["resume","pack","map","settings","help","credits","again","quit"][i]
		var yy=y+81+i*55
		var hot=hit(x-10,yy,325,51,action)
		if hot or i==0:box(x-19,yy+10,3,31,AMBER)
		if hot:box(x-10,yy,325,51,WASH)
		txt(x,yy+34,name,23,AMBER if hot else WHITE,heavy)
	line(x,y+537,307)
	txt(x,y+566,"第 %02d 天     %s     %s"%[game.weather.day,game.weather.time_text(),game.weather.MODES[game.weather.mode]],16,MID)
	txt(ox+1190,oy+642,"0.3",15,MID,latin)
func map_panel():
	title("地区地图","达灵顿    /    华盛顿州     ·     右键标记，再次右键移除")
	var focus=game.focus_point()
	for i in game.region.places.size():
		var pt=game.region.places[i];var y=oy+66+i*32
		var hot=hit(ox,y,310,30,"place."+str(i))
		if hot or i==chosen:box(ox,y,310,30,Color(1,1,1,.16) if hot else WASH)
		if i==chosen:box(ox,y,3,30,AMBER)
		txt(ox+12,y+21,"%02d"%(i+1),14,MID,latin)
		txt(ox+46,y+21,pt.name+(" *" if i>=10 else ""),15,AMBER if i==chosen else WHITE)
		var meters=focus.distance_to(Vector2(pt.x,pt.z))
		txt(ox+228,y+21,"%.2f KM"%(meters*.001),14,MID,latin)
	txt(ox+4,oy+601,"*  外围虚构补给点",13,MID)
	button(ox,oy+613,151,43,"设为标记","pin")
	if not game.matchplay.active:button(ox+159,oy+613,151,43,"快速前往","go",false,true)
	elif game.marker.x>=0:button(ox+159,oy+613,151,43,"取消标记","unpin")
func settings():
	title("设置","修改后点击应用，返回时自动保存")
	for i in opt.TABS.size():button(ox+i*145,oy+70,140,42,opt.TABS[i],"tab."+str(i),tab==i)
	tip=""
	if tab==4:
		var i=0
		for key in opt.BIND:
			var x=ox+int(i/11)*614;var y=oy+128+(i%11)*43
			txt(x+12,y+27,opt.BIND[key][0],16)
			button(x+310,y,270,38,"请按键，Esc 取消" if capture==key else opt.name_of(key),"bind."+key,capture==key)
			i+=1
	else:
		var j=0
		for k in opt.DATA[tab]:
			var row=opt.DATA[tab][k];var y=oy+138+j*45;var x=ox+354
			var hot=Rect2(ox,y,805,42).has_point(mouse)
			if hot:
				box(ox,y,805,42,WASH);tip=k
			line(ox,y+42,805,Color(1,1,1,.085));txt(ox+12,y+28,row[0],16)
			if row.size()==2:
				button(x+254,y+4,90,34,"关闭","off."+k,not opt.values[k])
				button(x+348,y+4,90,34,"开启","on."+k,opt.values[k])
			else:
				var p=float(opt.values[k]-row[2])/float(row[3]-row[2])
				hit(x,y,333,42,"slide."+k)
				box(x,y+19,333,4,HAIR);box(x,y+19,p*333,4,AMBER if hot or drag==k else MID)
				box(x+p*333-3,y+12,6,18,WHITE)
				txt(x+393,y+27,str(opt.values[k])+row[5],17,WHITE,latin,true)
			j+=1
		var item=tip if tip!="" else opt.DATA[tab].keys()[0];var row=opt.DATA[tab][item]
		var sx=ox+856
		line(sx,oy+138,374)
		txt(sx,oy+184,row[0],21,WHITE,heavy)
		if row.size()>2:
			txt(sx,oy+221,row[6],14,MID)
			txt(sx,oy+269,"默认值    "+str(row[1])+row[5],15,AMBER)
		else:txt(sx,oy+223,"默认    "+("开启" if row[1] else "关闭"),15,AMBER)
		if tab==1:txt(sx,oy+330,"当前窗口   %d × %d"%[game.get_window().size.x,game.get_window().size.y],15,MID)
	line(ox,oy+607,1230)
	txt(ox,oy+646,"同一按键重复绑定时，两个操作会交换键位。" if tab==4 else "未保存的修改" if dirty else "设置保存在这台电脑上",15,MID)
	button(ox+849,oy+622,177,43,"恢复本页默认","reset")
	button(ox+1035,oy+622,195,43,"应用","apply",false,true)

func inventory():
	title("背包","点击拾取或使用    /    右键丢下物品")
	var bag=game.loot
	for i in 2:
		var x=ox+i*409.
		txt(x,oy+100,"附近物品" if i==0 else "随身物品",22,WHITE,heavy)
		if i==1:txt(x+223,oy+98,"%.1f  /  16.0 KG"%bag.weight(),16,AMBER,latin)
		line(x,oy+115,378)
		var rows: Array=(last_seen if not game.infected() else []) if i==0 else bag.bag.keys()
		if not rows:txt(x+12,oy+170,("无法拾取" if game.vehicle or game.infected() else "附近没有物品") if i==0 else "背包是空的",16,MID)
		for j in range(min(rows.size(),8)):
			var key=rows[j].key if i==0 else rows[j];var desc=bag.ITEMS[key]
			var y=oy+129+j*65
			var hot=hit(x,y,378,61,("get."+rows[j].id if i==0 else "use."+key))
			box(x,y,378,61,Color(1,1,1,.18) if hot else WASH)
			box(x,y,3,61,Color(desc[3]));item_icon(x+36,y+30,key,Color(desc[3]))
			txt(x+71,y+25,desc[0],17,AMBER if hot else WHITE,heavy)
			txt(x+71,y+47,("%.1f m"%game.p.distance_to(rows[j].p)) if i==0 else desc[2],13,MID)
			txt(x+316,y+35,"拾取" if i==0 else ("使用" if hot else "× "+str(bag.bag[key])),15)
	var a=ox+855;var y=oy+100
	bio_inventory(a,y)
	line(a,y+295,375)
	for i in 2:
		var amt=[game.health,game.stamina][i]
		txt(a,y+337+i*54,["生命","体力"][i],15)
		box(a+65,y+326+i*54,243,7,HAIR);box(a+65,y+326+i*54,amt*2.43,7,WHITE if i==0 else AMBER)
		txt(a+330,y+337+i*54,str(roundi(amt)),16,WHITE,latin)
	if game.boost>0.:txt(a,y+448,"体力增益还剩 %d 秒"%ceili(game.boost),15,AMBER)
	if game.vehicle:txt(a,y+487,"停车下车后可以丢下物品",15,MID)
func item_icon(x,y,k,c):
	if k in ["wrap","aid"]:
		box(x-17,y-12,34,24,c);box(x-7,y-2,14,4,WHITE);box(x-2,y-7,4,14,WHITE)
	elif k=="fuel":
		box(x-14,y-13,28,30,c);box(x-7,y-17,14,4,c);box(x-10,y-9,20,5,SHADOW)
	else:
		box(x-10,y-12,20,28,c);box(x-10,y-12,20,2,MID);box(x-10,y+14,20,2,MID)
		box(x-10,y-1,20,6,WHITE)
		if k=="drink":box(x-6,y-18,12,6,MID)
func help():
	title("操作指南","当前键位     /     在设置中重新绑定")
	var i=0
	for k in opt.BIND:
		var x=ox+(i/8)*395;var y=oy+97+(i%8)*55
		line(x,y+17,355,HAIR);cap(x+10,y-16,opt.name_of(k));txt(x+148,y+3,opt.BIND[k][0])
		i+=1
	txt(ox,oy+556,"鼠标右键聚焦，滚轮调整跟随距离。地图右键标记地点。F10 隐藏界面，Esc 返回。",16)
	txt(ox,oy+597,"人类用鼠标左键攻击，感染者用左键撕咬和撞门。被咬后可用绷带处理伤口，潜伏感染需在医疗站用血袋清除。",16)
	txt(ox,oy+638,"一个昼夜为 20 分钟。暂停、打开背包和地图都会停表。退出游戏后本局结束。",16,MID)
func acknowledgments():
	title("制作与授权","Before the Cure   /   Darrington")
	for i in 16:
		var idx=page*16+i
		if idx>=credits.size():break
		var s=credits[idx]
		txt(ox,oy+93+i*32,s.left(125),14,MID)
	if page>0:button(ox,oy+617,131,39,"上一页","prev")
	if (page+1)*16<credits.size():button(ox+150,oy+617,131,39,"下一页","next")

func slide(k,x):
	var row=opt.DATA[tab][k]
	var f=clampf((x-ox-354.)/333.,0.,1.)
	opt.values[k]=clampi(roundi(lerpf(row[2],row[3],f)/row[4])*row[4],row[2],row[3]);dirty=true
func _gui_input(e):
	if mode=="":return
	if e is InputEventMouseMotion:
		mouse=e.position
		if drag!="":slide(drag,mouse.x)
		queue_redraw();return
	if not e is InputEventMouseButton:return
	if not e.pressed:drag="";return
	if capture!="":capture="";queue_redraw();return
	mouse=e.position
	for entry in targets:
		if not entry[0].has_point(mouse):continue
		var action=entry[1].get_slice(".",0)
		var val=entry[1].substr(action.length()+1) if entry[1].length()>action.length() else ""
		if e.button_index==MOUSE_BUTTON_RIGHT:
			if action=="use":game.loot.drop(val)
			queue_redraw();return
		if e.button_index!=MOUSE_BUTTON_LEFT:return
		match action:
			"quit":game.close_game()
			"back":back()
			"role":start_mode=int(val)
			"people":population=int(val)
			"duration":minutes_per=int(val)
			"begin":game.matchplay.start(start_mode,population,minutes_per*60.)
			"again":game.close_game(true)
			"unpin":game.marker=Vector2(-1,-1);large.queue_redraw()
			"resume":open_panel("")
			"pack","settings","map","help","credits":open_panel(action)
			"place":select_place(int(val))
			"go":open_panel("");game.travel(chosen)
			"pin":
				var target=game.region.places[chosen]
				game.marker=Vector2(target.x,target.z);game.hud.message("已标记　"+target.name);large.queue_redraw()
			"tab":tab=int(val)
			"bind":capture=val
			"on","off":opt.values[val]=action=="on";dirty=true
			"slide":drag=val;slide(val,mouse.x)
			"reset":opt.reset(tab);dirty=true
			"apply":commit()
			"get":
				if game.loot.records.has(val):game.loot.take(game.loot.records[val])
			"use":game.loot.use(val)
			"prev":page=maxi(0,page-1)
			"next":page+=1
		refresh=0.;queue_redraw();return
