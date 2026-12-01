extends SceneTree
## Prints da fase 5: Battle Royale em dupla (partida local de verdade).
##  1) colega derrubado: pose no chão, nome vermelho, "Reanimar" e painel da equipe;
##  2) reanimando (barra enchendo);
##  3) você derrubado (rastejando) com o aviso.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/capturar_fase5.gd -- <pasta>

var pasta := ""


func _foto(nome: String, quadros := 6) -> void:
	for i in quadros:
		await process_frame
	root.get_texture().get_image().save_png(pasta.path_join(nome + ".png"))
	print("FOTO ", nome)


func _init() -> void:
	pasta = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(pasta)
	await process_frame
	var cfg = root.get_node("Settings")
	cfg.set_value("graphics", "profile", "quality")
	root.theme = VentaniaTheme.build(cfg.is_mobile)
	await root.get_node("SceneManager").go("game", {"modo": "br_local", "bots": 7, "equipe": 2})
	var jogo := current_scene
	for i in 30 * 40:
		await physics_frame
		if jogo.server and jogo.server.partida.estado == Protocol.MATCH_ONIBUS:
			break
	var srv: GameServer = jogo.server
	srv.partida.onibus.fecha = srv.tick + 2
	for i in 90:
		await physics_frame
	var eu = srv.clientes.values().filter(func(c): return c.bot == null)[0]
	var colega = srv.clientes.values().filter(func(c): return c != eu and c.equipe == eu.equipe)[0]
	var inimigo = srv.clientes.values().filter(func(c): return c.equipe != eu.equipe)[0]
	var base: Vector3 = srv.world.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	base.y = srv.world.ground_height(base.x, base.z) + 0.3
	for c in [eu, colega]:
		c.pawn.queda = 0
		c.pawn.velocity = Vector3.ZERO
	eu.pawn.global_position = base
	colega.pawn.global_position = base + Vector3(0.4, 0, -1.7)
	colega.bot.ordem = colega.pawn.global_position       # colega parado para a foto
	srv.partida.config["protecao_inicio_s"] = 0
	for i in 40:
		await physics_frame
	srv.combat.apply_damage(inimigo, {"id": colega.id, "cliente": colega}, 300, false, colega.pawn.global_position, "rajada")
	jogo.camera.yaw = 0.0
	jogo.camera.pitch = -14.0
	for i in 45:
		await physics_frame
	await _foto("colega_derrubado", 4)
	Input.action_press("interact")
	var tirou := false
	for i in 400:
		await physics_frame
		if not tirou and colega.interact_steps == 0 and eu.interact_steps > Equipes.revive_steps() / 2:
			await _foto("reanimando", 1)
			tirou = true
		if not colega.derrubado:
			break
	Input.action_release("interact")
	for i in 40:
		await physics_frame
	await _foto("reanimado", 2)
	# agora você: derrubado, rastejando para a frente
	srv.combat.apply_damage(inimigo, {"id": eu.id, "cliente": eu}, 300, false, eu.pawn.global_position, "rajada")
	jogo.camera.yaw = 160.0
	jogo.camera.pitch = -10.0
	Input.action_press("move_forward")
	for i in 40:
		await physics_frame
	await _foto("voce_derrubado", 2)
	Input.action_release("move_forward")
	print("CAPTURA_FASE5 colega_reanimado=%s eu_derrubado=%s" % [not colega.derrubado, eu.derrubado])
	quit()
