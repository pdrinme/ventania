// Céu de desenho animado (redesign 1.5): degradê forte → horizonte claro, sol com halo
// e nuvens chapadas em duas cores (corpo branco e base lilás), com borda nítida e
// deriva lenta com o vento. Só o fundo: a luz ambiente do jogo é cor fixa (sem
// radiância), então o custo é um pixel de céu por pixel de céu. No detalhe "baixo" o
// jogo usa cor chapada e este shader nem roda.
shader_type sky;

uniform vec3 cor_alto : source_color = vec3(0.16, 0.52, 0.95);
uniform vec3 cor_meio : source_color = vec3(0.40, 0.74, 1.0);
uniform vec3 cor_horizonte : source_color = vec3(0.86, 0.95, 1.0);
uniform vec3 cor_nuvem : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 cor_nuvem_base : source_color = vec3(0.74, 0.78, 0.98);
uniform vec3 cor_sol : source_color = vec3(1.0, 0.96, 0.82);
uniform float cobertura : hint_range(0.0, 1.0) = 0.46;
uniform float velocidade = 0.004;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float ruido(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.55;
	for (int i = 0; i < 4; i++) {
		v += ruido(p) * a;
		p = p * 2.03 + vec2(1.7, 9.2);
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	vec3 cor = mix(cor_horizonte, cor_meio, smoothstep(0.0, 0.22, h));
	cor = mix(cor, cor_alto, smoothstep(0.22, 0.85, h));
	if (h < 0.0) {
		cor = mix(cor_horizonte, cor_meio * 0.9, smoothstep(0.0, -0.4, h));
	}
	// sol: disco nítido + halo suave
	float s = dot(d, LIGHT0_DIRECTION);
	cor += cor_sol * (smoothstep(0.9985, 0.9992, s) * 1.2 + pow(max(s, 0.0), 64.0) * 0.35);
	// nuvens: projeta a direção num "teto" plano (perspectiva de camada) e corta o fbm
	if (h > 0.02) {
		vec2 uv = d.xz / (h + 0.18) * 1.6 + vec2(TIME * velocidade, TIME * velocidade * 0.4);
		float n = fbm(uv);
		float corpo = smoothstep(1.0 - cobertura, 1.0 - cobertura + 0.03, n);
		// duas cores com um fbm só: a beirada lilás e o miolo branco (custo de um campo)
		float miolo = smoothstep(1.0 - cobertura + 0.05, 1.0 - cobertura + 0.09, n);
		vec3 nuvem = mix(cor_nuvem_base, cor_nuvem, miolo);
		float some = smoothstep(0.02, 0.12, h);           // somem no horizonte (sem serrilhado)
		cor = mix(cor, nuvem, corpo * some);
	}
	COLOR = cor;
}
