"""Partes do corpo esculpidas (volumes) a partir das juntas do esqueleto v2.

Cada método adiciona formas à Escultura já com o OSSO certo (para os pesos) e o
MATERIAL pedido (roupa ou pele). Roupas em camadas = a mesma forma um pouco mais
gorda, com outro material e prioridade maior (ganha a superfície).
"""

import math

import numpy as np

import esqueleto as esq
from sdf import Escultura, rot_euler


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def base_de(y, z_dica=(0, -1, 0)):
    """Matriz com colunas (x, y, z): y = direção dada, z o mais perto de z_dica."""
    y = _n(y)
    z = np.asarray(z_dica, float)
    z = z - y * np.dot(z, y)
    if np.linalg.norm(z) < 1e-6:
        z = np.array([1.0, 0, 0]) - y * y[0]
    z = _n(z)
    x = np.cross(y, z)
    return np.stack([x, y, z], 1)


TIPOS = {
    # medidas (m) do corpo sem roupa
    "heroi": dict(peito=(0.165, 0.115), cintura=(0.125, 0.095), quadril=(0.145, 0.105), trapezio=0.075,
                  pescoco=0.052, deltoide=0.075, braco=(0.056, 0.05), antebraco=(0.05, 0.042), pulso=0.034,
                  coxa=0.085, joelho=0.06, panturrilha=0.062, tornozelo=0.04, mao=1.15, pe=1.15, barriga=0.0),
    "agil": dict(peito=(0.14, 0.1), cintura=(0.105, 0.082), quadril=(0.135, 0.1), trapezio=0.06,
                 pescoco=0.045, deltoide=0.06, braco=(0.046, 0.042), antebraco=(0.042, 0.036), pulso=0.029,
                 coxa=0.08, joelho=0.054, panturrilha=0.056, tornozelo=0.034, mao=1.05, pe=1.08, barriga=0.0),
    "pesado": dict(peito=(0.2, 0.15), cintura=(0.19, 0.15), quadril=(0.175, 0.13), trapezio=0.095,
                   pescoco=0.07, deltoide=0.09, braco=(0.068, 0.062), antebraco=(0.064, 0.055), pulso=0.045,
                   coxa=0.1, joelho=0.072, panturrilha=0.075, tornozelo=0.05, mao=1.3, pe=1.2, barriga=0.06),
    "magro": dict(peito=(0.13, 0.092), cintura=(0.1, 0.078), quadril=(0.118, 0.09), trapezio=0.055,
                  pescoco=0.04, deltoide=0.052, braco=(0.04, 0.037), antebraco=(0.037, 0.032), pulso=0.026,
                  coxa=0.066, joelho=0.046, panturrilha=0.048, tornozelo=0.03, mao=1.05, pe=1.1, barriga=0.0),
    "colosso": dict(peito=(0.22, 0.15), cintura=(0.17, 0.125), quadril=(0.165, 0.12), trapezio=0.11,
                    pescoco=0.075, deltoide=0.11, braco=(0.074, 0.068), antebraco=(0.07, 0.06), pulso=0.048,
                    coxa=0.1, joelho=0.074, panturrilha=0.078, tornozelo=0.052, mao=1.35, pe=1.25, barriga=0.02),
}


class Corpo:
    def __init__(self, p, tipo="heroi", secundarios=()):
        self.p = p
        self.t = dict(TIPOS[tipo])
        self.esc = Escultura()
        self.ossos = esq.ossos(p, secundarios)
        self.J = {}
        for n, c, t, _ in self.ossos:
            self.J[n] = np.asarray(c, float)
            self.J[n + ".fim"] = np.asarray(t, float)
        self.rosto = None
        self.preserva = []          # (centro, raio): regiões com mais polígonos

    # ---------------------------------------------------------------- utilidades
    def j(self, n):
        return self.J[n]

    def ponto(self, osso, t):
        """Ponto a fração t do osso (0 = cabeça, 1 = cauda)."""
        return self.J[osso] + (self.J[osso + ".fim"] - self.J[osso]) * t

    def cap(self, a, b, ra, rb, mat, osso, k=0.02, **kw):
        return self.esc.capsula(a, b, ra, rb, mat, osso, k=k, **kw)

    # ---------------------------------------------------------------- tronco
    def tronco(self, mat_peito, mat_barriga=None, mat_quadril=None, infla=0.0, k=0.05, prioridade=0.0,
               ombreira=1.0, so=("quadril", "barriga", "peito", "trapezio")):
        t, J = self.t, self.J
        mat_barriga = mat_barriga or mat_peito
        mat_quadril = mat_quadril or mat_barriga
        e = self.esc
        i = infla
        hips, spine, chest, up, neck = J["Hips"], J["Spine"], J["Chest"], J["UpperChest"], J["Neck"]
        kw = dict(k=k, prioridade=prioridade)
        if "quadril" in so:
            qx, qy = t["quadril"]
            e.elipsoide(hips + [0, 0.005, -0.005], (qx + i, qy + i, 0.1 + i), mat_quadril, "Hips", **kw)
        if "barriga" in so:
            cx, cy = t["cintura"]
            b = t["barriga"]
            e.elipsoide((spine + chest) * 0.5 + [0, -b * 0.5, -0.01], (cx + i + b * 0.4, cy + i + b, 0.11 + i),
                        mat_barriga, "Spine", **kw)
        if "peito" in so:
            px, py = t["peito"]
            e.elipsoide(chest + [0, -0.006, 0.06], (px + i, py + i, 0.13 + i), mat_peito, "Chest", **kw)
            e.elipsoide(up + [0, 0.004, 0.0], (px * 0.95 + i, py * 0.9 + i, 0.09 + i), mat_peito, "UpperChest", **kw)
        if "trapezio" in so:
            tr = t["trapezio"] * ombreira
            for s in (1, -1):
                o = J["LeftUpperArm" if s > 0 else "RightUpperArm"]
                a = up + [s * 0.04, 0.01, 0.06]
                e.capsula(a, o + [0, 0.008, 0.0], tr + i, t["deltoide"] * ombreira + i, mat_peito,
                          "LeftShoulder" if s > 0 else "RightShoulder", k=k * 0.6, prioridade=prioridade)

    def pescoco(self, mat, infla=0.0, k=0.03):
        J, t = self.J, self.t
        self.esc.capsula(J["Neck"] - [0, 0, 0.03], J["Head"] + [0, 0, 0.02], t["pescoco"] + infla, t["pescoco"] * 0.92 + infla,
                         mat, "Neck", k=k)

    # ---------------------------------------------------------------- cabeça
    def cabeca(self, mat="pele", forma="redonda", largura=1.0, mandibula=1.0, queixo=0.0, nariz="botao",
               orelhas=True, cor_rosto=None, rosto=None, nariz_tam=1.0, bochechas=1.0):
        """Crânio + bochechas/mandíbula + nariz + orelhas. Define a área do rosto."""
        J, p = self.J, self.p
        e = self.esc
        base = J["Head"]
        H = p["cabeca"]
        r = H * 0.44 * largura
        c = base + [0, 0, H * 0.5]
        if forma == "redonda":
            e.elipsoide(c, (r, r * 0.98, H * 0.48), mat, "Head", k=0.02)
        elif forma == "oval":
            e.elipsoide(c + [0, 0, H * 0.02], (r * 0.92, r * 0.95, H * 0.52), mat, "Head", k=0.02)
        elif forma == "quadrada":
            e.caixa(c, (r * 0.82, r * 0.8, H * 0.4), mat, "Head", r=r * 0.2, k=0.02)
        # bochechas e mandíbula (rosto "cheio" de desenho animado)
        # (mais estreita e mais à frente que o crânio: cabeça de "gota" de desenho,
        # sem papada dos lados)
        mz = base[2] + H * 0.29
        e.elipsoide([0, -r * 0.3, mz], (r * 0.74 * mandibula * bochechas, r * 0.62, H * 0.24), mat, "Head", k=0.06)
        if queixo > 0:
            e.elipsoide([0, -r * 0.55, base[2] + H * 0.12], (r * 0.4 * queixo + 0.02, r * 0.35, H * 0.12), mat, "Head", k=0.04)
        # nariz
        nz = base[2] + H * 0.38
        if nariz == "botao":
            e.elipsoide([0, -r * 0.93, nz], (0.017 * nariz_tam, 0.014 * nariz_tam, 0.015 * nariz_tam), mat, "Head", k=0.012)
        elif nariz == "batata":
            e.elipsoide([0, -r * 0.98, nz - 0.005], (0.03 * nariz_tam, 0.026 * nariz_tam, 0.026 * nariz_tam), mat, "Head", k=0.015)
        elif nariz == "pontudo":
            e.capsula([0, -r * 0.85, nz + 0.02], [0, -r * 1.08 - 0.02 * nariz_tam, nz - 0.008], 0.018, 0.012 * nariz_tam, mat, "Head", k=0.015)
        if orelhas:
            for s in (1, -1):
                e.elipsoide([s * r * 0.98, 0.01, base[2] + H * 0.42], (0.018, 0.03, 0.042), mat, "Head", k=0.015,
                            rot=rot_euler(0, 0, s * 20))
        # área do rosto (UV própria)
        cz = base[2] + H * 0.43
        self.rosto_geo = dict(cx=0.0, cz=cz, largura=r * 1.9, altura=H * 0.86, r=r, cy=c[1], material=mat)
        lim_y = c[1] - r * 0.35
        larg, alt = r * 0.95, H * 0.43

        def mascara(P, lim_y=lim_y, larg=larg, alt=alt, cz=cz):
            return (P[:, 1] < lim_y) & (np.abs(P[:, 0]) < larg) & (np.abs(P[:, 2] - cz) < alt)
        self.rosto_geo["mascara"] = mascara
        self.preserva.append((np.array([0, -r * 0.8, cz]), r * 1.1))
        return c, r

    def rosto_def(self, **R):
        """Parâmetros de desenho do rosto (textura.rosto)."""
        g = dict(self.rosto_geo)
        g.update(R)
        self.rosto = g

    # ---------------------------------------------------------------- braços
    def bracos(self, mat_braco, mat_antebraco=None, mat_mao="pele", infla=0.0, k=0.03, prioridade=0.0,
               so=("braco", "antebraco"), punho=None, bolso=None, escala=1.0):
        t, J = self.t, self.J
        mat_antebraco = mat_antebraco or mat_braco
        for lado in ("Left", "Right"):
            o, c, p = J[f"{lado}UpperArm"], J[f"{lado}LowerArm"], J[f"{lado}Hand"]
            d = _n(c - o)
            if "braco" in so:
                bx, by = t["braco"]
                self.cap(o - d * 0.01, c, t["deltoide"] * 0.85 * escala + infla, bx * 0.88 * escala + infla, mat_braco,
                         f"{lado}UpperArm", k=k, prioridade=prioridade, achatar=by / bx, eixo_achatar=(0, 1, 0))
            if "antebraco" in so:
                ax, ay = t["antebraco"]
                self.cap(c, p - d * 0.01, ax * escala + infla, t["pulso"] * escala + infla, mat_antebraco,
                         f"{lado}LowerArm", k=k, prioridade=prioridade, achatar=ay / ax, eixo_achatar=(0, 1, 0))
            if punho:
                # punho/barra da manga: anel
                m, z0, gros = punho
                pos = c + (p - c) * z0
                self.esc.toro(pos, t["antebraco"][0] * escala + infla + 0.006, gros, m, f"{lado}LowerArm",
                              rot=base_de(d, (0, -1, 0))[:, [0, 2, 1]], k=0.008, prioridade=prioridade + 0.002)

    def maos(self, mat="pele", luva=None, escala=None, dedos=3):
        """Mãos cartunescas: palma gordinha, polegar e 3 dedos grossos (indicador +
        dois do grupo Fingers). luva: (material do punho, altura)."""
        e, J = self.esc, self.J
        s_m = escala or self.t["mao"]
        for lado, sx in (("Left", 1), ("Right", -1)):
            pul = J[f"{lado}Hand"]
            base = J[f"{lado}Hand.fim"]
            d = _n(base - pul)
            R = base_de(d, (0, -1, 0))          # z = frente (polegar)
            palma_c = pul + d * 0.05 * s_m
            e.caixa(palma_c, (0.022 * s_m, 0.034 * s_m, 0.034 * s_m), mat, f"{lado}Hand", r=0.014 * s_m, rot=R, k=0.012)
            # dedos: indicador (frente) e dois do grupo (atrás)
            fr = R[:, 2]
            dedos_l = [("Index", 0.017, 0.0115), ("Fingers", -0.006, 0.011), ("Fingers", -0.028, 0.0105)]
            for nome, off, rr in dedos_l[:dedos]:
                a = J[f"{lado}{nome}1"] - fr * 0.022 + fr * off * s_m
                m = J[f"{lado}{nome}2"] - fr * 0.022 + fr * off * s_m
                f_ = J[f"{lado}{nome}2.fim"] - fr * 0.022 + fr * off * s_m
                a = pul + (a - pul) * s_m
                m = pul + (m - pul) * s_m
                f_ = pul + (f_ - pul) * s_m
                e.capsula(a - d * 0.012, m, rr * s_m * 1.06, rr * s_m, mat, f"{lado}{nome}1", k=0.004)
                e.capsula(m, f_ - d * rr * s_m * 0.6, rr * s_m, rr * s_m * 0.94, mat, f"{lado}{nome}2", k=0.004)
            t0, t1, t2 = J[f"{lado}Thumb1"], J[f"{lado}Thumb2"], J[f"{lado}Thumb2.fim"]
            t0, t1, t2 = (pul + (q - pul) * s_m for q in (t0, t1, t2))
            e.capsula(t0, t1, 0.014 * s_m, 0.012 * s_m, mat, f"{lado}Thumb1", k=0.008)
            e.capsula(t1, t2, 0.012 * s_m, 0.011 * s_m, mat, f"{lado}Thumb2", k=0.004)
            self.preserva.append((palma_c + d * 0.03, 0.09 * s_m))
            if luva:
                m_l, alt = luva
                self.cap(pul - d * alt, pul + d * 0.012, self.t["pulso"] + 0.012, self.t["pulso"] + 0.014, m_l,
                         f"{lado}Hand", k=0.006, prioridade=0.004)

    # ---------------------------------------------------------------- pernas
    def pernas(self, mat_coxa, mat_canela=None, infla=0.0, k=0.03, prioridade=0.0, so=("coxa", "canela"),
               ate=1.0, alarga=0.0, escala=1.0):
        """alarga: a barra abre (calça larga, saia, manto). ate: fração da canela coberta."""
        t, J = self.t, self.J
        mat_canela = mat_canela or mat_coxa
        for lado in ("Left", "Right"):
            q, j, tz = J[f"{lado}UpperLeg"], J[f"{lado}LowerLeg"], J[f"{lado}Foot"]
            if "coxa" in so:
                self.cap(q + [0, 0, 0.03], j, t["coxa"] * escala + infla, t["joelho"] * escala + infla * 0.9 + alarga * 0.3,
                         mat_coxa, f"{lado}UpperLeg", k=k, prioridade=prioridade)
            if "canela" in so:
                fim = j + (tz - j) * ate
                pm = j + (tz - j) * 0.3
                self.cap(j, pm + [0, 0.012, 0], t["joelho"] * escala + infla + alarga * 0.3, t["panturrilha"] * escala + infla + alarga * 0.5,
                         mat_canela, f"{lado}LowerLeg", k=k, prioridade=prioridade)
                self.cap(pm + [0, 0.012, 0], fim, t["panturrilha"] * escala + infla + alarga * 0.5,
                         t["tornozelo"] * escala + infla + alarga, mat_canela, f"{lado}LowerLeg", k=k * 1.2, prioridade=prioridade)

    def pes(self, mat="sapato", sola="sola", cano=0.0, mat_cano=None, bico=1.0, altura=1.0, escala=None,
            cadarco=None, biqueira=None):
        """Calçado grande de desenho animado: corpo, bico redondo, sola grossa."""
        e, J = self.esc, self.J
        s_p = escala or self.t["pe"]
        for lado in ("Left", "Right"):
            tor, bola, ponta = J[f"{lado}Foot"], J[f"{lado}Toes"], J[f"{lado}Toes.fim"]
            x = tor[0]
            comp = self.p["pe"] * s_p
            calc = np.array([x, self.p["calcanhar"] * s_p, 0.05 * altura])
            frente = np.array([x, -(comp - self.p["calcanhar"] * s_p), 0.045 * altura])
            meio = np.array([x, (calc[1] + frente[1]) * 0.5, 0.055 * altura])
            larg = 0.05 * s_p
            e.elipsoide(meio + [0, 0.02, 0.01], (larg, comp * 0.42, 0.048 * altura), mat, f"{lado}Foot", k=0.02)
            e.esfera(calc + [0, -0.01, 0.0], 0.045 * altura, mat, f"{lado}Foot", k=0.03)
            e.elipsoide(frente + [0, 0.035, -0.003], (larg * 1.08 * bico, 0.06 * bico, 0.04 * altura), biqueira or mat,
                        f"{lado}Toes", k=0.03, prioridade=0.001 if biqueira else 0.0)
            e.capsula(tor + [0, 0.0, 0.0], meio + [0, 0.01, 0.04 * altura], self.t["tornozelo"] + 0.012, 0.045 * altura,
                      mat, f"{lado}Foot", k=0.03)
            # sola: placa arredondada no chão
            e.caixa([x, (calc[1] + frente[1] + 0.03) * 0.5, 0.012], (larg * 1.02, comp * 0.5 + 0.005, 0.012),
                    sola, f"{lado}Foot", r=0.012, k=0.006, prioridade=0.003)
            if cano > 0:
                self.cap(tor + [0, 0.0, 0.0], tor + [0, 0.0, cano], self.t["tornozelo"] + 0.024, self.t["tornozelo"] + 0.03,
                         mat_cano or mat, f"{lado}LowerLeg", k=0.015, prioridade=0.002)
            if cadarco:
                for i in range(3):
                    pz = meio + [0, -0.02 - i * 0.025, 0.05 * altura + 0.005 - i * 0.006]
                    e.caixa(pz, (larg * 0.55, 0.004, 0.004), cadarco, f"{lado}Foot", r=0.003, k=0.003,
                            rot=rot_euler(-20, 0, 0), prioridade=0.004)
