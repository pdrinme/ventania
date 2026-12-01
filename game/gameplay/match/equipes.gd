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


## Como distribute, mas mantém cada grupo do lobby junto (fila online): `grupos`
## é uma lista de listas de ids, na ordem de prioridade (humanos antes dos bots).
## Os grupos maiores entram primeiro, cada um na primeira equipe com espaço;
## os grupos de 1 (solo e bots) completam as vagas. Um grupo maior que a equipe
## (não deveria acontecer: o meta-servidor recusa) é dividido em pedaços.
static func distribute_groups(grupos: Array, tamanho: int) -> Dictionary:
	var r := {}
	if tamanho <= 1:
		for g: Array in grupos:
			for id in g:
				r[id] = 0
		return r
	var pedacos: Array = []
	for g: Array in grupos:
		for i in range(0, g.size(), tamanho):
			pedacos.append(g.slice(i, i + tamanho))
	# ordem estável: maiores primeiro, empate mantém a ordem dada
	var idx := range(pedacos.size())
	idx.sort_custom(func(a, b): return pedacos[a].size() > pedacos[b].size() or (pedacos[a].size() == pedacos[b].size() and a < b))
	var ocupacao: Array[int] = []
	for i in idx:
		var p: Array = pedacos[i]
		var equipe := -1
		for e in ocupacao.size():
			if ocupacao[e] + p.size() <= tamanho:
				equipe = e
				break
		if equipe < 0:
			ocupacao.append(0)
			equipe = ocupacao.size() - 1
		ocupacao[equipe] += p.size()
		for id in p:
			r[id] = equipe + 1
	return r


static func same(a: int, b: int) -> bool:
	return a != 0 and a == b


## Chave de "lado" de um jogador: a equipe, ou o próprio id (negativo) se for solo.
static func side(equipe: int, id: int) -> int:
	return equipe if equipe != 0 else -id
