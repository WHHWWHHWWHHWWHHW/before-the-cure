extends SceneTree
func _initialize():
	var f=FileAccess.open("res://data/Engine-Licenses.txt",FileAccess.WRITE)
	f.store_line("Godot Engine — MIT License\n");f.store_line(Engine.get_license_text())
	for entry in Engine.get_copyright_info():
		f.store_line("\n"+entry.name)
		for notice in entry.parts:
			for attribution in notice.copyright:f.store_line(attribution)
			f.store_line("License: "+notice.license)
	var licenses=Engine.get_license_info()
	for id in licenses:f.store_line("\n"+id+"\n"+licenses[id])
	f.close();quit()
