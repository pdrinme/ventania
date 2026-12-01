"""As skins v2 do Ventania. Cada função recebe nada e devolve (Corpo, spec, estilo).

spec["materiais"]: material -> {cor, cor2, padrao, escala, costura, desgaste}.
estilo: parâmetros do jeito de se mover (animacao.py).
"""

import numpy as np

import esqueleto as esq
from corpo import Corpo, base_de
from sdf import rot_euler

PELE = {"clara": "#f6cfae", "media": "#dfa47a", "morena": "#b47650", "escura": "#7a4a33"}


def _m(cor, padrao="liso", **kw):
    d = {"cor": cor, "padrao": padrao}
    d.update(kw)
    return d


# ====================================================================== RECRUTA
def recruta():
    """Recruta: corta-vento teal com capuz abaixado, cachecol coral comprido
    voando, cabelo espetado pelo vento, bermuda cargo e tênis enormes."""
    p = esq.proporcoes(cabeca=0.43, quadril_z=0.9, pe=0.23)
    J0 = esq.juntas(p)
    up = J0["UpperChest"]
    # cachecol: duas pontas atrás, caindo pelas costas
    sec = [("cachecol", [up + [0.05, 0.11, 0.1], up + [0.08, 0.2, 0.0], up + [0.1, 0.26, -0.14], up + [0.11, 0.3, -0.3]],
            "UpperChest")]
    c = Corpo(p, "heroi", sec)
    e, J = c.esc, c.J
    # corpo e roupa
    c.tronco("jaqueta", mat_quadril="bermuda", infla=0.018, k=0.06)
    c.pescoco("pele")
    c.bracos("jaqueta", infla=0.016, k=0.035, punho=("punho", 0.86, 0.016))
    c.bracos("pele", so=("antebraco",))
    c.maos("pele")
    c.pernas("bermuda", "pele", infla=0.0)
    c.pernas("bermuda", infla=0.022, so=("coxa",), k=0.04, prioridade=0.002)
    # barra da bermuda e bolsos cargo
    for lado, s in (("Left", 1), ("Right", -1)):
        j = J[f"{lado}LowerLeg"]
        e.toro(j + [0, 0, 0.05], c.t["joelho"] + 0.028, 0.012, "bermuda_barra", f"{lado}UpperLeg", k=0.006, prioridade=0.003)
        q = J[f"{lado}UpperLeg"]
        e.caixa((q + j) * 0.5 + [s * 0.08, -0.01, 0.02], (0.018, 0.05, 0.06), "bermuda_bolso", f"{lado}UpperLeg", r=0.01,
                k=0.01, prioridade=0.004, rot=rot_euler(0, 0, s * 8))
    c.pes("tenis", "sola", cano=0.05, mat_cano="meia", cadarco="branco", biqueira="sola")
    # jaqueta: zíper, gola alta e capuz caído nas costas
    up, ch = J["UpperChest"], J["Chest"]
    e.caixa(ch + [0, -0.128, 0.03], (0.006, 0.01, 0.17), "ziper", "Chest", r=0.004, k=0.008, prioridade=0.01)
    cx, cy = c.t["cintura"]
    e.elipsoide(J["Spine"] + [0, 0, -0.005], (cx + 0.035, cy + 0.035, 0.03), "jaqueta_barra", "Spine", k=0.012, prioridade=0.003)
    e.elipsoide(up + [0, 0.1, 0.11], (0.12, 0.07, 0.09), "capuz", "UpperChest", k=0.04)
    e.toro(J["Neck"] + [0, 0.0, 0.0], 0.07, 0.03, "jaqueta", "UpperChest", k=0.02, prioridade=0.003)
    # cachecol: volta no pescoço + pontas (ossos de balanço)
    e.toro(J["Neck"] + [0, -0.005, 0.03], 0.075, 0.032, "cachecol", "Neck", k=0.015, prioridade=0.01)
    pts = [J["Sec_cachecol_1"], J["Sec_cachecol_2"], J["Sec_cachecol_3"], J["Sec_cachecol_3.fim"]]
    for i in range(3):
        e.capsula(pts[i], pts[i + 1], 0.034 - i * 0.004, 0.03 - i * 0.004, "cachecol", f"Sec_cachecol_{i + 1}", k=0.012,
                  achatar=0.4, eixo_achatar=(0, 1, 0.3))
    # cabeça
    cab, r = c.cabeca("pele", "redonda", nariz="botao", queixo=0.4, largura=0.94)
    hb = J["Head"]
    H = p["cabeca"]
    # cabelo: calota + mechas espetadas para trás e para o lado (vento)
    e.elipsoide(cab + [0, 0.05, 0.06], (r * 1.04, r * 1.0, H * 0.42), "cabelo", "Head", k=0.02, prioridade=0.002)
    e.elipsoide(cab + [0, 0.1, -0.05], (r * 0.95, r * 0.75, H * 0.36), "cabelo", "Head", k=0.03, prioridade=0.002)
    mechas = [((0.0, -0.75, 0.85), (0.05, -0.2, 1.25), 0.06), ((0.4, -0.5, 0.8), (0.75, 0.1, 1.05), 0.05),
              ((-0.4, -0.55, 0.8), (-0.55, 0.2, 1.2), 0.05), ((0.1, 0.2, 1.0), (0.3, 0.9, 1.15), 0.055),
              ((-0.2, 0.3, 0.95), (-0.35, 0.95, 1.05), 0.05), ((0.6, 0.1, 0.7), (1.05, 0.5, 0.85), 0.04),
              ((-0.6, 0.0, 0.7), (-1.0, 0.5, 0.95), 0.04), ((0.0, 0.6, 0.7), (0.05, 1.15, 0.6), 0.05)]
    for (a, b, rr) in mechas:
        pa = cab + np.array(a) * [r, r, H * 0.5]
        pb = cab + np.array(b) * [r, r, H * 0.5]
        e.capsula(pa, pb, rr, 0.008, "cabelo", "Head", k=0.03, prioridade=0.002)
    # franja caindo na testa (três mechas de comprimentos diferentes)
    for (x0, x1, z1, rr) in ((-0.02, 0.06, 0.08, 0.035), (-0.075, -0.05, 0.14, 0.028), (0.075, 0.11, 0.16, 0.026)):
        e.capsula(cab + [x0, -r * 0.8, H * 0.3], cab + [x1, -r * 0.97, H * z1], rr, 0.008, "cabelo", "Head",
                  k=0.02, prioridade=0.002)
    # laterais e costeletas: cobre as têmporas até a orelha
    for s_ in (1, -1):
        e.elipsoide(cab + [s_ * r * 0.8, 0.02, H * 0.12], (r * 0.3, r * 0.62, H * 0.28), "cabelo", "Head", k=0.03,
                    prioridade=0.002)
        e.capsula(cab + [s_ * r * 0.9, -r * 0.3, H * 0.2], cab + [s_ * r * 0.93, -r * 0.38, -H * 0.06], 0.024, 0.01,
                  "cabelo", "Head", k=0.02, prioridade=0.002)
    # óculos de aviador na testa (rígido)
    for s in (1, -1):
        e.cilindro(cab + [s * 0.055, -r * 0.88, H * 0.3], 0.034, 0.014, "lente", "Head", rot=rot_euler(80, 0, 0),
                   rigido=True, k=0.004, prioridade=0.02)
        e.toro(cab + [s * 0.055, -r * 0.92, H * 0.3], 0.036, 0.009, "metal", "Head", rot=rot_euler(80, 0, 0),
               rigido=True, k=0.004, prioridade=0.02)
    e.toro(cab + [0, 0.0, H * 0.25], r * 1.04, 0.01, "couro", "Head", rot=rot_euler(-12, 0, 0), k=0.005, prioridade=0.015)
    c.rosto_def(olhos=dict(sep=0.058, z=0.018, rx=0.03, ry=0.04, iris="#3d8bd9", inclina=4),
                sobrancelha=dict(cor="#4a2a1c", inclina=8, grossura=0.0036),
                boca=dict(z=-0.062, larg=0.03, sorriso=0.75), nariz=dict(cor="#b5704a"),
                bochecha="#f08a7a", sardas="#a5643e")
    spec = {"materiais": {
        "pele": _m(PELE["media"], "pele"),
        "jaqueta": _m("#19b5a5", "tecido", escala=1.0, costura=True, desgaste=0.25),
        "jaqueta_barra": _m("#0f7f7a", "trico", escala=1.0),
        "punho": _m("#0f7f7a", "trico"),
        "capuz": _m("#139d90", "tecido", costura=True),
        "ziper": _m("#f2c94c", "metal"),
        "cachecol": _m("#ff6b5b", "listras", cor2="#ffd2a6", escala=0.06),
        "bermuda": _m("#c49a5a", "tecido", costura=True, desgaste=0.2),
        "bermuda_barra": _m("#a87d42", "tecido"),
        "bermuda_bolso": _m("#b88d4e", "tecido", costura=True),
        "tenis": _m("#f4f1ea", "couro", desgaste=0.2),
        "sola": _m("#ff6b5b", "liso"),
        "meia": _m("#ffd14a", "trico"),
        "branco": _m("#ffffff"),
        "cabelo": _m("#5a3422", "cabelo"),
        "lente": _m("#a6ecff", "liso"),
        "metal": _m("#c8a24a", "metal"),
        "couro": _m("#5b3a24", "couro"),
    }}
    estilo = {"nome": "confiante"}
    return c, spec, estilo


# ====================================================================== BRISA
def brisa():
    """Brisa: ágil, jaqueta bomber lilás curta com gola laranja, camiseta listrada,
    legging teal com joelheiras, tênis de cano alto, rabo de cavalo alto que
    balança e óculos de aviador na testa."""
    p = esq.proporcoes(cabeca=0.42, quadril_z=0.95, ombro_x=0.175, pe=0.22, chest_z=1.22)
    J0 = esq.juntas(p)
    hb = J0["Head"]
    H = p["cabeca"]
    topo = hb + [0, 0.11, H * 0.86]
    sec = [("rabo", [topo, topo + [0, 0.13, -0.02], topo + [0, 0.21, -0.17], topo + [0, 0.24, -0.4]], "Head")]
    c = Corpo(p, "agil", sec)
    e, J = c.esc, c.J
    c.tronco("camiseta", mat_quadril="legging", infla=0.006, k=0.05, so=("quadril", "barriga"))
    c.tronco("jaqueta", infla=0.022, k=0.06, so=("peito", "trapezio"))
    c.pescoco("pele")
    c.bracos("jaqueta", infla=0.02, k=0.035, punho=("punho", 0.88, 0.017))
    c.bracos("pele", so=("antebraco",))
    c.maos("pele")
    c.pernas("legging", infla=0.004)
    for lado, s_ in (("Left", 1), ("Right", -1)):
        j = J[f"{lado}LowerLeg"]
        e.elipsoide(j + [0, -0.045, 0.0], (0.058, 0.035, 0.06), "joelheira", f"{lado}LowerLeg", k=0.012, prioridade=0.01)
    c.pes("tenis", "sola", cano=0.13, mat_cano="tenis_cano", cadarco="cadarco", biqueira="sola")
    # barra da jaqueta curta (acima do umbigo) e gola
    ch, up = J["Chest"], J["UpperChest"]
    px, py = c.t["peito"]
    e.elipsoide(ch + [0, 0.0, -0.02], (px + 0.04, py + 0.04, 0.035), "punho", "Chest", k=0.012, prioridade=0.004)
    e.toro(J["Neck"] + [0, 0.008, -0.01], 0.072, 0.028, "gola", "UpperChest", k=0.015, prioridade=0.006)
    for s_ in (1, -1):
        e.caixa(up + [s_ * 0.07, -0.12, 0.0], (0.045, 0.012, 0.07), "gola", "UpperChest", r=0.008, k=0.012,
                prioridade=0.006, rot=rot_euler(-15, 0, s_ * 25))
    e.caixa(ch + [-0.09, -0.12, 0.08], (0.022, 0.008, 0.018), "remendo", "Chest", r=0.006, k=0.006, prioridade=0.012)
    # cabeça
    cab, r = c.cabeca("pele", "oval", nariz="botao", queixo=0.2, largura=0.96, nariz_tam=0.6, bochechas=0.92)
    e.elipsoide(cab + [0, 0.035, 0.05], (r * 1.05, r * 1.02, H * 0.42), "cabelo", "Head", k=0.02, prioridade=0.002)
    # franja de lado e mechas na frente das orelhas
    e.capsula(cab + [-0.07, -r * 0.8, H * 0.32], cab + [0.08, -r * 0.92, H * 0.12], 0.04, 0.015, "cabelo", "Head",
              k=0.025, prioridade=0.002)
    for s_ in (1, -1):
        e.capsula(cab + [s_ * r * 0.88, -r * 0.35, H * 0.18], cab + [s_ * r * 0.92, -r * 0.4, -H * 0.18], 0.028, 0.012,
                  "cabelo", "Head", k=0.02, prioridade=0.002)
    e.toro(topo + [0, -0.01, -0.01], 0.04, 0.018, "elastico", "Head", rot=rot_euler(-60, 0, 0), k=0.008, prioridade=0.01)
    pts = [J["Sec_rabo_1"], J["Sec_rabo_2"], J["Sec_rabo_3"], J["Sec_rabo_3.fim"]]
    raios = [(0.05, 0.068), (0.068, 0.06), (0.06, 0.018)]
    for i in range(3):
        e.capsula(pts[i], pts[i + 1], raios[i][0], raios[i][1], "cabelo", f"Sec_rabo_{i + 1}", k=0.02)
    # óculos de aviador no cabelo
    for s_ in (1, -1):
        e.cilindro(cab + [s_ * 0.06, -r * 0.6, H * 0.43], 0.034, 0.013, "lente", "Head", rot=rot_euler(45, 0, 0),
                   rigido=True, k=0.004, prioridade=0.02)
        e.toro(cab + [s_ * 0.06, -r * 0.63, H * 0.44], 0.036, 0.009, "metal", "Head", rot=rot_euler(45, 0, 0),
               rigido=True, k=0.004, prioridade=0.02)
        e.esfera(cab + [s_ * r * 1.0, 0.0, -H * 0.02], 0.014, "metal", "Head", k=0.004, prioridade=0.02)   # brinco
    e.toro(cab + [0, 0.02, H * 0.38], r * 1.03, 0.011, "couro", "Head", rot=rot_euler(-32, 0, 0), k=0.005, prioridade=0.015)
    c.rosto_def(olhos=dict(sep=0.056, z=0.018, rx=0.031, ry=0.042, iris="#2fb59a", inclina=8, cilios=True),
                sobrancelha=dict(cor="#3b2216", inclina=10, grossura=0.0028),
                boca=dict(z=-0.064, larg=0.026, sorriso=0.85, labio="#e2706a"), nariz=dict(cor="#b0684a", r=0.009),
                bochecha="#f28c8c")
    spec = {"materiais": {
        "pele": _m(PELE["morena"], "pele"),
        "camiseta": _m("#ffffff", "listras", cor2="#ff7a59", escala=0.035),
        "jaqueta": _m("#9b6ef0", "tecido", costura=True, desgaste=0.2),
        "punho": _m("#ff9a3c", "trico"),
        "gola": _m("#ff9a3c", "trico"),
        "remendo": _m("#ffd23c"),
        "legging": _m("#1f6f78", "tecido", escala=0.7),
        "joelheira": _m("#ff6b5b", "couro", desgaste=0.3),
        "tenis": _m("#f7f3ea", "couro", desgaste=0.15),
        "tenis_cano": _m("#ffd23c", "couro"),
        "cadarco": _m("#ff6b5b"),
        "sola": _m("#4b3cbf"),
        "cabelo": _m("#2c1a14", "cabelo"),
        "elastico": _m("#ff6b5b"),
        "lente": _m("#9ff0ff"),
        "metal": _m("#d9b24a", "metal"),
        "couro": _m("#4a2c1c", "couro"),
    }}
    estilo = {"nome": "agil", "inclina": 1.0, "ginga": 1.4, "quique": 1.2, "balanco": 1.15, "energia": 1.3,
              "base": -0.01, "pe_fora": 4.0, "joelho": 1.0, "passo": 1.05, "variacoes": ("alongar", "pulinhos")}
    return c, spec, estilo


# ====================================================================== GUARDIÃO
def guardiao():
    """Guardião: herói colossal de armadura azul-tormenta e dourado. Ombreiras
    enormes, peitoral com o emblema do vento, elmo com viseira (olhos que brilham),
    pluma e capa que balançam, manoplas e botas de placas."""
    p = esq.proporcoes(cabeca=0.37, quadril_z=0.9, ombro_x=0.23, ombro_z=1.4, pe=0.25, chest_z=1.2)
    J0 = esq.juntas(p)
    up0, hb = J0["UpperChest"], J0["Head"]
    H = p["cabeca"]
    # capa em linha reta (os painéis ficam coplanares e emendam sem degrau);
    # quem curva a capa no jogo são as molas
    a0, a1 = up0 + np.array([0, 0.17, 0.08]), up0 + np.array([0, 0.36, -0.84])
    sec = [("capa", [a0 + (a1 - a0) * t for t in (0.0, 1 / 3, 2 / 3, 1.0)],
            "UpperChest"),
           ("pluma", [hb + [0, 0.02, H * 0.95], hb + [0, 0.12, H * 1.05], hb + [0, 0.24, H * 0.98], hb + [0, 0.32, H * 0.82]],
            "Head")]
    c = Corpo(p, "colosso", sec)
    e, J = c.esc, c.J
    # corpo (malha por baixo, só aparece nas juntas)
    c.tronco("malha", infla=0.01, k=0.06)
    c.pescoco("malha", infla=0.01)
    c.bracos("malha", infla=0.01)
    c.pernas("malha", infla=0.01)
    c.maos("manopla", escala=1.32)
    ch, up, hips = J["Chest"], J["UpperChest"], J["Hips"]
    px, py = c.t["peito"]
    # peitoral (duas peças: barriga e peito) + emblema
    e.elipsoide(ch + [0, -0.01, 0.07], (px + 0.03, py + 0.035, 0.16), "armadura", "Chest", k=0.03, prioridade=0.01)
    e.elipsoide(up + [0, 0.0, 0.0], (px * 0.98 + 0.03, py * 0.92 + 0.03, 0.1), "armadura", "UpperChest", k=0.03, prioridade=0.01)
    e.elipsoide((J["Spine"] + ch) * 0.5 + [0, -0.01, -0.02], (c.t["cintura"][0] + 0.03, c.t["cintura"][1] + 0.03, 0.08),
                "armadura2", "Spine", k=0.02, prioridade=0.01)
    e.toro(ch + [0, -py - 0.04, 0.09], 0.05, 0.012, "ouro", "Chest", rot=rot_euler(90, 0, 0), k=0.006, prioridade=0.02)
    e.esfera(ch + [0, -py - 0.035, 0.09], 0.03, "gema", "Chest", k=0.008, prioridade=0.02)
    e.toro(ch + [0, 0.0, 0.0], px + 0.012, 0.012, "ouro", "Chest", k=0.008, prioridade=0.015)
    # cinto e saiote de placas
    e.toro(hips + [0, 0, 0.06], c.t["quadril"][0] + 0.03, 0.03, "couro", "Hips", k=0.01, prioridade=0.012)
    e.caixa(hips + [0, -c.t["quadril"][1] - 0.04, 0.06], (0.04, 0.012, 0.035), "ouro", "Hips", r=0.008, k=0.006, prioridade=0.02)
    for a in (-60, -25, 25, 60, 150, 210):
        rr = np.radians(a)
        pos = hips + [np.sin(rr) * (c.t["quadril"][0] + 0.02), -np.cos(rr) * (c.t["quadril"][1] + 0.02), -0.04]
        osso = "LeftUpperLeg" if np.sin(rr) > 0.3 else ("RightUpperLeg" if np.sin(rr) < -0.3 else "Hips")
        e.caixa(pos, (0.055, 0.012, 0.075), "armadura2", osso, r=0.01, k=0.006, prioridade=0.008,
                rot=rot_euler(-8, 0, -a), rigido=True)
    # ombreiras (rígidas, em camadas) e braçadeiras
    for lado, s_ in (("Left", 1), ("Right", -1)):
        o = J[f"{lado}UpperArm"]
        d = J[f"{lado}LowerArm"] - o
        d = d / np.linalg.norm(d)
        R = base_de(d, (0, 0, 1))
        e.elipsoide(o + [s_ * 0.03, 0, 0.05], (0.13, 0.15, 0.1), "armadura", f"{lado}UpperArm", k=0.01, prioridade=0.03,
                    rigido=True, rot=rot_euler(0, s_ * -25, 0))
        e.elipsoide(o + [s_ * 0.08, 0, -0.01], (0.1, 0.13, 0.07), "armadura2", f"{lado}UpperArm", k=0.01, prioridade=0.031,
                    rigido=True, rot=rot_euler(0, s_ * -45, 0))
        e.toro(o + [s_ * 0.04, 0, 0.08], 0.11, 0.012, "ouro", f"{lado}UpperArm", k=0.006, prioridade=0.035, rigido=True,
               rot=rot_euler(0, s_ * -25, 0))
        cot, pul = J[f"{lado}LowerArm"], J[f"{lado}Hand"]
        c.cap(cot + (pul - cot) * 0.3, pul - (pul - cot) * 0.02, c.t["antebraco"][0] + 0.022, c.t["pulso"] + 0.03,
              "manopla", f"{lado}LowerArm", k=0.012, prioridade=0.01)
        e.toro(pul - (pul - cot) * 0.03, c.t["pulso"] + 0.03, 0.012, "ouro", f"{lado}LowerArm", k=0.006, prioridade=0.02,
               rot=base_de(pul - cot, (0, -1, 0))[:, [0, 2, 1]])
        # coxote e grevas
        q, j, tz = J[f"{lado}UpperLeg"], J[f"{lado}LowerLeg"], J[f"{lado}Foot"]
        c.cap(q + (j - q) * 0.25, j - (j - q) * 0.1, c.t["coxa"] + 0.02, c.t["joelho"] + 0.02, "armadura2",
              f"{lado}UpperLeg", k=0.015, prioridade=0.01)
        e.elipsoide(j + [0, -0.06, 0.01], (0.065, 0.045, 0.07), "armadura", f"{lado}LowerLeg", k=0.01, prioridade=0.02,
                    rigido=True)
        c.cap(j + (tz - j) * 0.15, tz + [0, 0, 0.04], c.t["panturrilha"] + 0.025, c.t["tornozelo"] + 0.03, "armadura",
              f"{lado}LowerLeg", k=0.015, prioridade=0.01)
    c.pes("bota", "sola", altura=1.15, bico=1.1)
    # capa: painéis finos que alargam para baixo, presos às costas
    pts = [J["Sec_capa_1"], J["Sec_capa_2"], J["Sec_capa_3"], J["Sec_capa_3.fim"]]
    for i in range(3):
        a, b = np.asarray(pts[i]), np.asarray(pts[i + 1])
        d = b - a
        L = np.linalg.norm(d)
        R = base_de(d, (0, 1, 0))
        e.caixa((a + b) * 0.5, (0.23, L * 0.5 + (0.03 if i == 0 else 0.0), 0.014), "capa", f"Sec_capa_{i + 1}",
                r=0.014, rot=R, k=0.03 if i == 0 else 0.003, prioridade=0.03)
        # o Decimate achataria a capa em triângulos enormes (a textura sairia
        # com manchas da armadura): guarda mais vértices nela
        c.preserva.append(((a + b) * 0.5, 0.2))
    for s_ in (1, -1):
        e.esfera(up + [s_ * 0.13, -0.08, 0.06], 0.035, "ouro", "UpperChest", k=0.008, prioridade=0.03)
    # elmo
    base = J["Head"]
    rc = H * 0.5
    cc = base + [0, 0.0, H * 0.48]
    e.elipsoide(cc, (rc * 0.95, rc, H * 0.55), "armadura", "Head", k=0.01, rigido=True)
    e.toro(cc + [0, 0, -H * 0.05], rc * 0.98, 0.016, "ouro", "Head", k=0.005, rigido=True, prioridade=0.01)
    e.caixa(cc + [0, 0, H * 0.32], (0.016, rc * 0.95, 0.03), "ouro", "Head", r=0.012, k=0.01, rigido=True, prioridade=0.01)
    # viseira escura (onde ficam os olhos) e grade da boca
    e.elipsoide(cc + [0, -rc * 0.62, -H * 0.02], (rc * 0.72, rc * 0.42, H * 0.17), "visor", "Head", k=0.01,
                rigido=True, prioridade=0.02)
    e.caixa(cc + [0, -rc * 0.82, -H * 0.27], (rc * 0.5, 0.04, H * 0.09), "armadura2", "Head", r=0.025, k=0.02,
            rigido=True, prioridade=0.015)
    for s_ in (1, -1):
        e.capsula(cc + [s_ * rc * 0.85, 0.0, H * 0.15], cc + [s_ * rc * 1.45, 0.06, H * 0.55], 0.03, 0.008, "ouro", "Head",
                  k=0.015, rigido=True, prioridade=0.02)   # asas do elmo
    pts = [J["Sec_pluma_1"], J["Sec_pluma_2"], J["Sec_pluma_3"], J["Sec_pluma_3.fim"]]
    for i in range(3):
        e.capsula(pts[i], pts[i + 1], 0.05 - i * 0.008, 0.045 - i * 0.012, "pluma", f"Sec_pluma_{i + 1}", k=0.02,
                  achatar=0.45, eixo_achatar=(1, 0, 0))
    c.preserva.append((cc + [0, -rc, 0], rc * 1.2))
    cz = cc[2] - H * 0.02
    c.rosto_geo = dict(cx=0.0, cz=cz, largura=rc * 1.7, altura=H * 0.5, r=rc, cy=cc[1], material="visor")

    def mascara(P, cz=cz, rc=rc, cy=cc[1]):
        return (P[:, 1] < cy - rc * 0.4) & (np.abs(P[:, 0]) < rc * 0.8) & (np.abs(P[:, 2] - cz) < H * 0.22)
    c.rosto_geo["mascara"] = mascara
    c.rosto_def(tipo="humano", olhos=dict(sep=0.045, z=0.0, rx=0.022, ry=0.014, iris="#7df9ff", estilo="brilho"),
                boca=dict(z=-0.2), linha="#7df9ff")
    spec = {"materiais": {
        "malha": _m("#5d6b8a", "trico", escala=0.6),
        "armadura": _m("#3c4fc4", "metal", desgaste=0.5),
        "armadura2": _m("#2c3a96", "metal", desgaste=0.45),
        "ouro": _m("#f2c14e", "metal", desgaste=0.6),
        "gema": _m("#7df9ff"),
        "visor": _m("#141629", "liso"),
        "manopla": _m("#3c4fc4", "metal", desgaste=0.5),
        "couro": _m("#6b4029", "couro", costura=True),
        "bota": _m("#2c3a96", "metal", desgaste=0.5),
        "sola": _m("#2a2026", "couro"),
        "capa": _m("#d8443c", "tecido", costura=True, cor_costura="#f2c14e"),
        "pluma": _m("#ffffff", "cabelo"),
    }, "linhas": True}
    estilo = {"nome": "colosso", "inclina": -2.0, "cabeca": -2.0, "bracos": 14.0, "cotovelo": 10.0, "base": 0.04,
              "pe_fora": 10.0, "joelho": 8.0, "quique": 0.7, "ginga": 0.6, "balanco": 0.8, "peso": 1.4, "energia": 0.7,
              "passo": 0.95, "variacoes": ("bater_peito", "olhar_volta")}
    return c, spec, estilo


SKINS = {
    "recruta_base_01": recruta,
    "recruta_brisa_01": brisa,
    "guardiao_01": guardiao,
}
