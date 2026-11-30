class_name CorrenteVentoVisual
extends Node3D
## Visual de uma corrente de vento (fase 3): um respiradouro de pedra com grade
## teal no chão e uma coluna de vento de desenho animado (faixas brancas em espiral
## subindo, transparente) com folhinhas girando. Só visual: a área que lança fica no
## mapa (Mapa._criar_areas_corrente), igual no servidor e no cliente.

const SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 cor : source_color = vec4(0.85, 0.97, 1.0, 1.0);
uniform float velocidade = 1.4;
void fragment() {
	float v = UV.y;                                  // 0 em baixo, 1 em cima
	float faixa = fract(UV.x * 3.0 + v * 2.2 - TIME * velocidade);
	float listra = smoothstep(0.0, 0.08, faixa) * (1.0 - smoothstep(0.22, 0.32, faixa));
	float some = smoothstep(0.0, 0.12, v) * (1.0 - smoothstep(0.55, 1.0, v));
	ALBEDO = cor.rgb;
	ALPHA = (listra * 0.75 + 0.08) * some;
}
"""

const ALTURA := 14.0
var _folhas: Array[Node3D] = []
var _t := 0.0


func _ready() -> void:
	# respiradouro no chão: anel de pedra, grade teal e o redemoinho do jogo
	var aro := MeshInstance3D.new()
	var cil := CylinderMesh.new()
	cil.top_radius = Movement.CORRENTE_RAIO + 0.35
	cil.bottom_radius = Movement.CORRENTE_RAIO + 0.5
	cil.height = 0.3
	cil.radial_segments = 20
	aro.mesh = cil
	aro.material_override = _cor(Color("a7a196"))
	aro.position.y = 0.05
	add_child(aro)
	var grade := MeshInstance3D.new()
	var g := CylinderMesh.new()
	g.top_radius = Movement.CORRENTE_RAIO
	g.bottom_radius = Movement.CORRENTE_RAIO
	g.height = 0.32
	g.radial_segments = 20
	grade.mesh = g
	grade.material_override = _cor(Color("167c84"))
	grade.position.y = 0.06
	add_child(grade)
	for i in 4:
		var barra := MeshInstance3D.new()
		var b := BoxMesh.new()
		b.size = Vector3(Movement.CORRENTE_RAIO * 2.0, 0.08, 0.14)
		barra.mesh = b
		barra.material_override = _cor(Color("22b8a8"))
		barra.position.y = 0.24
		barra.rotation.y = i * PI / 4.0
		add_child(barra)
	ArteContorno.apply_fine(self)
	# coluna de vento
	var col := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = Movement.CORRENTE_RAIO * 1.25
	c.bottom_radius = Movement.CORRENTE_RAIO * 0.9
	c.height = ALTURA
	c.radial_segments = 16
	c.rings = 1
	c.cap_top = false
	c.cap_bottom = false
	col.mesh = c
	var sh := Shader.new()
	sh.code = SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	col.material_override = m
	col.position.y = ALTURA / 2.0
	col.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(col)
	# folhinhas subindo em espiral
	var folha_mat := _cor(Color("86db5c"))
	for i in 6:
		var f := MeshInstance3D.new()
		var fm := BoxMesh.new()
		fm.size = Vector3(0.22, 0.03, 0.12)
		f.mesh = fm
		f.material_override = folha_mat
		f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		f.set_meta("fase", float(i) / 6.0)
		add_child(f)
		_folhas.append(f)


func _cor(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	return m


func _process(dt: float) -> void:
	_t += dt
	for f in _folhas:
		var k := fmod(float(f.get_meta("fase")) + _t * 0.35, 1.0)
		var a := k * TAU * 2.0 + float(f.get_meta("fase")) * TAU
		var r := Movement.CORRENTE_RAIO * (0.6 + 0.4 * k)
		f.position = Vector3(cos(a) * r, 0.4 + k * ALTURA * 0.8, sin(a) * r)
		f.rotation = Vector3(a, a * 1.3, 0.0)
		f.visible = k < 0.92
