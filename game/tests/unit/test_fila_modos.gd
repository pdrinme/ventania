extends TestCase
## Fila online por modo (v1.13.0): grupos do lobby ficam na mesma equipe,
## cada sala anuncia o modo pelo tamanho da equipe e o lobby avisa quando o
## grupo não cabe no modo.


func test_grupo_fica_junto_em_duplas() -> void:
	# um solo chega antes da dupla: sem grupos, a dupla seria separada
	var eq := Equipes.distribute_groups([[1], [2, 3], [4], [5]], 2)
	assert_eq(eq[2], eq[3], "a dupla do lobby fica junta")
	assert_eq(eq[1], eq[4], "os solos completam outra dupla")
	assert_true(eq[1] != eq[2])
	assert_eq(eq[5], 3)


func test_quartetos_completam_com_quem_sobra() -> void:
	var eq := Equipes.distribute_groups([[1, 2], [3, 4, 5], [6], [7], [8]], 4)
	assert_eq(eq[3], eq[4])
	assert_eq(eq[4], eq[5])
	assert_eq(eq[1], eq[2])
	assert_true(eq[1] != eq[3], "2 + 3 não cabem num quarteto")
	var por_equipe := {}
	for id in eq:
		por_equipe[eq[id]] = int(por_equipe.get(eq[id], 0)) + 1
	for e in por_equipe:
		assert_true(por_equipe[e] <= 4, "nenhuma equipe passa de 4")
	assert_eq(por_equipe.size(), 2, "8 pessoas = 2 quartetos")


func test_sem_grupos_igual_ao_antigo() -> void:
	var ids := [10, 11, 12, 13, 14]
	assert_eq(Equipes.distribute_groups(ids.map(func(i): return [i]), 2), Equipes.distribute(ids, 2))
	assert_eq(Equipes.distribute_groups([[1, 2]], 1).values(), [0, 0], "solo: sem equipe")


func test_grupo_grande_demais_e_dividido() -> void:
	var eq := Equipes.distribute_groups([[1, 2, 3]], 2)
	assert_eq(eq[1], eq[2])
	assert_true(eq[3] != eq[1])


func test_jogadores_agrupados_pelo_ticket() -> void:
	var c := func(id: int, g: String) -> Dictionary: return {"id": id, "grupo": g}
	var grupos := PartidaBR.grupos_de([c.call(1, "x"), c.call(2, ""), c.call(3, "x"), c.call(4, "y"), c.call(5, "")])
	assert_eq(grupos, [[1, 3], [2], [4], [5]])


func test_tamanhos_por_sala() -> void:
	var sm: GDScript = load("res://scenes/server/server_main.gd")
	assert_eq(sm.parse_team_sizes("1,2,4"), [1, 2, 4])
	assert_eq(sm.parse_team_sizes(" 2 , 3 ,"), [2, 1], "3 não existe: vira solo")


func test_lobby_avisa_grupo_grande() -> void:
	var menu: GDScript = load("res://scenes/menu/main_menu.gd")
	var solo := {"online": true, "equipe": 1}
	var dupla := {"online": true, "equipe": 2}
	var quarteto := {"online": true, "equipe": 4}
	assert_eq(menu.size_warning(solo, 1), "")
	assert_true(menu.size_warning(solo, 2).contains("dupla ou quarteto"))
	assert_true(menu.size_warning(dupla, 3).contains("quarteto"))
	assert_eq(menu.size_warning(quarteto, 4), "")
	assert_eq(menu.size_warning({"online": false}, 3), "", "offline não avisa")
	assert_eq(menu.mode_for_party("br_duplas"), "br_online_duplas")
	assert_eq(menu.mode_for_party("br"), "br_online")
	assert_eq(menu.mode_for_party("treino"), "treino_online")
