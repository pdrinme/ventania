"""Animações v2: geradas para CADA skin, com o esqueleto e o estilo dela.

Como funciona:
  - Um "controle" (dicionário de números) descreve a pose: quadril, coluna,
    braços (ângulos + cotovelo + punho + dedos) e pés (POSIÇÃO no chão + inclinação).
  - As pernas são resolvidas por IK de dois ossos: o pé fica onde foi posto. Nas
    passadas o pé de apoio anda para trás exatamente na velocidade do jogo, então
    o personagem não desliza. O quadril desce sozinho quando a perna não alcança.
  - Poses-chave são interpoladas por Catmull-Rom (cíclico nos loops) e cada parte
    do corpo chega com um atraso próprio (quadril lidera; cabeça, antebraço e mãos
    vêm depois): ação sobreposta, sem cara de robô.
  - O estilo da skin (postura, ginga, quique, balanço dos braços, peso) muda
    todas as animações; as variações de idle são próprias de cada skin.

Eixos (armadura, Blender): X = esquerda do personagem, Y = costas, Z = cima.
Ângulos em graus. Coluna: p = inclina para a frente, r = para a esquerda, y = gira
para a esquerda. Braço: ab = ângulo abaixo da horizontal (0 = T, 90 = para baixo),
sw = para a frente, tw = cotovelo para fora, el = dobra do cotovelo.
"""

import math

import numpy as np

FPS = 30
TRONCO = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"]


# ---------------------------------------------------------------- matemática
def rot(eixo, graus):
    e = np.asarray(eixo, float)
    e = e / np.linalg.norm(e)
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    x, y, z = e
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


RX = lambda g: rot((1, 0, 0), g)  # noqa: E731
RY = lambda g: rot((0, 1, 0), g)  # noqa: E731
RZ = lambda g: rot((0, 0, 1), g)  # noqa: E731


def _n(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def alinhar(a1, b1, a2, b2):
    """Rotação que leva o par (a1, b1) ao par (a2, b2) (a = direção principal)."""
    def base(a, b):
        a = _n(a)
        b = _n(b - a * np.dot(a, b))
        return np.stack([a, b, np.cross(a, b)], 1)
    return base(a2, b2) @ base(a1, b1).T


def quat(m):
    """Matriz 3x3 -> quaternion (w, x, y, z)."""
    t = np.trace(m)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s])
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    if i == 0:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        return np.array([(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s])
    if i == 1:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        return np.array([(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s])
    s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
    return np.array([(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s])


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- esqueleto
class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.nomes = [b.name for b in arm.data.bones]
        self.pai = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
        self.cab = {b.name: np.array(b.head_local) for b in arm.data.bones}
        self.cau = {b.name: np.array(b.tail_local) for b in arm.data.bones}
        self.M = {b.name: np.array(b.matrix_local.to_3x3()) for b in arm.data.bones}
        self.dir = {n: _n(self.cau[n] - self.cab[n]) for n in self.nomes}
        self.comp = {n: float(np.linalg.norm(self.cau[n] - self.cab[n])) for n in self.nomes}
        self.ordem = []
        vistos = set()

        def vis(n):
            if n in vistos:
                return
            if self.pai[n]:
                vis(self.pai[n])
            vistos.add(n)
            self.ordem.append(n)
        for n in self.nomes:
            vis(n)
        L = {}
        for s, lado in ((1, "Left"), (-1, "Right")):
            L[lado] = dict(
                coxa=self.comp[f"{lado}UpperLeg"], canela=self.comp[f"{lado}LowerLeg"],
                braco=self.comp[f"{lado}UpperArm"], ante=self.comp[f"{lado}LowerArm"])
        self.L = L
        # geometria do pé (repouso)
        self.pe = {}
        for lado in ("Left", "Right"):
            tor = self.cab[f"{lado}Foot"]
            bola = self.cab[f"{lado}Toes"]
            self.pe[lado] = dict(tornozelo=tor, bola=np.array([bola[0], bola[1], 0.0]),
                                 calcanhar=np.array([tor[0], tor[1] + 0.06, 0.0]))


# ---------------------------------------------------------------- pose
PADRAO_CTRL = {}


def _g(c, k, d=0.0):
    return c.get(k, d)


def resolver(rig, c, prof=0):
    """Controle -> (deltas locais D por osso, deslocamento do quadril)."""
    D = {n: np.eye(3) for n in rig.nomes}
    Dg = {}

    def spine(n, pre):
        return RZ(_g(c, pre + "y")) @ RY(_g(c, pre + "r")) @ RX(_g(c, pre + "p"))
    D["Hips"] = spine("Hips", "h")
    D["Spine"] = spine("Spine", "s")
    D["Chest"] = spine("Chest", "c")
    D["UpperChest"] = spine("UpperChest", "u")
    D["Neck"] = spine("Neck", "n")
    D["Head"] = spine("Head", "k")
    hips_off = np.array([_g(c, "tx"), _g(c, "ty"), _g(c, "tz")])

    for s, lado, L in ((1, "Left", "L_"), (-1, "Right", "R_")):
        # clavícula
        D[f"{lado}Shoulder"] = RZ(-s * _g(c, L + "clf")) @ RY(-s * _g(c, L + "cl"))
        # braço (no referencial de repouso do ombro)
        d0 = rig.dir[f"{lado}UpperArm"]
        a0 = _n(np.cross([0, 1, 0], d0))
        ab = _g(c, L + "ab", 75.0)
        sw = _g(c, L + "sw")
        Rs = RX(-sw) @ RZ(s * _g(c, L + "sz"))
        d = Rs @ np.array([s * math.cos(math.radians(ab)), 0, -math.sin(math.radians(ab))])
        a = _n(np.cross(Rs @ np.array([0, 1, 0]), d))
        a = rot(d, s * _g(c, L + "tw")) @ a
        dl = rot(a, _g(c, L + "el", 10.0)) @ d
        A = alinhar(d0, a0, d, a)
        B = alinhar(d0, a0, dl, a)
        D[f"{lado}UpperArm"] = A
        D[f"{lado}LowerArm"] = A.T @ B
        n0 = _n(np.cross(d0, a0))
        D[f"{lado}Hand"] = rot(a0, _g(c, L + "wf")) @ rot(n0, s * _g(c, L + "wd")) @ rot(d0, s * _g(c, L + "wt"))
        dedo = _g(c, L + "fi", 0.25)
        eixo = np.array([0, s, 0.0])
        for nm, k in (("Index", 0.85), ("Fingers", 1.0)):
            D[f"{lado}{nm}1"] = rot(eixo, 70 * dedo * k)
            D[f"{lado}{nm}2"] = rot(eixo, 80 * dedo * k)
        pol = _g(c, L + "th", dedo * 0.6)
        td = rig.dir[f"{lado}Thumb1"]
        teixo = _n(np.cross(td, [s * 0.4, 0, -1]))
        D[f"{lado}Thumb1"] = rot(teixo, 35 * pol)
        D[f"{lado}Thumb2"] = rot(teixo, 45 * pol)
        D[f"{lado}Toes"] = RX(-_g(c, L + "toe"))
    # FK do tronco (para achar as juntas do quadril)
    G = {}
    P = {}
    for n in rig.ordem:
        p = rig.pai[n]
        if p is None:
            G[n] = D[n]
            P[n] = rig.cab[n].copy()
            continue
        G[n] = G[p] @ D[n] if not n.endswith(("UpperLeg", "LowerLeg", "Foot", "Toes")) else None
        P[n] = None
    # posições do quadril em diante (só o que as pernas precisam)
    Gh = G["Root"] @ D["Hips"]
    Ph = rig.cab["Hips"] + hips_off
    for s, lado, L in ((1, "Left", "L_"), (-1, "Right", "R_")):
        quad = Ph + Gh @ (rig.cab[f"{lado}UpperLeg"] - rig.cab["Hips"])
        tor, piso_bola, piso_calc = _tornozelo(rig, lado, c, L)
        Lc, Ls = rig.L[lado]["coxa"], rig.L[lado]["canela"]
        alcance = (Lc + Ls) * 0.995
        v = tor - quad
        dist = np.linalg.norm(v)
        if dist > alcance:
            if _g(c, L + "livre") or prof > 6:
                tor = quad + v / dist * alcance
            else:
                # baixa o quadril até alcançar (corrige todos os ossos de cima)
                dz = _desce(quad, tor, alcance)
                hips_off[2] -= dz
                return resolver(rig, {**c, "tz": hips_off[2]}, prof + 1)
            v = tor - quad
            dist = alcance
        # joelho: plano definido pela frente do quadril girada + abertura
        frente = RZ(_g(c, "hy") + _g(c, L + "yaw")) @ np.array([0, -1, 0.0])
        eixo_perna = _n(v)
        polo = rot(eixo_perna, -s * _g(c, L + "kn", 4.0)) @ (frente - eixo_perna * np.dot(frente, eixo_perna))
        polo = _n(polo)
        cosA = np.clip((Lc * Lc + dist * dist - Ls * Ls) / (2 * Lc * dist), -1, 1)
        ang = math.acos(cosA)
        dcoxa = math.cos(ang) * eixo_perna + math.sin(ang) * polo
        joelho = quad + dcoxa * Lc
        dcan = _n(tor - joelho)
        cr = np.cross(dcoxa, dcan)
        eixo_dobra = _n(cr) if np.linalg.norm(cr) > 1e-4 else _n(np.cross(polo, eixo_perna))
        d0 = rig.dir[f"{lado}UpperLeg"]
        a0 = _n(np.cross([0, -1, 0], d0))
        Gc = alinhar(d0, a0, dcoxa, eixo_dobra)
        Gs = alinhar(rig.dir[f"{lado}LowerLeg"], a0, dcan, eixo_dobra)
        D[f"{lado}UpperLeg"] = Gh.T @ Gc
        D[f"{lado}LowerLeg"] = Gc.T @ Gs
        # pé: gira com a inclinação e o rumo
        Gp = RZ(_g(c, L + "yaw") + _g(c, "pe_yaw")) @ RX(-_g(c, L + "fp")) @ rot([0, 1, 0], -s * _g(c, L + "fr"))
        D[f"{lado}Foot"] = Gs.T @ Gp
    return D, hips_off


def _desce(quad, tor, alcance):
    dxy = math.hypot(tor[0] - quad[0], tor[1] - quad[1])
    if dxy >= alcance:
        return quad[2] - tor[2]
    zmax = tor[2] + math.sqrt(alcance * alcance - dxy * dxy)
    return max(0.0, quad[2] - zmax) + 1e-4


def _tornozelo(rig, lado, c, L):
    """Tornozelo a partir do controle do pé: (fx, fy) = onde fica o tornozelo com o
    pé plano, fz = altura do pé; fp > 0 levanta a ponta (gira no calcanhar), fp < 0
    levanta o calcanhar (gira na bola)."""
    G = rig.pe[lado]
    t0 = G["tornozelo"]
    base = np.array([_g(c, L + "fx", t0[0]), _g(c, L + "fy", t0[1]), _g(c, L + "fz")])
    plano = np.array([base[0], base[1], t0[2] + base[2]])
    fp = _g(c, L + "fp")
    if abs(fp) < 1e-6:
        return plano, None, None
    yaw = RZ(_g(c, L + "yaw") + _g(c, "pe_yaw"))
    piv_rest = G["calcanhar"] if fp > 0 else G["bola"]
    piv = base + yaw @ (piv_rest - np.array([t0[0], t0[1], 0.0]))
    R = yaw @ RX(-fp) @ yaw.T
    return piv + R @ (plano - piv), None, None


# ---------------------------------------------------------------- curvas
def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def curva(chaves, t, loop):
    """chaves: [(t, valor)] com t em 0..1 crescente. Catmull-Rom."""
    ts = [k[0] for k in chaves]
    vs = [k[1] for k in chaves]
    n = len(chaves)
    if loop:
        t = t % 1.0
        ts_e = [ts[-1] - 1.0] + ts + [ts[0] + 1.0, ts[1] + 1.0 if n > 1 else ts[0] + 1.0]
        vs_e = [vs[-1]] + vs + [vs[0], vs[1] if n > 1 else vs[0]]
    else:
        t = min(max(t, 0.0), 1.0)
        ts_e = [ts[0] - 1e-3] + ts + [ts[-1] + 1e-3]
        vs_e = [vs[0]] + vs + [vs[-1]]
        ts_e.append(ts_e[-1] + 1e-3)
        vs_e.append(vs[-1])
    for i in range(1, len(ts_e) - 2):
        if ts_e[i] <= t <= ts_e[i + 1]:
            u = (t - ts_e[i]) / max(1e-9, ts_e[i + 1] - ts_e[i])
            return _catmull(vs_e[i - 1], vs_e[i], vs_e[i + 1], vs_e[i + 2], u)
    return vs[-1] if not loop else vs[0]


# atraso de cada controle (fração da duração): a ponta da cadeia chega depois
ATRASO = {"h": 0.0, "s": 0.012, "c": 0.024, "u": 0.03, "n": 0.05, "k": 0.065,
          "cl": 0.03, "clf": 0.03, "ab": 0.035, "sw": 0.035, "sz": 0.035, "tw": 0.04, "el": 0.06,
          "wf": 0.085, "wd": 0.085, "wt": 0.08, "fi": 0.1, "th": 0.1}


def _atraso(k):
    if k.startswith(("L_", "R_")):
        return ATRASO.get(k[2:], 0.0)
    if k[:1] in "hscunk" and len(k) == 2:
        return ATRASO.get(k[0], 0.0)
    return 0.0


def poses(chaves, loop=True, atrasos=True, escala_atraso=1.0):
    """chaves: [(t, ctrl)] -> função t -> ctrl interpolado com atrasos."""
    nomes = set()
    for _, c in chaves:
        nomes |= set(c)

    def f(t):
        out = {}
        for k in nomes:
            # quem não aparece numa chave herda o valor da chave anterior (ou da base)
            ck = []
            ult = None
            for tk, c in chaves:
                if k in c:
                    ult = c[k]
                ck.append((tk, ult))
            prim = next(v for _, v in ck if v is not None)
            ck = [(tk, v if v is not None else prim) for tk, v in ck]
            atr = _atraso(k) * escala_atraso if atrasos else 0.0
            out[k] = curva(ck, t - atr, loop)
        return out
    return f


def mistura(a, b, k):
    out = dict(a)
    for kk, v in b.items():
        out[kk] = a.get(kk, v) * (1 - k) + v * k
    return out


def soma(*cs):
    out = {}
    for c in cs:
        for k, v in c.items():
            out[k] = out.get(k, 0.0) + v
    return out


# ---------------------------------------------------------------- estilo
ESTILO_PADRAO = dict(
    inclina=2.0,        # tronco para a frente
    cabeca=0.0,         # cabeça para a frente (+) / para trás (-)
    ombros=0.0,         # clavícula para cima (+, ombros encolhidos) / baixo
    bracos=0.0,         # quanto os braços ficam abertos (graus a menos de "ab")
    cotovelo=0.0,       # dobra extra dos cotovelos
    base=0.0,           # pés mais afastados (m)
    pe_fora=7.0,        # pontas dos pés para fora (graus)
    joelho=4.0,         # joelhos para fora
    quique=1.0,         # sobe e desce na passada
    ginga=1.0,          # rebolado/giro do quadril
    balanco=1.0,        # balanço dos braços
    peso=1.0,           # personagens pesados amortecem mais
    energia=1.0,        # idle mais agitado
    passo=1.0,          # cadência (>1 = passos mais rápidos e curtos)
    variacoes=("olhar_volta", "alongar"),
)


def _e(est, k):
    return est.get(k, ESTILO_PADRAO[k])


def de_pe(rig, est, agach=0.0):
    """Pose base em pé (o idle começa dela)."""
    qx = rig.cab["LeftUpperLeg"][0]
    b = _e(est, "base")
    pf = _e(est, "pe_fora")
    ab = 78 - _e(est, "bracos")
    c = {
        "tz": -0.012 - agach, "hp": 0.0,
        "sp": _e(est, "inclina") * 0.4, "cp": _e(est, "inclina") * 0.6, "up": 0.0,
        "np": _e(est, "cabeca") * 0.4, "kp": -_e(est, "inclina") * 0.8 + _e(est, "cabeca") * 0.6,
        "L_fx": qx + 0.015 + b, "R_fx": -qx - 0.015 - b, "L_fy": 0.0, "R_fy": 0.0,
        "L_yaw": pf, "R_yaw": -pf, "L_kn": _e(est, "joelho"), "R_kn": _e(est, "joelho"),
    }
    for L in ("L_", "R_"):
        c.update({L + "ab": ab, L + "sw": 6.0, L + "el": 16 + _e(est, "cotovelo"), L + "cl": _e(est, "ombros"),
                  L + "wf": 8.0, L + "fi": 0.32, L + "tw": 0.0})
    return c


# ---------------------------------------------------------------- clipes
def idle(rig, est):
    """4 s: respira (3x), transfere o peso de uma perna para a outra, olha em volta
    devagar; braços soltos com balanço atrasado; dedos mexem um pouco."""
    b = de_pe(rig, est)
    en = _e(est, "energia")

    def f(t):
        w = t * 2 * math.pi
        resp = math.sin(w * 3)
        peso = math.sin(w)
        olhar = math.sin(w + 0.7) * 0.7 + math.sin(w * 2 + 2.0) * 0.3
        c = dict(b)
        c["tx"] = 0.018 * peso * en
        c["tz"] = b["tz"] - 0.006 * abs(peso) + 0.003 * resp
        c["hr"] = -3.0 * peso * en
        c["hy"] = 2.0 * math.sin(w + 1.2) * en
        c["sr"] = 1.6 * peso * en
        c["cr"] = 1.2 * peso * en
        c["cp"] = b["cp"] + 1.4 * resp
        c["up"] = -1.2 * resp
        c["ky"] = 14.0 * olhar * en
        c["kr"] = -2.0 * peso + 2.0 * math.sin(w * 2)
        c["kp"] = b["kp"] + 2.0 * math.sin(w * 2 + 0.4)
        c["ny"] = 5.0 * olhar * en
        # a perna que recebe o peso estica; a outra dobra e o pé vira um pouco
        c["L_fp"] = 0.0
        c["L_yaw"] = b["L_yaw"] + 2.0 * max(0.0, peso)
        c["R_yaw"] = b["R_yaw"] - 2.0 * max(0.0, -peso)
        for s, L in ((1, "L_"), (-1, "R_")):
            c[L + "sw"] = b[L + "sw"] + 2.0 * math.sin(w - 0.6 + s * 0.3) * en
            c[L + "ab"] = b[L + "ab"] - 1.5 * resp + 2.0 * s * peso
            c[L + "el"] = b[L + "el"] + 3.0 * math.sin(w * 2 - 0.9 + s)
            c[L + "fi"] = b[L + "fi"] + 0.08 * math.sin(w * 4 + s * 1.3)
            c[L + "cl"] = b[L + "cl"] + 1.5 * resp
        return c
    return f


def passada(rig, est, v, T, beta, perna_alta=0.12, inclina=4.0, braco=22.0, cotovelo=20.0, bob=0.03, voo=0.0,
            agach=0.0, giro=8.0, centro=0.04, salto_pe=1.0, corrida=0.0):
    """Ciclo de locomoção com pés plantados. v em m/s, T em s, beta = fração de apoio.
    O pé esquerdo toca o chão em t=0, o direito em t=0,5."""
    b = de_pe(rig, est, agach)
    qx = rig.cab["LeftUpperLeg"][0]
    L = v * T * beta              # quanto o pé de apoio anda para trás
    q = _e(est, "quique")
    g = _e(est, "ginga")
    bl = _e(est, "balanco")
    base_x = qx * 0.7 + _e(est, "base") * 0.5

    def pe(fase, s):
        """fase 0..1 a partir do toque desse pé."""
        if fase < beta:
            u = fase / beta
            y = -L * 0.5 + centro + L * u
            # calcanhar -> plano -> calcanhar sobe e gira na bola
            fp = 14.0 * (1 - ease(u / 0.18)) if u < 0.18 else 0.0
            if u > 0.62:
                fp = -32.0 * salto_pe * ease((u - 0.62) / 0.38)
            toe = -fp if fp < 0 else 0.0
            return dict(fx=s * base_x, fy=y, fz=0.0, fp=fp, toe=toe, livre=0.0)
        u = (fase - beta) / (1 - beta)
        y0, y1 = L * 0.5 + centro, -L * 0.5 + centro
        if corrida > 0:
            # corrida: o calcanhar sobe para o bumbum (perna dobra embaixo do corpo),
            # o joelho puxa para a frente alto e a perna estica para tocar o chão
            ky = [(0.0, y0), (0.35, y0 - 0.35 * (y0 - y1)), (0.72, y1 - 0.07), (1.0, y1)]
            kz = [(0.0, 0.0), (0.33, perna_alta), (0.72, perna_alta * 0.42), (1.0, 0.0)]
            y = curva(ky, u, False)
            z = max(0.0, curva(kz, u, False))
        else:
            e_ = ease(u)
            y = y0 - (y0 - y1) * e_
            z = perna_alta * math.sin(math.pi * min(1.0, u * 1.05)) ** 0.8
        fp = -32.0 * salto_pe * (1 - ease(u / 0.35)) + 18.0 * ease((u - 0.55) / 0.45)
        toe = 18.0 * (1 - ease(u / 0.4))
        return dict(fx=s * base_x * (1 - 0.15 * math.sin(math.pi * u)), fy=y, fz=z, fp=fp, toe=toe, livre=1.0)

    def f(t):
        c = dict(b)
        w = t * 2 * math.pi
        for s, Lp, off in ((1, "L_", 0.0), (-1, "R_", 0.5)):
            p = pe((t - off) % 1.0, s)
            for k, val in p.items():
                c[Lp + k] = val
        # quadril: desce no apoio (2x por ciclo), sobe na passagem/voo
        dois = math.cos(2 * w)
        c["tz"] = b["tz"] - bob * q * (0.5 + 0.5 * dois) + voo * max(0.0, -dois) - agach * 0.0
        c["tz"] = b["tz"] - bob * q * max(0.0, math.cos(2 * (w - 0.35))) + voo * max(0.0, math.sin(2 * w - 1.4))
        c["tx"] = 0.018 * g * math.sin(w)
        c["hr"] = -3.5 * g * math.sin(w)
        c["hy"] = -giro * g * math.cos(w)          # quadril gira com a perna que vai à frente
        c["hp"] = inclina * 0.3
        c["sp"] = b["sp"] + inclina * 0.4
        c["cp"] = b["cp"] + inclina * 0.5 + 1.5 * q * math.cos(2 * w)
        c["sy"] = giro * 0.5 * g * math.cos(w)
        c["cy"] = giro * 0.9 * g * math.cos(w - 0.25)    # tronco contra o quadril
        c["sr"] = 2.0 * g * math.sin(w)
        c["kp"] = b["kp"] - inclina * 0.6 + 1.5 * math.cos(2 * w - 0.6)
        c["ky"] = -giro * 0.6 * g * math.cos(w - 0.4)    # a cabeça estabiliza
        c["kr"] = 2.0 * g * math.sin(w - 0.5)
        for s, Lp in ((1, "L_"), (-1, "R_")):
            # braço contrário à perna do mesmo lado, chegando um pouco depois
            fase_b = math.cos(w - 0.55) * (-s)
            c[Lp + "sw"] = 6.0 + braco * bl * fase_b * (-1)
            c[Lp + "sw"] = 6.0 - braco * bl * math.cos(w - 0.5) * s
            c[Lp + "el"] = cotovelo + _e(est, "cotovelo") + cotovelo * 0.5 * max(0.0, -math.cos(w - 0.7) * s)
            c[Lp + "ab"] = b[Lp + "ab"] - 2.0 * abs(math.cos(w))
            c[Lp + "fi"] = 0.35 + 0.25 * min(1.0, cotovelo / 80.0)
            c[Lp + "wf"] = 10.0 + 6.0 * math.cos(w - 1.1) * s
        return c
    return f


def agachado(rig, est):
    b = de_pe(rig, est, 0.0)

    def f(t):
        w = t * 2 * math.pi
        resp = math.sin(w * 2)
        c = dict(b)
        c.update({"tz": -0.36, "hy": 0.0, "hp": 18.0, "sp": 10.0 + resp, "cp": 6.0 - resp * 0.8, "up": 2.0,
                  "np": -10.0, "kp": -18.0 + 2 * math.sin(w), "ky": 10.0 * math.sin(w + 0.4), "tx": 0.012 * math.sin(w)})
        qx = rig.cab["LeftUpperLeg"][0]
        c.update({"L_fx": qx + 0.06, "R_fx": -qx - 0.06, "L_fy": -0.12, "R_fy": 0.1, "L_fp": 0.0, "R_fp": -18.0,
                  "R_toe": 18.0, "L_kn": 14.0, "R_kn": 10.0})
        for s, L in ((1, "L_"), (-1, "R_")):
            c.update({L + "ab": 70.0, L + "sw": 30.0, L + "el": 55.0, L + "fi": 0.45, L + "tw": 10.0})
        return c
    return f


def pular(rig, est):
    """0,5 s: impulso (pernas esticam, braços sobem) e recolhe no ápice."""
    b = de_pe(rig, est)
    qx = rig.cab["LeftUpperLeg"][0]
    k0 = dict(b, tz=-0.1, hp=12, sp=10, cp=6, kp=-10, L_fp=0, R_fp=0, L_ab=80, R_ab=80, L_sw=-25, R_sw=-25, L_el=30, R_el=30)
    k1 = dict(b, tz=0.04, hp=-4, sp=-4, cp=-6, kp=6, L_fp=-38, R_fp=-38, L_toe=30, R_toe=30, L_fy=0.06, R_fy=0.03,
              L_ab=72, R_ab=74, L_sw=58, R_sw=48, L_el=28, R_el=24, L_livre=1, R_livre=1, L_fz=0.02, R_fz=0.0)
    k2 = dict(b, tz=0.0, hp=4, sp=6, cp=4, kp=-6, L_fx=qx + 0.03, R_fx=-qx - 0.03, L_fy=-0.18, R_fy=0.08,
              L_fz=0.34, R_fz=0.2, L_fp=10, R_fp=-20, L_livre=1, R_livre=1, L_ab=62, R_ab=66, L_sw=55, R_sw=35,
              L_el=55, R_el=45, L_fi=0.6, R_fi=0.6)
    return poses([(0.0, k0), (0.3, k1), (1.0, k2)], loop=False)


def queda(rig, est):
    b = de_pe(rig, est)
    qx = rig.cab["LeftUpperLeg"][0]

    def f(t):
        w = t * 2 * math.pi
        o = math.sin(w)
        c = dict(b)
        c.update({"tz": 0.0, "hp": -2, "sp": 3, "cp": -4 + o, "kp": 8, "L_livre": 1, "R_livre": 1,
                  "L_fx": qx + 0.05, "R_fx": -qx - 0.05, "L_fy": -0.14 + 0.04 * o, "R_fy": 0.06 - 0.04 * o,
                  "L_fz": 0.26 + 0.03 * o, "R_fz": 0.18 - 0.03 * o, "L_fp": 12, "R_fp": -10,
                  "L_ab": 28 + 6 * o, "R_ab": 32 - 6 * o, "L_sw": 20, "R_sw": 12, "L_el": 40 + 8 * o, "R_el": 40 - 8 * o,
                  "L_fi": 0.15, "R_fi": 0.15})
        return c
    return f


def aterrissar(rig, est):
    """0,5 s: amortece (desce rápido) e volta à pose de pé."""
    b = de_pe(rig, est)
    pz = _e(est, "peso")
    k_baixo = dict(b, tz=-0.2 * pz, hp=16, sp=12, cp=8, kp=-16, L_kn=10, R_kn=10, L_ab=60, R_ab=60, L_sw=25, R_sw=25,
                   L_el=40, R_el=40)
    k_sobe = dict(b, tz=0.005, hp=-2, sp=-1, cp=-2, kp=2)
    return poses([(0.0, dict(k_baixo, tz=-0.08)), (0.2, k_baixo), (0.62, k_sobe), (1.0, b)], loop=False)


def eliminado(rig, est):
    """1,6 s: tranco para trás, gira, cai de joelhos e tomba de frente (fica no chão)."""
    b = de_pe(rig, est)
    qx = rig.cab["LeftUpperLeg"][0]
    z0 = rig.cab["Hips"][2]
    k0 = dict(b)
    k1 = dict(b, tz=-0.02, hp=-10, sp=-12, cp=-14, kp=20, hy=20, cy=15, L_ab=30, R_ab=40, L_sw=-20, R_sw=10,
              L_el=30, R_el=50, L_fy=-0.05, R_fy=0.12, R_fp=-20, L_fi=0.1, R_fi=0.1)
    k2 = dict(b, tz=-0.28, hp=14, sp=10, cp=8, kp=10, hy=45, cy=10, L_fx=qx + 0.05, R_fx=-qx - 0.05,
              L_fy=0.25, R_fy=0.32, L_fz=0.0, R_fz=0.0, L_fp=-60, R_fp=-60, L_toe=50, R_toe=50, L_livre=1, R_livre=1,
              L_ab=70, R_ab=70, L_sw=10, R_sw=10, L_el=40, R_el=40)
    # joelhos no chão: quadril baixo
    k3 = dict(k2, tz=-(z0 - 0.52), hp=24, sp=16, kp=20, L_fy=0.48, R_fy=0.5, L_fz=0.05, R_fz=0.05, L_fp=-80, R_fp=-80,
              L_sw=30, R_sw=25, L_el=25, R_el=25)
    # tombando de frente
    k4 = dict(k3, tz=-(z0 - 0.2), hy=45, hp=80, sp=12, cp=6, kp=-30, tx=0.0, hyw=0, L_fy=0.62, R_fy=0.64,
              L_fz=0.04, R_fz=0.08, L_fp=-90, R_fp=-90, L_ab=85, R_ab=70, L_sw=60, R_sw=100, L_el=20, R_el=60,
              L_fi=0.3, R_fi=0.3)
    k5 = dict(k4, tz=-(z0 - 0.14), hp=88, kp=-38, L_sw=80, R_sw=120, L_el=10, R_el=40)
    k2["hy"] = 30
    return poses([(0.0, k0), (0.12, k1), (0.38, k2), (0.55, k3), (0.8, k4), (1.0, k5)], loop=False)


def reacao_tiro(rig, est):
    z = {}
    k = {"sp": -2.0, "cp": -4.0, "up": -2.0, "kp": 2.0}
    return poses([(0.0, z), (0.25, k), (1.0, {"sp": 0.0, "cp": 0.0, "up": 0.0, "kp": 0.0})], loop=False, atrasos=False)


def reacao_recarga(rig, est):
    zero = {"sp": 0.0, "cp": 0.0, "up": 0.0, "kp": 0.0, "ky": 0.0, "cy": 0.0, "np": 0.0}
    a = {"sp": 3.0, "cp": 5.0, "up": 2.0, "kp": 14.0, "np": 6.0, "ky": 8.0, "cy": 6.0}
    bb = {"sp": 2.0, "cp": 3.0, "up": 1.0, "kp": 10.0, "np": 4.0, "ky": -4.0, "cy": 2.0}
    return poses([(0.0, zero), (0.25, a), (0.65, bb), (1.0, zero)], loop=False)


def reacao_equipar(rig, est):
    zero = {"sy": 0.0, "cy": 0.0, "cp": 0.0, "ky": 0.0}
    g = {"sy": -4.0, "cy": -9.0, "cp": 3.0, "ky": 6.0}
    return poses([(0.0, zero), (0.4, g), (1.0, zero)], loop=False)


def acenar(rig, est):
    b = idle(rig, est)(0.0)
    k = [(0.0, b)]
    for i, (tt, bal) in enumerate(((0.15, 0), (0.28, 25), (0.41, -15), (0.54, 25), (0.67, -15), (0.8, 0))):
        k.append((tt, dict(b, R_ab=-55, R_sw=20, R_el=60 + bal, R_wd=bal * 0.3, R_fi=0.05, ky=-8, kr=-6, cr=4,
                           tx=0.015, hr=-3)))
    k.append((1.0, b))
    return poses(k, loop=False)


# --- entrada na partida
def preparar(rig, est):
    b = de_pe(rig, est)

    def f(t):
        w = t * 2 * math.pi
        r = math.sin(w * 2)
        c = dict(b)
        c.update({"tz": -0.2 - 0.01 * r, "hp": 10, "sp": 10 + r, "cp": 6 - r, "np": -6, "kp": -10, "ky": 8 * math.sin(w),
                  "L_fy": -0.14, "R_fy": 0.1, "R_fp": -16, "R_toe": 16, "L_kn": 10, "R_kn": 8,
                  "L_ab": 70, "L_sw": 30, "L_el": 45, "R_ab": -30, "R_sw": 30, "R_el": 70, "R_fi": 0.6})
        return c
    return f


def saltar(rig, est):
    b = de_pe(rig, est)
    qx = rig.cab["LeftUpperLeg"][0]
    k0 = dict(b, tz=-0.18, hp=14, sp=12, cp=8, kp=-12, L_ab=75, R_ab=75, L_sw=-30, R_sw=-30, L_el=30, R_el=30)
    k1 = dict(b, tz=0.0, hp=-14, sp=-10, cp=-10, kp=-14, L_fp=-30, R_fp=-30, L_livre=1, R_livre=1, L_fz=0.1, R_fz=0.12,
              L_fy=0.12, R_fy=0.16, L_fx=qx + 0.12, R_fx=-qx - 0.12, L_ab=-10, R_ab=-10, L_sw=20, R_sw=20, L_el=20, R_el=20,
              L_fi=0.05, R_fi=0.05)
    return poses([(0.0, k0), (0.5, k1), (1.0, k1)], loop=False)


def queda_livre(rig, est):
    """Braços e pernas abertos, arqueado (o corpo é deitado pela Godot)."""
    qx = rig.cab["LeftUpperLeg"][0]
    b = de_pe(rig, est)

    def f(t):
        w = t * 2 * math.pi
        o, o2 = math.sin(w), math.sin(2 * w + 0.7)
        c = dict(b)
        c.update({"tz": 0.0, "hp": -10, "sp": -12 + 2 * o2, "cp": -10, "np": -12, "kp": -22 + 3 * o2, "ky": 6 * o,
                  "L_livre": 1, "R_livre": 1, "L_fx": qx + 0.26, "R_fx": -qx - 0.26, "L_fy": 0.28 + 0.03 * o2,
                  "R_fy": 0.28 - 0.03 * o2, "L_fz": 0.3, "R_fz": 0.3, "L_fp": -20, "R_fp": -20,
                  "L_ab": -5 + 6 * o, "R_ab": -5 - 6 * o, "L_sw": 25, "R_sw": 25, "L_el": 45 + 8 * o2, "R_el": 45 - 8 * o2,
                  "L_fi": 0.1, "R_fi": 0.1, "L_tw": 40, "R_tw": 40})
        return c
    return f


def mergulho(rig, est):
    qx = rig.cab["LeftUpperLeg"][0]
    b = de_pe(rig, est)

    def f(t):
        o = math.sin(t * 4 * math.pi)
        c = dict(b)
        c.update({"tz": 0.0, "sp": -4, "cp": -6, "np": -22, "kp": -30 + 2 * o, "L_livre": 1, "R_livre": 1,
                  "L_fx": qx - 0.02, "R_fx": -qx + 0.02, "L_fy": 0.1 + 0.02 * o, "R_fy": 0.1 - 0.02 * o, "L_fz": 0.1,
                  "R_fz": 0.1, "L_fp": -50, "R_fp": -50, "L_ab": 82, "R_ab": 82, "L_sw": -28 + 2 * o, "R_sw": -28 - 2 * o,
                  "L_el": 6, "R_el": 6, "L_fi": 0.05, "R_fi": 0.05})
        return c
    return f


def planador(rig, est):
    qx = rig.cab["LeftUpperLeg"][0]
    b = de_pe(rig, est)

    def f(t):
        w = t * 2 * math.pi
        s = math.sin(w)
        c = dict(b)
        c.update({"tz": 0.0, "sp": 2, "cp": -4, "np": -6, "kp": -8, "ky": 6 * math.sin(w + 1),
                  "L_livre": 1, "R_livre": 1, "L_fy": -0.06 + 0.1 * s, "R_fy": 0.02 - 0.1 * s, "L_fz": 0.12 + 0.04 * max(0, s),
                  "R_fz": 0.1 + 0.04 * max(0, -s), "L_fp": -25, "R_fp": -25,
                  "L_ab": -62, "R_ab": -62, "L_sw": 10, "R_sw": 10, "L_el": 28, "R_el": 28, "L_fi": 0.85, "R_fi": 0.85})
        return c
    return f


def planador_abrir(rig, est):
    a, b = queda_livre(rig, est)(0.0), planador(rig, est)(0.0)
    return poses([(0.0, a), (1.0, b)], loop=False)


def aterrissar_pesado(rig, est):
    b = de_pe(rig, est)
    qx = rig.cab["LeftUpperLeg"][0]
    k1 = dict(b, tz=-0.42, hp=20, sp=18, cp=10, kp=-20, L_fy=-0.18, R_fy=0.16, R_fp=-30, R_toe=30, L_kn=12, R_kn=12,
              L_ab=86, L_sw=50, L_el=8, R_ab=40, R_sw=-20, R_el=40, L_fi=0.05)
    return poses([(0.0, dict(k1, tz=-0.2)), (0.22, k1), (0.6, dict(k1, tz=-0.15, hp=8, sp=6, kp=-6)), (1.0, b)], loop=False)


def maos_fechadas(rig, est):
    b = de_pe(rig, est)
    return lambda t: dict(b, L_fi=1.0, R_fi=1.0, L_th=0.8, R_th=0.8)


# --- variações de idle (próprias de cada skin)
def _variacao(rig, est, nome):
    b = idle(rig, est)(0.0)
    V = {
        "olhar_volta": [(0.25, dict(b, ky=55, ny=20, cy=10, hy=4)), (0.55, dict(b, ky=-50, ny=-18, cy=-10, hy=-4)),
                        (0.8, dict(b, ky=-10))],
        "alongar": [(0.2, dict(b, L_ab=-70, R_ab=-70, L_sw=10, R_sw=10, L_el=60, R_el=60, cp=-8, up=-6, kp=10, tz=0.02,
                               L_fp=-12, R_fp=-12, L_toe=12, R_toe=12, L_fi=0.0, R_fi=0.0)),
                    (0.45, dict(b, L_ab=-75, R_ab=-75, L_sw=5, R_sw=5, L_el=40, R_el=40, cr=12, sr=8, kp=6, tz=0.02,
                                L_fp=-14, R_fp=-14, L_toe=14, R_toe=14)),
                    (0.65, dict(b, L_ab=-75, R_ab=-75, L_el=40, R_el=40, cr=-12, sr=-8, kp=6)),
                    (0.85, dict(b, L_ab=60, R_ab=60))],
        "relogio": [(0.2, dict(b, L_ab=60, L_sw=60, L_el=110, L_wt=-40, L_tw=20, kp=24, ky=10, cp=4)),
                    (0.6, dict(b, L_ab=60, L_sw=62, L_el=112, L_wt=-40, L_tw=20, kp=26, ky=12, cp=5, R_fi=0.5)),
                    (0.8, dict(b, ky=-20, kp=0))],
        "pulinhos": [(0.15, dict(b, tz=-0.05, L_el=50, R_el=50)), (0.25, dict(b, tz=0.03, L_fp=-30, R_fp=-30, L_toe=30, R_toe=30)),
                     (0.35, dict(b, tz=-0.05)), (0.45, dict(b, tz=0.03, L_fp=-30, R_fp=-30, L_toe=30, R_toe=30)),
                     (0.55, dict(b, tz=-0.04)), (0.7, dict(b, sy=10, cy=15, L_sw=40, R_sw=-30)),
                     (0.85, dict(b, sy=-10, cy=-15, L_sw=-30, R_sw=40))],
        "bater_peito": [(0.25, dict(b, R_ab=40, R_sw=70, R_el=120, R_tw=30, cp=-6, kp=-8, R_fi=1.0)),
                        (0.35, dict(b, R_ab=45, R_sw=62, R_el=128, R_tw=30, cp=-2, R_fi=1.0)),
                        (0.45, dict(b, R_ab=40, R_sw=70, R_el=120, R_tw=30, cp=-6, R_fi=1.0)),
                        (0.55, dict(b, R_ab=45, R_sw=62, R_el=128, R_tw=30, cp=-2, R_fi=1.0)),
                        (0.75, dict(b, cp=-6, kp=-10, L_ab=70, R_ab=70))],
        "cocar_cabeca": [(0.25, dict(b, R_ab=-40, R_sw=50, R_el=120, R_tw=10, kr=-12, ky=-10, R_fi=0.5)),
                         (0.4, dict(b, R_ab=-35, R_sw=52, R_el=125, R_wf=20, kr=-12, R_fi=0.6)),
                         (0.55, dict(b, R_ab=-40, R_sw=50, R_el=118, R_wf=-10, kr=-14, R_fi=0.5)),
                         (0.7, dict(b, R_ab=-35, R_sw=52, R_el=125, kr=-12)), (0.85, dict(b))],
        "luneta": [(0.25, dict(b, R_ab=10, R_sw=75, R_el=100, R_tw=-20, L_ab=20, L_sw=70, L_el=95, L_tw=-10,
                               kp=-6, ky=-5, R_fi=0.9, L_fi=0.9, cp=-4)),
                   (0.45, dict(b, R_ab=10, R_sw=78, R_el=100, R_tw=-20, L_ab=20, L_sw=72, L_el=95, L_tw=-10,
                               kp=-8, ky=-30, cy=-12, R_fi=0.9, L_fi=0.9)),
                   (0.7, dict(b, R_ab=10, R_sw=78, R_el=100, R_tw=-20, L_ab=20, L_sw=72, L_el=95, L_tw=-10,
                              kp=-8, ky=30, cy=12, R_fi=0.9, L_fi=0.9)),
                   (0.85, dict(b))],
        "recalibrar": [(0.1, dict(b, ky=25, kr=10)), (0.18, dict(b, ky=-25, kr=-10)), (0.26, dict(b, ky=15, kp=-15)),
                       (0.34, dict(b, kp=20, L_ab=10, R_ab=10, L_el=0, R_el=0)),
                       (0.5, dict(b, kp=20, L_ab=10, R_ab=10, L_sw=0, R_sw=0, L_el=5, R_el=5, cy=40)),
                       (0.62, dict(b, kp=20, L_ab=10, R_ab=10, L_el=5, R_el=5, cy=-40)), (0.8, dict(b, kp=-6))],
        "olhar_ceu": [(0.25, dict(b, kp=-35, np=-15, cp=-6, R_ab=-50, R_sw=70, R_el=10, R_fi=0.0, R_tw=-30)),
                      (0.55, dict(b, kp=-38, np=-16, cp=-6, ky=-15, R_ab=-55, R_sw=70, R_el=10, R_fi=0.0, R_tw=-30)),
                      (0.8, dict(b, kp=-10))],
        "cheirar_flor": [(0.25, dict(b, R_ab=40, R_sw=70, R_el=110, R_tw=-10, R_fi=0.8, kp=18, cp=6)),
                         (0.45, dict(b, R_ab=40, R_sw=72, R_el=118, R_tw=-10, R_fi=0.8, kp=12, cp=-4, up=-6, tz=0.01)),
                         (0.65, dict(b, R_ab=40, R_sw=70, R_el=110, R_fi=0.8, kp=-8, cp=-8, kr=10)),
                         (0.85, dict(b))],
        "ajustar_capacete": [(0.25, dict(b, L_ab=-45, L_sw=40, L_el=110, R_ab=-45, R_sw=40, R_el=110, kp=6, L_fi=0.7, R_fi=0.7)),
                             (0.45, dict(b, L_ab=-48, L_sw=40, L_el=112, R_ab=-48, R_sw=40, R_el=112, kp=6, kr=8, L_fi=0.8, R_fi=0.8)),
                             (0.6, dict(b, L_ab=-48, L_sw=40, L_el=112, R_ab=-48, R_sw=40, R_el=112, kp=6, kr=-8, L_fi=0.8, R_fi=0.8)),
                             (0.85, dict(b))],
    }
    k = [(0.0, b)] + V[nome] + [(1.0, b)]
    return poses(k, loop=False)


# ---------------------------------------------------------------- gravação
CLIPES = [
    # nome, função, duração (s) ou None (locomoção), loop
    ("idle-loop", lambda r, e: idle(r, e), 4.0, True),
    ("caminhar-loop", lambda r, e: passada(r, e, 1.8, 0.92 / _e(e, "passo"), 0.6, perna_alta=0.09, inclina=3, braco=16,
                                           cotovelo=16, bob=0.02, giro=7, centro=0.03), 0.92, True),
    ("andar-loop", lambda r, e: passada(r, e, 4.5, 0.66 / _e(e, "passo"), 0.27, perna_alta=0.34, inclina=16, braco=36,
                                        cotovelo=75, bob=0.03, voo=0.035, giro=10, centro=0.09, corrida=1.0), 0.66, True),
    ("correr-loop", lambda r, e: passada(r, e, 6.5, 0.56 / _e(e, "passo"), 0.22, perna_alta=0.45, inclina=30, braco=52,
                                         cotovelo=88, bob=0.035, voo=0.055, giro=12, centro=0.12, corrida=1.4), 0.56, True),
    ("agachado-loop", lambda r, e: agachado(r, e), 2.0, True),
    ("agachado_andar-loop", lambda r, e: _agachado_andar(r, e), 0.64, True),
    ("pular", lambda r, e: pular(r, e), 0.5, False),
    ("queda-loop", lambda r, e: queda(r, e), 0.8, True),
    ("aterrissar", lambda r, e: aterrissar(r, e), 0.5, False),
    ("eliminado", lambda r, e: eliminado(r, e), 1.6, False),
    ("reacao_tiro", lambda r, e: reacao_tiro(r, e), 0.27, False),
    ("reacao_recarga", lambda r, e: reacao_recarga(r, e), 1.0, False),
    ("reacao_equipar", lambda r, e: reacao_equipar(r, e), 0.34, False),
    ("preparar-loop", lambda r, e: preparar(r, e), 2.0, True),
    ("saltar", lambda r, e: saltar(r, e), 0.6, False),
    ("queda_livre-loop", lambda r, e: queda_livre(r, e), 1.6, True),
    ("mergulho-loop", lambda r, e: mergulho(r, e), 1.2, True),
    ("planador_abrir", lambda r, e: planador_abrir(r, e), 0.45, False),
    ("planador-loop", lambda r, e: planador(r, e), 2.0, True),
    ("aterrissar_pesado", lambda r, e: aterrissar_pesado(r, e), 1.0, False),
    ("acenar", lambda r, e: acenar(r, e), 1.6, False),
    ("maos_fechadas", lambda r, e: maos_fechadas(r, e), 0.1, False),
]


def _agachado_andar(rig, est):
    f = passada(rig, est, 2.5, 0.64, 0.6, perna_alta=0.08, inclina=4, braco=14, cotovelo=50, bob=0.015, giro=5,
                centro=0.0, agach=0.0)
    ag = agachado(rig, est)

    def g(t):
        c = f(t)
        a = ag(0.0)
        for k in ("hp", "sp", "cp", "np", "kp", "L_ab", "R_ab", "L_sw", "R_sw", "L_el", "R_el", "L_tw", "R_tw"):
            c[k] = a[k] + (c.get(k, 0) - de_pe(rig, est).get(k, 0)) * 0.5
        c["tz"] = c["tz"] - 0.3
        return c
    return g


def animar(arm, corpo, est):
    """Cria todas as ações (uma trilha NLA por ação) na armadura."""
    import bpy
    rig = Rig(arm)
    arm.animation_data_create()
    acoes = []
    variacoes = list(est.get("variacoes", ESTILO_PADRAO["variacoes"]))
    lista = list(CLIPES)
    for i, nome in enumerate(variacoes[:2]):
        lista.append((f"idle_var{i + 1}", (lambda r, e, n=nome: _variacao(r, e, n)), est.get("dur_var", 3.2), False))
    for nome, fn, dur, loop in lista:
        f = fn(rig, est)
        n = max(2, int(round(dur * FPS)))
        acao = bpy.data.actions.new(nome)
        arm.animation_data.action = acao
        ant = {}
        passo = 1 if dur < 1.2 else 2
        quadros = list(range(0, n + 1, passo))
        if quadros[-1] != n:
            quadros.append(n)
        for q in quadros:
            t = q / n
            c = f(t if not loop else (t % 1.0 if q < n else 0.0))
            D, off = resolver(rig, c)
            for bn in rig.nomes:
                if bn.startswith("Sec_") or bn == "Root":
                    continue
                M = rig.M[bn]
                ql = quat(M.T @ D[bn] @ M)
                if bn in ant and np.dot(ant[bn], ql) < 0:
                    ql = -ql
                ant[bn] = ql
                pb = arm.pose.bones[bn]
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = tuple(ql)
                pb.keyframe_insert("rotation_quaternion", frame=1 + q)
            hb = arm.pose.bones["Hips"]
            hb.location = tuple(rig.M["Hips"].T @ off)
            hb.keyframe_insert("location", frame=1 + q)
        acao.use_fake_user = True
        acoes.append(acao)
    for a in acoes:
        tr = arm.animation_data.nla_tracks.new()
        tr.name = a.name
        tr.strips.new(a.name, 1, a)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
