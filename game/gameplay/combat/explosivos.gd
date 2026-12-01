class_name Explosivos
extends RefCounted
## Granadas (fase 3). O servidor é a autoridade: simula o voo, os quiques e a
## explosão (dano em área com queda pela distância, só com linha de visada, e dano
## alto em construções). Os clientes recebem S_THROW (posição e velocidade iniciais)
## e simulam o mesmo voo só para desenhar; a explosão (S_BOOM) traz a posição final.

const GRAVIDADE := 24.0
const QUIQUE := 0.42              # fração da velocidade que sobra num quique
const ATRITO_CHAO := 0.7          # perda de velocidade horizontal ao bater no chão
const RAIO_BOLA := 0.08
const SUBIR_GRAUS := 9.0          # o arremesso sai um pouco acima da mira
const HERDA_VEL := 0.4            # parte da velocidade do jogador que vai junto
const MAX_ATIVAS := 64

var server: GameServer
var ativas: Array = []            # [{"id","dono","pos","vel","fim","item","parada"}]
var _proximo := 1
var explosoes := 0                # diagnóstico/testes


func _init(s: GameServer) -> void:
	server = s


## Um passo de voo (servidor e cliente usam a mesma conta). Retorna [pos, vel, parada].
static func passo(espaco: PhysicsDirectSpaceState3D, pos: Vector3, vel: Vector3, dt: float, parada: bool) -> Array:
	if parada:
		return [pos, Vector3.ZERO, true]
	vel.y -= GRAVIDADE * dt
	var alvo := pos + vel * dt
	var q := PhysicsRayQueryParameters3D.create(pos, alvo, Pawn.LAYER_WORLD)
	var r := espaco.intersect_ray(q)
	if r.is_empty():
		return [alvo, vel, false]
	var n: Vector3 = r["normal"]
	vel = vel.bounce(n) * QUIQUE
	if n.y > 0.6:
		vel.x *= ATRITO_CHAO
		vel.z *= ATRITO_CHAO
	pos = (r["position"] as Vector3) + n * RAIO_BOLA
	if n.y > 0.6 and vel.length() < 1.2:
		return [pos, Vector3.ZERO, true]
	return [pos, vel, false]


## Origem e velocidade do arremesso a partir da mira.
static func arremesso(pawn: Pawn, yaw: float, pitch: float, forca: float) -> Array:
	var raio := Combat.aim_ray(pawn.global_position, pawn.crouched, yaw, minf(pitch + deg_to_rad(SUBIR_GRAUS), 1.4))
	var vel: Vector3 = raio["dir"] * forca + pawn.velocity * HERDA_VEL
	return [raio["origin"], vel]


func lancar(c: GameServer.Cliente, item: String, yaw: float, pitch: float) -> void:
	if ativas.size() >= MAX_ATIVAS:
		return
	var d := ItemDB.consumable(item)
	var a := arremesso(c.pawn, yaw, pitch, float(d["forca"]))
	var origem: Vector3 = a[0]
	# não atravessa parede encostada: a granada sai do peito se o ombro estiver dentro de algo
	var peito := c.pawn.global_position + Vector3(0, 1.3, 0)
	var q := PhysicsRayQueryParameters3D.create(peito, origem, Pawn.LAYER_WORLD)
	var r := server.world.get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty():
		origem = peito.lerp(r["position"], 0.5)
	var id := _proximo
	_proximo = (_proximo % 60000) + 1
	ativas.append({"id": id, "dono": c.id, "pos": origem, "vel": a[1], "item": item, "parada": false,
			"fim": server.tick + roundi(float(d["pavio_s"]) * Protocol.TICK_RATE)})
	server.broadcast_near(origem, Protocol.pack_throw(id, c.id, origem, a[1]), true)
	server.bots_hear(c)


func update(dt: float) -> void:
	if ativas.is_empty():
		return
	var espaco := server.world.get_world_3d().direct_space_state
	var restantes := []
	for g in ativas:
		var r := passo(espaco, g["pos"], g["vel"], dt, g["parada"])
		g["pos"] = r[0]
		g["vel"] = r[1]
		g["parada"] = r[2]
		if server.tick >= int(g["fim"]) or (g["pos"] as Vector3).y < server.world.death_height():
			_explodir(g)
		else:
			restantes.append(g)
	ativas = restantes


func _explodir(g: Dictionary) -> void:
	explosoes += 1
	var d := ItemDB.consumable(g["item"])
	var raio := float(d["raio"])
	var centro: Vector3 = g["pos"]
	server.broadcast_near(centro, Protocol.pack_boom(g["id"], centro, raio), true)
	var dono: GameServer.Cliente = server.client_by_id(int(g["dono"]))
	var espaco := server.world.get_world_3d().direct_space_state
	# jogadores e bonecos: dano cai com a distância; parede no meio protege
	if dono and dono.pawn:
		for o: GameServer.Cliente in server.clientes.values():
			if o.pawn == null or o.dead:
				continue
			_atingir(espaco, dono, {"id": o.id, "cliente": o}, o.pawn.global_position, centro, raio, d, g["item"])
		for b in server.bonecos:
			_atingir(espaco, dono, {"id": b["id"], "boneco": b}, (b["pawn"] as Pawn).global_position, centro, raio, d, g["item"])
	# construções no raio
	var forma := SphereShape3D.new()
	forma.radius = raio * 0.8
	var pq := PhysicsShapeQueryParameters3D.new()
	pq.shape = forma
	pq.transform = Transform3D(Basis(), centro)
	pq.collision_mask = Pawn.LAYER_WORLD
	var vistos := {}
	for h in espaco.intersect_shape(pq, 32):
		var col: Object = h["collider"]
		if col is Node and (col as Node).has_meta("peca_id"):
			var pid := int((col as Node).get_meta("peca_id"))
			if vistos.has(pid):
				continue
			vistos[pid] = true
			server.build.damage(pid, float(d["dano_construcao"]), dono)


func _atingir(espaco: PhysicsDirectSpaceState3D, dono: GameServer.Cliente, alvo: Dictionary, pes: Vector3,
		centro: Vector3, raio: float, d: Dictionary, item: String) -> void:
	var meio := pes + Vector3(0, 0.9, 0)
	var dist := minf(centro.distance_to(meio), centro.distance_to(pes + Vector3(0, 0.2, 0)))
	if dist > raio:
		return
	var q := PhysicsRayQueryParameters3D.create(centro + Vector3(0, 0.15, 0), meio, Pawn.LAYER_WORLD)
	var r := espaco.intersect_ray(q)
	if not r.is_empty():
		var q2 := PhysicsRayQueryParameters3D.create(centro + Vector3(0, 0.15, 0), pes + Vector3(0, 1.6, 0), Pawn.LAYER_WORLD)
		if not espaco.intersect_ray(q2).is_empty():
			return                         # coberto: a explosão não passa pela parede
	var k := clampf(dist / raio, 0.0, 1.0)
	var dano := roundi(float(d["dano"]) * lerpf(1.0, float(d["dano_minimo"]), k))
	if dano > 0:
		server.combat.apply_damage(dono, alvo, dano, false, meio, item)


func reset() -> void:
	ativas.clear()
