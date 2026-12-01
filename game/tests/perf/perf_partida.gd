extends SceneTree
## Custo de CPU do CLIENTE numa partida Battle Royale local (fase 4): servidor neste
## processo com bots, jogador já no chão. Mede o tempo de _process (scripts do cliente:
## HUD, visuais, câmera, animação) e de _physics_process (servidor + previsão) por quadro.
## Uso: xvfb-run godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/perf/perf_partida.gd -- [bots=16] [segundos=15] [--simular-celular]


func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var bots := int(a[0]) if a.size() > 0 and a[0].is_valid_int() else 16
	var seg := float(a[1]) if a.size() > 1 and a[1].is_valid_float() else 15.0
	await process_frame
	var cfg = root.get_node("Settings")
	cfg.set_value("graphics", "profile", "performance" if cfg.is_mobile else "balanced")
	cfg.set_value("graphics", "dynamic_resolution", not "--sem-dinamica" in a)
	root.theme = VentaniaTheme.build(root.get_node("Settings").is_mobile)
	await root.get_node("SceneManager").go("game", {"modo": "br_local", "bots": bots})
	var jogo := current_scene
	for i in 30 * 40:
		await physics_frame
		if jogo.server and jogo.server.partida and jogo.server.partida.estado == Protocol.MATCH_ONIBUS:
			break
	jogo.server.partida.onibus.fecha = jogo.server.tick + 2
	for i in 90:
		await physics_frame
	var c = jogo.server.clientes.values()[0]
	var poi: Vector3 = jogo.mundo.points_of_interest()[0]["pos"]
	c.pawn.global_position = poi + Vector3(0, jogo.mundo.ground_height(poi.x, poi.z) - poi.y + 1.0, 0)
	c.pawn.queda = 0
	c.pawn.velocity = Vector3.ZERO
	# bots descem perto (para haver personagens na tela)
	for i in 30 * 25:
		await physics_frame
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var proc := PackedFloat64Array()
	var fis := PackedFloat64Array()
	var quadro := PackedFloat64Array()
	if "--sem-3d" in a:
		root.disable_3d = true
	var ini := Time.get_ticks_msec()
	while Time.get_ticks_msec() - ini < seg * 1000.0:
		await process_frame
		jogo.camera.yaw += 0.6
		proc.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
		fis.append(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
		quadro.append(root.get_process_delta_time() * 1000.0)
	if "--camadas" in a:
		for cl in jogo.find_children("*", "CanvasLayer", true, false):
			if not (cl as CanvasLayer).visible:
				continue
			var antes := await _medir(90)
			(cl as CanvasLayer).visible = false
			var sem := await _medir(90)
			(cl as CanvasLayer).visible = true
			print("PERF_CAMADA %s (%d nós) process com=%.2f sem=%.2f" % [cl.get_path(), cl.find_children("*", "", true, false).size(), antes, sem])
	if "--scripts" in a:
		# custo de _process de cada script (desligando um tipo de cada vez)
		var por := {}
		for n in root.find_children("*", "", true, false):
			var sc: Script = n.get_script()
			if sc and n.is_processing():
				var k := sc.resource_path.get_file()
				if not por.has(k):
					por[k] = []
				por[k].append(n)
		var linhas := []
		for k in por:
			var base := await _medir(60)
			for n in por[k]:
				if is_instance_valid(n):
					n.set_process(false)
			var sem := await _medir(60)
			for n in por[k]:
				if is_instance_valid(n):
					n.set_process(true)
			print("PERF_SCRIPT %-32s x%-3d %.3f ms (base %.2f)" % [k, por[k].size(), base - sem, base])
	print("PERF_PARTIDA bots=%d quadros=%d process_ms=%.2f (p95 %.2f) physics_ms=%.2f (p95 %.2f) quadro_ms=%.1f vivos=%d nos=%d escala_3d=%.2f" % [
			bots, proc.size(), _media(proc), _p95(proc), _media(fis), _p95(fis), _media(quadro),
			jogo.server.clientes.size(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), root.scaling_3d_scale])
	quit()


func _media(v: PackedFloat64Array) -> float:
	var t := 0.0
	for x in v:
		t += x
	return t / maxf(1.0, v.size())


func _p95(v: PackedFloat64Array) -> float:
	var s := v.duplicate()
	s.sort()
	return s[int(s.size() * 0.95)] if s.size() > 0 else 0.0


func _medir(n: int) -> float:
	var t := 0.0
	for i in n:
		await process_frame
		t += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	return t / n
