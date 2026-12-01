class_name EntregasVisual
extends Node3D
## Entregas aéreas no cliente (fase 3): o caixote desce do céu balançando no balão
## (a altura vem do tick de pouso, igual para todos), com um feixe de luz dourado
## marcando o ponto desde o anúncio. Ao pousar o balão solta e sobe sumindo; ao
## abrir, o caixote "estoura" e some (o loot chega pelo servidor).

const MODELO := "res://assets/baus_coletaveis/entrega_aerea_01.glb"

const FEIXE := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 cor : source_color = vec4(1.0, 0.85, 0.3, 1.0);
void fragment() {
	float v = UV.y;
	float pulso = 0.75 + 0.25 * sin(TIME * 3.0 - v * 10.0);
	ALBEDO = cor.rgb;
	ALPHA = 0.32 * (1.0 - v) * pulso;
}
"""

var _cena: PackedScene
var _mat_feixe: ShaderMaterial
var _lista := {}                  # id -> {"no", "balao", "feixe", "pos", "pouso", "aberta", "t_aberta", "t_solto"}
var tick_agora: Callable          # () -> float (tick do servidor estimado)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_cena = load(MODELO) as PackedScene
	var sh := Shader.new()
	sh.code = FEIXE
	_mat_feixe = ShaderMaterial.new()
	_mat_feixe.shader = sh


func on_drop(d: Dictionary) -> void:
	var e: Dictionary = _lista.get(d["id"], {})
	if e.is_empty():
		var no: Node3D = _cena.instantiate() if _cena else Node3D.new()
		ArteContorno.apply_fine(no)
		add_child(no)
		var feixe := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 0.9
		c.bottom_radius = 0.9
		c.height = 160.0
		c.radial_segments = 10
		c.rings = 1
		c.cap_top = false
		c.cap_bottom = false
		feixe.mesh = c
		feixe.material_override = _mat_feixe
		feixe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(feixe)
		feixe.global_position = (d["pos"] as Vector3) + Vector3(0, 80.0, 0)
		e = {"no": no, "balao": no.find_child("balao", true, false), "feixe": feixe, "pos": d["pos"],
				"pouso": d["land_tick"], "aberta": false, "t_aberta": 0.0, "t_solto": 0.0, "pousou": false}
		_lista[d["id"]] = e
		if not d["open"]:
			_som("entrega_chegando", -4.0)
	if d["open"] and not e["aberta"]:
		e["aberta"] = true
		_som_em("bau_abrir", e["pos"])
		(e["feixe"] as Node3D).visible = false


## Entrega mais perto do ponto (pousada e fechada) até a distância, ou {}.
func nearest(pos: Vector3, dist: float) -> Dictionary:
	var agora: float = tick_agora.call() if tick_agora.is_valid() else 0.0
	var melhor := {}
	for e in _lista.values():
		if e["aberta"] or agora < float(e["pouso"]):
			continue
		var d := pos.distance_to(e["pos"])
		if d < dist:
			dist = d
			melhor = e
	return melhor


func count() -> int:
	return _lista.size()


## Entregas ainda fechadas (para a bússola): posições.
func closed_positions() -> Array:
	var out := []
	for e: Dictionary in _lista.values():
		if not e["aberta"]:
			out.append(e["pos"])
	return out


func clear() -> void:
	for e in _lista.values():
		(e["no"] as Node3D).queue_free()
		(e["feixe"] as Node3D).queue_free()
	_lista.clear()


func _process(dt: float) -> void:
	var agora: float = tick_agora.call() if tick_agora.is_valid() else 0.0
	for id in _lista.keys():
		var e: Dictionary = _lista[id]
		var no: Node3D = e["no"]
		var falta := (float(e["pouso"]) - agora) / Protocol.TICK_RATE
		var base: Vector3 = e["pos"]
		if falta > 0.0:
			var k := falta / Entregas.QUEDA_S
			no.global_position = base + Vector3(sin(agora * 0.05) * 0.6 * k, Entregas.ALTURA * k, 0)
			no.rotation = Vector3(sin(agora * 0.07) * 0.08 * k, agora * 0.01, cos(agora * 0.06) * 0.08 * k)
		else:
			if not e["pousou"]:
				e["pousou"] = true
				_som_em("entrega_pouso", base)
			no.global_position = base
			no.rotation = Vector3(0, no.rotation.y, 0)
			var balao: Node3D = e["balao"]
			if balao and balao.visible:
				# o balão solta e sobe sumindo
				e["t_solto"] += dt
				balao.position.y += dt * 6.0
				balao.scale = Vector3.ONE * maxf(0.01, 1.0 - e["t_solto"] / 2.5)
				if e["t_solto"] > 2.5:
					balao.visible = false
		if e["aberta"]:
			e["t_aberta"] += dt
			var t: float = e["t_aberta"]
			no.scale = Vector3.ONE * maxf(0.01, 1.0 + t * 1.5 - t * t * 6.0)
			if t > 0.5:
				no.queue_free()
				(e["feixe"] as Node3D).queue_free()
				_lista.erase(id)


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

