extends SceneTree
## Deslizar e escalar bordas (v1.5), com a física compartilhada servidor/cliente.
## Confere que:
##  - agachar correndo desliza (flag sliding), ganha um impulso pequeno e freia sozinho;
##  - agachar andando NÃO desliza (vira agachado normal);
##  - repetir deslize no plano não deixa mais rápido que correr com folga (sem "spam");
##  - ladeira abaixo o deslize ganha velocidade (até o teto) e vai mais longe;
##  - pular no meio do deslize levanta e sai com o embalo;
##  - no ar, indo contra uma borda de 1,8 m, sobe nela; uma parede de 4 m não é escalada;
##  - mesma sequência de comandos dá o mesmo resultado (determinismo para a predição).
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_deslizar.gd

var falhas := 0
var dt := 1.0 / Protocol.TICK_RATE


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _caixa(pos: Vector3, tam: Vector3, rot_x := 0.0) -> void:
	var corpo := StaticBody3D.new()
	corpo.collision_layer = Pawn.LAYER_WORLD
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = tam
	cs.shape = b
	corpo.add_child(cs)
	corpo.transform = Transform3D(Basis(Vector3.RIGHT, rot_x), pos)
	root.add_child(corpo)


func _pawn(pos: Vector3) -> Pawn:
	var p := Pawn.new()
	root.add_child(p)
	p.global_position = pos
	return p


func _cmd(botoes: int, frente := 1.0) -> Protocol.InputCmd:
	var c := Protocol.InputCmd.new()
	c.move = Vector2(0, frente)
	c.yaw = 0.0
	c.buttons = botoes
	return c


func _passos(p: Pawn, c: Protocol.InputCmd, n: int) -> void:
	for i in n:
		Movement.step(p, c, dt)
		await physics_frame


func _vh(p: Pawn) -> float:
	return Vector2(p.velocity.x, p.velocity.z).length()


func _init() -> void:
	await process_frame
	# pista plana (x = 0), ladeira de 15° descendo para -Z (x = 10), bordas (x = 20 e 30)
	_caixa(Vector3(0, -0.5, -40), Vector3(4, 1, 120))
	var a := deg_to_rad(15.0)
	_caixa(Vector3(10, -0.5, 10), Vector3(4, 1, 20))
	_caixa(Vector3(10, -20.0 * sin(a) / 2.0 - 0.5 * cos(a), -20.0 * cos(a) / 2.0 + 0.5 * sin(a)), Vector3(4, 1, 20), -a)
	_caixa(Vector3(10, -20.0 * sin(a) - 0.5, -20.0 * cos(a) - 30), Vector3(4, 1, 60))
	_caixa(Vector3(20, -0.5, 0), Vector3(4, 1, 40))
	_caixa(Vector3(20, 0.9, -6), Vector3(4, 1.8, 4))        # borda de 1,8 m
	_caixa(Vector3(30, -0.5, 0), Vector3(4, 1, 40))
	_caixa(Vector3(30, 2.0, -6), Vector3(4, 4.0, 0.22))     # parede de construção (4 m)
	await physics_frame
	var correr := Protocol.BTN_SPRINT
	var deslizar := Protocol.BTN_SPRINT | Protocol.BTN_CROUCH

	# 1) deslize no plano
	var p := _pawn(Vector3(0, 0.05, 15))
	await _passos(p, _cmd(correr), 20)
	var v_corrida := _vh(p)
	await _passos(p, _cmd(deslizar), 1)
	_checar(p.sliding and p.crouched, "agachar correndo começa a deslizar")
	_checar(_vh(p) > v_corrida + 0.8 and _vh(p) <= Movement.SPRINT_SPEED + Movement.SLIDE_BOOST + 0.01,
			"impulso de entrada pequeno (%.2f → %.2f m/s)" % [v_corrida, _vh(p)])
	var z0 := p.global_position.z
	var n := 0
	while p.sliding and n < 200:
		await _passos(p, _cmd(deslizar), 1)
		n += 1
	var dist_plano := z0 - p.global_position.z
	_checar(not p.sliding and p.crouched and n < 200, "no plano o deslize termina sozinho (%.1f s, %.1f m)" % [n * dt, dist_plano])
	_checar(dist_plano > 5.0 and dist_plano < 16.0, "distância do deslize no plano razoável (%.1f m)" % dist_plano)
	p.queue_free()

	# 2) agachar andando não desliza
	p = _pawn(Vector3(0, 0.05, 15))
	await _passos(p, _cmd(0), 20)
	await _passos(p, _cmd(Protocol.BTN_CROUCH), 3)
	_checar(not p.sliding and p.crouched, "agachar andando não desliza")
	p.queue_free()

	# 3) "spam" de deslize no plano: média não passa muito da corrida
	p = _pawn(Vector3(0, 0.05, 15))
	await _passos(p, _cmd(correr), 20)
	z0 = p.global_position.z
	for k in 12:
		await _passos(p, _cmd(deslizar), 6)
		await _passos(p, _cmd(correr), 4)
	var media := (z0 - p.global_position.z) / (120 * dt)
	_checar(media < Movement.SPRINT_SPEED + 1.0, "repetir deslize não vira atalho de velocidade (média %.2f m/s, correr %.2f)" % [media, Movement.SPRINT_SPEED])
	p.queue_free()

	# 4) ladeira abaixo: acelera e vai mais longe (começa a deslizar perto do topo, z ≈ 1)
	p = _pawn(Vector3(10, 0.05, 5.5))
	await _passos(p, _cmd(correr), 20)
	z0 = p.global_position.z
	var v_max := 0.0
	n = 0
	while (p.sliding or n == 0) and n < 300:
		await _passos(p, _cmd(deslizar), 1)
		v_max = maxf(v_max, _vh(p))
		n += 1
	var dist_ladeira := z0 - p.global_position.z
	_checar(v_max > Movement.SPRINT_SPEED + Movement.SLIDE_BOOST + 1.0 and v_max <= Movement.SLIDE_MAX + 0.01,
			"ladeira acelera o deslize (máx. %.1f m/s, teto %.1f)" % [v_max, Movement.SLIDE_MAX])
	_checar(dist_ladeira > dist_plano * 1.5, "ladeira vai mais longe (%.1f m contra %.1f m no plano)" % [dist_ladeira, dist_plano])
	p.queue_free()

	# 5) pulo no meio do deslize
	p = _pawn(Vector3(0, 0.05, 15))
	await _passos(p, _cmd(correr), 20)
	await _passos(p, _cmd(deslizar), 5)
	var v_antes := _vh(p)
	await _passos(p, _cmd(deslizar | Protocol.BTN_JUMP), 1)
	_checar(not p.crouched and not p.sliding and p.velocity.y > 5.0, "pular no deslize levanta e sobe")
	_checar(_vh(p) > Movement.SPRINT_SPEED, "sai do pulo com o embalo (%.2f → %.2f m/s)" % [v_antes, _vh(p)])
	p.queue_free()

	# 6) escalar borda de 1,8 m
	p = _pawn(Vector3(20, 0.05, 0))
	await _passos(p, _cmd(correr), 8)                 # chega perto (borda começa em z = -4)
	var subiu := false
	for i in 60:
		await _passos(p, _cmd(correr | (Protocol.BTN_JUMP if i == 0 else 0)), 1)
		if p.grounded and p.global_position.y > 1.7:
			subiu = true
			break
	_checar(subiu, "escala borda de 1,8 m pulando contra ela (y = %.2f)" % p.global_position.y)
	p.queue_free()

	# 7) parede de 4 m não se escala
	p = _pawn(Vector3(30, 0.05, 0))
	await _passos(p, _cmd(correr), 8)
	var y_max := 0.0
	for i in 60:
		await _passos(p, _cmd(correr | (Protocol.BTN_JUMP if i == 0 else 0)), 1)
		y_max = maxf(y_max, p.global_position.y)
	_checar(y_max < Movement.JUMP_HEIGHT + 0.3, "parede de 4 m não é escalada (altura máx. %.2f m)" % y_max)
	p.queue_free()

	# 8) determinismo: dois corpos, mesmos comandos, mesmo resultado
	var p1 := _pawn(Vector3(10, 0.05, 15))
	var p2 := _pawn(Vector3(10, 0.05, 15))
	var seq := []
	for i in 20:
		seq.append(_cmd(correr))
	for i in 40:
		seq.append(_cmd(deslizar))
	seq.append(_cmd(deslizar | Protocol.BTN_JUMP))
	for i in 20:
		seq.append(_cmd(correr))
	for c in seq:
		Movement.step(p1, c, dt)
		await physics_frame
	for c in seq:
		Movement.step(p2, c, dt)
		await physics_frame
	_checar(p1.global_position.distance_to(p2.global_position) < 0.01, "mesmos comandos, mesma posição (dif. %.4f m)" % p1.global_position.distance_to(p2.global_position))

	print("DESLIZAR %s" % ("OK" if falhas == 0 else "FALHOU (%d)" % falhas))
	quit(0 if falhas == 0 else 1)
