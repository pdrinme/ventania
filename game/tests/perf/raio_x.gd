extends SceneTree
## Raio-x do custo de render (fase 4): em pontos fixos da rota "fora", mede chamadas
## de desenho e primitivas com cada categoria escondida, para achar o que pesa.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1280x720 -s res://tests/perf/raio_x.gd -- <perfil>

func _medir(n := 4) -> Array:
	var d := 0
	var p := 0
	for i in n:
		await process_frame
	for i in 3:
		await process_frame
		d += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		p += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	return [d / 3, p / 3]


func _init() -> void:
	var perfil: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() > 0 else "performance"
	await process_frame
	root.get_node("Settings").set_value("graphics", "profile", perfil)
	var mapa := IlhaVentania.new()
	root.add_child(mapa)
	var bc := BuildClient.new()
	root.add_child(bc)
	bc.setup(mapa)
	var cam := Camera3D.new()
	cam.fov = 70
	cam.add_to_group("camera_principal")
	root.add_child(cam)
	cam.current = true
	var pessoas := []
	for i in 12:
		var v := PawnVisual.new()
		root.add_child(v)
		v.set_held(ItemDB.index_of("rajada"))
		pessoas.append(v)
	await process_frame
	var cats := {}
	for n in root.find_children("*", "GeometryInstance3D", true, false):
		var g := n as GeometryInstance3D
		var cat := "outros"
		var cam_s := str(g.get_path())
		if g is MultiMeshInstance3D:
			cat = "multimesh_contorno" if (g as MultiMeshInstance3D).material_override != null else "multimesh"
		elif "Terreno" in cam_s or g.name.begins_with("terreno") or g.get_parent() == mapa and g is MeshInstance3D:
			cat = "mapa_malhas"
		if bc.is_ancestor_of(g):
			cat = "construcoes"
		for v in pessoas:
			if (v as Node).is_ancestor_of(g):
				cat = "personagens"
		if not cats.has(cat):
			cats[cat] = []
		cats[cat].append(g)
	for c in cats:
		print("CAT %s: %d nós" % [c, cats[c].size()])
	var tot := [0, 0]
	var por := {}
	for poi in mapa.points_of_interest():
		var p: Vector3 = poi["pos"] + Vector3(25, 0, 25)
		p.y = mapa.ground_height(p.x, p.z) + 3.2
		cam.look_at_from_position(p, poi["pos"] + Vector3(0, 1.5, 0))
		for i in pessoas.size():
			var q := p + Basis(Vector3.UP, cam.rotation.y) * Vector3((i % 4 - 1.5) * 3, 0, -6 - (i % 3) * 4)
			q.y = mapa.ground_height(q.x, q.z)
			pessoas[i].global_position = q
		var base: Array = await _medir()
		tot[0] += base[0]
		tot[1] += base[1]
		for c in cats:
			for g in cats[c]:
				g.visible = false
			var r: Array = await _medir(2)
			for g in cats[c]:
				g.visible = true
			if not por.has(c):
				por[c] = [0, 0]
			por[c][0] += base[0] - r[0]
			por[c][1] += base[1] - r[1]
	var n := mapa.points_of_interest().size()
	print("RAIOX perfil=%s total: draws=%d prims=%d" % [perfil, tot[0] / n, tot[1] / n])
	for c in por:
		print("RAIOX   %-20s draws=%4d prims=%7d" % [c, por[c][0] / n, por[c][1] / n])
	quit()
