#!/usr/bin/env python3
"""Gera os efeitos sonoros do jogo por síntese (WAV mono 16 bits, 22 kHz). Só stdlib.
Sons originais do projeto (ruído filtrado + osciladores + envelopes).

Uso: python3 tools/audio/gerar_sons_jogo.py  ->  game/assets/audio/jogo/*.wav
"""
import math
import os
import random
import struct
import wave

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SAIDA = os.path.join(RAIZ, "game", "assets", "audio", "jogo")
TAXA = 22050
rnd = random.Random(42)


def env_exp(t, ataque, decaimento):
    return min(1.0, t / max(ataque, 1e-4)) * math.exp(-t / decaimento)


def ruido_filtrado(n, corte):
    """Ruído branco num passa-baixa de 1 polo (corte em Hz)."""
    a = math.exp(-2 * math.pi * corte / TAXA)
    y, out = 0.0, []
    for _ in range(n):
        y = (1 - a) * rnd.uniform(-1, 1) + a * y
        out.append(y)
    pico = max(abs(v) for v in out) or 1.0
    return [v / pico for v in out]


def mix(*faixas):
    n = max(len(f) for f in faixas)
    return [sum(f[i] for f in faixas if i < len(f)) for i in range(n)]


def tiro(dur, corte, grave_hz, grave_vol, decaimento, estalo=0.6):
    n = int(TAXA * dur)
    r = ruido_filtrado(n, corte)
    out = []
    for i in range(n):
        t = i / TAXA
        g = math.sin(2 * math.pi * grave_hz * t * (1 - 0.5 * t / dur)) * grave_vol * math.exp(-t / (decaimento * 1.4))
        out.append((r[i] * estalo + g) * env_exp(t, 0.0015, decaimento))
    return out


def clique(freq, dur=0.03, vol=0.5):
    n = int(TAXA * dur)
    r = ruido_filtrado(n, 6000)
    return [(r[i] * 0.6 + math.sin(2 * math.pi * freq * i / TAXA) * 0.5) * vol * math.exp(-(i / TAXA) / (dur * 0.25)) for i in range(n)]


def silencio(dur):
    return [0.0] * int(TAXA * dur)


def tom(freqs, dur, vol=0.4, decai=None, onda="sin"):
    n = int(TAXA * dur)
    out = []
    for i in range(n):
        t = i / TAXA
        f = freqs[0] + (freqs[-1] - freqs[0]) * (i / n)
        fase = 2 * math.pi * f * t
        s = math.sin(fase) if onda == "sin" else (2 / math.pi) * math.asin(math.sin(fase))
        e = min(1.0, t / 0.004) * (math.exp(-t / decai) if decai else (1 - i / n))
        out.append(s * e * vol)
    return out


def salvar(nome, amostras, vol=0.85):
    so = os.environ.get("SOMENTE")              # ex.: SOMENTE=explosao,queda_caixa (não regrava os outros)
    if so and nome not in so.split(","):
        return
    os.makedirs(SAIDA, exist_ok=True)
    pico = max(abs(v) for v in amostras) or 1.0
    with wave.open(os.path.join(SAIDA, nome + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(b"".join(struct.pack("<h", int(v / pico * vol * 32767)) for v in amostras))
    print("SOM:", nome)


# disparos por categoria
salvar("tiro_pistola", tiro(0.22, 5200, 140, 0.5, 0.045))
salvar("tiro_rifle", tiro(0.30, 4200, 95, 0.8, 0.06))
salvar("tiro_smg", tiro(0.16, 6000, 160, 0.4, 0.03))
salvar("tiro_espingarda", tiro(0.55, 2600, 70, 1.2, 0.11, estalo=0.9))
salvar("tiro_precisao", mix(tiro(0.9, 3400, 55, 1.4, 0.16, estalo=1.0), [0.0] * int(TAXA * 0.12) + [v * 0.25 for v in tiro(0.6, 1500, 40, 0.6, 0.2)]))
salvar("sem_municao", clique(1800, 0.05, 0.6), vol=0.5)
# recarga: soltar carregador, encaixar, armar
salvar("recarga_inicio", mix(clique(900, 0.05), silencio(0.0)), vol=0.6)
salvar("recarga_fim", clique(1400, 0.04) + silencio(0.06) + clique(700, 0.06, 0.7), vol=0.7)
salvar("cartucho", clique(1100, 0.05), vol=0.55)
salvar("bomba", clique(500, 0.07, 0.8) + silencio(0.05) + clique(800, 0.06, 0.8), vol=0.7)
salvar("sacar", ruido_filtrado(int(TAXA * 0.12), 3000)[:int(TAXA * 0.12)] and
       [v * math.exp(-(i / TAXA) / 0.04) * 0.5 for i, v in enumerate(ruido_filtrado(int(TAXA * 0.12), 3000))] + clique(1200, 0.03, 0.4), vol=0.5)
# baú: destrava + rangido curto + tilintar ascendente
destrava = clique(600, 0.06, 0.9) + silencio(0.03)
rangido = [math.sin(2 * math.pi * (180 + 60 * math.sin(i / TAXA * 30)) * i / TAXA) * 0.35 * (1 - i / (TAXA * 0.25)) for i in range(int(TAXA * 0.25))]
brilho = []
for k, f in enumerate([880, 1175, 1568, 2093]):
    brilho = mix(brilho, silencio(0.07 * k) + tom([f, f * 1.01], 0.5, 0.3, decai=0.18))
salvar("bau_abrir", destrava + mix(rangido, silencio(0.08) + brilho), vol=0.75)
salvar("loot_pop", tom([500, 900], 0.09, 0.4, decai=0.05), vol=0.5)
salvar("pegar", tom([700, 1050], 0.08, 0.5, decai=0.05) + tom([1050, 1400], 0.08, 0.4, decai=0.05), vol=0.6)
# acertos
salvar("acerto", tom([2200, 2000], 0.05, 0.5, decai=0.02, onda="tri"), vol=0.5)
salvar("acerto_cabeca", tom([2600, 2600], 0.05, 0.5, decai=0.03) + tom([3300, 3300], 0.09, 0.5, decai=0.04), vol=0.55)
salvar("dano", mix(ruido_filtrado(int(TAXA * 0.12), 900), tom([180, 120], 0.12, 0.6)), vol=0.6)
# consumíveis
salvar("escudo_ok", tom([600, 1200], 0.25, 0.4, decai=0.12) + tom([1200, 1600], 0.18, 0.3, decai=0.1), vol=0.6)
salvar("cura_ok", tom([520, 780], 0.2, 0.4, decai=0.1) + tom([780, 1040], 0.2, 0.35, decai=0.1), vol=0.6)
salvar("gole", tom([300, 200], 0.08, 0.4, decai=0.04), vol=0.4)
salvar("atadura", [v * 0.6 for v in ruido_filtrado(int(TAXA * 0.15), 2500)], vol=0.35)
salvar("aterrissar", mix(ruido_filtrado(int(TAXA * 0.1), 600), tom([90, 60], 0.1, 0.8)), vol=0.45)
# picareta: corte de ar, impactos por material e sacar
def whoosh(dur, f0, f1, vol=0.6):
    n = int(TAXA * dur)
    out, y = [], 0.0
    for i in range(n):
        t = i / TAXA
        corte = f0 + (f1 - f0) * math.sin(math.pi * t / dur)
        a = math.exp(-2 * math.pi * corte / TAXA)
        y = (1 - a) * rnd.uniform(-1, 1) + a * y
        out.append(y * math.sin(math.pi * t / dur) ** 1.5 * vol)
    return out


def batida(dur, corte, grave, decai, ressoa=None):
    n = int(TAXA * dur)
    r = ruido_filtrado(n, corte)
    out = []
    for i in range(n):
        t = i / TAXA
        s = r[i] * math.exp(-t / (decai * 0.4)) + math.sin(2 * math.pi * grave * t) * 0.8 * math.exp(-t / decai)
        if ressoa:
            s += sum(math.sin(2 * math.pi * f * t) for f in ressoa) * 0.18 * math.exp(-t / (decai * 3.5))
        out.append(s * min(1.0, t / 0.001))
    return out


salvar("golpe_ar", whoosh(0.22, 300, 2200), vol=0.5)
salvar("golpe_madeira", batida(0.25, 1400, 150, 0.05), vol=0.8)
salvar("golpe_pedra", mix(batida(0.22, 4200, 220, 0.03), ruido_filtrado(int(TAXA * 0.2), 2500)[:int(TAXA * 0.2)] and
       [v * math.exp(-(i / TAXA) / 0.06) * 0.4 for i, v in enumerate(ruido_filtrado(int(TAXA * 0.2), 2500))]), vol=0.75)
salvar("golpe_metal", batida(0.6, 6000, 420, 0.04, ressoa=[1870, 2630, 3410]), vol=0.7)
salvar("golpe_terra", batida(0.18, 700, 90, 0.04), vol=0.6)
salvar("picareta_sacar", whoosh(0.16, 500, 1600, 0.4) + clique(900, 0.04, 0.5), vol=0.5)
# inventário
salvar("largar", tom([600, 380], 0.1, 0.45, decai=0.05), vol=0.5)
salvar("inv_erro", tom([330, 300], 0.09, 0.45, onda="tri") + silencio(0.03) + tom([300, 260], 0.11, 0.45, onda="tri"), vol=0.45)
salvar("inv_mover", clique(1500, 0.03, 0.5) + tom([900, 1100], 0.05, 0.3, decai=0.03), vol=0.45)
# construção
salvar("construir", mix(batida(0.18, 1800, 160, 0.035), silencio(0.05) + clique(1300, 0.04, 0.4)), vol=0.6)
salvar("desabar", mix(ruido_filtrado(int(TAXA * 0.7), 900)[:int(TAXA * 0.7)] and
       [v * math.exp(-(i / TAXA) / 0.25) for i, v in enumerate(ruido_filtrado(int(TAXA * 0.7), 900))], tom([110, 55], 0.5, 0.6)), vol=0.65)
# Ônibus de Batalha e Tormenta
salvar("salto", whoosh(0.45, 400, 2600, 0.7), vol=0.6)
salvar("planador", mix(whoosh(0.3, 300, 1200, 0.5), clique(700, 0.05, 0.5)), vol=0.55)
alerta = []
for k, f in enumerate([392, 523, 659]):
    alerta = mix(alerta, silencio(0.12 * k) + tom([f, f * 0.99], 0.55, 0.35, decai=0.25))
salvar("tormenta_alerta", mix(alerta, [v * 0.4 for v in whoosh(0.9, 150, 700)]), vol=0.6)


# ================================================================ Ônibus dos Ventos (1.4)
# Loops SEM EMENDA: todo tom tem número inteiro de ciclos no comprimento do loop e
# todo ruído é cruzado (o fim desliza para o começo), então o loop não "clica".
def _passa_baixa(x, corte):
    a = math.exp(-2 * math.pi * corte / TAXA)
    y, out = 0.0, []
    for v in x:
        y = (1 - a) * v + a * y
        out.append(y)
    return out


def _ruido(n):
    return [rnd.uniform(-1, 1) for _ in range(n)]


def _laco(x, n, cruz):
    """Fecha um loop de n amostras a partir de n + cruz: o rabo é misturado no começo."""
    out = x[:n]
    for i in range(cruz):
        k = i / cruz
        out[i] = x[n + i] * (1 - k) + out[i] * k
    return out


def _normal(x, pico=1.0):
    m = max(abs(v) for v in x) or 1.0
    return [v / m * pico for v in x]


def motor_onibus(dur=2.0):
    """Turboélice: zumbido das pás (dente de serra 72 Hz modulado na passagem das pás,
    18 Hz), ronco grave, assobio da turbina (1,15 e 1,73 kHz com leve vibrato) e ar."""
    n = int(TAXA * dur)
    cruz = int(TAXA * 0.25)
    ar = _normal(_passa_baixa(_ruido(n + cruz), 900))
    ar = _laco(ar, n, cruz)
    out = []
    for i in range(n):
        t = i / TAXA
        f = 72.0
        serra = sum(math.sin(2 * math.pi * f * h * t) / h for h in range(1, 9))
        pas = 0.55 + 0.45 * abs(math.sin(2 * math.pi * 9.0 * t)) ** 1.5          # 18 batidas/s
        ronco = math.sin(2 * math.pi * 36.0 * t) * 0.8
        vib = 0.004 * math.sin(2 * math.pi * 3.0 * t)
        apito = math.sin(2 * math.pi * 1150.0 * t * (1 + vib)) * 0.06 + math.sin(2 * math.pi * 1730.0 * t) * 0.035
        out.append(serra * 0.32 * pas + ronco * 0.3 + apito + ar[i] * 0.28)
    return out


def cabine_onibus(dur=3.0):
    """Dentro do ônibus: o motor abafado (só os graves), sacolejo lento da carroceria e
    rangidos/chocalhos esparsos de metal e madeira."""
    n = int(TAXA * dur)
    m = motor_onibus(dur)
    # filtra DUAS voltas e usa a segunda: o filtro já "aquecido" não cria clique na emenda
    abafado = _passa_baixa(_passa_baixa(m + m, 380), 380)[n:]
    cruz = int(TAXA * 0.3)
    chiado = _laco(_normal(_passa_baixa(_ruido(n + cruz), 2200)), n, cruz)
    out = []
    for i in range(n):
        t = i / TAXA
        sacolejo = 0.8 + 0.2 * math.sin(2 * math.pi * (1 / dur) * 2 * t)
        out.append(abafado[i] * 1.6 * sacolejo + chiado[i] * 0.05)
    r = random.Random(7)
    for k in range(7):                                     # chocalhos (posições fixas: loop estável)
        ini = int(r.uniform(0.05, dur - 0.2) * TAXA)
        f = r.choice((420, 610, 880, 1240))
        for j in range(int(TAXA * 0.06)):
            tt = j / TAXA
            out[(ini + j) % n] += math.sin(2 * math.pi * f * tt) * math.exp(-tt / 0.012) * 0.18
    for k in range(2):                                     # rangido longo
        ini = int((0.4 + k * 1.5) * TAXA)
        for j in range(int(TAXA * 0.35)):
            tt = j / TAXA
            f = 160 + 50 * math.sin(tt * 25)
            out[(ini + j) % n] += math.sin(2 * math.pi * f * tt) * math.sin(math.pi * tt / 0.35) * 0.07
    return out


def vento(dur=3.0, corte_a=500, corte_b=2600, rajadas=2):
    """Vento contínuo (altitude): duas faixas de ruído com volume que "respira" em
    rajadas (número inteiro de rajadas por loop)."""
    n = int(TAXA * dur)
    cruz = int(TAXA * 0.4)
    grave = _laco(_normal(_passa_baixa(_ruido(n + cruz), corte_a)), n, cruz)
    agudo = _laco(_normal(_passa_baixa(_ruido(n + cruz), corte_b)), n, cruz)
    out = []
    for i in range(n):
        t = i / TAXA
        g = 0.65 + 0.35 * math.sin(2 * math.pi * rajadas / dur * t)
        h = 0.5 + 0.5 * math.sin(2 * math.pi * (rajadas + 1) / dur * t + 1.3)
        out.append(grave[i] * g * 0.8 + (agudo[i] - grave[i] * 0.5) * h * 0.35)
    return out


def buzina(toques=((0.0, 0.28), (0.36, 0.5))):
    """Buzina de dois tons (Fá + Lá, levemente desafinada e "rouca")."""
    total = max(a + d for a, d in toques) + 0.15
    out = silencio(total)
    for ini, d in toques:
        for i in range(int(TAXA * d)):
            t = i / TAXA
            e = min(1.0, t / 0.02) * min(1.0, (d - t) / 0.06)
            s = 0.0
            for f in (349.2, 440.0, 351.0):
                fase = 2 * math.pi * f * t * (1 - 0.01 * math.exp(-t / 0.05))
                s += max(-0.6, min(0.6, math.sin(fase) * 1.4)) + 0.3 * math.sin(2 * fase)
            out[int(ini * TAXA) + i] += s * e * 0.3
    return out


def portas_onibus():
    """Portas abrindo: ar comprimido (chiado que decai), trava (clunk) e campainha."""
    n = int(TAXA * 1.6)
    chiado = _normal(_passa_baixa(_ruido(n), 6000))
    grave = _normal(_passa_baixa(_ruido(n), 500))
    out = []
    for i in range(n):
        t = i / TAXA
        e = min(1.0, t / 0.01) * math.exp(-t / 0.35)
        out.append((chiado[i] - grave[i] * 0.6) * e * 0.5)
    out = mix(out, silencio(0.45) + clique(140, 0.12, 1.0))
    sino = mix(tom([988, 988], 0.6, 0.35, decai=0.25), silencio(0.22) + tom([784, 784], 0.8, 0.35, decai=0.3))
    return mix(out, silencio(0.6) + sino)


salvar("onibus_motor", motor_onibus(), vol=0.7)
salvar("onibus_cabine", cabine_onibus(), vol=0.65)
salvar("vento_altitude", vento(3.0, 450, 2800, 2), vol=0.7)
salvar("onibus_vento", vento(2.0, 900, 4000, 1), vol=0.6)
salvar("onibus_buzina", buzina(), vol=0.75)
salvar("onibus_buzina_curta", buzina(((0.0, 0.18),)), vol=0.7)
salvar("onibus_portas", portas_onibus(), vol=0.7)
# eliminação: baque e o vento levando o corpo
salvar("eliminado", mix(batida(0.35, 700, 70, 0.12), silencio(0.05) + [v * 0.5 for v in whoosh(0.5, 300, 900)]), vol=0.6)
salvar("rajada", whoosh(1.1, 250, 2200, 0.7), vol=0.6)


# ---- v1.5: retorno de combate e movimento (no fim: não mexe na semente dos sons antigos) ----
def vidro(dur=0.45):
    """Estilhaço cristalino: vários tons agudos inarmônicos decaindo + ruído brilhante."""
    n = int(TAXA * dur)
    r = ruido_filtrado(n, 9000)
    parciais = [(2350, 0.09), (3170, 0.07), (4020, 0.05), (5230, 0.04), (6610, 0.03)]
    out = []
    for i in range(n):
        t = i / TAXA
        s = sum(math.sin(2 * math.pi * f * t) * math.exp(-t / d) for f, d in parciais) * 0.35
        out.append(s + r[i] * 0.5 * env_exp(t, 0.001, 0.04))
    return out


salvar("escudo_quebrou", mix(vidro(), tom([900, 300], 0.18, 0.5, decai=0.06, onda="tri")), vol=0.6)
# eliminação: "ding" duplo subindo + estalo grave (claro e recompensador)
salvar("eliminou", mix(clique(180, 0.06, 0.8),
                        tom([880, 880], 0.12, 0.5, decai=0.07) + tom([1320, 1320], 0.32, 0.5, decai=0.12)), vol=0.6)
# deslize: chiado de tecido no chão
salvar("deslizar", [v * env_exp(i / TAXA, 0.02, 0.25) for i, v in enumerate(ruido_filtrado(int(TAXA * 0.6), 1800))], vol=0.45)


# ---- v1.8 (fase 3): granada, entrega aérea e corrente de vento ----
def explosao(dur=1.3):
    """Estouro grave: pancada de baixa frequência, estalo de ruído e um rolar que some."""
    n = int(TAXA * dur)
    r1 = ruido_filtrado(n, 2200)
    r2 = ruido_filtrado(n, 380)
    out = []
    for i in range(n):
        t = i / TAXA
        grave = math.sin(2 * math.pi * (70 - 35 * min(1.0, t / 0.4)) * t) * math.exp(-t / 0.22)
        out.append(grave * 1.1 + r1[i] * env_exp(t, 0.001, 0.07) * 0.9 + r2[i] * env_exp(t, 0.01, 0.45) * 1.2)
    return out


salvar("explosao", explosao(), vol=0.9)
salvar("granada_arremesso", mix(whoosh(0.28, 400, 1800, 0.6), clique(1600, 0.03, 0.5)), vol=0.55)
salvar("granada_quique", clique(420, 0.05, 0.7), vol=0.4)
salvar("entrega_chegando", mix(whoosh(1.6, 200, 900, 0.5), silencio(0.2) + tom([660, 880], 0.35, 0.3, decai=0.2)
                               + tom([880, 1175], 0.45, 0.3, decai=0.25)), vol=0.6)
salvar("entrega_pouso", mix(batida(0.4, 900, 60, 0.14), silencio(0.08) + tom([523, 784], 0.4, 0.3, decai=0.2)), vol=0.7)
salvar("corrente_vento", whoosh(1.0, 300, 3000, 0.8), vol=0.7)

