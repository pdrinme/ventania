class_name Bussola
extends Control
## Bússola no topo da tela (efeitos e HUD do redesign): faixa com os pontos cardeais
## (N, NE, L, SE, S, SO, O, NO), marcas a cada 15°, o rumo em graus no centro e
## marcadores: colegas (bolinha azul com a inicial), entrega aérea (losango dourado),
## zona segura (círculo branco, só quando você está fora dela).
## yaw: rumo da câmera (rad, convenção do jogo: 0 = -Z, positivo gira para a esquerda).

const LARGURA := 520.0
const ALTURA := 34.0
const CAMPO_GRAUS := 150.0          # quanto da volta aparece na faixa
const CARDEAIS := {0: "N", 45: "NE", 90: "L", 135: "SE", 180: "S", 225: "SO", 270: "O", 315: "NO"}

var yaw := 0.0
## [{"rumo": rad (mesma convenção), "tipo": "colega"|"entrega"|"zona", "cor": Color, "texto": String, "dist": float}]
var marcadores: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(LARGURA, ALTURA + 26)
	set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP, Control.PRESET_MODE_MINSIZE, 8)
	grow_horizontal = Control.GROW_DIRECTION_BOTH


## Toque: o canto superior esquerdo é do minimapa e do ping; a bússola vai um pouco
## para a direita (entre eles e o botão de pausa).
func set_touch_layout(toque: bool) -> void:
	anchor_left = 0.645 if toque else 0.5
	anchor_right = anchor_left
	offset_left = -LARGURA * 0.5
	offset_right = LARGURA * 0.5


func _process(_delta: float) -> void:
	if is_visible_in_tree():
		queue_redraw()


## Graus da bússola (0 = N, 90 = L, sentido horário) para um rumo do jogo.
static func degrees(rumo: float) -> float:
	return fposmod(-rad_to_deg(rumo), 360.0)


## Rumo do jogo (rad) de "de" para "para" no plano.
static func bearing(de: Vector3, para: Vector3) -> float:
	var d := para - de
	return atan2(-d.x, -d.z)


## Posição x (0..LARGURA) de um rumo na faixa, ou NAN se estiver fora do campo.
static func strip_x(rumo: float, yaw_cam: float) -> float:
	var rel := wrapf(degrees(rumo) - degrees(yaw_cam), -180.0, 180.0)
	if absf(rel) > CAMPO_GRAUS * 0.5:
		return NAN
	return LARGURA * 0.5 + rel / CAMPO_GRAUS * LARGURA


func _draw() -> void:
	var f := VentaniaTheme.FONTE_FORTE
	var faixa := Rect2(0, 0, LARGURA, ALTURA)
	draw_style_box(VentaniaTheme._caixa(Color(VentaniaTheme.NOITE, 0.72), 14, VentaniaTheme.TINTA, 2, 0), faixa)
	var centro := degrees(yaw)
	var passo := LARGURA / CAMPO_GRAUS
	# marcas e letras
	var g0 := int(floor((centro - CAMPO_GRAUS * 0.5) / 15.0)) * 15
	var g := g0
	while g <= centro + CAMPO_GRAUS * 0.5:
		var x := LARGURA * 0.5 + (g - centro) * passo
		if x > 10.0 and x < LARGURA - 10.0:
			var gm := posmod(g, 360)
			if CARDEAIS.has(gm):
				var txt: String = CARDEAIS[gm]
				var tam := 20 if txt.length() == 1 else 15
				var cor := VentaniaTheme.AMARELO if gm == 0 else VentaniaTheme.BRANCO
				var w := f.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
				draw_string_outline(f, Vector2(x - w * 0.5, 24), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, 5, VentaniaTheme.TINTA)
				draw_string(f, Vector2(x - w * 0.5, 24), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, cor)
			else:
				draw_line(Vector2(x, 9), Vector2(x, ALTURA - 9), Color(1, 1, 1, 0.55), 2.0)
		g += 15
	# marcadores
	for m: Dictionary in marcadores:
		var x := strip_x(float(m["rumo"]), yaw)
		var fora := is_nan(x)
		if fora:
			# fora do campo: encosta na borda do lado certo (seta)
			var rel := wrapf(degrees(float(m["rumo"])) - centro, -180.0, 180.0)
			x = 14.0 if rel < 0.0 else LARGURA - 14.0
		var cor: Color = m.get("cor", Color.WHITE)
		var p := Vector2(x, ALTURA * 0.5)
		match str(m.get("tipo", "")):
			"colega":
				draw_circle(p, 10.0, VentaniaTheme.TINTA)
				draw_circle(p, 8.0, cor)
				var ini := str(m.get("texto", "?")).left(1).to_upper()
				var wi := f.get_string_size(ini, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
				draw_string(f, p + Vector2(-wi * 0.5, 5), ini, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, VentaniaTheme.TINTA)
			"entrega":
				var pts := PackedVector2Array([p + Vector2(0, -11), p + Vector2(10, 0), p + Vector2(0, 11), p + Vector2(-10, 0)])
				draw_colored_polygon(pts, VentaniaTheme.TINTA)
				var dentro := PackedVector2Array([p + Vector2(0, -8), p + Vector2(7, 0), p + Vector2(0, 8), p + Vector2(-7, 0)])
				draw_colored_polygon(dentro, cor)
			"zona":
				draw_arc(p, 9.0, 0, TAU, 20, VentaniaTheme.TINTA, 5.0)
				draw_arc(p, 9.0, 0, TAU, 20, cor, 2.5)
		if fora:
			continue
		if m.has("dist") and float(m["dist"]) > 0.0:
			var dt := "%dm" % roundi(float(m["dist"]))
			var wd := f.get_string_size(dt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
			draw_string_outline(f, Vector2(x - wd * 0.5, ALTURA + 13), dt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, 4, VentaniaTheme.TINTA)
			draw_string(f, Vector2(x - wd * 0.5, ALTURA + 13), dt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, cor)
	# rumo no centro: setinha e o número
	var c := LARGURA * 0.5
	draw_colored_polygon(PackedVector2Array([Vector2(c - 7, ALTURA + 1), Vector2(c + 7, ALTURA + 1), Vector2(c, ALTURA - 7)]), VentaniaTheme.AMARELO)
	var num := "%d" % roundi(fposmod(centro, 360.0))
	var wn := f.get_string_size(num, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
	draw_string_outline(f, Vector2(c - wn * 0.5, ALTURA + 18), num, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, 5, VentaniaTheme.TINTA)
	draw_string(f, Vector2(c - wn * 0.5, ALTURA + 18), num, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, VentaniaTheme.BRANCO)
