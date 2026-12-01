extends SceneTree
## Bots com granadas e entregas aéreas, no servidor de verdade:
##  - a mira de arremesso (BotCerebro.throw_aim) faz a granada explodir perto do alvo
##    a 10, 15 e 19 m (mesmo voo do servidor, Explosivos.passo);
##  - um bot em combate com o inimigo escondido arremessa a granada sozinho;
##  - um bot sem inimigos por perto vai até a entrega aérea pousada e abre.
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_bots_granada.gd

var falhas := 0
var dt := 1.0 / Protocol.TICK_RATE
var server: GameServer
var mapa: IlhaVentania


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _chao(x: float, z: float) -> Vector3:
	return Vector3(x, mapa.ground_height(x, z) + 0.05, z)


func _init() -> void:
	await process_frame
	mapa = IlhaVentania.new()
	mapa.com_ambiente = false
	root.add_child(mapa)
	server = GameServer.new(mapa, 3, "treino")
	root.add_child(server)
	for i in 4:
		await physics_frame
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	var a := server.add_bot("dificil")
	a.pawn.global_position = _chao(base.x, base.z)
	a.pawn.velocity = Vector3.ZERO
	await physics_frame
	# ---- mira de arremesso
	var espaco := mapa.get_world_3d().direct_space_state
	var forca := float(ItemDB.consumable("estouro")["forca"])
	var pavio := float(ItemDB.consumable("estouro")["pavio_s"])
	for dist in [10.0, 15.0, 19.0]:
		var alvo := _chao(base.x + dist * 0.6, base.z - dist * 0.8)
		var mira := BotCerebro.aim_simulated(espaco, a.pawn, alvo, forca, pavio)
		var ar := Explosivos.arremesso(a.pawn, mira.x, mira.y, forca)
		var r := [ar[0], ar[1], false]
		for i in roundi(pavio * Protocol.TICK_RATE):
			r = Explosivos.passo(espaco, r[0], r[1], dt, r[2])
		var erro := Vector2((r[0] as Vector3).x - alvo.x, (r[0] as Vector3).z - alvo.z).length()
		_checar(erro < 3.5, "granada mirada a %.0f m explode a %.1f m do alvo" % [dist, erro])

	# ---- bot em combate arremessa sozinho (inimigo agachado, fora da vista)
	for porta in [24871, 24872, 24873, 24874]:
		if server.start(porta, "127.0.0.1") == OK:
			break
	var b := server.add_bot("facil")
	b.pawn.global_position = _chao(base.x, base.z - 16.0)
	b.pawn.velocity = Vector3.ZERO
	b.bot.ordem = b.pawn.global_position      # o alvo fica parado
	a.inv.add_item("estouro", 0, 2)
	a.inv.add_item("rajada", 2, 1)
	a.bot.dif["granadas"] = 1.0
	var lancou := false
	for i in 30 * 12:
		# mantém o bot "lembrando" do inimigo (como se o tivesse visto ali)
		a.bot.inimigo = b.id
		a.bot.inimigo_pos = b.pawn.global_position
		a.bot.memoria_pos = b.pawn.global_position
		a.bot.memoria_tick = server.tick
		a.bot.visto_tick = server.tick - Protocol.TICK_RATE * 2
		a.bot.estado = "combater"
		a.bot._prox_decisao = server.tick + 999
		await physics_frame
		if server.explosivos.ativas.size() > 0:
			lancou = true
			break
	_checar(lancou, "bot arremessou a granada no inimigo escondido")
	var perto := 1e9
	for i in 30 * 4:
		await physics_frame
		for g in server.explosivos.ativas:
			perto = minf(perto, (g["pos"] as Vector3).distance_to(b.pawn.global_position))
	_checar(perto < 5.0, "a granada do bot chegou perto do alvo (%.1f m)" % perto)
	a.bot.dif["granadas"] = 0.0

	# ---- entrega aérea
	server.remove_bot(b)
	a.bot.inimigo = 0
	a.bot.memoria_pos = Vector3.INF
	a.bot.estado = "explorar"
	a.bot._prox_decisao = server.tick
	var ponto := _chao(base.x + 22.0, base.z + 6.0)
	var e := server.entregas.drop_at(ponto)
	e["pouso"] = server.tick - 1               # já pousada
	var abriu := false
	for i in 30 * 30:
		await physics_frame
		if e["aberta"]:
			abriu = true
			break
	_checar(abriu and a.stats.get("entregas", 0) == 1, "bot foi até a entrega aérea e abriu")

	print("BOTS_GRANADA %s (%d falha[s])" % ["OK" if falhas == 0 else "FALHOU", falhas])
	quit(1 if falhas > 0 else 0)
