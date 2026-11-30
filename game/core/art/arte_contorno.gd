class_name ArteContorno
extends RefCounted
## Contorno de desenho animado (redesign 1.5), em duas partes:
## - Personagens, armas, itens no chão, baús e marcos soltos: material M_paleta_personagem
##   (cópia do material do kit) com next_pass de contorno fino e recuado, para olhos,
##   boca e botões não virarem borrões. Barato: poucos objetos.
## - Cenário e construções (MultiMesh): um "gêmeo" de cada grupo, com a MESMA MultiMesh e
##   só o material de contorno, visível até ALCANCE_CENARIO metros. Longe, o gêmeo nem é
##   desenhado (economiza as chamadas de desenho que um next_pass gastaria no mapa todo).
## Settings escolhe o modo (Gráficos → Contorno): "off", "characters" ou "all".

const MAT_KIT := "res://assets/texturas_materiais/M_paleta_ventania.tres"
const MAT_PERSONAGEM := "res://assets/texturas_materiais/M_paleta_personagem.tres"
const CONTORNO_KIT := "res://assets/texturas_materiais/M_contorno_ventania.tres"
const CONTORNO_PERSONAGEM := "res://assets/texturas_materiais/M_contorno_personagem.tres"
const GRUPO_CENARIO := "contorno_cenario"
const ALCANCE_CENARIO := 120.0

static var _modo := "all"


static func mode() -> String:
	return _modo


static func set_mode(modo: String, arvore: SceneTree = null) -> void:
	_modo = modo
	var pers := load(MAT_PERSONAGEM) as ShaderMaterial
	if pers:
		pers.next_pass = load(CONTORNO_PERSONAGEM) if modo != "off" else null
	if arvore:
		for n in arvore.get_nodes_in_group(GRUPO_CENARIO):
			(n as Node3D).visible = modo == "all"


## Troca o material do kit pelo de contorno fino em todas as malhas do modelo.
static func apply_fine(raiz: Node) -> void:
	var kit := load(MAT_KIT)
	var pers := load(MAT_PERSONAGEM)
	for mi: MeshInstance3D in raiz.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			if mi.mesh.surface_get_material(i) == kit:
				mi.set_surface_override_material(i, pers)


## Gêmeo de contorno de um grupo de cenário (filho do grupo: some junto com ele).
static func add_scenery_twin(mmi: MultiMeshInstance3D, alcance := ALCANCE_CENARIO) -> MultiMeshInstance3D:
	var g := MultiMeshInstance3D.new()
	g.name = "Contorno"
	g.multimesh = mmi.multimesh
	g.material_override = load(CONTORNO_KIT)
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var fim := mmi.visibility_range_end
	g.visibility_range_end = minf(fim, alcance) if fim > 0.0 else alcance
	g.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	g.visible = _modo == "all"
	g.add_to_group(GRUPO_CENARIO)
	mmi.add_child(g)
	return g
