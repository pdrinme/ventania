class_name Entregas
extends RefCounted
## Entregas aéreas (fase 3). Na partida BR, quando a Tormenta começa a fechar nas
## fases escolhidas, um caixote com balão cai do céu num ponto da próxima zona
## segura. Ele leva QUEDA_S segundos para pousar (todos veem a descida e um feixe de
## luz), e quem segurar Interagir perto dele por ABRIR_S segundos solta loot de
## raridade alta: uma arma Épica ou Lendária com munição, uma célula de escudo grande
## e granadas. O servidor decide tudo; o cliente só desenha (S_DROP).

const ALTURA := 95.0              # de onde o caixote começa a cair (m acima do pouso)
const QUEDA_S := 12.0
const ABRIR_S := 1.6
const RAIO_ABRIR := 2.8
const FASES_PADRAO := [1, 2, 3]   # fases da Tormenta (a partir de 1) que trazem entrega
const ID_BASE := 10000            # interact_chest >= ID_BASE = abrindo uma entrega

var server: GameServer
var lista: Array = []             # [{"id","pos","pouso","aberta","abrindo"}]
var _proximo := 1
var _rng := RandomNumberGenerator.new()
var abertas := 0                  # diagnóstico/testes


func _init(s: GameServer) -> void:
	server = s


static func passos_abrir() -> int:
	return roundi(ABRIR_S * Protocol.TICK_RATE)


## Chamado quando a Tormenta começa a fechar (fase = número da fase, a partir de 1).
func on_storm_closing(fase: int, centro: Vector2, raio: float, semente: int) -> void:
	var fases: Array = server.partida.config.get("entregas_fases", FASES_PADRAO) if server.partida else FASES_PADRAO
	if not fase in fases:
		return
	_rng.seed = semente * 977 + fase
	for tentativa in 24:
		var a := _rng.randf() * TAU
		var d := sqrt(_rng.randf()) * raio * 0.6
		var q := centro + Vector2(cos(a), sin(a)) * d
		var pos := _chao(q)
		if pos != Vector3.INF:
			drop_at(pos)
			return


## Ponto de pouso (raio de cima para baixo): no chão ou num telhado, nunca na água.
func _chao(q: Vector2) -> Vector3:
	var de := Vector3(q.x, 220.0, q.y)
	var r := server.world.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(de, Vector3(q.x, -50.0, q.y), Pawn.LAYER_WORLD))
	if r.is_empty() or (r["normal"] as Vector3).y < 0.8:
		return Vector3.INF
	if server.world.ground_height(q.x, q.y) < 1.0:
		return Vector3.INF
	return r["position"]


func drop_at(pos: Vector3) -> Dictionary:
	var e := {"id": _proximo, "pos": pos, "pouso": server.tick + roundi(QUEDA_S * Protocol.TICK_RATE), "aberta": false, "abrindo": 0}
	_proximo += 1
	lista.append(e)
	server.broadcast(_pacote(e), true)
	server.log_msg("entrega aérea %d a caminho de (%.0f, %.0f)" % [e["id"], pos.x, pos.z])
	return e


func _pacote(e: Dictionary) -> PackedByteArray:
	return Protocol.pack_drop(e["id"], e["pos"], e["pouso"], e["aberta"])


func full_state() -> Array[PackedByteArray]:
	var out: Array[PackedByteArray] = []
	for e in lista:
		out.append(_pacote(e))
	return out


## Entrega pousada e fechada mais perto (até RAIO_ABRIR), ou -1 (índice na lista).
func nearest(pos: Vector3) -> int:
	var melhor := -1
	var dmin := RAIO_ABRIR
	for i in lista.size():
		var e: Dictionary = lista[i]
		if e["aberta"] or server.tick < int(e["pouso"]):
			continue
		var d := pos.distance_to(e["pos"])
		if d < dmin:
			dmin = d
			melhor = i
	return melhor


func open(i: int) -> void:
	var e: Dictionary = lista[i]
	if e["aberta"]:
		return
	e["aberta"] = true
	abertas += 1
	server.broadcast(_pacote(e), true)
	var base: Vector3 = e["pos"] + Vector3(0, 0.3, 0)
	var loot := server.loot
	var rr := RandomNumberGenerator.new()
	rr.seed = int(e["id"]) * 7919 + server.tick
	var arma := ItemDB.roll_weapon(rr)
	var raridade := 4 if rr.randf() < 0.4 else 3          # Lendária (40%) ou Épica
	loot.spawn_item(arma, raridade, 1, -1, base + Vector3(1.2, 0, 0))
	loot.spawn_ammo(ItemDB.weapon(arma)["municao"], base + Vector3(1.2, 0, 0.9), int(ItemDB.ammo(ItemDB.weapon(arma)["municao"])["caixa"]) * 2)
	loot.spawn_item("celula_g", 0, 1, -1, base + Vector3(-1.2, 0, 0))
	loot.spawn_item("estouro", 0, 2, -1, base + Vector3(0, 0, -1.2))


func reset() -> void:
	lista.clear()
