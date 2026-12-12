extends RefCounted

const BIND={
 "up":["前进",KEY_W],"down":["后退",KEY_S],"left":["左移",KEY_A],"right":["右移",KEY_D],
 "run":["冲刺 / 车辆加速",KEY_SHIFT],"slow":["慢走",KEY_CTRL],"jump":["跳跃 / 手刹",KEY_SPACE],"auto":["自动奔跑",KEY_EQUAL],
 "crouch":["蹲下",KEY_C],"prone":["趴下",KEY_Z],"lean_l":["向左侧身",KEY_Q],"lean_r":["向右侧身",KEY_E],
 "use":["互动 / 上下车",KEY_F],"pack":["背包",KEY_TAB],"view":["切换视角",KEY_V],"free":["自由观察",KEY_ALT],
 "map":["地图",KEY_M],"light":["手电 / 车灯",KEY_L],"climate":["切换天气",KEY_T],"clock":["切换时段",KEY_Y],
 "shoulder":["切换肩位",KEY_H],"reload":["换弹",KEY_R]}
const TABS=["控制","画面","声音","界面","键位"]
# Label, initial value, min, max, step, suffix, explanation
const DATA=[
 {"tpp":["第三人称灵敏度",50,1,100,1,"","常规环视时的鼠标移动速度。"],
 "fpp":["第一人称灵敏度",44,1,100,1,"","步行第一人称视角的转向速度。"],
 "aim":["聚焦灵敏度",29,1,100,1,"","使用鼠标右键放大视野时的转向速度。"],
 "vertical":["垂直灵敏度倍率",100,25,200,5,"%","独立调整上下转动的幅度。"],
 "drive":["驾驶视角灵敏度",48,1,100,1,"","适用于驾驶室和车外的跟随镜头。"],
 "free":["自由观察灵敏度",54,1,100,1,"","按住自由观察键时生效。"],
 "invert":["反转鼠标 Y 轴",false],"toggle":["右键切换聚焦",false],"sprint":["按一次切换冲刺",false],
 "bob":["行走镜头晃动",32,0,100,1,"%","降低第一人称的上下起伏。"]},
 {"fullscreen":["全屏",false],"fov":["水平视野",94,75,115,1,"°","两种步行视角共用。"],
 "quality":["高细节植被和阴影",true],"scale":["渲染比例",100,55,125,5,"%","只改变三维场景的内部渲染分辨率。"],
 "ao":["环境光遮蔽",true],"aa":["多重采样抗锯齿",true],"vsync":["垂直同步",true],
 "limit":["帧率上限",120,30,240,10," FPS","关闭垂直同步后可测试更高帧率。"],
 "distance":["跟随距离",30,16,60,1,"","第三人称距离，单位为分米。也可使用滚轮调整。"]},
 {"master":["主音量",80,0,100,1,"%","设置所有游戏声音的音量。"],
 "engine":["车辆引擎",74,0,100,1,"%","调节驾驶时的引擎声。"],
 "nature":["环境音",57,0,100,1,"%","包括风声与雨声。"],
 "effects":["脚步与物品",68,0,100,1,"%","脚步声随地面材质改变。"]},
 {"mini":["小地图",true],"compass":["罗盘",true],"reticle":["中心点",true],
 "hints":["互动提示",true],"fps":["帧率显示",false],"size":["小地图大小",100,75,135,5,"%","放大右下角的局部地图。"],
 "contrast":["高对比度准星",false],"clock":["时间和天气",true]}]
var values={}
var keys={}
var path:String
var loaded=false
func _init(location:String):
	path=location
	reset()
	var cfg=ConfigFile.new()
	if cfg.load(path)!=OK:return
	loaded=true
	for tab in DATA:
		for k in tab:
			var val=cfg.get_value("game",k,values[k]);var row=tab[k]
			if row.size()==2:
				if val is bool:values[k]=val
			elif val is int:values[k]=clampi(val,row[2],row[3])
	var restored={}
	for k in keys:
		var code=cfg.get_value("keys",k,keys[k])
		if not code is int or code<=0 or code in [KEY_ESCAPE,KEY_F10] or restored.values().has(code):return
		restored[k]=code
	keys=restored
func reset(tab=-1):
	for i in DATA.size():
		if tab==-1 or tab==i:
			for k in DATA[i]:values[k]=DATA[i][k][1]
	if tab in [-1,4]:
		for k in BIND:keys[k]=BIND[k][1]
func name_of(k:String)->String:
	return OS.get_keycode_string(keys[k])
func rebind(k,code):
	if code<=0 or code in [KEY_ESCAPE,KEY_F10]:return
	var old=keys.find_key(code)
	if old!=null:keys[old]=keys[k]
	keys[k]=code
func save()->bool:
	var cfg=ConfigFile.new()
	for k in values:cfg.set_value("game",k,values[k])
	for k in keys:cfg.set_value("keys",k,keys[k])
	return cfg.save(path)==OK
