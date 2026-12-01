extends SceneTree
## Prints da fase 3: granada (em voo e explodindo), corrente de vento lançando um
## personagem planando e a entrega aérea descendo e pousada. Precisa de janela.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/capturar_fase3.gd -- <pasta>

var pasta := ""
var _tick := 0.0


func _foto(nome: String, quadros := 6) -> void:
	for i in quadros:
		await process_frame
	root.get_texture().get_image().save_png(pasta.path_join(nome + ".png"))
	print("FOTO ", nome)


func _boneco(mapa: IlhaVentania, traje: String, pos: Vector3, anim: String, t: float, yaw := 0.0) -> Node3D:
	var m := (load(Cosmeticos.config()["trajes"][traje]) as PackedScene).instantiate() as Node3D
	ArteContorno.apply_fine(m)
	mapa.add_child(m)
	m.global_position = pos
	m.rotation.y = yaw
	var ap := m.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	ap.play(anim)
	ap.seek(t, true)
	ap.pause()
	return m


func _init() -> void:
	pasta = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(pasta)
	await process_frame
	root.get_node("Settings").set_value("graphics", "profile", "quality")
	var mapa := IlhaVentania.new()
	root.add_child(mapa)
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.current = true
	cam.fov = 60
	for i in 3:
		await physics_frame

	# 1) corrente de vento com alguém subindo planando
	var cv: Vector3 = mapa.wind_currents()[6]
	var b1 := _boneco(mapa, "traje_explorador", cv + Vector3(0, 7.5, 0), "planador", 0.3, 0.6)
	var plan := load("res://assets/cenario/planador_01.glb") if ResourceLoader.exists("res://assets/cenario/planador_01.glb") else null
	if plan:
		var pn := (plan as PackedScene).instantiate() as Node3D
		ArteContorno.apply_fine(pn)
		b1.add_child(pn)
		pn.position = Vector3(0, 2.3, 0)
	_boneco(mapa, "traje_recruta", cv + Vector3(3.2, 0, 2.0), "correr", 0.2, -2.2)
	cam.look_at_from_position(cv + Vector3(9, 4.5, 11), cv + Vector3(0, 4.5, 0))
	await _foto("corrente_vento", 30)

	# 2) granada: em voo e explodindo perto de uma parede
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	base.y = mapa.ground_height(base.x, base.z)
	var ex := ExplosivosVisual.new()
	mapa.add_child(ex)
	await process_frame
	_boneco(mapa, "traje_capitao_mare", base + Vector3(-3, 0, 2), "idle", 0.2, -0.8)
	ex.throw({"id": 1, "owner": 1, "pos": base + Vector3(-2.2, 1.6, 1.4), "vel": Vector3(5.5, 4.0, -3.0)})
	for i in 8:
		await physics_frame
	var gpos: Vector3 = ex._voando[1]["pos"]
	cam.look_at_from_position(base + Vector3(-1.0, 2.0, 4.5), gpos)
	await _foto("granada_voo", 3)
	# a explosão anima pelo tempo real: com o render por software cada quadro leva
	# ~0,2 s, então a foto sai no primeiro quadro (bola de fogo inchando)
	cam.look_at_from_position(base + Vector3(2, 2.4, 6.5), base + Vector3(1.5, 1.2, -2))
	ex.boom({"id": 2, "pos": base + Vector3(2.5, 0.1, -3), "radius": 5.0})
	await _foto("granada_explosao", 1)

	# 3) entrega aérea: descendo com o feixe e pousada
	var ent := EntregasVisual.new()
	ent.tick_agora = func() -> float: return _tick
	mapa.add_child(ent)
	await process_frame
	var pe := base + Vector3(-25, 0, -18)
	pe.y = mapa.ground_height(pe.x, pe.z)
	_tick = 1000.0
	ent.on_drop({"id": 1, "pos": pe, "land_tick": 1000 + roundi(Entregas.QUEDA_S * 0.1 * Protocol.TICK_RATE), "open": false})
	_boneco(mapa, "traje_brisa", pe + Vector3(-3.5, 0, 4), "correr", 0.3, 2.6)
	cam.fov = 55
	cam.look_at_from_position(pe + Vector3(10, 3, 14), pe + Vector3(0, 6, 0))
	await _foto("entrega_descendo", 10)
	_tick = 1000.0 + Entregas.QUEDA_S * Protocol.TICK_RATE
	cam.look_at_from_position(pe + Vector3(5, 2.2, 6.5), pe + Vector3(0, 1.0, 0))
	await _foto("entrega_pousada", 10)
	print("FASE3_OK")
	quit()
