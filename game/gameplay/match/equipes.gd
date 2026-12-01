class_name Equipes
extends RefCounted
## Equipes (fase 5 do redesign): duplas e quartetos no Battle Royale.
## - Sem fogo amigo: colegas não se ferem (a própria granada ainda fere quem jogou).
## - Quem "morre" com algum colega ainda de pé fica DERRUBADO: rasteja devagar, não
##   atira, não constrói, não pega nada e perde vida aos poucos (sangra). Mais dano
##   (ou a vida acabar) elimina de vez.
## - Um colega de pé reanima segurando Interagir perto do derrubado por REANIMAR_S.
## - Quando ninguém da equipe está mais de pé, os derrubados são eliminados juntos.
## - Vence a última equipe com alguém vivo.

const TAMANHOS := [1, 2, 4]
const DERRUBADO_VIDA := 100
const SANGRAR_POR_S := 4                 # 100 de vida = 25 s no chão sem ajuda
const REANIMAR_S := 4.0
const REANIMAR_RAIO := 2.2
const REANIMADO_VIDA := 30


static func revive_steps() -> int:
	return roundi(REANIMAR_S * Protocol.TICK_RATE)


static func valid_size(n: int) -> int:
	return n if n in TAMANHOS else 1


## Distribui os ids em equipes de `tamanho` (1..N), na ordem dada: humanos primeiro
## (ficam juntos), bots completam. Tamanho 1: todos 0 (sem equipe).
static func distribute(ids: Array, tamanho: int) -> Dictionary:
	var r := {}
	for i in ids.size():
		r[ids[i]] = 0 if tamanho <= 1 else i / tamanho + 1
	return r


static func same(a: int, b: int) -> bool:
	return a != 0 and a == b


## Chave de "lado" de um jogador: a equipe, ou o próprio id (negativo) se for solo.
static func side(equipe: int, id: int) -> int:
	return equipe if equipe != 0 else -id
