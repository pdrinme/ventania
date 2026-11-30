// Contorno de desenho animado (v1.5, redesign fase 2): "casco invertido".
// Usado como next_pass do material do kit (M_paleta_ventania): a malha é desenhada de
// novo, só as faces de trás, empurrada para fora pela normal em ESPAÇO DE TELA (largura
// em pixels, igual perto e longe), e pintada com uma versão escura da própria cor.
// - Afina de longe e some depois de some_m (nada de "borrão" no horizonte).
// - Repete a envergadura "torta" das construções do mapa (toon_paleta.gdshader), para o
//   contorno acompanhar a peça.
// - Compatível com o renderizador Compatibility (GLES3). Ligado pelo nível de detalhe
//   (Settings): no "baixo" o next_pass é removido e não custa nada.
shader_type spatial;
render_mode unshaded, cull_front, specular_disabled, shadows_disabled, ambient_light_disabled;

uniform sampler2D paleta : source_color, filter_nearest, repeat_disable;
uniform vec3 cor_linha : source_color = vec3(0.09, 0.07, 0.16);
// quanto da cor da peça entra na linha (0 = linha chapada)
uniform float mistura_cor : hint_range(0.0, 1.0) = 0.3;
// largura em "pixels de uma tela de 720 linhas com FOV 70°": a linha acompanha a resolução
uniform float largura_px : hint_range(0.0, 8.0) = 3.2;
// a linha afina de PERTO_M até LONGE_M e some depois de SOME_M
uniform float perto_m = 25.0;
uniform float longe_m = 110.0;
uniform float some_m = 220.0;
// o casco recua (para longe da câmera): detalhes rentes à superfície (olhos, botões,
// molduras) ficam atrás da própria peça e não viram borrões; a silhueta continua
uniform float recuo_m = 0.04;

void vertex() {
	if (INSTANCE_CUSTOM.w > 0.5) {
		vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		vec3 off = vec3(sin(w.y * 0.31 + w.z * 0.09 + 1.3) * sin(w.x * 0.045 + w.z * 0.061 + 0.4),
				sin(w.x * 0.07 + w.z * 0.05) * 0.25,
				sin(w.y * 0.27 + w.x * 0.11 + 2.1) * cos(w.z * 0.052 - w.x * 0.037)) * 0.12;
		VERTEX += transpose(mat3(MODEL_MATRIX)) * off;
	}
	// Empurra o VÉRTICE pela normal (não escreve POSITION: no Compatibility isso pula a
	// transformação das instâncias de MultiMesh). A largura em metros sai da distância à
	// câmera, para dar ~largura_px na tela perto e longe.
	vec3 mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float dist = distance(mundo, CAMERA_POSITION_WORLD);
	float k = mix(1.0, 0.6, smoothstep(perto_m, longe_m, dist)) * (1.0 - smoothstep(longe_m, some_m, dist));
	// 0,00194 m por pixel a cada metro (2·tan(35°)/720). PROJECTION_MATRIX e VIEWPORT_SIZE
	// não chegam certos nas instâncias de MultiMesh no Compatibility: valor fixo.
	float metros = largura_px * k * dist * 0.00194;
	// sombra (projeção ortográfica da luz direcional): sem casco, a sombra não engorda
	if (PROJECTION_MATRIX[3][3] > 0.5) {
		metros = 0.0;
	}
	float escala = max(length(MODEL_MATRIX[0].xyz), 1e-4);
	vec3 longe = (mundo - CAMERA_POSITION_WORLD) / max(dist, 1e-4) * recuo_m * step(metros, 1e9) * step(1e-6, metros);
	VERTEX += normalize(NORMAL) * metros / escala + transpose(mat3(MODEL_MATRIX)) * longe / (escala * escala);
}

void fragment() {
	vec3 base = texture(paleta, UV).rgb;
	ALBEDO = mix(cor_linha, base * 0.32, mistura_cor);
}
