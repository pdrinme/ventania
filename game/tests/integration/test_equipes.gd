extends SceneTree
## Equipes, derrubado e reanimação (fase 5), no servidor de verdade (sem rede):
##  - pacotes novos (S_DOWNED, S_TEAM, S_MATCH com equipes, S_PLAYER_INFO com equipe);
##  - duplas sorteadas no início da partida; sem fogo amigo (o tiro passa pelo colega);
##  - dano fatal com colega de pé derruba (F_DOWNED): rasteja devagar, não atira, sangra;
##  - colega segurando Interagir perto reanima com 30 de vida;
##  - equipe sem ninguém de pé: os derrubados caem juntos; a outra dupla vence
##    e as duas pessoas dela ficam em 1º;
##  - solo continua igual (sem derrubar).
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_equipes.gd

var falhas := 0
var server: GameServer
var mapa: IlhaVentania


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _chao(x: float, z: float) -> Vector3:
	return Vector3(x, mapa.ground_height(x, z) + 0.05, z)


func _cmd(botoes: int, mover := Vector2.ZERO) -> Protocol.InputCmd:
	var c := Protocol.InputCmd.new()
	c.buttons = botoes
	c.move = mover
	return c


func _dano(de: GameServer.Cliente, em: GameServer.Cliente, n: int) -> void:
	server.combat.apply_damage(de, {"id": em.id, "cliente": em}, n, false, em.pawn.global_position, "rajada")


func _init() -> void:
	await process_frame
	# ---- pacotes
	var d := Protocol.unpack_downed(Protocol.pack_downed(3, 9, 4))
	_checar(d["killer"] == 3 and d["victim"] == 9 and d["weapon"] == 4, "S_DOWNED vai e volta")
	var tm := Protocol.unpack_team(Protocol.pack_team([{"id": 5, "hp": 80, "shield": 20, "state": 1, "revive": 0.5}]))
	_checar(tm.size() == 1 and tm[0]["id"] == 5 and tm[0]["hp"] == 80 and tm[0]["state"] == 1 and absf(tm[0]["revive"] - 0.5) < 0.01, "S_TEAM vai e volta")
	var m := Protocol.unpack_match(Protocol.pack_match({"estado": 3, "vivos": 7, "total": 8, "resta_ms": 1000, "vencedor": 0, "equipe": 2, "equipes": 4}))
	_checar(m["equipe"] == 2 and m["equipes"] == 4, "S_MATCH leva tamanho e equipes vivas")
	_checar(Protocol.unpack_player_info(Protocol.pack_player_info(4, "Ana", "", "", "", 3))["team"] == 3, "S_PLAYER_INFO leva a equipe")
	var eq := Equipes.distribute([10, 11, 12, 13, 14], 2)
	_checar(eq[10] == 1 and eq[11] == 1 and eq[12] == 2 and eq[13] == 2 and eq[14] == 3, "duplas na ordem (humanos primeiro)")
	_checar(Equipes.distribute([1, 2], 1).values() == [0, 0], "solo: sem equipe")

	# ---- partida em duplas
	mapa = IlhaVentania.new()
	mapa.com_ambiente = false
	root.add_child(mapa)
	var cfg: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/integration/partida_rapida.json"))
	cfg["equipe"] = 2
	cfg["protecao_inicio_s"] = 0
	server = GameServer.new(mapa, 7, "br", cfg)
	root.add_child(server)
	for i in 4:
		await physics_frame
	var bots := []
	for i in 4:
		bots.append(server.add_bot("facil"))
	server.set_physics_process(false)          # o teste conduz o servidor
	var p := server.partida
	p._iniciar()
	var a: GameServer.Cliente = bots[0]
	var b: GameServer.Cliente = bots[1]
	var c: GameServer.Cliente = bots[2]
	var dd: GameServer.Cliente = bots[3]
	_checar(a.equipe != 0 and a.equipe == b.equipe and c.equipe == dd.equipe and a.equipe != c.equipe, "duas duplas sorteadas")
	_checar(p.total_lados == 2 and p.match_dict()["equipe"] == 2, "partida conta 2 equipes")
	p.estado = Protocol.MATCH_JOGO
	p.t = 100
	p.tormenta = Tormenta.new(cfg["tormenta"], 1, func(_c: Vector2, _r: float) -> bool: return true)
	var base: Vector3 = mapa.points_of_interest()[0]["pos"] + Vector3(-30, 0, 32)
	var lugares := [Vector3(0, 0, 0), Vector3(1.2, 0, 0), Vector3(0, 0, -15), Vector3(3, 0, -15)]
	for i in 4:
		var cl: GameServer.Cliente = bots[i]
		cl.pawn.queda = 0
		cl.pawn.velocity = Vector3.ZERO
		cl.pawn.global_position = _chao(base.x + lugares[i].x, base.z + lugares[i].z)
	await physics_frame

	# sem fogo amigo
	_dano(a, b, 50)
	_checar(b.vit.health == 100, "colega não leva dano")
	var alvos := server.combat._alvos(a, server.tick).map(func(x): return x["id"])
	_checar(not alvos.has(b.id) and alvos.has(c.id), "o tiro passa pelo colega (não é alvo)")

	# derrubar
	_dano(c, b, 250)
	_checar(b.derrubado and not b.dead and b.vit.health == Equipes.DERRUBADO_VIDA, "dano fatal com colega de pé: derrubado (não eliminado)")
	_checar(b.pawn.flags() & Protocol.F_DOWNED != 0 and p.vivos.has(b.id), "derrubado vai no snapshot e ainda conta como vivo")
	# rasteja devagar
	var antes := b.pawn.global_position
	for i in 30:
		Movement.step(b.pawn, _cmd(Protocol.BTN_SPRINT | Protocol.BTN_JUMP, Vector2(0, 1)), 1.0 / 30.0)
	var andou := Vector2(b.pawn.global_position.x - antes.x, b.pawn.global_position.z - antes.z).length()
	_checar(andou > 0.4 and andou <= Movement.DOWNED_SPEED * 1.05, "derrubado rasteja devagar (%.2f m em 1 s, sem correr nem pular)" % andou)
	# não atira
	b.inv.add_item("rajada", 0, 1)
	var arma := b.inv.slots.find_custom(func(s): return s.item == "rajada")
	if arma >= 0:
		b.inv.select(arma)
	var pente: int = b.inv.current().mag
	for i in 10:
		b.simulados += 1
		server.combat.process(b, _cmd(Protocol.BTN_FIRE))
	_checar(b.inv.current().mag == pente, "derrubado não atira")
	# sangra
	p._sangrar()
	_checar(b.vit.health == Equipes.DERRUBADO_VIDA - Equipes.SANGRAR_POR_S, "derrubado sangra %d por segundo" % Equipes.SANGRAR_POR_S)

	# reanimar: A vai até B e segura Interagir
	a.pawn.global_position = b.pawn.global_position + Vector3(1.0, 0, 0)
	var passos := Equipes.revive_steps()
	for i in passos - 1:
		a.simulados += 1
		server.combat.process(a, _cmd(Protocol.BTN_INTERACT))
	_checar(b.derrubado and server.combat.action_of(a)[0] == Protocol.ACT_REVIVE, "reanimando (ação aparece para os outros)")
	p._sangrar()
	_checar(b.vit.health == Equipes.DERRUBADO_VIDA - Equipes.SANGRAR_POR_S, "não sangra enquanto é reanimado")
	a.simulados += 1
	server.combat.process(a, _cmd(Protocol.BTN_INTERACT))
	_checar(not b.derrubado and b.vit.health == Equipes.REANIMADO_VIDA and b.pawn.flags() & Protocol.F_DOWNED == 0, "reanimado com %d de vida" % Equipes.REANIMADO_VIDA)

	# equipe inteira cai: derruba B, elimina A -> B cai junto; a outra dupla vence
	_dano(c, b, 200)
	_checar(b.derrubado, "derrubado de novo")
	_dano(dd, a, 300)
	_checar(a.derrubado == false and a.dead, "último de pé: eliminado direto (ninguém para reanimar)")
	_checar(b.dead and not p.vivos.has(b.id), "derrubado sem colega de pé é eliminado junto")
	p._checar_vitoria()
	_checar(p.estado == Protocol.MATCH_FIM and p.vencedor in [c.id, dd.id], "a outra dupla vence")
	_checar(p.participantes[c.id]["colocacao"] == 1 and p.participantes[dd.id]["colocacao"] == 1, "as duas pessoas da dupla vencedora em 1º")
	_checar(p.participantes[a.id]["colocacao"] == 2 and p.participantes[b.id]["colocacao"] == 2, "a dupla eliminada fica em 2º (as duas)")
	_checar(c.stats.get("derrubou", 0) >= 1 and a.stats.get("reanimou", 0) == 1, "estatísticas: derrubou e reanimou")

	# ---- solo: sem derrubar
	p.config["equipe"] = 1
	p._reiniciar()
	var s1 := server.add_bot("facil")
	var s2 := server.add_bot("facil")
	var s3 := server.add_bot("facil")
	p._iniciar()
	p.estado = Protocol.MATCH_JOGO
	p.t = 100
	p.tormenta = Tormenta.new(cfg["tormenta"], 1, func(_c: Vector2, _r: float) -> bool: return true)
	for cl in [s1, s2, s3]:
		cl.pawn.queda = 0
	_checar(s1.equipe == 0 and s2.equipe == 0, "solo: ninguém em equipe")
	_dano(s1, s2, 300)
	_checar(s2.dead and not s2.derrubado, "solo: dano fatal elimina (sem derrubar)")

	# ---- bots em dupla: o colega vem reanimar sozinho
	p.config["equipe"] = 2
	p._reiniciar()
	var r1 := server.add_bot("medio")
	var r2 := server.add_bot("medio")
	var r3 := server.add_bot("facil")
	var r4 := server.add_bot("facil")
	p._iniciar()
	p.estado = Protocol.MATCH_JOGO
	p.t = 100
	p.tormenta = Tormenta.new(cfg["tormenta"], 1, func(_c: Vector2, _r: float) -> bool: return true)
	var perto := _chao(base.x, base.z)
	var longe: Vector3 = mapa.points_of_interest()[3]["pos"]
	for i in 4:
		var cl: GameServer.Cliente = [r1, r2, r3, r4][i]
		cl.pawn.queda = 0
		cl.pawn.velocity = Vector3.ZERO
		cl.pawn.global_position = perto + Vector3(i * 6.0, 0, 0) if i < 2 else _chao(longe.x + i * 4.0, longe.z)
	_checar(r1.equipe == r2.equipe, "bots r1 e r2 na mesma dupla")
	_dano(r3, r1, 300)
	_checar(r1.derrubado, "bot derrubado")
	for porta in [24861, 24862, 24863, 24864]:
		if server.start(porta, "127.0.0.1") == OK:
			break
	server.set_physics_process(true)
	var levantou := false
	for i in 30 * 25:
		await physics_frame
		if not r1.derrubado:
			levantou = true
			break
	server.set_physics_process(false)
	_checar(levantou and not r1.dead and r2.stats.get("reanimou", 0) == 1, "o bot colega foi até o derrubado e reanimou")

	print("EQUIPES %s (%d falha[s])" % ["OK" if falhas == 0 else "FALHOU", falhas])
	quit(1 if falhas > 0 else 0)
