// Shader dos personagens v2 (reconstrução 1.14): textura pintada por skin + luz cartoon.
// Compatível com o renderizador Compatibility (GLES3).
// - A cor vem da textura própria do personagem (1024 px, pintada pelo gerador:
//   tecido, costuras, linhas de tinta, oclusão e rosto).
// - O ROSTO fica na célula de cima à esquerda (1/4 x 1/4). As 3 células ao lado têm
//   o mesmo rosto em outras expressões; `expressao` escolhe qual (0 normal,
//   1 piscando, 2 esforço, 3 dor). Cada personagem tem sua cópia do material
//   (PawnVisual), então trocar a expressão não custa nada.
// - Luz em faixas como o shader do kit (toon_paleta), com sombra fria e brilho de borda.
shader_type spatial;
render_mode specular_disabled;

uniform sampler2D textura : source_color, filter_linear_mipmap, repeat_disable;
uniform int expressao = 0;
uniform vec3 cor_sombra : source_color = vec3(0.55, 0.52, 0.95);
uniform float limite_luz : hint_range(-1.0, 1.0) = 0.02;
uniform float suavidade : hint_range(0.0, 0.5) = 0.07;
uniform float forca_rim : hint_range(0.0, 1.0) = 0.3;
uniform float saturacao : hint_range(0.5, 2.0) = 1.08;
// clarão branco curto ao levar dano (PawnVisual)
uniform float clarao : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 uv = UV;
	if (uv.x < 0.25 && uv.y < 0.25) {
		uv.x += 0.25 * float(clamp(expressao, 0, 3));
	}
	vec3 cor = texture(textura, uv).rgb;
	cor = max(mix(vec3(dot(cor, vec3(0.3, 0.59, 0.11))), cor, saturacao), vec3(0.0));
	ALBEDO = mix(cor, vec3(1.0), clarao * 0.6);
	EMISSION = vec3(1.0, 0.9, 0.85) * clarao * 0.5;
	ROUGHNESS = 1.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float faixa = smoothstep(limite_luz, limite_luz + suavidade, ndl) * ATTENUATION;
	float plena = smoothstep(0.5, 0.5 + suavidade, ndl) * ATTENUATION;
	vec3 tom = mix(cor_sombra * 0.14, vec3(0.8), faixa) + vec3(0.12) * plena;
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * faixa * forca_rim;
	DIFFUSE_LIGHT += (tom + rim) * LIGHT_COLOR / PI;
}
