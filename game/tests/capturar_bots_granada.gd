extends SceneTree
## Print: bot arremessando a Estouro num inimigo agachado atrás de uma parede
## (a mira é a mesma dos bots: BotCerebro.aim_simulated). Precisa de janela.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/capturar_bots_granada.gd -- <pasta>


func _init() -> void:
	var pasta: String = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(pasta)
	await process_frame
	root.get_node("Settings").set_value("graphics", "profile", "quality")
	var mapa := IlhaVentania.new()
	root.add_child(mapa)
	var cam := Camera3D.new()
	cam.fov = 60
	root.add_child(cam)
	cam.current = true
	for i in 3:
		await physics_frame
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	base.y = mapa.ground_height(base.x, base.z)
	var bot := PawnVisual.new()
	bot.traje = "traje_capitao_mare"
	root.add_child(bot)
	bot.global_position = base
	bot.set_held(ItemDB.index_of("estouro"))
	var alvo_pos := base + Vector3(0, 0, -15)
	alvo_pos.y = mapa.ground_height(alvo_pos.x, alvo_pos.z)
	var alvo := PawnVisual.new()
	alvo.traje = "traje_explorador"
	root.add_child(alvo)
	alvo.global_position = alvo_pos
	alvo.update_state(Vector3.ZERO, Protocol.F_ON_FLOOR | Protocol.F_CROUCHED, PI)
	var p := Pawn.new()
	mapa.add_child(p)
	p.global_position = base
	var dg := ItemDB.consumable("estouro")
	var mira := BotCerebro.aim_simulated(mapa.get_world_3d().direct_space_state, p, alvo_pos, float(dg["forca"]), float(dg["pavio_s"]))
	bot.update_state(Vector3.ZERO, Protocol.F_ON_FLOOR, mira.x)
	bot.set_aim(mira.y, false)
	var ex := ExplosivosVisual.new()
	mapa.add_child(ex)
	for i in 20:
		await process_frame
	var ar := Explosivos.arremesso(p, mira.x, mira.y, float(dg["forca"]))
	ex.throw({"id": 1, "owner": 1, "pos": ar[0], "vel": ar[1]})
	cam.look_at_from_position(base + Vector3(13, 3.2, -7.5), base + Vector3(0, 2.0, -7.5))
	for i in 11:
		await physics_frame
	await process_frame
	root.get_texture().get_image().save_png(pasta.path_join("granada_bot_voo.png"))
	var fim := alvo_pos
	if ex._voando.has(1):
		for i in 60:
			await physics_frame
		fim = ex._voando[1]["pos"] if ex._voando.has(1) else alvo_pos
	ex.boom({"id": 1, "pos": fim, "radius": 5.0})
	await process_frame
	await process_frame
	root.get_texture().get_image().save_png(pasta.path_join("granada_bot_boom.png"))
	print("CAPTURA_BOTS_GRANADA queda a %.1f m do alvo" % fim.distance_to(alvo_pos))
	quit()
