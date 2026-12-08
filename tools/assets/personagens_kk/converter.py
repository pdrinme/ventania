"""Personagens sobre a base KayKit (CC0, Kay Lousberg).

Pega um personagem do pacote "Adventurers" e as animações da biblioteca KayKit
(mesmo esqueleto Rig_Medium), e entrega um GLB pronto para o jogo:

1. tira armas/escudos e os ossos de controle de IK do Blender;
2. reproporciona o corpo (pernas mais longas, cabeça menor) para caber nas
   hitboxes do jogo (cabeça em ~1,62 m, ver gameplay/combat/hitbox.gd);
3. renomeia os ossos para os nomes humanoides da Godot que o jogo usa
   (Hips, Spine, Chest, Head, LeftUpperArm, LeftHand, ...);
4. junta tudo numa malha só (1 draw call) e aplica a customização da skin
   (skins.py: cores da paleta, peças escondidas, acessórios);
5. escolhe e renomeia os clipes para os nomes do jogo, ajusta o tempo da
   locomoção para os pés não patinarem na velocidade do jogo, e exporta.

Uso: .venv-bpy/bin/python tools/assets/personagens_kk/converter.py [ids...]
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
KK = os.path.join(RAIZ, "assets_src", "terceiros", "kaykit")
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "tools", "assets", "blender"))

import skins  # noqa: E402

ALTURA = 1.86            # topo da cabeça (m)
NOMES = {"root": "Root", "hips": "Hips", "spine": "Spine", "chest": "Chest", "head": "Head"}
for _s, _L in (("l", "Left"), ("r", "Right")):
    NOMES.update({f"upperarm.{_s}": f"{_L}UpperArm", f"lowerarm.{_s}": f"{_L}LowerArm", f"wrist.{_s}": f"{_L}Hand",
                  f"hand.{_s}": f"{_L}Palm", f"handslot.{_s}": f"{_L}HandSlot", f"upperleg.{_s}": f"{_L}UpperLeg",
                  f"lowerleg.{_s}": f"{_L}LowerLeg", f"foot.{_s}": f"{_L}Foot", f"toes.{_s}": f"{_L}Toes"})
PERNA = {"upperleg.l", "lowerleg.l", "foot.l", "toes.l", "upperleg.r", "lowerleg.r", "foot.r", "toes.r"}

# clipe do jogo <- clipe KayKit. "-loop" no nome: a Godot importa em loop.
# vel: velocidade do jogo (m/s) para a qual o passo é ajustado (sem patinar).
CLIPES = [
    ("idle-loop", "Idle", None),
    ("caminhar-loop", "Walking_A", 1.8),
    ("andar-loop", "Running_A", 4.5),
    ("correr-loop", "Running_HoldingRifle", 6.5),
    ("agachado-loop", "Crouching", None),
    ("agachado_andar-loop", "Sneaking", 2.5),
    ("pular", "Jump_Start", None),
    ("queda-loop", "Jump_Idle", None),
    ("aterrissar", "Jump_Land", None),
    ("aterrissar_pesado", "Jump_Land", None),
    ("saltar", "Jump_Start", None),
    ("queda_livre-loop", "Jump_Idle", None),
    ("mergulho-loop", "Jump_Idle", None),
    ("planador-loop", "Jump_Idle", None),
    ("planador_abrir", "Jump_Start", None),
    ("preparar-loop", "Idle_B", None),
    ("eliminado", "Death_A", None),
    ("acenar", "Waving", None),
    ("rastejar-loop", "Crawling", None),
    ("interagir", "Interact", None),
    ("pegar", "PickUp", None),
    ("dano", "Hit_A", None),
    ("idle_var1", "Idle_B", None),
    ("idle_var2", "Cheering", None),
]
# reações somadas ao tronco por cima de tudo (pawn_visual REACOES): chaves de
# rotação (graus em X = inclinar para a frente, Z = girar) em Spine e Chest.
REACOES = {
    "reacao_tiro": [(0.0, 0, 0), (0.03, -6, 0), (0.2, 0, 0)],
    "reacao_recarga": [(0.0, 0, 0), (0.25, 9, 8), (0.7, 9, -6), (1.0, 0, 0)],
    "reacao_equipar": [(0.0, 0, 0), (0.15, 7, 4), (0.4, 0, 0)],
}
ANIM_EXTRAS = ["Rig_Medium_General.glb", "Rig_Medium_MovementBasic.glb", "Rig_Medium_MovementAdvanced.glb",
               "Rig_Medium_Simulation.glb"]


# ------------------------------------------------------------------ cena
def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def importar(caminho):
    antes = set(bpy.data.objects)
    acoes_antes = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=caminho)
    return [o for o in bpy.data.objects if o not in antes], [a for a in bpy.data.actions if a not in acoes_antes]


def _por_osso_em_grupo(o):
    """Peça presa a um osso (capacete, capa, chapéu) vira malha com peso 1 nesse osso,
    em coordenadas do mundo (pose de repouso)."""
    mw = o.matrix_world.copy()
    osso = o.parent_bone if o.parent_type == "BONE" else ""
    o.parent = None
    o.matrix_world = mw
    for s in bpy.context.selected_objects:
        s.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    if osso:
        g = o.vertex_groups.new(name=osso)
        g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")


def montar(pecas):
    """pecas: ["Mage:Head", "Rogue:Body", ...]. Importa cada personagem-base uma vez,
    fica com a armadura do primeiro e com as malhas pedidas. Devolve
    (armadura, malhas, ações do primeiro, {malha: personagem de origem})."""
    bases = []
    for p in pecas:
        b = p.split(":")[0]
        if b not in bases:
            bases.append(b)
    arm, acoes, malhas, origem = None, [], [], {}
    for b in bases:
        novos, acs = importar(os.path.join(KK, "adventurers", b + ".glb"))
        a = next(o for o in novos if o.type == "ARMATURE")
        a.animation_data_clear()
        a.data.pose_position = "REST"
        bpy.context.view_layer.update()
        quero = {p.split(":")[1] for p in pecas if p.split(":")[0] == b}
        for o in novos:
            if o.type != "MESH":
                continue
            parte = o.name.split(".")[0]
            parte = parte[len(b) + 1:] if parte.startswith(b + "_") else parte
            if parte in quero:
                _por_osso_em_grupo(o)
                malhas.append(o)
                origem[o.name] = b
            else:
                bpy.data.objects.remove(o)
        if arm is None:
            arm, acoes = a, acs
        else:
            bpy.data.objects.remove(a)
            for x in acs:
                bpy.data.actions.remove(x)
    return arm, malhas, acoes, origem


def textura_de(origem):
    """Caminho da paleta de uma malha: personagem-base ou 'prop:<arquivo>'."""
    if origem.startswith("prop:"):
        return os.path.join(KK, "props", origem[5:])
    if origem.startswith("acc:"):
        return origem[4:]
    return os.path.join(KK, "adventurers", origem.lower().split("_")[0] + "_texture.png")


def props(arm, lista, malhas, origem):
    """Acessórios KayKit (abóbora, caixote, cacto...) presos a um osso.
    p: {"arq", "osso", "tam" (maior medida, m da escala KayKit), "pos" (do osso),
        "rot" (graus), "fora": nomes de nós a descartar}"""
    from mathutils import Euler
    for p in lista:
        novos, acs = importar(os.path.join(KK, "props", p["arq"]))
        for a in acs:
            bpy.data.actions.remove(a)
        ms = [o for o in novos if o.type == "MESH" and not any(f in o.name for f in p.get("fora", ()))]
        for o in novos:
            if o not in ms:
                bpy.data.objects.remove(o)
        for o in ms:
            for s_ in bpy.context.selected_objects:
                s_.select_set(False)
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            o.parent = None
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        pts = [v.co.copy() for o in ms for v in o.data.vertices]
        lo = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
        hi = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
        esc = p.get("tam", 1.0) / max(hi - lo)
        centro = (lo + hi) * 0.5
        R = Euler([math.radians(a) for a in p.get("rot", (0, 0, 0))]).to_matrix()
        alvo = arm.data.bones[p["osso"]].head_local + Vector(p.get("pos", (0, 0, 0)))
        tex = None
        for o in ms:
            for v in o.data.vertices:
                v.co = alvo + R @ ((v.co - centro) * esc)
            g = o.vertex_groups.new(name=p["osso"])
            g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
            for m in o.data.materials:
                for n in (m.node_tree.nodes if m and m.node_tree else []):
                    if n.type == "TEX_IMAGE" and n.image:
                        tex = os.path.basename(n.image.filepath)
            origem[o.name] = "prop:" + (p.get("tex") or tex)
            malhas.append(o)


def remodelar(arm, malhas, k_perna, s_cabeca, s_total):
    """Reproporciona o corpo (pernas, cabeça) e aplica a escala final.
    Cada osso tem uma função de deslocamento; o vértice usa a média pelos pesos."""
    B = arm.data.bones
    z_t = B["foot.l"].head_local.z          # tornozelo
    z_q = B["upperleg.l"].head_local.z       # quadril (articulação)
    d = (z_q - z_t) * (k_perna - 1.0)
    N = B["head"].head_local.copy()          # pescoço

    def f_perna(p):
        z = p.z if p.z <= z_t else z_t + (p.z - z_t) * k_perna
        return Vector((p.x, p.y, z)) * s_total

    def f_corpo(p):
        return (p + Vector((0, 0, d))) * s_total

    def f_cabeca(p):
        return (N + (p - N) * s_cabeca + Vector((0, 0, d))) * s_total

    def f_de(osso):
        if osso in PERNA:
            return f_perna
        if osso == "head":
            return f_cabeca
        if osso == "root":
            return lambda p: p * s_total
        return f_corpo

    for o in malhas:
        nomes = {g.index: g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            soma, acc = 0.0, Vector()
            for g in v.groups:
                n = nomes.get(g.group)
                if n is None or g.weight <= 0:
                    continue
                acc += f_de(n)(v.co) * g.weight
                soma += g.weight
            v.co = acc / soma if soma > 0 else v.co * s_total
    bpy.context.view_layer.objects.active = arm
    for s in bpy.context.selected_objects:
        s.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb):
        if b.name not in NOMES:          # ossos de controle de IK do Blender
            eb.remove(b)
    for b in eb:
        f = f_de(b.name)
        b.head, b.tail = f(b.head.copy()), f(b.tail.copy())
    bpy.ops.object.mode_set(mode="OBJECT")
    return d


def juntar(arm, malhas, nome):
    for s in bpy.context.selected_objects:
        s.select_set(False)
    for o in malhas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = malhas[0]
    if len(malhas) > 1:
        bpy.ops.object.join()
    o = malhas[0]
    o.name = nome
    o.data.name = nome
    o.parent = arm
    mod = o.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    # sem grupos de ossos que não existem mais
    for g in list(o.vertex_groups):
        if g.name not in NOMES:
            o.vertex_groups.remove(g)
    return o


def renomear_ossos(arm, malha):
    for velho, novo in NOMES.items():
        if velho in arm.data.bones:
            arm.data.bones[velho].name = novo
    for g in malha.vertex_groups:
        if g.name in NOMES:
            g.name = NOMES[g.name]


# ------------------------------------------------------------------ animação
def _acao_jogo(origem, nome, escala_pos, tempo):
    """Cópia da ação com caminhos renomeados, posições escaladas e tempo esticado."""
    a = origem.copy()
    a.name = nome
    import re
    padrao = re.compile(r'pose\.bones\["([^"]+)"\]')

    def caminho(dp):
        m = padrao.search(dp)
        if not m:
            return None
        velho = m.group(1)
        if velho not in NOMES:
            return None
        return dp.replace(f'["{velho}"]', f'["{NOMES[velho]}"]')

    curvas = list(a.fcurves) if hasattr(a, "fcurves") else []
    if not curvas:
        # Blender 5: canais em camadas/faixas
        for camada in a.layers:
            for faixa in camada.strips:
                for bag in faixa.channelbags:
                    curvas.extend(bag.fcurves)
    remover = []
    for fc in curvas:
        novo = caminho(fc.data_path)
        if novo is None:
            remover.append(fc)
            continue
        fc.data_path = novo
        esc = escala_pos if fc.data_path.endswith("location") else 1.0
        for k in fc.keyframe_points:
            k.co.x *= tempo
            k.handle_left.x *= tempo
            k.handle_right.x *= tempo
            k.co.y *= esc
            k.handle_left.y *= esc
            k.handle_right.y *= esc
    for fc in remover:
        try:
            fc.id_data.fcurves.remove(fc)
        except Exception:
            for camada in a.layers:
                for faixa in camada.strips:
                    for bag in faixa.channelbags:
                        if fc in list(bag.fcurves):
                            bag.fcurves.remove(fc)
    return a


def _passo(arm, acao):
    """Velocidade do pé de apoio no clipe (m/s): quanto o pé mais baixo anda para
    trás em relação ao quadril, por segundo, enquanto está no chão."""
    arm.animation_data_create()
    arm.animation_data.action = acao
    if hasattr(acao, "slots") and len(acao.slots):
        arm.animation_data.action_slot = acao.slots[0]
    f0, f1 = acao.frame_range
    fps = bpy.context.scene.render.fps
    pb = arm.pose.bones
    amostras = []
    f = f0
    while f <= f1:
        bpy.context.scene.frame_set(int(f))
        pe = []
        for lado in ("Left", "Right"):
            p = arm.matrix_world @ pb[f"{lado}Foot"].head
            q = arm.matrix_world @ pb["Hips"].head
            pe.append((p.z, p.y - q.y))
        amostras.append(min(pe))
        f += 1
    arm.animation_data.action = None
    vels = []
    for i in range(1, len(amostras)):
        (z0, y0), (z1, y1) = amostras[i - 1], amostras[i]
        if max(z0, z1) < min(a[0] for a in amostras) + 0.03:   # pé no chão
            vels.append(abs(y1 - y0) * fps)
    return sorted(vels)[len(vels) // 2] if vels else 0.0


def animar(arm, acoes_base, escala_pos, extras_feitos):
    por_nome = {}
    for a in acoes_base + extras_feitos:
        por_nome.setdefault(a.name.split(".")[0], a)
    arm.animation_data_create()
    feitas = []
    for nome_jogo, nome_kk, vel in CLIPES:
        org = por_nome.get(nome_kk)
        if org is None:
            print("FALTA clipe", nome_kk)
            continue
        a = _acao_jogo(org, nome_jogo, escala_pos, 1.0)
        if vel:
            v = _passo(arm, a)
            if v > 0.05:
                # passo do clipe -> velocidade do jogo: estica ou encurta o tempo
                fator = min(1.4, max(0.55, v / vel))
                a2 = _acao_jogo(org, nome_jogo + "_t", escala_pos, fator)
                bpy.data.actions.remove(a)
                a = a2
                a.name = nome_jogo
                print(f"  {nome_jogo}: passo {v:.2f} m/s -> {vel} m/s (tempo x{fator:.2f})")
        feitas.append(a)
    fps = bpy.context.scene.render.fps
    from mathutils import Euler
    for nome, chaves in REACOES.items():
        a = bpy.data.actions.new(nome)
        arm.animation_data.action = a
        if hasattr(a, "slots") and len(a.slots):
            arm.animation_data.action_slot = a.slots[0]
        for t, px, rz in chaves:
            for osso, peso in (("Spine", 0.4), ("Chest", 0.6)):
                pb = arm.pose.bones[osso]
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Euler((math.radians(px * peso), 0, math.radians(rz * peso))).to_quaternion()
                pb.keyframe_insert("rotation_quaternion", frame=1 + t * fps)
        for osso in ("Spine", "Chest"):
            arm.pose.bones[osso].rotation_quaternion = (1, 0, 0, 0)
        arm.animation_data.action = None
        feitas.append(a)
    for a in feitas:
        tr = arm.animation_data.nla_tracks.new()
        tr.name = a.name
        st = tr.strips.new(a.name, int(a.frame_range[0]), a)
        st.name = a.name
        tr.mute = False
    arm.animation_data.action = None
    return feitas


# ------------------------------------------------------------------ skin
def colorir(caminho, trocas):
    """Paleta KayKit: 8 x 4 faixas de gradiente (cada peça aponta as UVs para uma
    faixa). trocas: {(coluna, linha): "#rrggbb"}, linha 0 no topo da imagem. A cor
    nova multiplica o gradiente original (mantém o sombreado pintado).
    Devolve RGBA (h, w, 4) de baixo para cima, como o Blender guarda."""
    import numpy as np
    img = bpy.data.images.load(caminho)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    cw, ch = w // 8, h // 4
    for (col, lin), cor in dict(trocas).items():
        para = np.array([int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        y0, y1 = h - (lin + 1) * ch, h - lin * ch
        x0, x1 = col * cw, (col + 1) * cw
        bloco = px[y0:y1, x0:x1, :3]
        media = bloco.reshape(-1, 3).mean(0)
        lum = bloco.mean(2, keepdims=True) / max(media.mean(), 1e-3)
        px[y0:y1, x0:x1, :3] = np.clip(para * lum, 0, 1)
    return px


def atlas(malhas, origem, cores, asset_id):
    """Uma textura só: as paletas usadas (personagens-base e props, já recoloridas)
    num atlas 2x2 de 1024 px; as UVs de cada malha vão para a sua célula."""
    import numpy as np
    fontes = sorted(set(origem[o.name] for o in malhas))
    assert len(fontes) <= 4, f"no máximo 4 paletas por skin: {fontes}"
    T, C = 1024, 512
    px = np.zeros((T, T, 4), np.float32)
    px[..., 3] = 1
    cel = {}
    for i, f in enumerate(fontes):
        chave = f[5:].split(".")[0] if f.startswith("prop:") else ("acc" if f.startswith("acc:") else f)
        img = colorir(textura_de(f), cores.get(chave, {}))
        h, w = img.shape[:2]
        iy = np.linspace(0, h - 1, C).astype(int)
        ix = np.linspace(0, w - 1, C).astype(int)
        ox, oy = (i % 2) * C, (i // 2) * C
        px[oy:oy + C, ox:ox + C] = img[iy][:, ix]
        cel[f] = (ox / T, oy / T)
    nova = bpy.data.images.new(asset_id + "_paleta", T, T, alpha=True)
    nova.pixels[:] = px.ravel()
    saida = os.path.join(RAIZ, "assets_src", "personagens", "texturas", asset_id + "_paleta.png")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    nova.filepath_raw = saida
    nova.file_format = "PNG"
    nova.save()
    for o in malhas:
        ox, oy = cel[origem[o.name]]
        for uv in o.data.uv_layers.active.data:
            # props podem ter UV fora de 0..1 (repetição): traz para dentro
            u, v = uv.uv[0] % 1.0, uv.uv[1] % 1.0
            uv.uv = (u * 0.5 + ox, v * 0.5 + oy)
    return nova


ESPECIAIS = ("M_vidro_ventania", "M_agua_ventania")
PREVIA = "--previa" in sys.argv


def acessorios(cfg, malhas, origem, asset_id):
    """Peças modeladas (acessorios.py) ajustadas à cabeça KayKit da skin."""
    import acessorios as ac
    lista = cfg.get("acessorios", [])
    if not lista:
        return
    of = ac.Oficina(malhas[0].data.uv_layers.active.name)
    cabeca = [o for o in malhas if o.name.split(".")[0].split("_", 1)[-1] in ("Head", "Helmet")]
    if cabeca:
        of.superficie(cabeca)
    principal = malhas[0].data.materials[0]
    for nome, args in lista:
        ac.PECAS[nome](of, **args)
    caminho = os.path.join(RAIZ, "assets_src", "personagens", "texturas", asset_id + "_acessorios.png")
    of.paleta(caminho)
    for o in of.objs:
        especial = o.get("acc_material", "")
        if especial:
            m = bpy.data.materials.get(especial) or bpy.data.materials.new(especial)
            o.data.materials.append(m)
        else:
            o.data.materials.append(principal)
        origem[o.name] = "acc:" + caminho
        malhas.append(o)


def previa(asset_id, arm, corpo):
    """Renderiza a skin parada (frente, 3/4, costas e rosto) sem animar nem exportar."""
    cena = bpy.context.scene
    cena.render.engine = "BLENDER_EEVEE"
    cena.eevee.taa_render_samples = 4
    cena.render.resolution_x, cena.render.resolution_y = 520, 720
    mundo = bpy.data.worlds.new("w")
    mundo.color = (0.75, 0.85, 0.95)
    cena.world = mundo
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 3.5
    sol.rotation_euler = (math.radians(50), 0, math.radians(30))
    cena.collection.objects.link(sol)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    pasta = os.path.join("/tmp", "previa")
    os.makedirs(pasta, exist_ok=True)
    alvo = Vector((0, 0, 1.0))
    for nome, ang, dist, alt, foco, lente in (("frente", 0, 5.2, 1.1, 1.0, 50), ("34", 35, 5.2, 1.1, 1.0, 50),
                                             ("costas", 180, 5.2, 1.1, 1.0, 50), ("rosto", 20, 2.2, 1.65, 1.6, 50)):
        a = math.radians(ang)
        cam.location = Vector((math.sin(a) * dist, -math.cos(a) * dist, alt))
        d = Vector((0, 0, foco)) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lente
        cena.render.filepath = os.path.join(pasta, f"{asset_id}_{nome}.png")
        bpy.ops.render.render(write_still=True)


def converter(asset_id):
    cfg = skins.SKINS[asset_id]
    limpar()
    arm, malhas, acoes, origem = montar(cfg["pecas"])
    props(arm, cfg.get("props", []), malhas, origem)
    acessorios(cfg, malhas, origem, asset_id)
    extras = []
    for f in ([] if PREVIA else ANIM_EXTRAS):
        novos, acs = importar(os.path.join(KK, "animacoes", f))
        for o in novos:
            bpy.data.objects.remove(o)
        extras.extend(acs)
    # proporção: cabeça em ~1,62 m e topo em ALTURA
    k_perna, s_cab = cfg.get("perna", 1.35), cfg.get("cabeca", 0.6)
    topo = max((o.matrix_world @ v.co).z for o in malhas for v in o.data.vertices)
    B = arm.data.bones
    z_t, z_q, zN = B["foot.l"].head_local.z, B["upperleg.l"].head_local.z, B["head"].head_local.z
    topo_novo = zN + (z_q - z_t) * (k_perna - 1) + (topo - zN) * s_cab
    s_total = cfg.get("altura", ALTURA) / topo_novo
    remodelar(arm, malhas, k_perna, s_cab, s_total)
    img = atlas(malhas, origem, cfg.get("cores", {}), asset_id)
    corpo = juntar(arm, malhas, asset_id)
    renomear_ossos(arm, corpo)
    arm.name = "Armature"
    arm.data.pose_position = "POSE"
    # um material com o atlas (+ vidro/água do aquário, trocados na importação)
    nomes_mat = [m.name if m else "" for m in corpo.data.materials]
    por_face = [nomes_mat[p.material_index] for p in corpo.data.polygons]
    mat = next(m for m in corpo.data.materials if m and m.name not in ESPECIAIS)
    mat.name = "MK_" + asset_id
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE":
            n.image = img
            n.interpolation = "Closest"
    especiais = [n for n in ESPECIAIS if n in por_face]
    corpo.data.materials.clear()
    corpo.data.materials.append(mat)
    for n in especiais:
        corpo.data.materials.append(bpy.data.materials[n])
    for pol, n in zip(corpo.data.polygons, por_face):
        pol.material_index = 1 + especiais.index(n) if n in especiais else 0
    if PREVIA:
        previa(asset_id, arm, corpo)
        return
    animar(arm, acoes, s_total, extras)
    # ações que não viraram trilha não vão para o GLB
    usadas = {s.action for t in arm.animation_data.nla_tracks for s in t.strips}
    for a in list(bpy.data.actions):
        if a not in usadas:
            bpy.data.actions.remove(a)
    for im in list(bpy.data.images):
        if im != img and im.users == 0:
            bpy.data.images.remove(im)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "assets_src", "personagens", asset_id + ".blend"))
    _exportar(asset_id)


def _exportar(asset_id):
    import export_glb as ex
    with open(ex.ORCAMENTOS, encoding="utf-8") as f:
        orc = json.load(f)["categorias"]["personagens"]
    erros, avisos, stats = ex.verificar(bpy.context.scene, orc, False)
    for m in avisos:
        print("AVISO:", m)
    print("ESTATÍSTICAS:", json.dumps(stats, ensure_ascii=False))
    if erros:
        for m in erros:
            print("ERRO:", m)
        sys.exit(1)
    saida = os.path.join(RAIZ, "game", "assets", "personagens", f"{asset_id}.glb")
    ex.exportar(saida, True, False)
    print("EXPORTADO:", os.path.relpath(saida, RAIZ))


if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if not a.startswith("-")] or list(skins.SKINS)
    for i in ids:
        print(f"[{i}]")
        converter(i)
