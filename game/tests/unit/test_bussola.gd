extends TestCase


func test_rumos_cardeais() -> void:
	assert_true(is_equal_approx(Bussola.degrees(0.0), 0.0), "olhando para -Z é Norte")
	assert_true(is_equal_approx(Bussola.degrees(PI / 2.0), 270.0), "yaw +90° (olha para -X) é Oeste")
	var leste := Bussola.bearing(Vector3.ZERO, Vector3(10, 0, 0))
	assert_true(is_equal_approx(Bussola.degrees(leste), 90.0), "+X é Leste")
	var sul := Bussola.bearing(Vector3.ZERO, Vector3(0, 0, 10))
	assert_true(is_equal_approx(Bussola.degrees(sul), 180.0), "+Z é Sul")


func test_posicao_na_faixa() -> void:
	var meio := Bussola.LARGURA * 0.5
	assert_true(is_equal_approx(Bussola.strip_x(0.3, 0.3), meio), "rumo da câmera fica no centro")
	var nordeste := Bussola.bearing(Vector3.ZERO, Vector3(10, 0, -10))
	assert_true(Bussola.strip_x(nordeste, 0.0) > meio, "olhando para o Norte, o Nordeste fica à direita")
	assert_true(is_nan(Bussola.strip_x(PI, 0.0)), "atrás fica fora da faixa")
