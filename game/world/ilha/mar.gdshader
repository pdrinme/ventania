// Mar de desenho animado (redesign 1.5): duas cores (raso turquesa perto da ilha, fundo
// azul longe), faixas de espuma branca que vão e voltam na praia e brilhos chapados
// que piscam com o vento. A distância até a costa vem de uma textura pequena gerada a
// partir do relevo (IlhaVentania), então não precisa de textura de profundidade.
shader_type spatial;
render_mode specular_disabled, shadows_disabled;

uniform sampler2D costa : filter_linear, repeat_disable;   // r = 1 na areia → 0 no mar aberto
uniform float meia_largura = 300.0;                         // metros cobertos pela textura (±)
uniform vec3 cor_raso : source_color = vec3(0.30, 0.86, 0.88);
uniform vec3 cor_fundo : source_color = vec3(0.10, 0.50, 0.85);
uniform vec3 cor_espuma : source_color = vec3(0.97, 1.0, 1.0);

global uniform float detalhe_arte;

varying vec3 mundo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec2 uv = mundo.xz / (meia_largura * 2.0) + 0.5;
	float perto = (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? 0.0 : texture(costa, uv).r;
	vec3 cor = mix(cor_fundo, cor_raso, smoothstep(0.05, 0.6, perto));
	// espuma: 2 faixas que avançam e recuam na praia
	float onda = perto + sin(TIME * 0.9) * 0.04;
	float faixa1 = smoothstep(0.86, 0.88, onda) * (1.0 - smoothstep(0.93, 0.95, onda));
	float faixa2 = smoothstep(0.70, 0.72, onda + sin(TIME * 0.9 + 1.7) * 0.03) * (1.0 - smoothstep(0.75, 0.77, onda + sin(TIME * 0.9 + 1.7) * 0.03));
	cor = mix(cor, cor_espuma, max(faixa1, faixa2 * 0.7) * step(0.02, perto));
	// brilhos: células que piscam (só com detalhe médio/alto)
	if (detalhe_arte > 0.5) {
		vec2 c = floor(mundo.xz * 0.35);
		float b = hash(c);
		float pisca = step(0.985, b) * step(0.6, sin(TIME * 2.0 + b * 40.0));
		vec2 f = fract(mundo.xz * 0.35) - 0.5;
		cor = mix(cor, vec3(1.0), pisca * (1.0 - smoothstep(0.05, 0.12, length(f * vec2(1.0, 3.0)))));
	}
	ALBEDO = cor;
	ROUGHNESS = 1.0;
}
