extends SceneTree
## Custo de CPU do visual do personagem (AnimationTree + mira + IK nos dois braços).
## Uso: godot --headless --path game -s res://tests/perf/perf_visual.gd -- [N=16] [cena]
## cena "partida" (fase 4): câmera no meio, personagens espalhados de 5 a 150 m em
## volta (metade atrás da câmera), como numa partida; mede o LOD de animação.


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var n := int(args[0]) if args.size() > 0 else 16
	var partida := args.size() > 1 and args[1] == "partida"
	if partida:
		var cam := Camera3D.new()
		cam.fov = 70
		cam.far = 500
		root.add_child(cam)
		cam.current = true
		cam.position = Vector3(0, 1.6, 0)
	Engine.max_fps = 0          # mede o custo, não a espera pelo próximo quadro
	var vis: Array[PawnVisual] = []
	for i in n:
		var v := PawnVisual.new()
		v.position = Vector3(i * 2.0, 0, 0)
		if partida:
			var ang := TAU * float(i) / n
			v.position = Vector3(sin(ang), 0, cos(ang)) * lerpf(5.0, 150.0, fmod(i * 0.618, 1.0))
		root.add_child(v)
		vis.append(v)
	await process_frame
	Engine.max_fps = 0          # (de novo: o autoload Settings reaplica o limite ao iniciar)
	var itens := ["rajada", "faisca", "trovao", "zumbido", "gaviao", "celula_p", "picareta"]
	for i in n:
		vis[i].set_held(ItemDB.index_of(itens[i % itens.size()]))
	var tempos := PackedFloat64Array()
	for f in 240:
		for i in n:
			var v := vis[i]
			v.update_state(Vector3(0, 0, -4.5 + (i % 3) * 2.0), Protocol.F_ON_FLOOR, 0.0)
			v.set_aim(sin(f * 0.05) * 0.4, i % 2 == 0)
			var acao := Protocol.ACT_SWING if i % 7 == 6 else (Protocol.ACT_RELOAD if i % 4 == 0 else 0)
			v.set_action(acao, fmod(f / 60.0, 1.0))
		await process_frame
		# tempo de _process do quadro (o tempo de parede fica preso ao limite de FPS)
		tempos.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
	var total := 0.0
	for t in tempos.slice(40):
		total += t
	var media := total / (tempos.size() - 40)
	if partida:
		var passos := {}
		for v in vis:
			passos[v.animation_lod_step()] = passos.get(v.animation_lod_step(), 0) + 1
		print("PERF_VISUAL lod (passo: personagens) ", passos)
	print("PERF_VISUAL personagens=%d quadro_medio=%.2f ms (%.3f ms por personagem, inclui o quadro inteiro)" % [n, media, media / n])
	quit()
