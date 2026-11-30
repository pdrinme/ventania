class_name ExplosivosVisual
extends Node3D
## Granadas no cliente (fase 3): desenha cada granada em voo (mesma conta de voo do
## servidor, Explosivos.passo, com o mundo do cliente) e a explosão de desenho
## animado: bola de fogo que incha e some, anel de choque no chão, fumaça e lascas.
## A posição final vem do servidor (S_BOOM), então um voo um pouco diferente só
## muda o caminho desenhado, nunca onde explodiu.

const MODELO := "res://assets/baus_coletaveis/estouro_01.glb"
const VIDA_BOLA := 0.45
const VIDA_ANEL := 0.5
const VIDA_FUMACA := 1.4

var _cena: PackedScene
var _voando := {}                  # id -> {"no", "pos", "vel", "parada"}
var _bolas: Array = []             # [{"no", "t", "raio"}]
var _mat_fogo: StandardMaterial3D
var _mat_miolo: StandardMaterial3D
var _mat_anel: StandardMaterial3D
var _mat_fumaca: StandardMaterial3D
var explosoes := 0                 # testes/diagnóstico


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_cena = load(MODELO) as PackedScene
	_mat_fogo = _mat(Color("ff7a2a"))
	_mat_miolo = _mat(Color("ffe35a"))
	_mat_anel = _mat(Color(1.0, 0.95, 0.85, 0.8))
	_mat_fumaca = _mat(Color(0.86, 0.84, 0.92, 0.85))
	_mat_fumaca.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL


func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func throw(t: Dictionary) -> void:
	if _voando.has(t["id"]):
		return
	var no: Node3D = _cena.instantiate() if _cena else Node3D.new()
	ArteContorno.apply_fine(no)
	add_child(no)
	no.global_position = t["pos"]
	_voando[t["id"]] = {"no": no, "pos": t["pos"], "vel": t["vel"], "parada": false, "giro": randf() * TAU}
	_som_em("granada_arremesso", t["pos"])


func boom(b: Dictionary) -> void:
	explosoes += 1
	var g: Dictionary = _voando.get(b["id"], {})
	if not g.is_empty():
		(g["no"] as Node3D).queue_free()
		_voando.erase(b["id"])
	var pos: Vector3 = b["pos"]
	var raio: float = b["radius"]
	_som_em("explosao", pos)
	var bola := Node3D.new()
	add_child(bola)
	bola.global_position = pos
	var fogo := _esfera(_mat_fogo.duplicate(), 1.0)
	var miolo := _esfera(_mat_miolo.duplicate(), 0.6)
	bola.add_child(fogo)
	bola.add_child(miolo)
	var anel := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.85
	tm.outer_radius = 1.0
	tm.rings = 24
	tm.ring_segments = 4
	anel.mesh = tm
	anel.material_override = _mat_anel.duplicate()
	anel.scale = Vector3(0.3, 0.05, 0.3)
	bola.add_child(anel)
	var fumacas: Array = []
	var n := maxi(3, roundi(7 * _particulas()))
	for i in n:
		var f := _esfera(_mat_fumaca.duplicate(), 1.0)
		var a := TAU * i / n + randf() * 0.4
		f.set_meta("dir", Vector3(cos(a), randf_range(0.35, 0.9), sin(a)).normalized())
		bola.add_child(f)
		fumacas.append(f)
	_bolas.append({"no": bola, "fogo": fogo, "miolo": miolo, "anel": anel, "fumacas": fumacas, "t": 0.0, "raio": raio})


func _esfera(m: Material, r: float) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 14
	s.rings = 7
	mi.mesh = s
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _physics_process(dt: float) -> void:
	if _voando.is_empty():
		return
	var espaco := get_world_3d().direct_space_state
	for id in _voando.keys():
		var g: Dictionary = _voando[id]
		var r := Explosivos.passo(espaco, g["pos"], g["vel"], dt, g["parada"])
		g["pos"] = r[0]
		g["vel"] = r[1]
		g["parada"] = r[2]
		if not g["parada"]:
			g["giro"] += dt * 9.0
		var no: Node3D = g["no"]
		no.global_position = g["pos"]
		no.rotation = Vector3(g["giro"], g["giro"] * 0.6, 0.0)
		if (g["pos"] as Vector3).y < -200.0:
			no.queue_free()
			_voando.erase(id)


func _process(dt: float) -> void:
	for i in range(_bolas.size() - 1, -1, -1):
		var b: Dictionary = _bolas[i]
		b["t"] += dt
		var t: float = b["t"]
		var raio: float = b["raio"]
		# bola de fogo: incha rápido até ~metade do raio e some
		var k := clampf(t / VIDA_BOLA, 0.0, 1.0)
		var s := raio * 0.55 * (1.0 - pow(1.0 - minf(k * 1.8, 1.0), 3.0))
		(b["fogo"] as MeshInstance3D).scale = Vector3.ONE * maxf(s, 0.01)
		(b["miolo"] as MeshInstance3D).scale = Vector3.ONE * maxf(s * (1.08 - 1.3 * k), 0.01)   # clarão amarelo por cima, depois o fogo
		((b["fogo"] as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = 1.0 - k * k
		((b["miolo"] as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = 1.0 - k
		# anel de choque rente ao chão até o raio
		var ka := clampf(t / VIDA_ANEL, 0.0, 1.0)
		var ra := raio * (0.3 + 0.7 * sqrt(ka))
		(b["anel"] as MeshInstance3D).scale = Vector3(ra, 0.05 + 0.2 * (1.0 - ka), ra)
		((b["anel"] as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = 0.8 * (1.0 - ka)
		# fumaça: bolas que saem para fora e para cima, crescem e somem
		var kf := clampf(t / VIDA_FUMACA, 0.0, 1.0)
		for f: MeshInstance3D in b["fumacas"]:
			var dir: Vector3 = f.get_meta("dir")
			f.position = dir * raio * (0.25 + 0.5 * sqrt(kf)) + Vector3(0, kf * 1.5, 0)
			f.scale = Vector3.ONE * raio * (0.06 + 0.16 * sqrt(kf))
			(f.material_override as StandardMaterial3D).albedo_color.a = 0.7 * (1.0 - kf) * clampf(t / 0.15, 0.0, 1.0)
		if t > VIDA_FUMACA:
			(b["no"] as Node3D).queue_free()
			_bolas.remove_at(i)


func flying() -> int:
	return _voando.size()


func clear() -> void:
	for g in _voando.values():
		(g["no"] as Node3D).queue_free()
	_voando.clear()


# autoloads por caminho: este script também é usado por ferramentas (-s) sem autoload
func _som_em(nome: String, pos: Vector3) -> void:
	var a := get_node_or_null("/root/Audio")
	if a:
		a.play_at(nome, pos)


func _som(nome: String, vol := 0.0) -> void:
	var a := get_node_or_null("/root/Audio")
	if a:
		a.play_sfx(nome, vol)


func _particulas() -> float:
	var s := get_node_or_null("/root/Settings")
	return s.particle_factor() if s else 1.0

