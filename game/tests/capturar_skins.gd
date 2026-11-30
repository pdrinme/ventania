extends SceneTree
## Vitrine das skins (redesign): fila com todos os trajes (corpo inteiro, de frente e
## de 3/4) e um retrato de cada, na luz do jogo e com o contorno. Precisa de janela.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/capturar_skins.gd -- <pasta> [ids...]

var pasta := ""


func _foto(nome: String) -> void:
	for i in 6:
		await process_frame
	root.get_texture().get_image().save_png(pasta.path_join(nome + ".png"))
	print("FOTO ", nome)


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	pasta = args[0]
	DirAccess.make_dir_recursive_absolute(pasta)
	await process_frame
	root.get_node("Settings").set_value("graphics", "profile", "quality")
	var mapa := IlhaVentania.new()
	root.add_child(mapa)
	var cam := Camera3D.new()
	cam.add_to_group("camera_principal")
	root.add_child(cam)
	cam.current = true
	var cfg := Cosmeticos.config()
	var trajes: Array = cfg["trajes"].keys() if args.size() < 2 else args.slice(1)
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	base.y = mapa.ground_height(base.x, base.z)
	var bonecos := []
	for i in trajes.size():
		var m := (load(cfg["trajes"][trajes[i]]) as PackedScene).instantiate() as Node3D
		var p := base + Vector3((i - (trajes.size() - 1) / 2.0) * 1.25, 0, 0)
		p.y = mapa.ground_height(p.x, p.z)
		m.position = p
		ArteContorno.apply_fine(m)
		root.add_child(m)
		TrajeFx.attach(m, trajes[i])
		var ap := m.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
		ap.play("idle")
		ap.seek(0.4, true)
		bonecos.append(m)
	var largura := trajes.size() * 1.25
	cam.fov = 50
	for b in bonecos:
		b.rotation_degrees.y = 0
	cam.look_at_from_position(base + Vector3(0, 1.4, largura * 0.62 + 1.5), base + Vector3(0, 1.05, 0))
	await _foto("fila_frente")
	for b in bonecos:
		b.rotation_degrees.y = 35
	await _foto("fila_34")
	for b in bonecos:
		b.rotation_degrees.y = 180
	await _foto("fila_costas")
	cam.fov = 30
	for i in bonecos.size():
		var b: Node3D = bonecos[i]
		b.rotation_degrees.y = -20
		cam.look_at_from_position(b.position + Vector3(0.0, 1.5, 5.0), b.position + Vector3(0, 1.05, 0))
		await _foto("corpo_%s" % trajes[i])
		cam.look_at_from_position(b.position + Vector3(0.1, 1.68, 1.25), b.position + Vector3(0, 1.62, 0))
		await _foto("rosto_%s" % trajes[i])
	# perfil e correndo (peças soltas aparecem quando o corpo se mexe)
	var anim := OS.get_environment("SKINS_ANIM")
	if anim != "":
		for i in bonecos.size():
			var b: Node3D = bonecos[i]
			var ap := b.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
			ap.play(anim)
			ap.seek(float(OS.get_environment("SKINS_T")) if OS.get_environment("SKINS_T") != "" else 0.2, true)
			for ang in [90, 150]:
				b.rotation_degrees.y = ang
				cam.look_at_from_position(b.position + Vector3(0.0, 1.3, 3.6), b.position + Vector3(0, 1.0, 0))
				await _foto("%s%d_%s" % [anim, ang, trajes[i]])
	print("SKINS_OK")
	quit()
