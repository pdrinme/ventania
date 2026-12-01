class_name EquipeHud
extends VBoxContainer
## Painel da equipe (fase 5): um cartão por colega com nome, escudo e vida.
## Derrubado: cartão vermelho, "DERRUBADO" e a barra de reanimação; fora: apagado.
## Fica na coluna de informações da partida (embaixo do minimapa).

const LARGURA := 230
var _cartoes := {}            # id -> {"raiz","nome","vida","escudo","estado"}
var nomes := {}               # id -> nome (do jogo)
var meu_id := 0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 4)
	visible = false


## membros: [{"id","hp","shield","state","revive"}] (S_TEAM)
func set_team(membros: Array) -> void:
	visible = membros.size() > 1
	var vistos := {}
	for m: Dictionary in membros:
		vistos[m["id"]] = true
		if not _cartoes.has(m["id"]):
			_cartoes[m["id"]] = _novo_cartao()
		_atualizar(_cartoes[m["id"]], m)
	for id in _cartoes.keys():
		if not vistos.has(id):
			(_cartoes[id]["raiz"] as Node).queue_free()
			_cartoes.erase(id)


func clear() -> void:
	set_team([])


func _novo_cartao() -> Dictionary:
	var raiz := PanelContainer.new()
	raiz.custom_minimum_size = Vector2(LARGURA, 0)
	raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 2)
	raiz.add_child(col)
	var linha := HBoxContainer.new()
	col.add_child(linha)
	var nome := Label.new()
	nome.theme_type_variation = "Pequeno"
	nome.add_theme_font_override("font", VentaniaTheme.FONTE_FORTE)
	nome.add_theme_color_override("font_outline_color", VentaniaTheme.TINTA)
	nome.add_theme_constant_override("outline_size", 6)
	nome.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nome.clip_text = true
	linha.add_child(nome)
	var estado := Label.new()
	estado.theme_type_variation = "Pequeno"
	estado.add_theme_font_override("font", VentaniaTheme.FONTE_FORTE)
	estado.add_theme_color_override("font_outline_color", VentaniaTheme.TINTA)
	estado.add_theme_constant_override("outline_size", 6)
	linha.add_child(estado)
	var escudo := _barra(Color("4fb3ff"), 7)
	col.add_child(escudo)
	var vida := _barra(Color("5ccf60"), 10)
	col.add_child(vida)
	add_child(raiz)
	return {"raiz": raiz, "nome": nome, "vida": vida, "escudo": escudo, "estado": estado}


func _atualizar(c: Dictionary, m: Dictionary) -> void:
	var st: int = m["state"]
	var eu: bool = m["id"] == meu_id
	(c["nome"] as Label).text = ("Você" if eu else nomes.get(m["id"], "Colega"))
	var fundo := Color(VentaniaTheme.NOITE, 0.78)
	var borda := VentaniaTheme.TINTA
	var vida: ProgressBar = c["vida"]
	var escudo: ProgressBar = c["escudo"]
	var rotulo: Label = c["estado"]
	match st:
		0:
			rotulo.text = ""
			vida.value = m["hp"]
			escudo.value = m["shield"]
			escudo.visible = true
			_cor_barra(vida, Color("5ccf60"))
		1:
			fundo = Color("8c1f2b", 0.85)
			borda = Color("ff6b6b")
			escudo.visible = false
			rotulo.text = "REANIMANDO" if m["revive"] > 0.0 else "DERRUBADO"
			rotulo.add_theme_color_override("font_color", Color("ffd23c") if m["revive"] > 0.0 else Color("ffb3b3"))
			# derrubado: a barra mostra a reanimação (amarela) ou o tempo que resta (vermelha)
			if m["revive"] > 0.0:
				vida.value = m["revive"] * 100.0
				_cor_barra(vida, Color("ffd23c"))
			else:
				vida.value = m["hp"]
				_cor_barra(vida, Color("ff5d5d"))
		_:
			fundo = Color(VentaniaTheme.NOITE, 0.5)
			rotulo.text = "FORA"
			rotulo.add_theme_color_override("font_color", Color("9a9aa8"))
			vida.value = 0
			escudo.visible = false
	(c["raiz"] as Control).modulate.a = 0.6 if st == 2 else 1.0
	var sb := VentaniaTheme._caixa(fundo, 12, borda, 2, 0)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 4
	sb.content_margin_bottom = 6
	(c["raiz"] as PanelContainer).add_theme_stylebox_override("panel", sb)
	(c["nome"] as Label).add_theme_color_override("font_color", Color("8fd3ff") if not eu else Color.WHITE)


func _barra(cor: Color, altura: int) -> ProgressBar:
	var p := ProgressBar.new()
	p.custom_minimum_size = Vector2(LARGURA - 20, altura)
	p.max_value = 100
	p.show_percentage = false
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0, 0, 0, 0.45)
	bg.set_corner_radius_all(4)
	p.add_theme_stylebox_override("background", bg)
	_cor_barra(p, cor)
	return p


func _cor_barra(p: ProgressBar, cor: Color) -> void:
	var fill := StyleBoxFlat.new()
	fill.bg_color = cor
	fill.set_corner_radius_all(4)
	p.add_theme_stylebox_override("fill", fill)
