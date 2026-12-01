class_name PartidaBR
extends RefCounted
## Regras da partida Battle Royale no servidor (autoridade).
##  ESPERA   — jogadores na área de espera (Mirante); sem dano; quem cai volta.
##             Com min_jogadores (ou depois de espera_maxima_s com 1+), começa a contagem.
##  CONTAGEM — contagem regressiva; quem entra ainda participa.
##  ONIBUS   — loot novo, inventário vazio (só a picareta); todos no Ônibus de
##             Batalha, que atravessa a ilha. Cada um salta quando quiser (Pular,
##             com as portas abertas sobre terra); quem fica é ejetado antes de o
##             ônibus sair da ilha. Queda livre → planador → chão. Sem dano entre
##             jogadores nesta fase (proteção de pouso).
##  JOGO     — começa quando o ônibus sai: a Tormenta nasce aqui (fase 1: anúncio
##             da zona, espera, fechamento…). Sem reaparecer. Eliminado = espectador.
##  FIM      — vencedor anunciado; depois de fim_s, nova partida (volta à ESPERA).
## Vitória: sobra 1 (partida com 2+); sozinho: sobreviver até a Tormenta terminar.
## Equipes (fase 5, config "equipe": 1, 2 ou 4): ver Equipes. Colocação e vitória
## contam EQUIPES (lados); derrubados ainda contam como vivos.

const ARQUIVO := "res://data/partida.json"

var server: GameServer
var config: Dictionary
var estado := Protocol.MATCH_ESPERA


func estado_nome() -> String:
	return {Protocol.MATCH_ESPERA: "esperando", Protocol.MATCH_CONTAGEM: "contagem", Protocol.MATCH_ONIBUS: "ônibus",
			Protocol.MATCH_JOGO: "em jogo", Protocol.MATCH_FIM: "fim"}.get(estado, "?")
var t := 0                          # ticks no estado atual
var modo_lobby := false             # sala do matchmaking (--meta): espera curta por humanos e depois bots
var _espera_desde := -1             # tick em que chegou o primeiro humano (modo lobby)
var tormenta: Tormenta
var onibus: OnibusBatalha
var saltaram := 0                   # diagnóstico/testes
var ejetados := 0
var participantes := {}             # id -> {"nome","eliminacoes","colocacao","inicio","fim"}
var vivos: Array[int] = []
var total_inicial := 0
var total_lados := 0                # equipes (ou jogadores solo) no início
var vencedor := 0
var partidas := 0                   # partidas iniciadas (diagnóstico/testes)
var historico: Array = []           # resumo de cada partida terminada (testes)
var _ultimo_envio := -999


func _init(s: GameServer, cfg := {}) -> void:
	server = s
	config = cfg if not cfg.is_empty() else carregar_config()


static func carregar_config() -> Dictionary:
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(ARQUIVO))
	return d if d is Dictionary else {}


func _ticks(s: float) -> int:
	return roundi(s * Protocol.TICK_RATE)


func dano_ativo() -> bool:
	return estado == Protocol.MATCH_JOGO and t >= _ticks(float(config.get("protecao_inicio_s", 0)))


func em_jogo() -> bool:
	return estado == Protocol.MATCH_JOGO or estado == Protocol.MATCH_ONIBUS


func team_size() -> int:
	return Equipes.valid_size(int(config.get("equipe", 1)))


## Agrupa os jogadores pelo grupo do lobby (ticket), na ordem dada. Quem não
## tem grupo (bots, entrada direta, partida local) forma um grupo de 1. Sem
## nenhum grupo (partida local), humanos ficam juntos como antes.
static func grupos_de(ordem: Array) -> Array:
	var r: Array = []
	var por_grupo := {}
	for c in ordem:
		if c.grupo.is_empty():
			r.append([c.id])
		elif por_grupo.has(c.grupo):
			por_grupo[c.grupo].append(c.id)
		else:
			por_grupo[c.grupo] = [c.id]
			r.append(por_grupo[c.grupo])
	return r


## Lados (equipes, ou jogadores solo) com alguém vivo -> quantos vivos.
func alive_sides() -> Dictionary:
	var r := {}
	for id in vivos:
		var c := server.client_by_id(id)
		var k := Equipes.side(c.equipe if c else 0, id)
		r[k] = int(r.get(k, 0)) + 1
	return r


func _lado(c: GameServer.Cliente) -> int:
	return Equipes.side(c.equipe, c.id)


func jogadores() -> Array:
	return server.clientes.values().filter(func(c): return c.pawn != null)


# ---------- ciclo ----------

func update() -> void:
	t += 1
	match estado:
		Protocol.MATCH_ESPERA:
			var n := jogadores().size()
			var minimo := int(config.get("min_jogadores", 2))
			if server.privada:
				# sala privada: quem decide é o dono (pelo lobby)
				if server.forcar_inicio and n >= 1:
					server.forcar_inicio = false
					_mudar(Protocol.MATCH_CONTAGEM)
			elif modo_lobby:
				# matchmaking: espera curta por mais pessoas; sem ninguém novo, os bots completam
				if n == 0:
					_espera_desde = -1
				elif _espera_desde < 0:
					_espera_desde = server.tick
				if n > 0:
					var passou := server.tick - _espera_desde
					var cheia: bool = n >= server.max_jogadores
					var pendentes: bool = server.reservas_pendentes > 0 and passou < _ticks(float(config.get("espera_lobby_max_s", 60)))
					if cheia or (passou >= _ticks(float(config.get("espera_lobby_s", 30))) and not pendentes):
						_mudar(Protocol.MATCH_CONTAGEM)
			elif n >= minimo or (n >= 1 and t >= _ticks(float(config.get("espera_maxima_s", 90)))):
				_mudar(Protocol.MATCH_CONTAGEM)
		Protocol.MATCH_CONTAGEM:
			if jogadores().is_empty() and not config.get("somente_bots", false):
				_mudar(Protocol.MATCH_ESPERA)
			elif t >= _ticks(float(config.get("contagem_s", 10))):
				_iniciar()
		Protocol.MATCH_ONIBUS:
			_atualizar_onibus()
		Protocol.MATCH_JOGO:
			if tormenta.update():
				server.broadcast(Protocol.pack_storm(tormenta.to_dict()), true)
				if tormenta.fechando and tormenta.t == 0:
					# a zona começou a fechar: entrega aérea na próxima zona segura (fase 3)
					server.entregas.on_storm_closing(tormenta.fase + 1, tormenta.c_para, tormenta.r_para, partidas * 31 + int(onibus.tick0 if onibus else 0))
			if t % Protocol.TICK_RATE == 0:
				_dano_tormenta()
				_sangrar()
			if t % (Protocol.TICK_RATE / 2) == 0:
				_enviar_equipes()
			_checar_vitoria()
		Protocol.MATCH_FIM:
			if t >= _ticks(float(config.get("fim_s", 15))):
				_reiniciar()
	if t - _ultimo_envio >= Protocol.TICK_RATE:
		_enviar_estado()


func _mudar(novo: int) -> void:
	estado = novo
	t = 0
	_enviar_estado()


func _enviar_estado() -> void:
	_ultimo_envio = t
	server.broadcast(Protocol.pack_match(match_dict()), true)


func match_dict() -> Dictionary:
	var resta := 0
	match estado:
		Protocol.MATCH_ESPERA:
			if modo_lobby:
				resta = 0 if _espera_desde < 0 else maxi(0, _ticks(float(config.get("espera_lobby_s", 30))) - (server.tick - _espera_desde))
			else:
				resta = maxi(0, _ticks(float(config.get("espera_maxima_s", 90))) - t)
		Protocol.MATCH_CONTAGEM:
			resta = maxi(0, _ticks(float(config.get("contagem_s", 10))) - t)
		Protocol.MATCH_ONIBUS:
			resta = maxi(0, onibus.fecha - server.tick)
		Protocol.MATCH_JOGO:
			resta = tormenta.ticks_left()
		Protocol.MATCH_FIM:
			resta = maxi(0, _ticks(float(config.get("fim_s", 15))) - t)
	var na_partida := estado == Protocol.MATCH_JOGO or estado == Protocol.MATCH_FIM or estado == Protocol.MATCH_ONIBUS
	return {"estado": estado, "vivos": vivos.size() if na_partida else jogadores().size(),
			"total": total_inicial, "resta_ms": roundi(resta * 1000.0 / Protocol.TICK_RATE), "vencedor": vencedor,
			"equipe": team_size(), "equipes": alive_sides().size() if na_partida else 0}


func _iniciar() -> void:
	partidas += 1
	participantes.clear()
	vivos.clear()
	vencedor = 0
	var semente := int(Time.get_unix_time_from_system()) + partidas * 7919 if not config.has("semente") else int(config["semente"]) + partidas
	server.loot.reset(semente)
	server.build.reset()                # mapa intacto e sem construções da partida anterior
	server.explosivos.reset()
	server.entregas.reset()
	var mundo := server.world
	tormenta = null
	saltaram = 0
	ejetados = 0
	_preencher_bots()
	# equipes: humanos primeiro, cada grupo do lobby junto; bots completam
	var ordem := jogadores().filter(func(c): return c.bot == null) + jogadores().filter(func(c): return c.bot != null)
	var eq := Equipes.distribute_groups(grupos_de(ordem), team_size())
	for c: GameServer.Cliente in ordem:
		c.equipe = eq[c.id]
		c.derrubado = false
		c.reanimando = 0
		c.pawn.derrubado = false
	server.broadcast_player_infos()
	var terra := func(x: float, z: float) -> bool: return mundo.ground_height(x, z) > 0.4
	onibus = OnibusBatalha.sortear(semente, server.tick + Protocol.TICK_RATE, mundo.limit(), terra)
	var k := 0
	for c: GameServer.Cliente in jogadores():
		c.inv = Inventory.new()
		c.vit.reset()
		c.dead = false
		server.combat.cancel(c)
		var dif = c.stats.get("dificuldade")
		c.stats = {} if dif == null else {"dificuldade": dif}
		c.pawn.queda = Pawn.NO_ONIBUS
		c.pawn.velocity = Vector3.ZERO
		c.pawn.global_position = _no_onibus(k)
		participantes[c.id] = {"nome": c.nome, "eliminacoes": 0, "colocacao": 0, "inicio": server.tick, "fim": 0, "assento": k,
				"conta": c.conta, "stats": {}, "equipe": c.equipe, "lado": _lado(c)}
		vivos.append(c.id)
		c.dirty = true
		k += 1
	total_inicial = vivos.size()
	total_lados = alive_sides().size()
	_mudar(Protocol.MATCH_ONIBUS)
	server.broadcast(Protocol.pack_bus(onibus.to_dict()), true)
	server.log_msg("partida %d começou com %d jogador(es): Ônibus de Batalha saindo" % [partidas, total_inicial])


## Posição de um jogador dentro do ônibus (assentos ao longo do corredor).
func _no_onibus(assento: int) -> Vector3:
	var p := onibus.position_at(server.tick)
	var ao_longo := onibus.direction() * ((assento % 6) - 2.5) * 1.2
	return p + ao_longo + Vector3(0, 0.6, 0)


## Pular dentro do ônibus com as portas abertas: salta (só este jogador).
func on_bus_input(c: GameServer.Cliente, cmd: Protocol.InputCmd) -> void:
	if estado == Protocol.MATCH_ONIBUS and cmd.has(Protocol.BTN_JUMP) and onibus.doors_open(server.tick):
		_saltar(c)
		saltaram += 1


func _saltar(c: GameServer.Cliente) -> void:
	c.pawn.queda = Pawn.QUEDA_LIVRE
	c.pawn.global_position = onibus.position_at(server.tick) + Vector3(0, -3.0, 0)
	c.pawn.velocity = onibus.direction() * 6.0 + Vector3(0, -2.0, 0)
	c.pawn.grounded = false
	c.dirty = true


func _atualizar_onibus() -> void:
	var ainda := 0
	for c: GameServer.Cliente in jogadores():
		if c.pawn.queda != Pawn.NO_ONIBUS:
			continue
		if onibus.finished(server.tick):
			_saltar(c)                  # portas fechando: ejetado, ainda sobre a ilha
			ejetados += 1
		else:
			c.pawn.global_position = _no_onibus(int(participantes.get(c.id, {}).get("assento", 0)))
			c.pawn.velocity = onibus.direction() * OnibusBatalha.VELOCIDADE
			ainda += 1
	if ainda == 0 and onibus.finished(server.tick):
		# o ônibus saiu da ilha: a Tormenta começa agora (fase 1: zona marcada + espera)
		var mundo := server.world
		var semente := int(onibus.tick0) * 31 + partidas
		tormenta = Tormenta.new(config["tormenta"], semente, func(c: Vector2, r: float) -> bool: return _zona_valida(mundo, c, r))
		_mudar(Protocol.MATCH_JOGO)
		server.broadcast(Protocol.pack_storm(tormenta.to_dict()), true)
		server.log_msg("partida %d: ônibus saiu (%d saltaram, %d ejetados); Tormenta fase 1" % [partidas, saltaram, ejetados])


## Centro de zona aceitável: em terra e longe o bastante do mar para a zona ser jogável.
static func _zona_valida(mundo: Mapa, c: Vector2, r: float) -> bool:
	if mundo.ground_height(c.x, c.y) <= 1.0:
		return false
	if mundo.has_method("inland"):
		return mundo.inland(c.x, c.y) >= minf(r * 0.35, 60.0) + 8.0
	return true


func _reiniciar() -> void:
	vivos.clear()
	participantes.clear()
	total_inicial = 0
	total_lados = 0
	vencedor = 0
	tormenta = null
	onibus = null
	for b in server.bots():
		server.remove_bot(b)
	for c: GameServer.Cliente in jogadores():
		c.inv = Inventory.new()
		c.vit.reset()
		c.dead = false
		server.combat.cancel(c)
		c.pawn.queda = 0
		server.respawn_lobby(c)
		c.dirty = true
	server.loot.reset(0, true)
	server.entregas.reset()
	_mudar(Protocol.MATCH_ESPERA)


# ---------- eventos ----------

## Jogador entrou: na espera/contagem participa; com a partida em andamento, assiste.
func on_join(c: GameServer.Cliente) -> void:
	if estado == Protocol.MATCH_JOGO or estado == Protocol.MATCH_FIM or estado == Protocol.MATCH_ONIBUS:
		c.dead = true
		c.dirty = true
	server.send_to(c.peer_id, Protocol.pack_match(match_dict()), true)
	if tormenta:
		server.send_to(c.peer_id, Protocol.pack_storm(tormenta.to_dict()), true)
	if onibus and estado == Protocol.MATCH_ONIBUS:
		server.send_to(c.peer_id, Protocol.pack_bus(onibus.to_dict()), true)


func on_leave(c: GameServer.Cliente) -> void:
	if vivos.has(c.id):
		_eliminar_registro(c.id, 0)


## Completa a partida com bots até `preencher_ate` (data/bots.json, ou "bots" na config).
func _preencher_bots() -> void:
	var cfg := BotCerebro.config()
	var b_cfg: Dictionary = config.get("bots", {})
	var alvo := int(b_cfg.get("preencher_ate", cfg.get("preencher_ate", 0)))
	var mistura: Array = b_cfg.get("mistura", cfg["mistura"])
	var humanos := jogadores().filter(func(c): return c.bot == null).size()
	for k in maxi(0, alvo - humanos):
		server.add_bot(mistura[k % mistura.size()])


## Chamado pelo CombatServer.eliminate. Retorna true se o jogador deve reaparecer (espera).
func on_elimination(v: GameServer.Cliente, quem: int) -> bool:
	if estado != Protocol.MATCH_JOGO and estado != Protocol.MATCH_ONIBUS:
		return true                 # espera/contagem/fim: só caiu do mapa, volta
	if not vivos.has(v.id):
		return false
	if quem != v.id and participantes.has(quem):
		participantes[quem]["eliminacoes"] += 1
	_eliminar_registro(v.id, quem)
	return false


func _eliminar_registro(id: int, _quem: int) -> void:
	var p: Dictionary = participantes.get(id, {})
	var c := server.client_by_id(id)
	var lados := alive_sides()
	var lado := Equipes.side(c.equipe if c else int(p.get("equipe", 0)), id)
	if not p.is_empty():
		p["colocacao"] = lados.size()
		p["fim"] = server.tick
		if c:
			p["stats"] = c.stats.duplicate()     # quem sai depois de eliminado não perde o que fez
	vivos.erase(id)
	if c:
		c.derrubado = false
		c.pawn.derrubado = false
	# a equipe inteira caiu: todos ficam com a mesma colocação
	if int(lados.get(lado, 0)) <= 1:
		for outro in participantes:
			if outro != id and int(participantes[outro].get("lado", 0)) == lado and lado > 0:
				participantes[outro]["colocacao"] = lados.size()
				_enviar_resultado(outro)
	_enviar_resultado(id)
	_enviar_estado()


func _enviar_resultado(id: int) -> void:
	var p: Dictionary = participantes.get(id, {})
	var c := server.client_by_id(id)
	if p.is_empty() or c == null:
		return
	var fim: int = p["fim"] if p["fim"] > 0 else server.tick
	var st: Dictionary = c.stats if vivos.has(id) or not p.has("stats") else p["stats"]
	server.send_to(c.peer_id, Protocol.pack_result({"colocacao": p["colocacao"], "total": total_lados if team_size() > 1 else total_inicial,
			"eliminacoes": p["eliminacoes"], "tempo_s": roundi((fim - int(p["inicio"])) / float(Protocol.TICK_RATE)),
			"vencedor": vencedor, "dano": int(st.get("dano", 0)), "baus": int(st.get("baus", 0)), "curas": int(st.get("curas", 0)),
			"coleta": int(st.get("coleta", 0)), "construcoes": int(st.get("construcoes", 0))}), true)


## A cada segundo: quem está fora da zona perde vida (ignora o escudo). Se o dano
## eliminaria todos os que restam, o de mais vida sobrevive (é o vencedor).
func _dano_tormenta() -> void:
	var dano := tormenta.damage_per_second()
	var fora := []
	for id in vivos:
		var c := server.client_by_id(id)
		if c and c.pawn and tormenta.is_outside(c.pawn.global_position):
			fora.append(c)
	fora.sort_custom(func(a, b): return a.vit.health < b.vit.health)
	for c: GameServer.Cliente in fora:
		if total_lados >= 2 and alive_sides().size() <= 1 and (team_size() <= 1 or vivos.size() <= 1):
			break                   # o último que resta é o vencedor
		c.dirty = true
		server.send_to(c.peer_id, Protocol.pack_damaged(dano, c.pawn.global_position), true)
		GameServer.add_stat(c, "dano_tormenta", dano)
		if c.vit.take_storm_damage(dano):
			server.combat.eliminate(c, c.id, "")


func _checar_vitoria() -> void:
	if estado != Protocol.MATCH_JOGO:
		return
	var acabou := false
	var lados := alive_sides()
	if total_lados >= 2 and lados.size() <= 1:
		acabou = true
	elif total_lados < 2 and (vivos.is_empty() or tormenta.terminou):
		acabou = true
	if not acabou:
		return
	vencedor = vivos[0] if lados.size() == 1 else 0
	if vencedor:
		# a equipe vencedora inteira fica em 1º (inclusive quem caiu antes)
		var lado: int = participantes[vencedor].get("lado", -vencedor)
		for id in participantes:
			if id == vencedor or (lado > 0 and int(participantes[id].get("lado", 0)) == lado):
				participantes[id]["colocacao"] = 1
		for id in vivos:
			participantes[id]["fim"] = server.tick
	var metricas := {}
	for c: GameServer.Cliente in server.clientes.values():
		if participantes.has(c.id):
			var m: Dictionary = c.stats.duplicate()
			m["colocacao"] = participantes[c.id]["colocacao"]
			m["eliminacoes"] = participantes[c.id]["eliminacoes"]
			m["tempo_s"] = (int(participantes[c.id]["fim"]) - int(participantes[c.id]["inicio"])) / float(Protocol.TICK_RATE)
			m["bot"] = c.bot != null
			metricas[c.id] = m
	historico.append({"partida": partidas, "total": total_inicial, "vencedor": vencedor, "saltaram": saltaram, "ejetados": ejetados, "metricas": metricas,
			"fase_tormenta": tormenta.fase, "duracao_s": t / float(Protocol.TICK_RATE),
			"colocacoes": participantes.duplicate(true)})
	server.log_msg("partida %d terminou: vencedor %d (%d jogador[es])" % [partidas, vencedor, total_inicial])
	_mudar(Protocol.MATCH_FIM)
	for id in participantes:
		_enviar_resultado(id)
	_relatorio()


## Etapa 9: relatório para o meta-servidor (só jogadores com conta). Quem concede
## XP e Faíscas é o meta-servidor; aqui só se conta o que aconteceu.
func _relatorio() -> void:
	var jogadores := []
	for id in participantes:
		var p: Dictionary = participantes[id]
		if int(p.get("conta", 0)) <= 0:
			continue
		var c := server.client_by_id(id)
		var st: Dictionary = c.stats if c and vivos.has(id) else p.get("stats", {})
		jogadores.append({"acc": p["conta"], "colocacao": p["colocacao"], "eliminacoes": p["eliminacoes"],
				"tempo_s": roundi((int(p["fim"]) - int(p["inicio"])) / float(Protocol.TICK_RATE)), "venceu": vencedor != 0 and int(p["colocacao"]) == 1,
				"baus": int(st.get("baus", 0)), "coleta": int(st.get("coleta", 0)), "construcoes": int(st.get("construcoes", 0)),
				"dano": int(st.get("dano", 0)), "curas": int(st.get("curas", 0))})
	if jogadores.is_empty():
		return
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	server.match_report.emit({"match_id": "%d-%d-%d-%08x" % [server.porta, partidas, int(Time.get_unix_time_from_system()), rng.randi()],
			"mode": "br", "total": total_inicial, "port": server.porta, "players": jogadores})


# ---------- equipes: derrubar, sangrar e reanimar (fase 5) ----------

## Colegas de pé (vivos e não derrubados) de c, sem contar c.
func standing_teammates(c: GameServer.Cliente) -> Array:
	var out := []
	if c.equipe == 0:
		return out
	for id in vivos:
		var o := server.client_by_id(id)
		if o and o != c and o.equipe == c.equipe and not o.derrubado and not o.dead:
			out.append(o)
	return out


## Em vez de eliminar: derruba (há algum colega de pé para reanimar).
func should_knock(v: GameServer.Cliente) -> bool:
	return team_size() > 1 and estado == Protocol.MATCH_JOGO and vivos.has(v.id) and not v.derrubado \
			and not standing_teammates(v).is_empty()


func knock(v: GameServer.Cliente, quem: int, arma: String) -> void:
	v.derrubado = true
	v.pawn.derrubado = true
	v.quem_derrubou = quem
	v.reanimando = 0
	v.sangrar_acc = 0
	v.vit.health = Equipes.DERRUBADO_VIDA
	v.vit.shield = 0
	v.dirty = true
	GameServer.add_stat(v, "derrubado")
	var k := server.client_by_id(quem)
	if k and k != v:
		GameServer.add_stat(k, "derrubou")
	server.broadcast(Protocol.pack_downed(quem, v.id, ItemDB.index_of(arma)), true)
	_enviar_equipes()


## Depois de uma eliminação: se a equipe não tem mais ninguém de pé, os derrubados caem juntos.
func after_elimination(v: GameServer.Cliente) -> void:
	if v.equipe == 0 or estado != Protocol.MATCH_JOGO:
		return
	if not standing_teammates(v).is_empty():
		_enviar_equipes()
		return
	for id in vivos.duplicate():
		var o := server.client_by_id(id)
		if o and o != v and o.equipe == v.equipe and o.derrubado:
			server.combat.eliminate(o, o.quem_derrubou if o.quem_derrubou else o.id, "")
	_enviar_equipes()


## Colega derrubado ao alcance de c (para reanimar), ou null.
func downed_teammate_near(c: GameServer.Cliente) -> GameServer.Cliente:
	if c.equipe == 0 or c.derrubado or c.dead:
		return null
	var melhor: GameServer.Cliente = null
	var melhor_d := Equipes.REANIMAR_RAIO
	for id in vivos:
		var o := server.client_by_id(id)
		if o and o != c and o.equipe == c.equipe and o.derrubado and o.pawn:
			var d := o.pawn.global_position.distance_to(c.pawn.global_position)
			if d <= melhor_d:
				melhor = o
				melhor_d = d
	return melhor


func revive(alvo: GameServer.Cliente, por: GameServer.Cliente) -> void:
	if not alvo.derrubado:
		return
	alvo.derrubado = false
	alvo.pawn.derrubado = false
	alvo.vit.health = Equipes.REANIMADO_VIDA
	alvo.vit.shield = 0
	alvo.quem_derrubou = 0
	alvo.dirty = true
	GameServer.add_stat(por, "reanimou")
	server.log_msg("%s reanimou %s" % [por.nome, alvo.nome])
	_enviar_equipes()


## Derrubados perdem vida aos poucos (a cada segundo).
func _sangrar() -> void:
	for id in vivos.duplicate():
		var c := server.client_by_id(id)
		if c == null or not c.derrubado:
			continue
		# sendo reanimado: não sangra
		var sendo := false
		for o: GameServer.Cliente in standing_teammates(c):
			if o.reanimando == c.id and o.interact_steps > 0:
				sendo = true
		if sendo:
			continue
		c.vit.health = maxi(0, c.vit.health - Equipes.SANGRAR_POR_S)
		c.dirty = true
		if c.vit.health <= 0:
			server.combat.eliminate(c, c.quem_derrubou if c.quem_derrubou else c.id, "")


## Estado dos colegas para cada equipe (vida, escudo, de pé/derrubado/fora, reanimação).
func _enviar_equipes() -> void:
	if team_size() <= 1:
		return
	var por_equipe := {}
	for id in participantes:
		var e := int(participantes[id].get("equipe", 0))
		if e == 0:
			continue
		if not por_equipe.has(e):
			por_equipe[e] = []
		var c := server.client_by_id(id)
		var estado_m := 2
		var prog := 0.0
		if c and vivos.has(id):
			estado_m = 1 if c.derrubado else 0
			for o: GameServer.Cliente in standing_teammates(c):
				if o.reanimando == c.id and o.interact_steps > 0:
					prog = o.interact_steps / float(Equipes.revive_steps())
		por_equipe[e].append({"id": id, "hp": c.vit.health if c and vivos.has(id) else 0, "shield": c.vit.shield if c and vivos.has(id) else 0,
				"state": estado_m, "revive": prog})
	for e in por_equipe:
		var pacote := Protocol.pack_team(por_equipe[e])
		for m in por_equipe[e]:
			var c := server.client_by_id(m["id"])
			if c and c.peer_id > 0:
				server.send_to(c.peer_id, pacote, true)
