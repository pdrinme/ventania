extends SceneTree
## Granada Estouro (fase 3), no servidor de verdade (sem rede):
##  - o pacote S_THROW/S_BOOM/S_DROP vai e volta igual;
##  - arremessar gasta uma do estoque e respeita o intervalo entre arremessos;
##  - a granada voa, quica, para no chão e explode depois do pavio;
##  - quem está perto leva mais dano que quem está na borda; fora do raio, nada;
##  - uma parede entre a explosão e o alvo protege;
##  - o voo do cliente (Explosivos.passo) chega ao mesmo ponto que o do servidor.
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_granada.gd

var falhas := 0
var dt := 1.0 / Protocol.TICK_RATE
var server: GameServer
var mapa: IlhaVentania


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _chao(x: float, z: float) -> Vector3:
	return Vector3(x, mapa.ground_height(x, z), z)


func _vida(c: GameServer.Cliente) -> int:
	return c.vit.health + c.vit.shield


func _rodar(n: int) -> void:
	for i in n:
		server.tick += 1
		server.explosivos.update(dt)
		await physics_frame


func _parede(pos: Vector3, tam: Vector3) -> StaticBody3D:
	var corpo := StaticBody3D.new()
	corpo.collision_layer = Pawn.LAYER_WORLD
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = tam
	cs.shape = b
	corpo.add_child(cs)
	root.add_child(corpo)
	corpo.global_position = pos
	return corpo


func _init() -> void:
	await process_frame
	# protocolo
	var t := Protocol.unpack_throw(Protocol.pack_throw(7, 3, Vector3(1, 2, 3), Vector3(4, 5, -6)))
	_checar(t["id"] == 7 and t["owner"] == 3 and t["pos"] == Vector3(1, 2, 3) and t["vel"] == Vector3(4, 5, -6), "S_THROW vai e volta")
	var bo := Protocol.unpack_boom(Protocol.pack_boom(9, Vector3(1, 2, 3), 5.0))
	_checar(bo["id"] == 9 and is_equal_approx(bo["radius"], 5.0), "S_BOOM vai e volta")
	var dr := Protocol.unpack_drop(Protocol.pack_drop(2, Vector3(5, 6, 7), 1234, true))
	_checar(dr["id"] == 2 and dr["land_tick"] == 1234 and dr["open"], "S_DROP vai e volta")
	_checar(ItemDB.is_throwable("estouro") and ItemDB.is_slot_item("estouro") and not ItemDB.is_throwable("curativo"), "Estouro é granada de espaço")

	mapa = IlhaVentania.new()
	mapa.com_ambiente = false
	root.add_child(mapa)
	server = GameServer.new(mapa, 1, "treino")
	root.add_child(server)
	for i in 4:
		await physics_frame
	var a := server.add_bot("facil")
	var b := server.add_bot("facil")
	var c := server.add_bot("facil")
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	a.pawn.global_position = _chao(base.x, base.z) + Vector3(0, 0.05, 0)
	b.pawn.global_position = _chao(base.x, base.z - 7.0) + Vector3(0, 0.05, 0)       # alvo perto do ponto de queda
	c.pawn.global_position = _chao(base.x + 30.0, base.z - 7.0) + Vector3(0, 0.05, 0) # bem longe
	for p in [a, b, c]:
		p.pawn.velocity = Vector3.ZERO
	await physics_frame
	a.inv.add_item("estouro", 0, 3)
	var slot := -1
	for i in Inventory.SLOTS:
		if a.inv.slots[i].item == "estouro":
			slot = i
	_checar(slot >= 0, "granada no inventário")
	a.inv.select(slot)

	# arremesso pelo fluxo de combate (Disparo): gasta uma e respeita o intervalo
	var cmd := Protocol.InputCmd.new()
	cmd.yaw = 0.0                   # para -Z
	cmd.pitch = deg_to_rad(-12.0)
	cmd.buttons = Protocol.BTN_FIRE
	a.prev_fire = false
	server.combat.process(a, cmd)
	_checar(server.explosivos.ativas.size() == 1 and a.inv.slots[slot].count == 2, "arremessou uma (sobram 2)")
	a.prev_fire = false
	server.combat.process(a, cmd)
	_checar(server.explosivos.ativas.size() == 1, "não arremessa de novo antes do intervalo")
	var vida_b := _vida(b)
	var vida_c := _vida(c)
	# voo do cliente em paralelo (mesma conta)
	var g: Dictionary = server.explosivos.ativas[0]
	var cli := {"pos": g["pos"], "vel": g["vel"], "parada": false}
	var espaco := mapa.get_world_3d().direct_space_state
	var parou := false
	var pos_final := Vector3.ZERO
	for i in 90:
		if server.explosivos.ativas.is_empty():
			break
		pos_final = server.explosivos.ativas[0]["pos"]
		parou = server.explosivos.ativas[0]["parada"]
		var r := Explosivos.passo(espaco, cli["pos"], cli["vel"], dt, cli["parada"])
		cli = {"pos": r[0], "vel": r[1], "parada": r[2]}
		await _rodar(1)
	_checar(server.explosivos.explosoes == 1, "explodiu depois do pavio")
	_checar(parou, "parou no chão antes de explodir")
	var dist_ab := Vector2(pos_final.x - a.pawn.global_position.x, pos_final.z - a.pawn.global_position.z).length()
	_checar(dist_ab > 4.0 and dist_ab < 20.0, "caiu à frente de quem arremessou (%.1f m)" % dist_ab)
	_checar((cli["pos"] as Vector3).distance_to(pos_final) < 0.3, "voo do cliente chega ao mesmo ponto (%.2f m)" % (cli["pos"] as Vector3).distance_to(pos_final))
	var dist_b := pos_final.distance_to(b.pawn.global_position)
	print("    queda a %.1f m do alvo; vida do alvo %d -> %d" % [dist_b, vida_b, _vida(b)])
	if dist_b < 4.5:
		_checar(_vida(b) < vida_b, "alvo perto levou dano")
	_checar(_vida(c) == vida_c, "alvo longe não levou dano")

	# dano cai com a distância e parede protege: explosões postas direto no chão
	var centro := _chao(base.x + 60.0, base.z) + Vector3(0, 0.1, 0)
	var perto := server.add_bot("facil")
	var borda := server.add_bot("facil")
	var coberto := server.add_bot("facil")
	perto.pawn.global_position = _chao(centro.x + 1.0, centro.z)
	borda.pawn.global_position = _chao(centro.x - 4.0, centro.z)
	coberto.pawn.global_position = _chao(centro.x, centro.z + 3.5)
	_parede(_chao(centro.x, centro.z + 1.6) + Vector3(0, 1.5, 0), Vector3(3.0, 3.0, 0.3))
	await physics_frame
	await physics_frame
	var v0 := [_vida(perto), _vida(borda), _vida(coberto)]
	server.explosivos.ativas.append({"id": 99, "dono": a.id, "pos": centro, "vel": Vector3.ZERO, "item": "estouro",
			"parada": true, "fim": server.tick + 1})
	await _rodar(2)
	var d_perto: int = v0[0] - _vida(perto)
	var d_borda: int = v0[1] - _vida(borda)
	var d_coberto: int = v0[2] - _vida(coberto)
	print("    dano: perto %d, borda %d, atrás da parede %d" % [d_perto, d_borda, d_coberto])
	_checar(d_perto > d_borda and d_borda > 0, "dano cai com a distância")
	_checar(d_coberto == 0, "parede protege")
	_checar(d_perto <= int(ItemDB.consumable("estouro")["dano"]), "dano no máximo o da granada")

	print("GRANADA %s" % ("OK" if falhas == 0 else "FALHOU (%d)" % falhas))
	quit(1 if falhas else 0)
