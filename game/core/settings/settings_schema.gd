class_name SettingsSchema
extends RefCounted
## Definição de todas as configurações: tipo, padrão, limites, opções.
## Fonte única usada pelo armazenamento, pela validação e pela tela de opções.

## tipo: "float" (min, max, step), "int_enum"/"str_enum" (options), "bool", "string", "dict"
const SPEC := {
	"graphics": {
		"profile": {"type": "str_enum", "options": ["performance", "balanced", "quality", "custom"], "default": "balanced"},
		"render_scale": {"type": "float", "min": 0.5, "max": 1.0, "step": 0.05, "default": 0.85},
		"msaa": {"type": "int_enum", "options": [0, 2, 4], "default": 0},
		"shadows": {"type": "str_enum", "options": ["off", "low", "high"], "default": "low"},
		"view_distance": {"type": "float", "min": 60.0, "max": 800.0, "step": 10.0, "default": 250.0},
		# detalhes do cenário: distância de detalhe (mobília, props, vegetação), densidade
		# da vegetação decorativa (arbustos, girassóis) e quantidade de partículas
		"detail": {"type": "str_enum", "options": ["baixo", "medio", "alto"], "default": "medio"},
		"fps_limit": {"type": "int_enum", "options": [30, 60, 90, 120, 0], "default": 60},
		# contorno de desenho animado (redesign 1.5): nada, só personagens/armas/itens, tudo
		"outline": {"type": "str_enum", "options": ["off", "characters", "all"], "default": "all"},
		# resolução 3D dinâmica (fase 4): desce sozinha quando o celular não segura o FPS
		"dynamic_resolution": {"type": "bool", "default": true, "mobile_only": true},
		"vsync": {"type": "bool", "default": true},
		"window_mode": {"type": "str_enum", "options": ["windowed", "fullscreen"], "default": "windowed", "pc_only": true},
		"show_fps": {"type": "bool", "default": false},
	},
	"audio": {
		"master": {"type": "float", "min": 0.0, "max": 1.0, "step": 0.05, "default": 0.8},
		"music": {"type": "float", "min": 0.0, "max": 1.0, "step": 0.05, "default": 0.7},
		"sfx": {"type": "float", "min": 0.0, "max": 1.0, "step": 0.05, "default": 0.8},
		"ui": {"type": "float", "min": 0.0, "max": 1.0, "step": 0.05, "default": 0.7},
	},
	"controls": {
		"mouse_sensitivity": {"type": "float", "min": 0.1, "max": 5.0, "step": 0.05, "default": 1.0, "pc_only": true},
		"gamepad_sensitivity": {"type": "float", "min": 0.1, "max": 5.0, "step": 0.05, "default": 1.0, "pc_only": true},
		"touch_sensitivity": {"type": "float", "min": 0.1, "max": 5.0, "step": 0.05, "default": 1.0, "mobile_only": true},
		"invert_y": {"type": "bool", "default": false},
		"auto_sprint": {"type": "bool", "default": true, "pc_only": true},
		"bindings": {"type": "dict", "default": {}},
	},
	"interface": {
		"ui_scale": {"type": "float", "min": 0.75, "max": 1.5, "step": 0.05, "default": 1.0},
		"camera_shake": {"type": "bool", "default": true},
		"touch_button_scale": {"type": "float", "min": 0.6, "max": 1.6, "step": 0.05, "default": 1.0, "mobile_only": true},
	},
	"network": {
		"player_name": {"type": "string", "default": "Jogador", "max_len": 16},
		"game_server": {"type": "string", "default": "127.0.0.1:24800", "max_len": 120},
		"server_url": {"type": "string", "default": "http://127.0.0.1:8080", "max_len": 200},
	},
}

## Rótulos em português para a interface.
const LABELS := {
	"profile": "Perfil gráfico", "render_scale": "Resolução 3D", "msaa": "Antisserrilhado (MSAA)",
	"shadows": "Sombras", "view_distance": "Distância de visão", "detail": "Detalhes do cenário", "baixo": "Baixos", "medio": "Médios", "alto": "Altos", "fps_limit": "Limite de FPS", "outline": "Contorno de desenho", "characters": "Só personagens e itens", "all": "Tudo",
	"vsync": "Sincronização vertical", "dynamic_resolution": "Resolução dinâmica", "window_mode": "Modo de janela", "show_fps": "Mostrar FPS",
	"master": "Volume geral", "music": "Música", "sfx": "Efeitos", "ui": "Interface",
	"mouse_sensitivity": "Sensibilidade do mouse", "gamepad_sensitivity": "Sensibilidade do controle",
	"touch_sensitivity": "Sensibilidade do toque", "invert_y": "Inverter eixo vertical", "auto_sprint": "Correr sempre",
	"ui_scale": "Escala da interface", "camera_shake": "Tremor da câmera",
	"server_url": "Meta-servidor (contas)", "player_name": "Seu nome", "game_server": "Servidor de partida",
	"touch_button_scale": "Tamanho dos botões de toque",
	"performance": "Baixo (desempenho)", "balanced": "Médio (equilibrado)", "quality": "Alto (qualidade)", "custom": "Personalizado",
	"off": "Desligadas", "low": "Baixas", "high": "Altas", "windowed": "Janela", "fullscreen": "Tela cheia",
}


static func label(key: Variant) -> String:
	return LABELS.get(str(key), str(key))


static func has(section: String, key: String) -> bool:
	return SPEC.has(section) and SPEC[section].has(key)


static func default_value(section: String, key: String) -> Variant:
	var d: Variant = SPEC[section][key]["default"]
	return d.duplicate(true) if d is Dictionary else d


## Retorna o valor corrigido (tipo e limites) ou o padrão se for inválido.
static func sanitize(section: String, key: String, value: Variant) -> Variant:
	if not has(section, key):
		return null
	var s: Dictionary = SPEC[section][key]
	match s["type"]:
		"float":
			if not (value is float or value is int):
				return s["default"]
			return clampf(snappedf(float(value), s["step"]), s["min"], s["max"])
		"int_enum":
			if (value is float or value is int) and int(value) in s["options"]:
				return int(value)
			return s["default"]
		"str_enum":
			return value if (value is String and value in s["options"]) else s["default"]
		"bool":
			return value if value is bool else s["default"]
		"string":
			return value.strip_edges().substr(0, s["max_len"]) if value is String else s["default"]
		"dict":
			return value.duplicate(true) if value is Dictionary else {}
	return s["default"]
