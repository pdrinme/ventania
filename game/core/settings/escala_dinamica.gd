class_name EscalaDinamica
extends Node
## Resolução 3D dinâmica (fase 4, otimização para celular): quando o aparelho não
## segura o limite de FPS (cena pesada, celular esquentando), a resolução 3D desce em
## passos de 5% até MINIMO; quando sobra folga por um tempo, sobe de volta até a
## "Resolução 3D" escolhida (o teto). O HUD continua sempre na resolução da tela.
## Com o limite de FPS ligado o quadro nunca fica "rápido demais" para provar folga,
## então subir é uma tentativa: se logo depois o quadro piora, a próxima tentativa
## espera o dobro (até ESPERA_MAX janelas).

const JANELA_S := 1.0          # média do tempo de quadro a cada janela
const PASSO := 0.05
const MINIMO := 0.5
const LENTO := 1.12            # janela com quadro médio acima de alvo × LENTO: desce
const FOLGA := 1.04            # abaixo de alvo × FOLGA: conta como janela boa
const ESPERA_MIN := 4          # janelas boas seguidas antes de tentar subir
const ESPERA_MAX := 32

var ativo := false
var teto := 1.0
var alvo_fps := 30
var escala := 1.0
var _soma := 0.0
var _quadros := 0
var _boas := 0
var _espera := ESPERA_MIN
var _subiu_agora := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## Novo teto (Resolução 3D do jogador): recomeça dele.
func set_ceiling(v: float) -> void:
	teto = v
	escala = v
	_boas = 0
	_espera = ESPERA_MIN
	_aplicar()


func set_active(v: bool) -> void:
	ativo = v
	if not v:
		escala = teto
		_aplicar()


func _process(delta: float) -> void:
	if not ativo:
		return
	_soma += delta
	_quadros += 1
	if _soma < JANELA_S:
		return
	var ms := _soma / _quadros * 1000.0
	_soma = 0.0
	_quadros = 0
	var alvo_ms := 1000.0 / float(alvo_fps if alvo_fps > 0 else 60)
	var r := step(escala, teto, ms, alvo_ms, _boas, _espera, _subiu_agora)
	escala = r[0]
	_boas = r[1]
	_espera = r[2]
	_subiu_agora = r[3]
	_aplicar()


## Um passo da regra (puro, testável): [escala, janelas_boas, espera, subiu_agora].
static func step(escala_: float, teto_: float, ms: float, alvo_ms: float, boas: int, espera: int, subiu: bool) -> Array:
	if ms > alvo_ms * LENTO:
		# piorou logo depois de subir: a próxima tentativa demora mais
		var e := mini(espera * 2, ESPERA_MAX) if subiu else espera
		return [maxf(MINIMO, snappedf(escala_ - PASSO, 0.01)), 0, e, false]
	if ms < alvo_ms * FOLGA:
		boas += 1
		if boas >= espera and escala_ < teto_:
			return [minf(teto_, snappedf(escala_ + PASSO, 0.01)), 0, espera, true]
		# ficou boa por um bom tempo depois da subida: volta a tentar mais cedo
		if boas >= ESPERA_MAX:
			return [escala_, 0, ESPERA_MIN, false]
		return [escala_, boas, espera, false]
	return [escala_, boas, espera, false]


func _aplicar() -> void:
	var vp := get_tree().root if is_inside_tree() else null
	if vp and not is_equal_approx(vp.scaling_3d_scale, escala):
		vp.scaling_3d_scale = escala
