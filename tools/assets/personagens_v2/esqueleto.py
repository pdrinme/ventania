"""Esqueleto v2 dos personagens do Ventania.

Nomes do SkeletonProfileHumanoid da Godot nos ossos principais (o IK das armas,
a mira do tronco e o ItemRig procuram por eles). Novidades em relação ao v1:
  - coluna em três partes (Spine, Chest, UpperChest);
  - mãos com polegar, indicador e um grupo para os outros dedos (2 falanges cada);
  - dedos do pé (Toes);
  - pose de repouso em A (braços 45° abaixo da horizontal): ombro deforma melhor;
  - PROPORÇÕES POR SKIN (pernas, tronco, ombros, cabeça, pés);
  - cadeias secundárias "Sec_<nome>_<i>" (cabelo, cachecol, capa...), que a Godot
    simula com SpringBoneSimulator3D.

Contratos com o gameplay (não mudam entre skins): altura dos ombros ~1,39 m,
osso Chest com origem perto de 1,2 m (o ItemRig mede os ombros a partir dele),
braço do ombro ao centro da mão ~0,58 m (alcance do IK das armas).

Coordenadas Blender: Z para cima, frente = -Y, esquerda = +X.
"""

import math

import numpy as np

A_POSE = 45.0          # graus abaixo da horizontal

PADRAO = {
    "quadril_z": 0.93,          # altura da junta do quadril (coxa)
    "quadril_x": 0.10,          # meia distância entre as coxas
    "joelho_t": 0.5,            # posição do joelho entre quadril e tornozelo
    "tornozelo_z": 0.10,
    "pe": 0.21,                 # comprimento do pé (calcanhar até a ponta)
    "calcanhar": 0.05,          # quanto o calcanhar fica atrás do tornozelo
    "ombro_z": 1.39,
    "ombro_x": 0.19,            # junta do ombro (cabeça do UpperArm)
    "braco": 0.27,
    "antebraco": 0.25,
    "mao": 0.085,               # pulso até a base dos dedos
    "dedo": 0.075,              # comprimento dos dedos (2 falanges)
    "pescoco_z": 1.45,
    "cabeca": 0.40,             # altura da cabeça (do pescoço ao topo)
    "chest_z": 1.21,
}


def proporcoes(**mud):
    p = dict(PADRAO)
    p.update(mud)
    return p


def _v(*a):
    return np.array(a, dtype=float)


def ossos(p, secundarios=()):
    """Lista [(nome, cabeça, cauda, pai)] em coordenadas Blender."""
    qz = p["quadril_z"]
    hips = _v(0, 0, qz + 0.05)
    spine = _v(0, 0, qz + 0.15)
    chest = _v(0, 0, p["chest_z"])
    upper = _v(0, 0, (p["chest_z"] + p["ombro_z"]) * 0.5 + 0.02)
    neck = _v(0, 0, p["pescoco_z"])
    head = _v(0, 0.005, p["pescoco_z"] + 0.07)
    topo = head + _v(0, 0, p["cabeca"] - 0.07)
    L = [
        ("Root", _v(0, 0, 0), _v(0, 0, 0.15), None),
        ("Hips", hips, spine, "Root"),
        ("Spine", spine, chest, "Hips"),
        ("Chest", chest, upper, "Spine"),
        ("UpperChest", upper, neck, "Chest"),
        ("Neck", neck, head, "UpperChest"),
        ("Head", head, topo, "Neck"),
    ]
    a = math.radians(A_POSE)
    for lado, s in (("Left", 1), ("Right", -1)):
        d = _v(s * math.cos(a), 0, -math.sin(a))          # direção do braço em A
        ombro = _v(s * p["ombro_x"], 0, p["ombro_z"])
        clav = _v(s * 0.045, -0.01, p["ombro_z"] - 0.01)
        cot = ombro + d * p["braco"]
        pulso = cot + d * p["antebraco"]
        base = pulso + d * p["mao"]
        ponta = base + d * p["dedo"]
        # palma voltada para o corpo: polegar à frente (-Y)
        L += [
            (f"{lado}Shoulder", clav, ombro, "UpperChest"),
            (f"{lado}UpperArm", ombro, cot, f"{lado}Shoulder"),
            (f"{lado}LowerArm", cot, pulso, f"{lado}UpperArm"),
            (f"{lado}Hand", pulso, base, f"{lado}LowerArm"),
        ]
        pol0 = pulso + d * 0.025 + _v(0, -0.035, 0)
        pol1 = pol0 + (d * 0.6 + _v(0, -0.55, 0)) * 0.045 / np.linalg.norm(d * 0.6 + _v(0, -0.55, 0))
        pol2 = pol1 + d * 0.04
        ind0 = base + _v(0, -0.022, 0)
        med0 = base + _v(0, 0.014, 0)
        for nome, b0, comp in (("Index", ind0, p["dedo"]), ("Fingers", med0, p["dedo"] * 0.95)):
            m = b0 + d * comp * 0.5
            L += [(f"{lado}{nome}1", b0, m, f"{lado}Hand"), (f"{lado}{nome}2", m, b0 + d * comp, f"{lado}{nome}1")]
        L += [(f"{lado}Thumb1", pol0, pol1, f"{lado}Hand"), (f"{lado}Thumb2", pol1, pol2, f"{lado}Thumb1")]
        # pernas
        q = _v(s * p["quadril_x"], 0, qz)
        tz = p["tornozelo_z"]
        tor = _v(s * p["quadril_x"], 0.01, tz)
        joe = q + (tor - q) * p["joelho_t"] + _v(0, -0.012, 0)
        bola = _v(s * p["quadril_x"], -(p["pe"] - p["calcanhar"]) * 0.68, 0.035)
        ponta_pe = _v(s * p["quadril_x"], -(p["pe"] - p["calcanhar"]), 0.03)
        L += [
            (f"{lado}UpperLeg", q, joe, "Hips"),
            (f"{lado}LowerLeg", joe, tor, f"{lado}UpperLeg"),
            (f"{lado}Foot", tor, bola, f"{lado}LowerLeg"),
            (f"{lado}Toes", bola, ponta_pe, f"{lado}Foot"),
        ]
    for nome, pontos, pai in secundarios:
        pts = [np.asarray(x, float) for x in pontos]
        anterior = pai
        for i in range(len(pts) - 1):
            n = f"Sec_{nome}_{i + 1}"
            L.append((n, pts[i], pts[i + 1], anterior))
            anterior = n
    return L


def juntas(p):
    """Posições úteis para a escultura (dicionário nome -> ponto)."""
    J = {}
    for nome, cab, cau, _ in ossos(p):
        J[nome] = cab
        J[nome + ".fim"] = cau
    return J


def criar_blender(p, secundarios=(), nome="esqueleto_v2"):
    """Cria a armadura no Blender e devolve o objeto."""
    import bpy
    from mathutils import Vector
    dados = bpy.data.armatures.new(nome)
    arm = bpy.data.objects.new(nome, dados)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    lista = ossos(p, secundarios)
    for n, cab, cau, pai in lista:
        b = dados.edit_bones.new(n)
        b.head, b.tail = Vector(cab), Vector(cau)
        # rolo: eixo Z do osso para a frente (-Y) quando possível; dedos com Z na palma
        y = (Vector(cau) - Vector(cab)).normalized()
        frente = Vector((0, -1, 0))
        if abs(y.dot(frente)) > 0.9:
            frente = Vector((0, 0, 1))
        b.align_roll(frente)
        if pai:
            b.parent = dados.edit_bones[pai]
            b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm
