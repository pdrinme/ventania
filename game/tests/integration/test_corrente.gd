extends SceneTree
## Correntes de vento (fase 3):
##  - o mapa tem correntes e duas instâncias (servidor e cliente) têm a mesma lista;
##  - entrar andando lança para o alto já planando (sobe mais de 10 m);
##  - depois desce planando e pousa (volta ao movimento normal);
##  - a mesma sequência de comandos dá o mesmo resultado (predição do cliente);
##  - longe da corrente nada acontece.
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_corrente.gd

var falhas := 0
var dt := 1.0 / Protocol.TICK_RATE


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _rodar(m: IlhaVentania, inicio: Vector3, n: int) -> Array:
	var p := Pawn.new()
	m.add_child(p)
	p.global_position = inicio
	await physics_frame
	var c := Protocol.InputCmd.new()
	c.yaw = PI / 2.0            # anda para -X
	c.move = Vector2(0, 1)
	var maxy := -999.0
	var lancou := false
	var pousou := false
	for i in n:
		Movement.step(p, c, dt)
		await physics_frame
		maxy = maxf(maxy, p.global_position.y - inicio.y)
		lancou = lancou or p.queda == Pawn.PLANADOR
		if lancou and p.queda == 0 and p.grounded:
			pousou = true
	var fim := p.global_position
	p.queue_free()
	return [lancou, maxy, pousou, fim]


func _init() -> void:
	await process_frame
	var a := IlhaVentania.new()
	a.com_ambiente = false
	root.add_child(a)
	var b := IlhaVentania.new()
	b.com_ambiente = false
	var vp := SubViewport.new()
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(vp)
	vp.add_child(b)
	for i in 3:
		await physics_frame
	var lista: Array = a.wind_currents()
	_checar(lista.size() >= 6, "mapa tem correntes (%d)" % lista.size())
	_checar(lista == b.wind_currents(), "servidor e cliente têm as mesmas correntes")
	var pos: Vector3 = lista[0]
	var r1: Array = await _rodar(a, pos + Vector3(4, 0.1, 0), 160)
	_checar(r1[0], "entrar na corrente lança planando")
	_checar(r1[1] > 10.0, "sobe mais de 10 m (%.1f m)" % r1[1])
	_checar(r1[2], "desce planando e pousa")
	var r2: Array = await _rodar(b, pos + Vector3(4, 0.1, 0), 160)
	_checar((r1[3] as Vector3).distance_to(r2[3]) < 0.01, "mesmo resultado no outro mundo (predição)")
	var longe: Array = await _rodar(a, pos + Vector3(4, 0.1, 30), 40)
	_checar(not longe[0] and longe[1] < 2.0, "longe da corrente nada acontece")
	print("CORRENTE %s" % ("OK" if falhas == 0 else "FALHOU (%d)" % falhas))
	quit(1 if falhas else 0)
