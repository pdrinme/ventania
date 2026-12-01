class_name PersonagemV2
extends RefCounted
## Recursos dos personagens v2 (reconstrução 1.14), por instância:
##  - material próprio (cópia) para trocar a EXPRESSÃO do rosto sem afetar os outros:
##    pisca a cada 2 a 5 s, faz força ao atirar/correr, careta de dor ao levar dano,
##    olhos fechados derrubado ou eliminado;
##  - contorno ligado/desligado por instância (LOD e Gráficos → Contorno);
##  - balanço físico das cadeias "Sec_*" (cachecol, rabo de cavalo, capa...) com
##    SpringBoneSimulator3D, só perto da câmera.
## Trajes antigos (material de paleta) não usam nada disto: criar() devolve null.

const SHADER := "res://assets/texturas_materiais/toon_personagem.gdshader"
enum Expr { NORMAL, PISCANDO, ESFORCO, DOR }

## Ajuste das molas por nome de cadeia (o resto usa PADRAO).
const MOLAS := {
	"PADRAO": {"rigidez": 1.6, "arrasto": 0.45, "gravidade": 1.2, "raio": 0.03},
	"cachecol": {"rigidez": 0.9, "arrasto": 0.35, "gravidade": 2.5, "raio": 0.03},
	"rabo": {"rigidez": 1.4, "arrasto": 0.4, "gravidade": 1.6, "raio": 0.04},
	"capa": {"rigidez": 1.6, "arrasto": 0.5, "gravidade": 3.2, "raio": 0.06},
	"pluma": {"rigidez": 2.5, "arrasto": 0.5, "gravidade": 0.8, "raio": 0.03},
	"antena": {"rigidez": 3.0, "arrasto": 0.3, "gravidade": 0.5, "raio": 0.02},
}

var mats: Array[ShaderMaterial] = []
var _contornos: Array[Material] = []
var _contorno := true
var molas: SpringBoneSimulator3D
var _piscar_em := randf_range(1.0, 4.0)
var _piscando := 0.0
var _expr_t := 0.0
var _expr := Expr.NORMAL
var _clarao := 0.0
var fixa := -1                 # expressão fixa (derrubado/eliminado); -1 = viva
var esforco := false           # correndo ou atirando: cara de esforço


## Prepara o modelo se ele for v2. Devolve null para trajes antigos.
static func criar(modelo: Node3D, sk: Skeleton3D) -> PersonagemV2:
	var v := PersonagemV2.new()
	for mi: MeshInstance3D in modelo.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i) as ShaderMaterial
			if m == null or m.shader == null or m.shader.resource_path != SHADER:
				continue
			var copia := m.duplicate() as ShaderMaterial
			if m.next_pass:
				copia.next_pass = m.next_pass.duplicate()
			mi.set_surface_override_material(i, copia)
			v.mats.append(copia)
			v._contornos.append(copia.next_pass)
	if v.mats.is_empty():
		return null
	if sk:
		v._montar_molas(sk)
	v.set_outline(ArteContorno.mode() != "off")
	return v


## Só troca a expressão de um modelo (vitrine, eliminação), sem criar a instância.
static func set_expression_on(modelo: Node, expr: int) -> void:
	for mi: MeshInstance3D in modelo.find_children("*", "MeshInstance3D", true, false):
		for i in mi.get_surface_override_material_count():
			var m := mi.get_surface_override_material(i) as ShaderMaterial
			if m == null and mi.mesh:
				m = mi.mesh.surface_get_material(i) as ShaderMaterial
				if m and m.shader and m.shader.resource_path == SHADER:
					m = m.duplicate() as ShaderMaterial
					mi.set_surface_override_material(i, m)
			if m and m.shader and m.shader.resource_path == SHADER:
				m.set_shader_parameter("expressao", expr)


func _montar_molas(sk: Skeleton3D) -> void:
	var cadeias := {}
	for b in sk.get_bone_count():
		var n := sk.get_bone_name(b)
		if not n.begins_with("Sec_"):
			continue
		var base := n.substr(4, n.rfind("_") - 4)
		var i := int(n.substr(n.rfind("_") + 1))
		if not cadeias.has(base):
			cadeias[base] = {"min": i, "max": i}
		cadeias[base]["min"] = mini(cadeias[base]["min"], i)
		cadeias[base]["max"] = maxi(cadeias[base]["max"], i)
	if cadeias.is_empty():
		return
	molas = SpringBoneSimulator3D.new()
	molas.name = "Molas"
	molas.setting_count = cadeias.size()
	var k := 0
	for base: String in cadeias:
		var c: Dictionary = cadeias[base]
		var cfg: Dictionary = MOLAS.get(_tipo(base), MOLAS["PADRAO"])
		molas.set_root_bone_name(k, "Sec_%s_%d" % [base, c["min"]])
		molas.set_end_bone_name(k, "Sec_%s_%d" % [base, c["max"]])
		molas.set_extend_end_bone(k, true)
		molas.set_end_bone_length(k, 0.08)
		molas.set_stiffness(k, cfg["rigidez"])
		molas.set_drag(k, cfg["arrasto"])
		molas.set_gravity(k, cfg["gravidade"])
		molas.set_radius(k, cfg["raio"])
		# referência no quadril: correr não arrasta as cadeias pelo mundo (o vento
		# externo dá o arrasto), só o balanço do corpo as move
		molas.set_center_from(k, SpringBoneSimulator3D.CENTER_FROM_BONE)
		molas.set_center_bone_name(k, "Hips")
		k += 1
	sk.add_child(molas)


static func _tipo(base: String) -> String:
	for t: String in MOLAS:
		if base.begins_with(t):
			return t
	return "PADRAO"


func set_outline(ligado: bool) -> void:
	if ligado == _contorno and not mats.is_empty() and (mats[0].next_pass != null) == ligado:
		return
	_contorno = ligado
	for i in mats.size():
		mats[i].next_pass = _contornos[i] if ligado else null


func set_springs(ligado: bool) -> void:
	if molas:
		molas.active = ligado


## Vento/queda: força externa nas molas (m/s² no mundo).
func set_wind(forca: Vector3) -> void:
	if molas:
		molas.external_force = forca


func hurt() -> void:
	_expr_t = 0.45
	_expr = Expr.DOR
	_clarao = 1.0


func effort(dur := 0.3) -> void:
	if _expr != Expr.DOR or _expr_t <= 0.0:
		_expr = Expr.ESFORCO
		_expr_t = maxf(_expr_t, dur)


func process(delta: float) -> void:
	var e := Expr.NORMAL
	if fixa >= 0:
		e = fixa
	else:
		_piscar_em -= delta
		if _piscar_em <= 0.0:
			_piscando = 0.13
			_piscar_em = randf_range(1.8, 5.0) if randf() > 0.15 else 0.25     # às vezes pisca duas vezes
		if _expr_t > 0.0:
			_expr_t -= delta
			e = _expr
		elif esforco:
			e = Expr.ESFORCO
		if _piscando > 0.0:
			_piscando -= delta
			if e != Expr.DOR:
				e = Expr.PISCANDO
	_clarao = move_toward(_clarao, 0.0, delta * 8.0)
	for m in mats:
		m.set_shader_parameter("expressao", e)
		m.set_shader_parameter("clarao", _clarao)
