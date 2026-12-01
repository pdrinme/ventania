class_name Movement
extends RefCounted
## Física de movimento do personagem. Usada IGUAL no servidor (autoridade) e no
## cliente (predição). Nunca leia Input aqui: tudo vem do InputCmd.

const WALK_SPEED := 4.5
const SPRINT_SPEED := 6.5
const CROUCH_SPEED := 2.5
const DOWNED_SPEED := 1.3              # derrubado (fase 5): rasteja, sem pular nem correr
const GRAVITY := 22.0
const JUMP_HEIGHT := 1.4
const JUMP_VELOCITY := 7.4             # ~1,4 m de altura com integração a 30 Hz (medido em teste)
const STICK_VELOCITY := -1.5           # no chão: empurra levemente para baixo para manter contato
const SNAP_DIST := 0.45                # "grudar" no chão ao descer degraus/rampas
const SNAP_VY_MIN := -3.5              # ainda gruda logo depois de perder o chão (queda lenta)
const GROUND_ACCEL := 45.0             # m/s² até a velocidade alvo
const AIR_ACCEL := 9.0
const MAX_FALL_SPEED := 45.0
const SPRINT_MIN_FORWARD := 0.5        # só corre andando para a frente

# deslizar (v1.5): agachar correndo. Mantém o embalo, desce ladeira ganhando
# velocidade e permite pular no meio (sai de pé com o embalo).
const SLIDE_MIN_SPEED := 5.6           # m/s horizontais para começar
const SLIDE_BOOST := 1.4               # impulso de entrada (não acumula: teto SPRINT+BOOST)
const SLIDE_FRICTION := 3.6            # m/s² de atrito no plano
const SLIDE_SLOPE := 24.0              # m/s² × seno da inclinação, ladeira abaixo (vence o atrito acima de ~9°)
const SLIDE_STEER := 7.0               # m/s² de correção lateral (não aumenta a velocidade)
const SLIDE_MAX := 13.0
const SLIDE_END_SPEED := 3.0           # abaixo disso vira agachado normal

# escalar bordas (v1.5): no ar, indo para a frente contra uma borda baixa,
# ganha impulso para subir. Não escala paredes inteiras (célula de 4 m).
const MANTLE_MAX := 2.15               # m acima dos pés (topo da borda)
const MANTLE_MIN := 0.45               # degraus menores o snap/step já resolvem
const MANTLE_VY := 5.6                 # m/s para cima enquanto sobe
const MANTLE_REACH := 0.55             # m à frente do centro da cápsula


# queda depois de saltar do ônibus
const QUEDA_TERMINAL := 26.0           # m/s (queda livre)
const QUEDA_HORIZONTAL := 10.0         # m/s de controle na queda livre
const MERGULHO_TERMINAL := 38.0        # mergulho: olhando bem para baixo e indo para a frente
const MERGULHO_HORIZONTAL := 6.0
const MERGULHO_PITCH := -0.7854        # -45 graus
const PLANADOR_DESCIDA := 6.5          # m/s descendo com o planador aberto
const PLANADOR_HORIZONTAL := 12.0
const PLANADOR_ALTURA := 38.0          # abre sozinho abaixo desta altura sobre o chão
const QUEDA_ACCEL := 12.0

# correntes de vento (fase 3): entrar na coluna lança para o alto já planando
const CORRENTE_RAIO := 1.8
const CORRENTE_ALTURA := 5.0           # altura da área no chão (quem passa planando baixo pega de novo)
const CORRENTE_VY := 24.0              # m/s para cima (sobe ~16 m antes de descer planando)


## Simula um passo. Modifica pawn.velocity, posição (move_and_slide) e agachamento.
static func step(pawn: Pawn, cmd: Protocol.InputCmd, dt: float) -> void:
	pawn.yaw = cmd.yaw
	if pawn.queda == Pawn.NO_ONIBUS:
		return                              # a posição vem do ônibus (servidor)
	if pawn.queda == 0 and in_wind_current(pawn):
		pawn.queda = Pawn.PLANADOR
		pawn.velocity.y = CORRENTE_VY
		pawn.grounded = false
		pawn.sliding = false
		if pawn.crouched and pawn.can_stand():
			pawn.set_crouched(false)
	if pawn.queda != 0:
		_queda(pawn, cmd, dt)
		return
	var no_chao := pawn.grounded
	var quer_agachar := cmd.has(Protocol.BTN_CROUCH) or pawn.derrubado
	var mov := cmd.move.limit_length(1.0)
	var dir := Basis(Vector3.UP, cmd.yaw) * Vector3(mov.x, 0.0, -mov.y)
	var horizontal := Vector3(pawn.velocity.x, 0.0, pawn.velocity.z)

	# começar a deslizar: agachou correndo, no chão e com embalo
	if quer_agachar and not pawn.derrubado and not pawn.crouched and pawn.sprinting and no_chao and horizontal.length() >= SLIDE_MIN_SPEED:
		pawn.sliding = true
		var v := horizontal.length()
		horizontal = horizontal / v * maxf(v, minf(v + SLIDE_BOOST, SPRINT_SPEED + SLIDE_BOOST))
	# agachar / levantar (levantar só se houver espaço acima)
	if quer_agachar and not pawn.crouched:
		pawn.set_crouched(true)
	elif not quer_agachar and pawn.crouched and pawn.can_stand():
		pawn.set_crouched(false)
	if not pawn.crouched:
		pawn.sliding = false

	pawn.sprinting = cmd.has(Protocol.BTN_SPRINT) and not cmd.has(Protocol.BTN_AIM) and not pawn.crouched and cmd.move.y >= SPRINT_MIN_FORWARD
	var velocidade := CROUCH_SPEED if pawn.crouched else (SPRINT_SPEED if pawn.sprinting else WALK_SPEED)
	if pawn.derrubado:
		pawn.sliding = false
		velocidade = DOWNED_SPEED

	var pulou := false
	var vy := pawn.velocity.y
	if pawn.sliding and no_chao:
		horizontal = _deslizar(pawn, horizontal, dir, dt)
		if horizontal.length() < SLIDE_END_SPEED:
			pawn.sliding = false
		elif cmd.has(Protocol.BTN_JUMP) and pawn.can_stand():
			# pulo no meio do deslize: levanta e sai com o embalo
			pawn.sliding = false
			pawn.set_crouched(false)
	else:
		if pawn.sliding:
			pawn.sliding = false              # saiu do chão: fica agachado, sem deslizar
		var alvo := dir * velocidade
		horizontal = horizontal.move_toward(alvo, (GROUND_ACCEL if no_chao else AIR_ACCEL) * dt)

	if no_chao:
		vy = STICK_VELOCITY
		if cmd.has(Protocol.BTN_JUMP) and not pawn.crouched and not pawn.derrubado:
			vy = JUMP_VELOCITY
			pulou = true
	else:
		vy = maxf(vy - GRAVITY * dt, -MAX_FALL_SPEED)
		if mov.y > 0.5 and not pawn.crouched and vy < MANTLE_VY and vy > -8.0 and _borda_a_frente(pawn, cmd.yaw):
			vy = MANTLE_VY

	pawn.velocity = Vector3(horizontal.x, vy, horizontal.z)
	pawn.move_and_slide()
	var no_chao_agora := pawn.is_on_floor()
	# "Grudar" manual: o snap nativo depende de estado interno do CharacterBody3D que
	# não viaja pela rede e quebra a predição. Este depende só de `grounded`.
	# também logo depois de perder o chão (lombada, descida íngreme): enquanto a
	# queda ainda é lenta. Pulos (subindo ou descendo rápido) e quedas de verdade
	# (mais de SNAP_DIST) não são afetados.
	var recem_saiu := not no_chao and vy < 0.0 and vy > SNAP_VY_MIN
	if (no_chao or recem_saiu) and not no_chao_agora and not pulou:
		var col := KinematicCollision3D.new()
		if pawn.test_move(pawn.global_transform, Vector3(0, -SNAP_DIST, 0), col) \
				and col.get_normal().angle_to(Vector3.UP) <= pawn.floor_max_angle:
			pawn.global_position += col.get_travel()
			no_chao_agora = true
	if no_chao_agora and pawn.velocity.y < 0.0:
		pawn.velocity.y = 0.0
	pawn.grounded = no_chao_agora


## Velocidade horizontal no deslize: atrito baixo, ladeira acelera, entrada
## corrige a direção sem ganhar velocidade.
static func _deslizar(pawn: Pawn, h: Vector3, dir: Vector3, dt: float) -> Vector3:
	var n := _normal_do_chao(pawn)
	var ladeira := Vector3.DOWN - n * n.dot(Vector3.DOWN)       # componente da gravidade ao longo do piso
	ladeira.y = 0.0
	var v0 := h.length()
	h += ladeira * SLIDE_SLOPE * dt
	var v1 := h.length()
	h += dir * SLIDE_STEER * dt
	if h.length() > v1:
		h = h.normalized() * v1
	h = h.move_toward(Vector3.ZERO, SLIDE_FRICTION * dt)
	if h.length() > v0:
		h = h.limit_length(maxf(v0, SLIDE_MAX))
	return h


## Normal do piso sob o jogador (raio no mundo: determinístico no servidor e na
## predição, diferente do estado interno do CharacterBody3D).
static func _normal_do_chao(pawn: Pawn) -> Vector3:
	var p := pawn.global_position
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.4, 0), p + Vector3(0, -0.8, 0), Pawn.LAYER_WORLD)
	var r := pawn.get_world_3d().direct_space_state.intersect_ray(q)
	return r["normal"] if not r.is_empty() else Vector3.UP


## Há uma borda baixa logo à frente (parede na altura do corpo e topo livre entre
## MANTLE_MIN e MANTLE_MAX acima dos pés)?
static func _borda_a_frente(pawn: Pawn, yaw: float) -> bool:
	var frente := Basis(Vector3.UP, yaw) * Vector3(0, 0, -1)
	var p := pawn.global_position
	var espaco := pawn.get_world_3d().direct_space_state
	# 1) algo sólido à frente na altura do peito
	var peito := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.9, 0), p + Vector3(0, 0.9, 0) + frente * (Pawn.RADIUS + MANTLE_REACH), Pawn.LAYER_WORLD)
	var bateu := espaco.intersect_ray(peito)
	if bateu.is_empty() or absf((bateu["normal"] as Vector3).y) > 0.5:
		return false
	# 2) topo da borda: raio para baixo logo depois da parede
	var x := p + frente * (Pawn.RADIUS + MANTLE_REACH)
	var topo := PhysicsRayQueryParameters3D.create(x + Vector3(0, MANTLE_MAX + 0.1, 0), x + Vector3(0, MANTLE_MIN, 0), Pawn.LAYER_WORLD)
	var t := espaco.intersect_ray(topo)
	if t.is_empty() or (t["normal"] as Vector3).y < 0.6:
		return false
	var altura: float = (t["position"] as Vector3).y - p.y
	if altura > MANTLE_MAX or altura < MANTLE_MIN:
		return false
	# 3) espaço livre em cima da borda para o corpo (não escala até um teto)
	var cima := PhysicsRayQueryParameters3D.create(p + Vector3(0, 1.0, 0), p + Vector3(0, (t["position"] as Vector3).y - p.y + Pawn.HEIGHT_STAND, 0), Pawn.LAYER_WORLD)
	return espaco.intersect_ray(cima).is_empty()



## Queda livre (rápida, pouco controle) e planador (abre sozinho perto do chão:
## desce devagar e anda mais). Ao tocar o chão volta ao movimento normal.
## Mergulho: em queda livre, olhando bem para baixo e indo para a frente. Cai mais
## rápido e controla menos para os lados. A animação vem da velocidade (rede).
static func diving(queda: int, cmd: Protocol.InputCmd) -> bool:
	return queda == Pawn.QUEDA_LIVRE and cmd.pitch < MERGULHO_PITCH and cmd.move.y > 0.3


## Dentro de uma corrente de vento (área do mapa na camada LAYER_VENTO).
static func in_wind_current(pawn: Pawn) -> bool:
	if not pawn.is_inside_tree():
		return false
	var q := PhysicsPointQueryParameters3D.new()
	q.position = pawn.global_position + Vector3(0, 0.6, 0)
	q.collision_mask = Pawn.LAYER_VENTO
	q.collide_with_areas = true
	q.collide_with_bodies = false
	return not pawn.get_world_3d().direct_space_state.intersect_point(q, 1).is_empty()


static func _queda(pawn: Pawn, cmd: Protocol.InputCmd, dt: float) -> void:
	if pawn.queda == Pawn.QUEDA_LIVRE:
		var q := PhysicsRayQueryParameters3D.create(pawn.global_position, pawn.global_position + Vector3(0, -PLANADOR_ALTURA, 0), Pawn.LAYER_WORLD)
		if not pawn.get_world_3d().direct_space_state.intersect_ray(q).is_empty():
			pawn.queda = Pawn.PLANADOR
	var planando := pawn.queda == Pawn.PLANADOR
	var mov := cmd.move.limit_length(1.0)
	var mergulho := diving(pawn.queda, cmd)
	var alvo := Basis(Vector3.UP, cmd.yaw) * Vector3(mov.x, 0.0, -mov.y) * (
			PLANADOR_HORIZONTAL if planando else (MERGULHO_HORIZONTAL if mergulho else QUEDA_HORIZONTAL))
	var horizontal := Vector3(pawn.velocity.x, 0.0, pawn.velocity.z).move_toward(alvo, QUEDA_ACCEL * dt)
	var vy := pawn.velocity.y
	if planando:
		vy = move_toward(vy, -PLANADOR_DESCIDA, GRAVITY * dt)
	else:
		var terminal := MERGULHO_TERMINAL if mergulho else QUEDA_TERMINAL
		# saindo do mergulho, freia até a terminal normal (sem salto de velocidade)
		vy = maxf(vy - GRAVITY * dt, -terminal) if vy >= -terminal else move_toward(vy, -terminal, GRAVITY * 1.5 * dt)
	pawn.velocity = Vector3(horizontal.x, vy, horizontal.z)
	pawn.move_and_slide()
	if pawn.is_on_floor():
		pawn.queda = 0
		pawn.grounded = true
		pawn.velocity.y = 0.0
	else:
		pawn.grounded = false
