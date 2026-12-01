extends SceneTree
## Personagens v2: giro (frente, 3/4, costas, perfil) + rosto nas 4 expressões.
## Uso: godot --path game --rendering-driver opengl3 --resolution 1600x900 -s res://tests/capturar_v2.gd -- saida.png caminho.glb [animacao] [tempo]

func _init() -> void:
	var a := OS.get_cmdline_user_args()
	await process_frame
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("9fd6f5")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c8d2ff")
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new()
	we.environment = env
	root.add_child(we)
	var sol := DirectionalLight3D.new()
	sol.rotation_degrees = Vector3(-35, -30 + 180, 0)
	sol.shadow_enabled = true
	root.add_child(sol)
	var chao := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(30, 30)
	chao.mesh = pm
	var mc := StandardMaterial3D.new()
	mc.albedo_color = Color("7fc77a")
	chao.material_override = mc
	root.add_child(chao)
	var anim: String = a[2] if a.size() > 2 else "idle"
	var tempo := float(a[3]) if a.size() > 3 else 0.5
	var giros := [-20.0, 30.0, 180.0, 90.0]
	var modelos := []
	for i in giros.size():
		var m := (load(a[1]) as PackedScene).instantiate() as Node3D
		m.position = Vector3((i - 1.5) * 1.3, 0, 0)
		m.rotation_degrees.y = giros[i]
		root.add_child(m)
		modelos.append(m)
		var aps := m.find_children("*", "AnimationPlayer", true, false)
		if aps.size() > 0:
			var ap := aps[0] as AnimationPlayer
			if ap.has_animation(anim):
				ap.play(anim)
				ap.seek(tempo, true)
				ap.pause()
	var cam := Camera3D.new()
	cam.fov = 30
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.1, 8.0), Vector3(0, 0.98, 0))
	for k in 20:
		await process_frame
	var img1 := root.get_texture().get_image()
	# rosto: as 4 expressões no personagem da esquerda
	cam.fov = 18
	var alvo := Vector3(-1.95, 1.66, 0)
	cam.look_at_from_position(alvo + Vector3(0.35, 0.04, 1.25), alvo)
	for e in 4:
		for mi: MeshInstance3D in (modelos[0] as Node).find_children("*", "MeshInstance3D", true, false):
			var mat := mi.mesh.surface_get_material(0)
			if mat is ShaderMaterial:
				(mat as ShaderMaterial).set_shader_parameter("expressao", e)
		for k in 6:
			await process_frame
		var img2 := root.get_texture().get_image()
		img2.resize(img1.get_width() / 4, img1.get_height() / 4)
		img1.blit_rect(img2, Rect2i(Vector2i.ZERO, img2.get_size()), Vector2i(e * img2.get_width(), 0))
	img1.save_png(a[0])
	quit()
