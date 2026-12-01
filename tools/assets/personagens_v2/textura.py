"""Pintura procedural das texturas dos personagens v2 (numpy).

Cada texel chega com a posição 3D na pose de repouso, a normal e o material do
volume. A cor sai de camadas, como num personagem pintado à mão:
  1. cor base do material + padrão (tecido, jeans, tricô, couro, metal, listras,
     xadrez, bolinhas, estrelas, palha, cabelo, painel, pele);
  2. gradiente de luz pintado (topo mais claro, base mais fria);
  3. oclusão ambiente calculada no próprio volume (dobras, axilas, encaixes);
  4. linhas de "tinta" nas fronteiras entre materiais e costuras tracejadas;
  5. desgaste nas bordas (cantos clareados) e sujeira nas partes baixas;
  6. o ROSTO (olhos, íris, brilho, sobrancelhas, boca, nariz, bochechas), em 4
     expressões: 0 normal, 1 piscando, 2 esforço, 3 dor.
"""

import numpy as np


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _lin(c):
    return np.asarray(c, float)


# ---------------------------------------------------------------- ruído
def _hash(ix, iy, iz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 65535.0


def ruido(P, f):
    q = P * f
    i = np.floor(q).astype(np.int64)
    t = q - i
    t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return out


def fbm(P, f, oit=3):
    s, a, tot = 0, 1.0, 0
    for _ in range(oit):
        s = s + a * ruido(P, f)
        tot += a
        a *= 0.5
        f *= 2.03
    return s / tot


def _celulas(P, f):
    """(distância ao centro da célula mais próxima, sorteio da célula) — bolinhas/estrelas."""
    q = P * f
    i = np.floor(q).astype(np.int64)
    melhor = np.full(len(P), 9.0)
    sorte = np.zeros(len(P))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                j = np.stack([_hash(c[:, 0], c[:, 1], c[:, 2]), _hash(c[:, 1] + 7, c[:, 2], c[:, 0]),
                              _hash(c[:, 2] + 3, c[:, 0], c[:, 1])], 1)
                d = np.linalg.norm(q - (c + 0.2 + 0.6 * j), axis=1)
                m = d < melhor
                melhor[m] = d[m]
                sorte[m] = j[m, 0]
    return melhor / f, sorte


# ---------------------------------------------------------------- padrões
def padrao(nome, P, N, base, cor2, esc):
    n1 = fbm(P, 9.0 / esc)
    fino = ruido(P, 70.0 / esc)
    c = base[None, :] * (0.95 + 0.1 * n1[:, None])
    if nome == "liso":
        return c * (0.98 + 0.04 * fino[:, None])
    if nome == "pele":
        # leve rubor nas partes altas e sardas finas opcionais
        return base[None, :] * (0.97 + 0.06 * n1[:, None])
    if nome == "tecido":
        t = np.sin(P[:, 0] * 900 / esc) * np.sin(P[:, 2] * 900 / esc) + np.sin(P[:, 1] * 900 / esc) * 0.5
        return c * (0.96 + 0.035 * t[:, None] + 0.04 * fino[:, None])
    if nome == "jeans":
        t = np.sin((P[:, 0] + P[:, 1] + P[:, 2] * 1.3) * 1100 / esc)
        manch = fbm(P, 4.0 / esc)
        claro = np.clip((manch - 0.55) * 3, 0, 1)
        c = c * (0.93 + 0.07 * t[:, None])
        return c * (1 - 0.25 * claro[:, None]) + (base * 1.35)[None, :] * 0.25 * claro[:, None]
    if nome == "trico":
        v = np.abs(np.sin(P[:, 0] * 420 / esc + np.abs(np.sin(P[:, 2] * 210 / esc)) * 2.2))
        lin = np.sin(P[:, 2] * 420 / esc) > 0.6
        return c * (0.9 + 0.12 * v[:, None]) * np.where(lin, 0.94, 1.0)[:, None]
    if nome == "couro":
        rug = fbm(P, 30.0 / esc)
        return c * (0.88 + 0.2 * rug[:, None])
    if nome == "metal":
        esc_ = np.sin(P[:, 2] * 1500 + fino * 9) * 0.5 + 0.5
        risco = (ruido(P * np.array([1, 1, 0.08]), 160) > 0.92).astype(float)
        c = base[None, :] * (0.9 + 0.12 * esc_[:, None] + 0.1 * n1[:, None])
        return c + 0.25 * risco[:, None]
    if nome == "listras":
        larg = esc
        lin = (np.mod(P[:, 2] / larg, 1.0) < 0.5)
        return np.where(lin[:, None], c, cor2[None, :] * (0.95 + 0.1 * n1[:, None]))
    if nome == "listras_v":
        ang = np.arctan2(P[:, 0], P[:, 1])
        lin = np.mod(ang * 12 / np.pi, 2.0) < 1.0
        return np.where(lin[:, None], c, cor2[None, :] * (0.95 + 0.1 * n1[:, None]))
    if nome == "xadrez":
        a = (np.mod(P[:, 0] / esc + 0.2 * P[:, 1] / esc, 1.0) < 0.3).astype(float)
        b = (np.mod(P[:, 2] / esc, 1.0) < 0.3).astype(float)
        fio = (np.mod((P[:, 0] + P[:, 2]) / esc * 4, 1.0) < 0.1).astype(float)
        m = np.clip(a * 0.5 + b * 0.5 + fio * 0.15, 0, 1)
        return c * (1 - m[:, None]) + (cor2[None, :]) * m[:, None]
    if nome == "bolinhas":
        d, _ = _celulas(P, 1.0 / esc)
        return np.where((d < esc * 0.22)[:, None], cor2[None, :], c)
    if nome == "estrelas":
        d, s = _celulas(P, 1.0 / esc)
        q = P * (1.0 / esc)
        ang = np.arctan2(q[:, 2], q[:, 0] + q[:, 1])
        raio = esc * (0.12 + 0.07 * np.cos(ang * 5)) * (0.6 + 0.8 * s)
        est = (d < raio) & (s > 0.35)
        pont = (d < esc * 0.05) & (s <= 0.35)
        return np.where((est | pont)[:, None], cor2[None, :], c)
    if nome == "palha":
        t = np.abs(np.sin(P[:, 0] * 500 / esc + n1 * 6)) * np.abs(np.sin(P[:, 2] * 260 / esc + n1 * 3))
        return c * (0.8 + 0.35 * t[:, None])
    if nome == "saco":
        t = (np.sin(P[:, 0] * 700 / esc) * 0.5 + 0.5) * (np.sin(P[:, 2] * 700 / esc) * 0.5 + 0.5)
        return c * (0.82 + 0.25 * t[:, None] + 0.1 * fino[:, None])
    if nome == "cabelo":
        # mechas: faixas seguindo a altura, com reflexo
        fio = np.sin(P[:, 0] * 260 / esc + P[:, 1] * 180 / esc + n1 * 8)
        refl = np.clip(N[:, 2] * 0.6 + 0.4, 0, 1) * (fio > 0.55)
        return c * (0.88 + 0.1 * fio[:, None]) + 0.12 * refl[:, None]
    if nome == "painel":
        g = 0.07 * esc
        lx = np.abs(np.mod(P[:, 2] / g, 1.0) - 0.5) > 0.47
        return c * np.where(lx, 0.78, 1.0)[:, None] * (0.95 + 0.08 * n1[:, None])
    if nome == "escamas":
        d, s = _celulas(P, 1.0 / esc)
        return c * (0.85 + 0.3 * np.clip(d / esc * 2, 0, 1))[:, None]
    return c


# ---------------------------------------------------------------- rosto
def _elipse(u, v, cu, cv, ru, rv, ang=0.0):
    ca, sa = np.cos(ang), np.sin(ang)
    x = (u - cu) * ca + (v - cv) * sa
    y = -(u - cu) * sa + (v - cv) * ca
    return np.sqrt((x / ru) ** 2 + (y / rv) ** 2) - 1.0      # <0 dentro (normalizado)


def _segmento(u, v, a, b):
    p = np.stack([u, v], 1)
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1)


def _arco(u, v, cu, cv, r, a0, a1):
    """Distância a um arco de círculo de a0 a a1 (rad)."""
    ang = np.arctan2(v - cv, u - cu)
    dentro = (ang >= a0) & (ang <= a1)
    d_circ = np.abs(np.hypot(u - cu, v - cv) - r)
    pa = np.array([cu + r * np.cos(a0), cv + r * np.sin(a0)])
    pb = np.array([cu + r * np.cos(a1), cv + r * np.sin(a1)])
    d_pontas = np.minimum(np.hypot(u - pa[0], v - pa[1]), np.hypot(u - pb[0], v - pb[1]))
    return np.where(dentro, d_circ, d_pontas)


def _tinta(cor, mascara, nova, suave=0.0):
    m = np.clip(mascara, 0, 1)[:, None]
    return cor * (1 - m) + np.asarray(nova)[None, :] * m


def _aa(d, larg):
    """máscara anti-serrilhada de uma distância (m) com largura de borda `larg` (m)."""
    return np.clip(0.5 - d / larg, 0, 1)


def rosto(cor, P, R, expr):
    """Desenha o rosto (coordenadas frontais em metros, centro do rosto em (0,0))."""
    u = P[:, 0] - R["cx"]
    v = P[:, 2] - R["cz"]
    aa = 0.0018
    tipo = R.get("tipo", "humano")
    tinta_escura = hexrgb(R.get("linha", "#2a1d22"))
    if tipo == "tela":
        return _rosto_tela(cor, u, v, R, expr)
    # bochechas
    if R.get("bochecha"):
        for s in (1, -1):
            d = _elipse(u, v, s * R["olhos"]["sep"] * 1.35, -0.03, 0.022, 0.014)
            cor = _tinta(cor, np.clip(-d * 1.2, 0, 1) * 0.5, hexrgb(R["bochecha"]))
    if R.get("sardas"):
        for s in (1, -1):
            for (du, dv) in ((0.0, 0.0), (0.012, 0.006), (-0.01, 0.007), (0.006, -0.008), (0.018, -0.004)):
                d = np.hypot(u - s * (R["olhos"]["sep"] * 1.2 + du), v - (-0.018 + dv)) - 0.0022
                cor = _tinta(cor, _aa(d, aa) * 0.6, hexrgb(R["sardas"]))
    # nariz: sombra em meia-lua e ponto de luz
    nz = R.get("nariz")
    if nz:
        d = _arco(u, v, 0.0, -0.006, nz.get("r", 0.011), -2.6, -0.5)
        cor = _tinta(cor, _aa(d - 0.0012, aa) * 0.55, hexrgb(nz.get("cor", "#b0603c")))
    # olhos
    O = R["olhos"]
    sep, oz, rx, ry = O["sep"], O.get("z", 0.012), O["rx"], O["ry"]
    estilo = O.get("estilo", "redondo")
    for s in (1, -1):
        cu = s * sep
        if estilo == "botao":
            cor = _olho_botao(cor, u, v, cu, oz, rx, O, expr, aa)
            continue
        if estilo == "brilho":         # olho todo escuro com brilho (visor, criatura)
            d = _elipse(u, v, cu, oz, rx, ry)
            fech = expr in (1, 3)
            if fech:
                dl = _arco(u, v, cu, oz + ry * 0.4, rx * 1.05, -2.6, -0.5)
                cor = _tinta(cor, _aa(dl - 0.0018, aa), tinta_escura)
            else:
                cor = _tinta(cor, _aa(d * rx, aa), hexrgb(O.get("iris", "#1d1d2a")))
                b = np.hypot(u - (cu - s * rx * 0.3), v - (oz + ry * 0.35)) - rx * 0.28
                cor = _tinta(cor, _aa(b, aa), np.array([1, 1, 1]))
            continue
        abre = {0: 1.0, 1: 0.0, 2: 0.62, 3: 0.0}[expr]
        if abre > 0.0:
            rv = ry * abre
            cv = oz - ry * (1 - abre) * 0.35
            ang = s * np.radians(O.get("inclina", 0.0))
            d = _elipse(u, v, cu, cv, rx, rv, ang)
            branco = hexrgb(O.get("branco", "#fbf8f2"))
            cor = _tinta(cor, _aa(d * rx, aa), branco)
            # íris e pupila (olhando levemente para o centro), cortadas pela pálpebra
            ir = rx * O.get("iris_r", 0.72)
            iu = cu - s * rx * 0.08
            iv = oz - ry * 0.04
            di = np.hypot((u - iu) / ir, (v - iv) / (ir * 1.12)) - 1.0
            dentro_olho = _aa(d * rx, aa)
            cor = _tinta(cor, _aa(di * ir, aa) * dentro_olho, hexrgb(O["iris"]))
            # degradê da íris (escura em cima)
            topo = np.clip((v - iv) / ir, 0, 1) * (di < 0)
            cor = cor * (1 - 0.35 * topo * dentro_olho)[:, None]
            dp = np.hypot(u - iu, (v - iv) / 1.1) - ir * O.get("pupila", 0.48)
            cor = _tinta(cor, _aa(dp, aa) * dentro_olho, np.array([0.06, 0.05, 0.08]))
            # brilhos
            for (bu, bv, br) in ((-0.32, 0.42, 0.3), (0.3, -0.3, 0.14)):
                db = np.hypot(u - (iu + s * ir * bu), v - (iv + ir * bv)) - ir * br
                cor = _tinta(cor, _aa(db, aa) * dentro_olho, np.array([1, 1, 1]))
            # contorno e pálpebra superior grossa (cílio)
            borda = np.abs(d * rx)
            cor = _tinta(cor, _aa(borda - 0.0009, aa) * (v > cv - rv * 0.2), tinta_escura)
            cil = _elipse(u, v, cu, cv + rv * 0.15, rx * 1.08, rv * 0.95, ang)
            cima = (v > cv + rv * 0.35) & (np.abs(cil * rx) < 0.0026 + 0.0012 * (np.abs(u - cu) < rx * 0.7))
            cor = _tinta(cor, cima.astype(float), tinta_escura)
            if O.get("cilios"):
                for k in (0.75, 1.0):
                    d = _segmento(u, v, (cu + s * rx * k, cv + rv * 0.55 * (1.1 - k * 0.3)),
                                  (cu + s * rx * (k + 0.35), cv + rv * (0.95 - k * 0.2)))
                    cor = _tinta(cor, _aa(d - 0.0012, aa), tinta_escura)
        else:
            # fechado: arco (piscar) ou >< (dor)
            if expr == 1:
                d = _arco(u, v, cu, oz + ry * 0.2, rx, -2.7, -0.45)
                cor = _tinta(cor, _aa(d - 0.0016, aa), tinta_escura)
            else:
                a = (cu - s * rx * 0.9, oz + ry * 0.5)
                m = (cu + s * rx * 0.5, oz)
                b = (cu - s * rx * 0.9, oz - ry * 0.5)
                d = np.minimum(_segmento(u, v, a, m), _segmento(u, v, m, b))
                cor = _tinta(cor, _aa(d - 0.0017, aa), tinta_escura)
    # sobrancelhas
    S = R.get("sobrancelha")
    if S:
        for s in (1, -1):
            cu = s * sep
            sz = oz + O["ry"] + S.get("dist", 0.012)
            inc = {0: S.get("inclina", 6.0), 1: S.get("inclina", 6.0), 2: -16.0, 3: 18.0}[expr]
            ang = np.radians(inc)
            meia = S.get("larg", O["rx"] * 1.1)
            a = (cu - s * meia * np.cos(ang) * 0.9, sz - meia * np.sin(ang) * 0.6 - (0.004 if expr == 2 else 0))
            b = (cu + s * meia * np.cos(ang), sz + meia * np.sin(ang) * 0.6)
            dd = _segmento(u, v, a, b)
            # mais grossa no meio
            g = S.get("grossura", 0.0032)
            cor = _tinta(cor, _aa(dd - g, aa), hexrgb(S["cor"]))
    # boca
    B = R.get("boca", {})
    bz = B.get("z", -0.055)
    bl = B.get("larg", 0.028)
    escura = hexrgb(B.get("dentro", "#5a1f2a"))
    if expr in (0, 1):
        sor = B.get("sorriso", 0.6)
        if B.get("aberta"):
            d = _elipse(u, v, 0, bz + 0.002, bl * 0.8, bl * 0.42)
            meia = v < bz + 0.004
            cor = _tinta(cor, _aa(d * bl, aa) * meia, escura)
            dl = _elipse(u, v, 0, bz - bl * 0.25, bl * 0.42, bl * 0.18)
            cor = _tinta(cor, _aa(dl * bl * 0.4, aa) * (_elipse(u, v, 0, bz + 0.002, bl * 0.8, bl * 0.42) < 0),
                         hexrgb(B.get("lingua", "#e86b7a")))
            cor = _tinta(cor, _aa(np.abs(d * bl) - 0.0011, aa) * meia, tinta_escura)
            dentes = (v > bz - 0.002) & (v < bz + 0.004) & (np.abs(u) < bl * 0.6) & (d < 0)
            cor = _tinta(cor, dentes.astype(float), np.array([1, 1, 1]))
        else:
            r = bl / max(sor, 0.2)
            meio = np.arcsin(min(1.0, bl / r))
            d = _arco(u, v, 0.0, bz + r * 0.92, r, -np.pi / 2 - meio, -np.pi / 2 + meio)
            cor = _tinta(cor, _aa(d - 0.0016, aa), tinta_escura)
            for s in (1, -1):
                dc = _segmento(u, v, (s * bl * 0.95, bz + r * 0.92 - r * np.cos(meio) + 0.001),
                               (s * bl * 1.15, bz + r * 0.92 - r * np.cos(meio) + 0.005))
                cor = _tinta(cor, _aa(dc - 0.0011, aa), tinta_escura)
        if B.get("labio"):
            d = _elipse(u, v, 0, bz - 0.006, bl * 0.55, 0.004)
            cor = _tinta(cor, _aa(d * 0.004, aa) * 0.7, hexrgb(B["labio"]))
    elif expr == 2:
        # dentes cerrados
        d = _elipse(u, v, 0, bz, bl * 0.95, bl * 0.32)
        cor = _tinta(cor, _aa(d * bl * 0.4, aa), np.array([0.98, 0.97, 0.95]))
        cor = _tinta(cor, _aa(np.abs(d * bl * 0.4) - 0.0009, aa), tinta_escura)
        cor = _tinta(cor, _aa(np.abs(v - bz) - 0.0007, aa) * (d < 0), tinta_escura * 1.5)
    else:
        # dor: boca aberta ondulada
        d = _elipse(u, v, 0, bz - 0.002, bl * 0.75, bl * 0.5)
        cor = _tinta(cor, _aa(d * bl * 0.5, aa), escura)
        cor = _tinta(cor, _aa(np.abs(d * bl * 0.5) - 0.001, aa), tinta_escura)
    # barba / bigode desenhados
    if R.get("bigode"):
        for s in (1, -1):
            d = _elipse(u, v, s * 0.018, bz + 0.016, 0.022, 0.009, s * 0.3)
            cor = _tinta(cor, _aa(d * 0.01, aa), hexrgb(R["bigode"]))
    return cor


def _olho_botao(cor, u, v, cu, oz, r, O, expr, aa):
    """Olho de botão costurado (espantalho): disco com 4 furos e linha em X."""
    fech = expr in (1, 3)
    d = np.hypot(u - cu, v - oz) - r
    cor = _tinta(cor, _aa(d, aa), hexrgb(O.get("iris", "#2a2a3a")))
    cor = _tinta(cor, _aa(np.abs(d) - 0.0012, aa), np.array([0.08, 0.07, 0.1]))
    aro = np.abs(np.hypot(u - cu, v - oz) - r * 0.72) - 0.001
    cor = _tinta(cor, _aa(aro, aa) * 0.6, np.array([0.05, 0.05, 0.08]))
    if fech:
        # linhas costuradas (X grosso)
        for a, b in (((cu - r, oz - r), (cu + r, oz + r)), ((cu - r, oz + r), (cu + r, oz - r))):
            dd = _segmento(u, v, a, b)
            cor = _tinta(cor, _aa(dd - 0.0022, aa), hexrgb(O.get("linha", "#e8d9a8")))
    else:
        for (du, dv) in ((-0.3, 0.3), (0.3, 0.3), (-0.3, -0.3), (0.3, -0.3)):
            dd = np.hypot(u - (cu + du * r), v - (oz + dv * r)) - r * 0.12
            cor = _tinta(cor, _aa(dd, aa), np.array([0.05, 0.05, 0.07]))
        for a, b in (((cu - r * 0.3, oz - r * 0.3), (cu + r * 0.3, oz + r * 0.3)),
                     ((cu - r * 0.3, oz + r * 0.3), (cu + r * 0.3, oz - r * 0.3))):
            dd = _segmento(u, v, a, b)
            cor = _tinta(cor, _aa(dd - 0.0011, aa), hexrgb(O.get("linha", "#e8d9a8")))
        b = np.hypot(u - (cu - r * 0.45), v - (oz + r * 0.5)) - r * 0.16
        cor = _tinta(cor, _aa(b, aa) * 0.8, np.array([1, 1, 1]))
    return cor


def _rosto_tela(cor, u, v, R, expr):
    """Rosto de pixels numa tela (robô): grade de LEDs acesos."""
    px = R.get("pixel", 0.011)
    acesa = hexrgb(R.get("cor_tela", "#7df9ff"))
    gu = np.floor(u / px + 0.5)
    gv = np.floor(v / px + 0.5)
    on = np.zeros(len(u), bool)
    O = R["olhos"]
    sep = O["sep"] / px
    oz = O.get("z", 0.01) / px
    for s in (1, -1):
        cu = s * sep
        if expr == 0:
            on |= (np.abs(gu - cu) <= 1) & (np.abs(gv - oz) <= 2)
        elif expr == 1:
            on |= (np.abs(gu - cu) <= 1.5) & (gv == oz - 1)
        elif expr == 2:
            on |= (np.abs(gu - cu) <= 1.5) & (np.abs(gv - oz) <= 1) & (gv - oz <= -s * (gu - cu) * 0.7 + 0.5)
        else:
            on |= ((gu - cu) == (gv - oz)) & (np.abs(gu - cu) <= 2) | ((gu - cu) == -(gv - oz)) & (np.abs(gu - cu) <= 2)
    bz = R.get("boca", {}).get("z", -0.05) / px
    if expr in (0, 1):
        on |= ((gv == bz) & (np.abs(gu) <= 2)) | ((gv == bz + 1) & (np.abs(gu) == 3))
    elif expr == 2:
        on |= (gv == bz) & (np.abs(gu) <= 3)
    else:
        on |= (gv == bz + (np.abs(gu) % 2)) & (np.abs(gu) <= 3)
    centro = np.hypot(u / px - gu, v / px - gv)
    led = on & (centro < 0.42)
    brilho = on & (centro < 0.75)
    cor = _tinta(cor, brilho.astype(float) * 0.35, acesa * 0.6)
    cor = _tinta(cor, led.astype(float), acesa)
    return cor


# ---------------------------------------------------------------- pintura
def pintar(esc, spec, P, N, rosto=None, no_rosto=None, expressao=0):
    from sdf import Escultura  # noqa: F401
    formas = esc.formas
    D = esc.distancias(P)
    idx, folga = esc.materiais(P, D)
    mats = spec["materiais"]
    cor = np.zeros((len(P), 3))
    nomes_mat = np.array([f.mat for f in formas])[idx]
    for nome in np.unique(nomes_mat):
        m = nomes_mat == nome
        M = mats[nome]
        base = hexrgb(M["cor"])
        cor2 = hexrgb(M.get("cor2", M["cor"]))
        cor[m] = padrao(M.get("padrao", "liso"), P[m], N[m], base, cor2, M.get("escala", 1.0))
        # desgaste: bordas convexas mais claras (curvatura pelo campo)
    # oclusão pelo volume
    occ = np.zeros(len(P))
    for h, w in ((0.008, 0.5), (0.02, 0.3), (0.045, 0.2)):
        F = esc.campo(P + N * h)
        occ += w * np.clip((h - F) / h, 0, 1)
    ao = np.clip(1.0 - occ * spec.get("ao", 1.3), 0.25, 1.0)
    # convexidade (desgaste nas quinas): o campo um pouco para dentro "sobra"
    Fi = esc.campo(P - N * 0.006)
    convexo = np.clip((Fi + 0.006) / 0.004, 0, 1)
    for nome in np.unique(nomes_mat):
        M = mats[nome]
        dg = M.get("desgaste", 0.0)
        if dg > 0:
            m = nomes_mat == nome
            cor[m] = cor[m] + (np.minimum(cor[m] * 1.4 + 0.08, 1.0) - cor[m]) * (convexo[m] * dg)[:, None]
    # gradiente pintado: topo quente/claro, base fria
    alto = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
    cor = cor * (0.9 + 0.16 * alto)[:, None]
    z = P[:, 2]
    frio = np.clip((0.5 - z) / 0.5, 0, 1) * 0.12
    cor = cor * (1 - frio[:, None]) + (cor * np.array([0.8, 0.85, 1.05]))[:, :] * frio[:, None]
    # AO com tom frio
    sombra = np.array([0.55, 0.5, 0.78])
    cor = cor * (ao[:, None] * (1 - (1 - ao[:, None]) * 0.0)) * 1.0 + 0 * sombra
    cor = cor * (1 - (1 - ao)[:, None] * 0.25) + (cor * sombra) * ((1 - ao)[:, None] * 0.25)
    # linhas de tinta nas fronteiras e nas dobras fundas
    if spec.get("linhas", True):
        lin = np.clip(1.0 - folga / spec.get("larg_linha", 0.0032), 0, 1)
        lin = lin * lin
        cor = cor * (1 - 0.72 * lin)[:, None] + np.array([0.08, 0.05, 0.1]) * (0.72 * lin)[:, None]
        dobra = np.clip((0.45 - ao) / 0.2, 0, 1)
        cor = cor * (1 - 0.45 * dobra)[:, None]
    # costuras tracejadas paralelas às fronteiras
    tr = np.sin((P[:, 0] * 1.0 + P[:, 1] * 1.3 + P[:, 2] * 0.7) * 520.0) > 0.1
    for nome in np.unique(nomes_mat):
        M = mats[nome]
        if not M.get("costura"):
            continue
        m = (nomes_mat == nome) & (folga > 0.0045) & (folga < 0.0068) & tr
        cc = hexrgb(M.get("cor_costura", "#f5e6c8"))
        cor[m] = cor[m] * 0.4 + cc * 0.6
    # rosto
    if rosto is not None and no_rosto is not None and no_rosto.any():
        f = no_rosto & (nomes_mat == rosto.get("material", "pele"))
        if f.any():
            cor[f] = _rosto_wrap(cor[f], P[f], rosto, expressao)
    return np.clip(cor, 0, 1)


def _rosto_wrap(cor, P, R, expr):
    return rosto(cor, P, R, expr)
