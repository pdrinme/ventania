extends SceneTree
## Captura do retorno de combate e do deslize (v1.5): no campo de treino, o
## jogador desliza e a tela mostra a faixa de eliminação, o X de eliminação e as
## setas de dano. Precisa de janela (xvfb-run).
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/capturar_sensacao.gd -- saida.png


func _init() -> void:
	var saida := OS.get_cmdline_user_args()[0]
	await process_frame
	root.theme = VentaniaTheme.build(root.get_node("Settings").is_mobile)
	await root.get_node("SceneManager").go("game", {"modo": "local", "bots": 0})
	var jogo := current_scene
	for i in 120:
		await physics_frame
		if jogo.pawn:
			break
	jogo.camera.yaw = 10.0
	jogo.camera.pitch = -6.0
	Input.action_press("move_forward")
	for i in 25:
		await physics_frame
	jogo.sampler.touch_crouch = true
	for i in 6:
		await physics_frame
	var deslizando: bool = jogo.pawn.sliding
	jogo.combat_hud.hit_marker(false, true)
	jogo.combat_hud.elim_banner("Boneco de treino", 3)
	jogo.combat_hud.damage_from(jogo.pawn.global_position, jogo.pawn.global_position + Vector3(10, 0, 0), jogo.camera.yaw_rad())
	jogo.combat_hud.damage_from(jogo.pawn.global_position, jogo.pawn.global_position + Vector3(-6, 0, 8), jogo.camera.yaw_rad())
	jogo.fx.shield_break(jogo.pawn.global_position + Vector3(0, 1.2, -4))
	for i in 8:
		await process_frame
	root.get_texture().get_image().save_png(saida)
	print("CAPTURA_SENSACAO deslizando=%s fov=%.1f" % [deslizando, jogo.camera.camera().fov])
	jogo.sampler.touch_crouch = false
	Input.action_release("move_forward")
	quit()
