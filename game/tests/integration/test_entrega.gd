extends SceneTree
## Entregas aéreas (fase 3), no servidor de verdade (sem rede):
##  - quando a Tormenta começa a fechar numa fase com entrega, um caixote é anunciado
##    dentro da próxima zona, em terra;
##  - antes de pousar não abre; depois, segurar Interagir pelo tempo certo abre;
##  - soltar o botão no meio zera o progresso;
##  - abrir solta loot raro (arma Épica ou Lendária, munição, escudo e granadas);
##  - fases sem entrega não trazem caixote.
## Uso: godot --headless --fixed-fps 30 --path game -s res://tests/integration/test_entrega.gd

var falhas := 0
var server: GameServer
var mapa: IlhaVentania


func _checar(ok: bool, msg: String) -> void:
	print(("  ok  " if ok else "  FALHOU  ") + msg)
	if not ok:
		falhas += 1


func _interagir(c: GameServer.Cliente, n: int, segurar := true) -> void:
	for i in n:
		server.tick += 1
		var cmd := Protocol.InputCmd.new()
		cmd.buttons = Protocol.BTN_INTERACT if segurar else 0
		server.combat.process(c, cmd)
		await physics_frame


func _init() -> void:
	await process_frame
	mapa = IlhaVentania.new()
	mapa.com_ambiente = false
	root.add_child(mapa)
	server = GameServer.new(mapa, 1, "treino")
	root.add_child(server)
	for i in 4:
		await physics_frame
	# fase sem entrega
	server.entregas.on_storm_closing(5, Vector2(10, 5), 60.0, 3)
	_checar(server.entregas.lista.is_empty(), "fase 5 não traz entrega")
	server.entregas.on_storm_closing(1, Vector2(10, 5), 60.0, 3)
	_checar(server.entregas.lista.size() == 1, "fase 1 anuncia uma entrega")
	var e: Dictionary = server.entregas.lista[0]
	var p: Vector3 = e["pos"]
	_checar(Vector2(p.x, p.z).distance_to(Vector2(10, 5)) <= 60.0 * 0.6 + 0.1 and mapa.ground_height(p.x, p.z) >= 1.0, "pouso dentro da zona e em terra")
	_checar(int(e["pouso"]) - server.tick == roundi(Entregas.QUEDA_S * Protocol.TICK_RATE), "leva %.0f s para pousar" % Entregas.QUEDA_S)
	var c := server.add_bot("facil")
	c.pawn.global_position = p + Vector3(1.0, 0.05, 0)
	await physics_frame
	await _interagir(c, Entregas.passos_abrir() + 5)
	_checar(not e["aberta"], "antes de pousar não abre")
	server.tick = int(e["pouso"]) + 1
	await _interagir(c, Entregas.passos_abrir() / 2)
	await _interagir(c, 1, false)
	_checar(c.interact_steps == 0 and not e["aberta"], "soltar o botão zera o progresso")
	var antes: Array = server.loot.loot.keys()
	await _interagir(c, Entregas.passos_abrir() + 1)
	_checar(e["aberta"] and server.entregas.abertas == 1, "segurar Interagir abre")
	var arma_rara := false
	var escudo := false
	var granadas := false
	for id in server.loot.loot:
		if id in antes:
			continue
		var l: Dictionary = server.loot.loot[id]
		var item := ItemDB.id_of(l["item"])
		arma_rara = arma_rara or (ItemDB.is_weapon(item) and int(l["rarity"]) >= 3)
		escudo = escudo or item == "celula_g"
		granadas = granadas or (item == "estouro" and int(l["count"]) == 2)
	_checar(arma_rara and escudo and granadas, "soltou arma Épica/Lendária, escudo grande e 2 granadas")
	_checar(server.entregas.nearest(c.pawn.global_position) == -1, "aberta não abre de novo")
	print("ENTREGA %s" % ("OK" if falhas == 0 else "FALHOU (%d)" % falhas))
	quit(1 if falhas else 0)
