"""Do volume (sdf.Escultura) ao objeto do Blender: malha, pesos, UV e textura.

1. Marching cubes na grade do campo -> malha fechada, sem peças soltas.
2. Redução (Decimate) até o orçamento, preservando rosto e mãos.
3. Pesos: cada vértice mistura os ossos das formas mais próximas e, nas juntas
   de uma cadeia (ombro-braço-antebraço-mão, quadril-coxa-canela-pé, coluna...),
   divide o peso entre o osso e o vizinho com uma rampa suave em volta da junta.
4. UV: o rosto vai para uma célula própria (256 px, no canto de cima) por
   projeção frontal; o resto é desembrulhado (Smart UV) nos 3/4 de baixo.
5. Textura: cada texel recebe a posição 3D, a normal e o material do volume e é
   pintado por textura.pintar() (tecido, costuras, linhas, oclusão, rosto).
"""

import math

import numpy as np

import esqueleto as esq
import textura as tx

TAM = 1024
CEL_ROSTO = 0.25                    # lado da célula do rosto (fração da textura)

# cadeias: osso -> filho que continua a deformação na junta da cauda
CONTINUA = {
    "Hips": "Spine", "Spine": "Chest", "Chest": "UpperChest", "UpperChest": "Neck", "Neck": "Head",
}
for _l in ("Left", "Right"):
    CONTINUA.update({
        f"{_l}Shoulder": f"{_l}UpperArm", f"{_l}UpperArm": f"{_l}LowerArm", f"{_l}LowerArm": f"{_l}Hand",
        f"{_l}Index1": f"{_l}Index2", f"{_l}Fingers1": f"{_l}Fingers2", f"{_l}Thumb1": f"{_l}Thumb2",
        f"{_l}UpperLeg": f"{_l}LowerLeg", f"{_l}LowerLeg": f"{_l}Foot", f"{_l}Foot": f"{_l}Toes",
    })
# juntas "de raiz" (o osso nasce de um pai que não é a continuação natural)
RAIZ = {}
for _l in ("Left", "Right"):
    RAIZ.update({f"{_l}UpperLeg": "Hips", f"{_l}Shoulder": "UpperChest"})
# largura da rampa de cada junta (m), pela junta do FILHO
LARGURA = {"Spine": 0.07, "Chest": 0.07, "UpperChest": 0.06, "Neck": 0.035, "Head": 0.035}
for _l in ("Left", "Right"):
    LARGURA.update({
        f"{_l}UpperArm": 0.06, f"{_l}LowerArm": 0.045, f"{_l}Hand": 0.03, f"{_l}Shoulder": 0.05,
        f"{_l}Index2": 0.012, f"{_l}Fingers2": 0.012, f"{_l}Thumb2": 0.012,
        f"{_l}UpperLeg": 0.07, f"{_l}LowerLeg": 0.055, f"{_l}Foot": 0.035, f"{_l}Toes": 0.02,
    })


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- malha
def malha_do_volume(esc, voxel):
    from skimage.measure import marching_cubes
    F, lo, v = esc.grade(voxel)
    V, Fc, _, _ = marching_cubes(F, 0.0, spacing=(v, v, v), gradient_direction="ascent")
    V = V + lo
    # sola rente ao chão: nada da malha abaixo de z = 0 (o suavizado das formas
    # passava ~1 cm)
    V[:, 2] = np.maximum(V[:, 2], 0.0)
    return V, Fc


def objeto_blender(nome, V, Fc, alvo_tris, preservar=None):
    """Cria o objeto, reduz até ~alvo_tris e suaviza. preservar(V) -> fator 0..1."""
    import bmesh
    import bpy
    me = bpy.data.meshes.new(nome)
    me.from_pydata(V.tolist(), [], Fc.tolist())
    me.validate()
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if preservar is not None:
        g = o.vertex_groups.new(name="_preservar")
        P = np.array([v.co for v in me.vertices])
        f = preservar(P)
        for i, val in enumerate(f):
            g.add([i], float(val), "REPLACE")
    n = len(me.polygons)
    # duas passadas: a primeira (com o grupo) protege rosto/mãos; a segunda acerta o total
    if preservar is not None:
        mod = o.modifiers.new("dec", "DECIMATE")
        mod.ratio = min(1.0, alvo_tris * 1.15 / n)
        mod.vertex_group = "_preservar"
        mod.vertex_group_factor = 6.0
        mod.invert_vertex_group = True
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
        n = len(o.data.polygons)
    if n > alvo_tris:
        mod = o.modifiers.new("dec", "DECIMATE")
        mod.ratio = alvo_tris / n
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
    if "_preservar" in o.vertex_groups:
        o.vertex_groups.remove(o.vertex_groups["_preservar"])
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---------------------------------------------------------------- pesos
def pesos(esc, P, lista_ossos, suave=0.012):
    """Pesos (N, n_ossos) para os pontos P."""
    nomes = [n for n, *_ in lista_ossos]
    idx = {n: i for i, n in enumerate(nomes)}
    cab = {n: np.asarray(c) for n, c, _, _ in lista_ossos}
    cau = {n: np.asarray(t) for n, _, t, _ in lista_ossos}
    pai = {n: pp for n, _, _, pp in lista_ossos}
    formas = [f for f in esc.formas if f.osso and f.op == "u" and not f.sem_peso]
    D = np.full((len(P), len(formas)), np.inf)
    for j, f in enumerate(formas):
        m = 0.08
        dentro = np.all((P >= f.lo - m) & (P <= f.hi + m), axis=1)
        if dentro.any():
            D[dentro, j] = f.d(P[dentro])
    dmin = D.min(axis=1, keepdims=True)
    s = np.array([0.0015 if f.rigido else max(suave, 0.4 * f.k) for f in formas])
    W0 = np.exp(-np.clip(D - dmin, 0, None) / s[None, :])
    W0[(D - dmin) > 5 * s[None, :]] = 0.0
    rig = np.array([f.rigido for f in formas])
    # forma rígida mais próxima manda sozinha
    jmin = D.argmin(axis=1)
    so_rigido = rig[jmin]
    W0[so_rigido] = 0.0
    W0[so_rigido, jmin[so_rigido]] = 1.0
    WB = np.zeros((len(P), len(nomes)))
    for j, f in enumerate(formas):
        WB[:, idx[f.osso]] += W0[:, j]
    WB /= np.maximum(WB.sum(axis=1, keepdims=True), 1e-9)

    # divisão nas juntas (não para vértices de forma rígida)
    W = np.zeros_like(WB)
    for b in nomes:
        w = WB[:, idx[b]]
        ativo = (w > 1e-4) & ~so_rigido
        W[~ativo, idx[b]] += w[~ativo]
        if not ativo.any():
            continue
        Pa = P[ativo]
        resto = np.ones(ativo.sum())
        partes = []
        # junta da cauda (com o filho que continua)
        filho = CONTINUA.get(b)
        if filho in idx:
            d = _dir_junta(cab, cau, b, filho)
            sx = (Pa - cab[filho]) @ d
            lw = LARGURA.get(filho, 0.04)
            wf = 0.5 * _smooth(-lw, lw, sx) * 2 * (sx < 0) + (sx >= 0) * (0.5 + 0.5 * _smooth(0, lw, sx))
            wf = _smooth(-lw, lw, sx)
            partes.append((filho, wf * 1.0))
        # junta da cabeça (com o pai)
        p = RAIZ.get(b) or next((k for k, v in CONTINUA.items() if v == b), None)
        if p in idx and pai.get(b) is not None:
            d = _dir_junta(cab, cau, p, b) if CONTINUA.get(p) == b else (cau[b] - cab[b]) / np.linalg.norm(cau[b] - cab[b])
            sx = (Pa - cab[b]) @ d
            lw = LARGURA.get(b, 0.04)
            wp = 1.0 - _smooth(-lw, lw, sx)
            partes.append((p, wp))
        tot = np.zeros(ativo.sum())
        for nome, ww in partes:
            tot += ww
        escala = np.where(tot > 1.0, 1.0 / np.maximum(tot, 1e-9), 1.0)
        for nome, ww in partes:
            W[ativo, idx[nome]] += w[ativo] * ww * escala
            resto -= ww * escala
        W[ativo, idx[b]] += w[ativo] * resto
    # no máximo 4 ossos
    ordem = np.argsort(-W, axis=1)
    corte = np.zeros_like(W, dtype=bool)
    np.put_along_axis(corte, ordem[:, :4], True, axis=1)
    W = np.where(corte, W, 0.0)
    W[W < 0.01] = 0.0
    W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-9)
    return W, nomes


def _dir_junta(cab, cau, p, f):
    a = cau[p] - cab[p]
    b = cau[f] - cab[f]
    d = a / np.linalg.norm(a) + b / np.linalg.norm(b)
    return d / np.linalg.norm(d)


def aplicar_pesos(o, W, nomes):
    for j, n in enumerate(nomes):
        col = W[:, j]
        nz = np.nonzero(col)[0]
        if len(nz) == 0:
            continue
        g = o.vertex_groups.new(name=n)
        for i in nz:
            g.add([int(i)], float(col[i]), "REPLACE")


# ---------------------------------------------------------------- UV
def uv(o, rosto):
    """rosto: dict com centro (x, z), largura e altura (m) da área do rosto e
    'mascara(P) -> bool' (vértices do rosto). Sem rosto (capacete fechado): None."""
    import bmesh
    import bpy
    me = o.data
    P = np.array([v.co for v in me.vertices])
    masc = rosto["mascara"](P) if rosto else np.zeros(len(P), bool)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    eh_rosto = [all(masc[v.index] for v in f.verts) for f in bm.faces]
    bm.free()
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    bm.faces.ensure_lookup_table()
    for f, r in zip(bm.faces, eh_rosto):
        f.select = not r
    bmesh.update_edit_mesh(me)
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.004, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    try:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    except Exception:
        pass
    bpy.ops.object.mode_set(mode="OBJECT")
    camada = me.uv_layers.active.data
    poli = me.polygons
    lado = CEL_ROSTO
    for p, r in zip(poli, eh_rosto):
        for li in p.loop_indices:
            if r:
                co = me.vertices[me.loops[li].vertex_index].co
                u = (co.x - rosto["cx"]) / rosto["largura"] + 0.5
                v = (co.z - rosto["cz"]) / rosto["altura"] + 0.5
                u = 0.02 + 0.96 * min(max(u, 0.0), 1.0)
                v = 0.02 + 0.96 * min(max(v, 0.0), 1.0)
                camada[li].uv = (u * lado, 1.0 - lado + v * lado)
            else:
                uu, vv = camada[li].uv
                camada[li].uv = (uu, vv * (1.0 - lado - 0.004))
    return np.array(eh_rosto)


# ---------------------------------------------------------------- textura
def _rasterizar(UV, tam):
    """UV (T, 3, 2) em pixels -> (pixel_linear, tri, bary(N,3))."""
    pix, tri, bar = [], [], []
    for t in range(len(UV)):
        a, b, c = UV[t]
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, tam - 1), min(y1, tam - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        q = np.stack([xs.ravel(), ys.ravel()], 1)
        v0, v1 = b - a, c - a
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12:
            continue
        w = q - a
        l1 = (w[:, 0] * v1[1] - v1[0] * w[:, 1]) / den
        l2 = (v0[0] * w[:, 1] - w[:, 0] * v0[1]) / den
        l0 = 1 - l1 - l2
        # inclui uma faixa de 0,7 px fora da borda (sem buracos entre triângulos)
        tol = 0.7 / max(np.linalg.norm(v0), np.linalg.norm(v1), 1.0)
        ok = (l0 >= -tol) & (l1 >= -tol) & (l2 >= -tol)
        if not ok.any():
            continue
        qi = (q[ok] - 0.5).astype(int)
        pix.append(qi[:, 1] * tam + qi[:, 0])
        tri.append(np.full(ok.sum(), t))
        bar.append(np.clip(np.stack([l0[ok], l1[ok], l2[ok]], 1), 0, 1))
    pix = np.concatenate(pix)
    tri = np.concatenate(tri)
    bar = np.concatenate(bar)
    bar /= bar.sum(1, keepdims=True)
    # um texel pode cair em dois triângulos (borda): fica o primeiro
    _, primeiro = np.unique(pix, return_index=True)
    return pix[primeiro], tri[primeiro], bar[primeiro]


def assar(o, esc, spec, eh_rosto, rosto, tam=TAM):
    """Pinta a textura do objeto. Devolve imagem float (tam, tam, 3)."""
    me = o.data
    me.calc_loop_triangles()
    lt = me.loop_triangles
    nT = len(lt)
    camada = me.uv_layers.active.data
    V = np.array([v.co for v in me.vertices])
    Nv = np.array([v.normal for v in me.vertices])
    tri_v = np.array([t.vertices for t in lt])
    tri_l = np.array([t.loops for t in lt])
    tri_p = np.array([t.polygon_index for t in lt])
    UVl = np.array([camada[i].uv for i in range(len(camada))])
    UV = UVl[tri_l]                                     # (T,3,2) Blender (v para cima)
    UVp = np.stack([UV[..., 0] * tam, (1.0 - UV[..., 1]) * tam], -1)
    pix, tri, bar = _rasterizar(UVp, tam)
    P = np.einsum("nk,nkj->nj", bar, V[tri_v[tri]])
    N = np.einsum("nk,nkj->nj", bar, Nv[tri_v[tri]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    # projeta o ponto de volta na superfície do volume (a malha reduzida desvia mm)
    for _ in range(2):
        # passo limitado: numa peça fina (capa) a normal da malha reduzida pode
        # apontar errado e um passo grande pularia para a peça de trás
        F = np.clip(esc.campo(P), -0.008, 0.008)
        P = P - N * F[:, None]
    face = eh_rosto[tri_p[tri]] if eh_rosto is not None else np.zeros(len(tri), bool)
    img = np.zeros((tam * tam, 3))
    tem = np.zeros(tam * tam, bool)
    cor = tx.pintar(esc, spec, P, N, rosto=rosto, no_rosto=face, expressao=0)
    img[pix] = cor
    tem[pix] = True
    # variações do rosto (piscando, esforço, dor) nas células à direita
    if face.any():
        lado = int(tam * CEL_ROSTO)
        pr, Pr, Nr = pix[face], P[face], N[face]
        for e in (1, 2, 3):
            c = tx.pintar(esc, spec, Pr, Nr, rosto=rosto, no_rosto=np.ones(len(Pr), bool), expressao=e)
            img[pr + e * lado] = c
            tem[pr + e * lado] = True
    img = img.reshape(tam, tam, 3)
    tem = tem.reshape(tam, tam)
    return _preencher(img, tem)


def _preencher(img, tem):
    """Espalha a cor das bordas das ilhas para o vazio (sem costura com mipmaps)."""
    from scipy.ndimage import distance_transform_edt
    _, (iy, ix) = distance_transform_edt(~tem, return_indices=True)
    return img[iy, ix]


def salvar_png(img, caminho):
    from PIL import Image
    a = np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(a, "RGB").save(caminho, optimize=True)


def material_blender(nome, caminho_png):
    import bpy
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nos = m.node_tree.nodes
    bsdf = nos.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 1.0
    t = nos.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(caminho_png)
    m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m
