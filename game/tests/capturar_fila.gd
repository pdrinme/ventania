extends SceneTree
## Capturas da fila por modo (v1.13.0) com um meta-servidor de verdade.
## A conta (líder de um grupo de 2) já deve existir (tools/preparar_lobby.py).
## Uma sala de duplas ocupada (heartbeat em "jogo") deixa a busca em andamento.
## Uso: godot --path game --rendering-driver opengl3 -s res://tests/capturar_fila.gd -- <pasta> <url_meta> <usuario> <senha>


func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var pasta: String = a[0]
	await process_frame
	var meta = root.get_node("Meta")
	var sm = root.get_node("SceneManager")
	root.theme = VentaniaTheme.build(root.get_node("Settings").is_mobile)
	meta.base_url = a[1]
	meta.session_token = ""
	await sm.go("menu")
	await _esperar(30)
	var menu = root.get_child(root.get_child_count() - 1)
	var r = await meta.login(a[2], a[3])
	print("login ", r["ok"], " ", r["error"])
	await _esperar(40)
	menu._modo_id = "br_online"
	menu._atualizar()
	await _esperar(10)
	_foto(pasta, "fila_solo_aviso")
	menu._abrir_modos()
	await _esperar(10)
	_foto(pasta, "fila_modos")
	menu._fechar_modal()
	menu._modo_id = "br_online_duplas"
	await meta.set_mode("br_duplas")
	menu._atualizar()
	await meta.queue()
	await _esperar(60)
	_foto(pasta, "fila_duplas_buscando")
	await meta.cancel_queue()
	quit(0)


func _esperar(n: int) -> void:
	for i in n:
		await process_frame


func _foto(pasta: String, nome: String) -> void:
	root.get_texture().get_image().save_png("%s/%s.png" % [pasta, nome])
	print("CAPTURA ", nome)
