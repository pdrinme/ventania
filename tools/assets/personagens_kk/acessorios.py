"""Peças de identidade das skins, modeladas por código sobre a base KayKit.

As peças seguem o desenho de cada skin desde a 1.7 (aquário do Capitão Maré,
escafandro de latão, cabeça de TV do Faz-Tudo, saco e chapéu de palha do
Espantalho, cabeça-planeta do Astrônomo, viseira em T do Guardião...) e o estilo
KayKit: volumes simples mas com chanfro, cantos arredondados e gradiente pintado
na paleta (claro em cima, escuro embaixo).

O que encosta na cabeça (óculos, bonés, toucas, coroa de folhas) é ajustado à
superfície real da cabeça KayKit por raios (BVH): a peça abraça o crânio em vez de
ser uma forma solta flutuando. Medidas na escala KayKit (cabeça ~1,1 m, frente em
-Y); o converter.remodelar reduz tudo junto com a cabeça.

Cada peça vira uma malha com peso 1 num osso (nomes KayKit: head, chest,
upperarm.l...), UV numa célula da paleta própria da skin (8 x 4 cores) e, se
pedir, um material especial (M_vidro_ventania / M_agua_ventania, trocados na
importação pelo post_import da Godot).
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree


def M(loc=(0, 0, 0), rot=(0, 0, 0), esc=1.0):
    e = esc if hasattr(esc, "__len__") else (esc, esc, esc)
    return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(e))


def _hex(c):
    return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]


# ------------------------------------------------------------------ formas
def lathe(perfil, seg=24, rx=1.0, ry=1.0, fechado=False):
    """Sólido de revolução em torno de Z. perfil: [(raio, z)]; raio 0 = polo.
    fechado: liga o último ponto ao primeiro (anel, como um toro)."""
    bm = bmesh.new()
    aneis = []
    for r, z in perfil:
        if r <= 1e-6:
            aneis.append([bm.verts.new((0, 0, z))])
        else:
            aneis.append([bm.verts.new((r * rx * math.cos(2 * math.pi * i / seg),
                                        r * ry * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    pares = list(zip(aneis, aneis[1:]))
    if fechado:
        pares.append((aneis[-1], aneis[0]))
    for A, B in pares:
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1:
                bm.faces.new((A[0], B[j], B[i]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def caixa(tam, chanfro=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(tam), verts=bm.verts[:])
    if chanfro > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chanfro, segments=segs, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def esfera(raio=(1, 1, 1), sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(raio), verts=bm.verts[:])
    return bm


def cilindro(r, h, seg=16, r2=None, chanfro=0.0):
    """Cilindro de pé (eixo Z, base em z=0)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts[:])
    if chanfro > 0:
        borda = [e for e in bm.edges if len(e.link_faces) == 2 and
                 abs(e.link_faces[0].normal.angle(e.link_faces[1].normal)) > 0.6]
        bmesh.ops.bevel(bm, geom=borda, offset=chanfro, segments=2, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    return bm


def tubo(pontos, raios, seg=8):
    """Tubo ao longo de uma polilinha, fechado nas pontas."""
    pts = [Vector(p) for p in pontos]
    if not hasattr(raios, "__len__"):
        raios = [raios] * len(pts)
    bm = bmesh.new()
    aneis = []
    ref = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if abs(t.dot(ref)) > 0.9:
            ref = Vector((1, 0, 0))
        a = t.cross(ref).normalized()
        b = t.cross(a).normalized()
        aneis.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * raios[i])
                      for k in range(seg)])
    for A, B in zip(aneis, aneis[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((A[k], A[j], B[j], B[k]))
    for anel, p in ((aneis[0], pts[0]), (aneis[-1], pts[-1])):
        c = bm.verts.new(p)
        for k in range(seg):
            bm.faces.new((anel[k], anel[(k + 1) % seg], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def chapa(contorno, esp, curva=0.0, chanfro=0.0):
    """Peça plana (folha, pena, aba, viseira) a partir de um contorno 2D no plano XY,
    com espessura em Z e curvatura opcional (z += curva * x²)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in contorno]
    f = bm.faces.new(vs)
    if f.normal.z < 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    novos = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, esp), verts=novos)
    bmesh.ops.translate(bm, vec=(0, 0, -esp / 2), verts=bm.verts[:])
    for v in bm.verts:
        v.co.z += curva * v.co.x * v.co.x
    if chanfro > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chanfro, segments=1, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def folha_contorno(c=1.0, l=0.4, n=7, ponta=1.0):
    """Contorno de folha/pena: base em y=0, ponta em y=c."""
    lado = []
    for i in range(1, n):
        t = i / n
        lado.append((l / 2 * math.sin(math.pi * t ** 0.8) * (1 - 0.15 * t), c * t))
    return [(0, 0)] + lado + [(0, c * ponta)] + [(-x, y) for x, y in reversed(lado)]


def xf(bm, m):
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts[:])
    return bm


def unir(*bms):
    alvo = bmesh.new()
    me = bpy.data.meshes.new("_tmp")
    for b in bms:
        b.to_mesh(me)
        alvo.from_mesh(me)
        b.free()
    bpy.data.meshes.remove(me)
    return alvo


# ------------------------------------------------------------------ oficina
class Oficina:
    """Junta as peças de uma skin e gera a paleta delas."""

    def __init__(self, uv_nome="UVMap"):
        self.cores = []
        self.objs = []
        self.uv_nome = uv_nome
        self.bvh = None
        self.centro = Vector((0, -0.02, 1.77))

    def superficie(self, malhas):
        """Prepara os raios contra a cabeça KayKit escolhida (malhas já no mundo)."""
        vs, fs = [], []
        for o in malhas:
            base = len(vs)
            vs.extend(o.matrix_world @ v.co for v in o.data.vertices)
            fs.extend([base + i for i in p.vertices] for p in o.data.polygons)
        self.bvh = BVHTree.FromPolygons(vs, fs)
        lo = Vector([min(v[i] for v in vs) for i in range(3)])
        hi = Vector([max(v[i] for v in vs) for i in range(3)])
        self.centro = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * 0.5))
        self.lo, self.hi = lo, hi

    def toque(self, direcao, centro=None, folga=0.0):
        """Ponto da superfície da cabeça na direção dada a partir do centro (raio de
        fora para dentro: pega a casca externa, inclusive cabelo). Devolve (ponto, normal)."""
        c = centro or self.centro
        d = Vector(direcao).normalized()
        ini = c + d * 3.0
        p, n, _, _ = self.bvh.ray_cast(ini, -d, 6.0)
        if p is None:
            return c + d * 0.5, d
        return p + d * folga, n

    def casca(self, theta_max, folga=0.04, seg=24, aneis=8, suavizar=4, centro=None):
        """Touca/capacete que abraça a cabeça: grade em coordenadas esféricas do topo
        até theta_max(fi) (graus a partir do topo; fi 0 = frente), cada vértice no
        ponto da superfície + folga. Devolve bmesh aberto (casca simples)."""
        c = centro or self.centro
        bm = bmesh.new()
        topo = bm.verts.new(self.toque((0, 0, 1), c, folga)[0])
        grade = []
        for i in range(1, aneis + 1):
            anel = []
            for k in range(seg):
                fi = 2 * math.pi * k / seg
                th = math.radians(theta_max(fi) if callable(theta_max) else theta_max) * i / aneis
                d = Vector((math.sin(th) * math.sin(fi), -math.sin(th) * math.cos(fi), math.cos(th)))
                anel.append(bm.verts.new(self.toque(d, c, folga)[0]))
            grade.append(anel)
        for k in range(seg):
            bm.faces.new((topo, grade[0][k], grade[0][(k + 1) % seg]))
        for A, B in zip(grade, grade[1:]):
            for k in range(seg):
                j = (k + 1) % seg
                bm.faces.new((A[k], B[k], B[j], A[j]))
        borda = set(grade[-1])
        for _ in range(suavizar):
            bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v not in borda], factor=0.5,
                                  use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            if (f.calc_center_median() - c).dot(f.normal) < 0:
                f.normal_flip()
        return bm

    def celula(self, cor):
        if cor not in self.cores:
            self.cores.append(cor)
        i = self.cores.index(cor)
        assert i < 32, "paleta da skin: no máximo 32 cores"
        return i

    def peca(self, bm, cor, osso="head", nome="acc", angulo=40, sub=0, espessura=0.0, material="",
             faceta=False, gradiente=True):
        me = bpy.data.meshes.new(nome)
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(nome, me)
        bpy.context.scene.collection.objects.link(o)
        if espessura:
            s = o.modifiers.new("s", "SOLIDIFY")
            s.thickness = espessura
            s.offset = 1.0
        if sub:
            s = o.modifiers.new("d", "SUBSURF")
            s.levels = sub
            s.render_levels = sub
        if o.modifiers:
            dg = bpy.context.evaluated_depsgraph_get()
            novo = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = novo
            bpy.data.meshes.remove(me)
            me = novo
        for p in me.polygons:
            p.use_smooth = not faceta
        if not faceta:
            me.set_sharp_from_angle(angle=math.radians(angulo))
        i = self.celula(cor)
        col, lin = i % 8, i // 8
        uv = me.uv_layers.new(name=self.uv_nome)
        zs = [v.co.z for v in me.vertices]
        z0, z1 = min(zs), max(zs)
        for l in me.loops:
            t = (me.vertices[l.vertex_index].co.z - z0) / max(z1 - z0, 1e-6) if gradiente else 0.6
            uv.data[l.index].uv = ((col + 0.5) / 8, 1 - (lin + 1) / 4 + (0.12 + 0.76 * t) / 4)
        g = o.vertex_groups.new(name=osso)
        g.add(list(range(len(me.vertices))), 1.0, "REPLACE")
        o["acc_material"] = material
        self.objs.append(o)
        return o

    def paleta(self, caminho):
        """Paleta 8 x 4 da skin: cada cor vira uma faixa com gradiente vertical."""
        import numpy as np
        W, H = 256, 128
        cw, ch = W // 8, H // 4
        px = np.ones((H, W, 4), np.float32)
        px[..., :3] = 0.5
        for i, cor in enumerate(self.cores):
            col, lin = i % 8, i // 8
            base = np.array(_hex(cor))
            y0 = H - (lin + 1) * ch              # pixels de baixo para cima
            for y in range(ch):
                t = y / (ch - 1)
                px[y0 + y, col * cw:(col + 1) * cw, :3] = np.clip(base * (0.78 + 0.34 * t), 0, 1)
        img = bpy.data.images.new("acc_paleta", W, H, alpha=True)
        img.pixels[:] = px.ravel()
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        img.filepath_raw = caminho
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)


# ------------------------------------------------------------------ peças
FRENTE = Vector((0, -1, 0))


def _no_rosto(of, x, z, folga=0.0):
    """Ponto na frente da cabeça (x, z) e a normal ali."""
    c = Vector((x, of.centro.y, z))
    p, n, _, _ = of.bvh.ray_cast(c + Vector((0, -3, 0)), Vector((0, 1, 0)), 6.0)
    if p is None:
        return c + Vector((0, -0.5, 0)), FRENTE
    return p + n * folga, n


def _alinhar(normal, rot_extra=0.0):
    """Matriz de rotação que leva +Z para a normal (com o 'cima' perto de +Z do mundo)."""
    z = Vector(normal).normalized()
    up = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((0, 1, 0))
    x = up.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    return m @ Matrix.Rotation(math.radians(rot_extra), 4, "Z")


def oculos(of, aro="#c98b3a", lente="#8fe3ff", tira="#3a2a20", z=None, inclinar=40, raio=0.16, sep=0.21,
           tira_larg=0.07):
    """Óculos de proteção levantados na testa, com tira em volta da cabeça."""
    z = z if z is not None else of.lo.z + (of.hi.z - of.lo.z) * 0.74
    # tira: anel que segue a cabeça na altura z (um pouco inclinado para trás)
    seg = 36
    pts = []
    for k in range(seg):
        fi = 2 * math.pi * k / seg
        d = Vector((math.sin(fi), -math.cos(fi), 0.0))
        zz = z + 0.06 * (1 - math.cos(fi)) * 0.5
        p, _ = of.toque(d, Vector((of.centro.x, of.centro.y, zz)), 0.025)
        pts.append(p)
    bm = bmesh.new()
    cima = [bm.verts.new(p + Vector((0, 0, tira_larg / 2))) for p in pts]
    baixo = [bm.verts.new(p - Vector((0, 0, tira_larg / 2))) for p in pts]
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((baixo[k], baixo[j], cima[j], cima[k]))
    of.peca(bm, tira, nome="oculos_tira", espessura=0.03)
    for lado in (-1, 1):
        p, n = _no_rosto(of, lado * sep, z, 0.01)
        n = (n + Vector((0, 0, math.tan(math.radians(inclinar))))).normalized()
        R = _alinhar(n)
        T = Matrix.Translation(p) @ R
        rim = lathe([(0, -0.01), (raio * 0.95, -0.01), (raio * 1.05, 0.02), (raio * 1.05, 0.09), (raio * 0.95, 0.11),
                     (raio * 0.8, 0.11), (raio * 0.8, 0.08), (0, 0.08)], seg=20)
        of.peca(xf(rim, T), aro, nome="oculos_aro", angulo=50)
        vidro = lathe([(0, 0.075), (raio * 0.8, 0.075), (raio * 0.8, 0.10), (0, 0.105)], seg=20)
        of.peca(xf(vidro, T), lente, nome="oculos_lente", gradiente=False)
        brilho = chapa([(-0.05, 0), (0.0, 0.03), (0.05, 0.0), (0.0, -0.01)], 0.012)
        of.peca(xf(brilho, T @ M((-raio * 0.35, raio * 0.35, 0.11), (0, 0, 35))), "#ffffff", nome="oculos_brilho",
                gradiente=False)
    ponte_a, _ = _no_rosto(of, -0.06, z, 0.03)
    ponte_b, _ = _no_rosto(of, 0.06, z, 0.03)
    of.peca(tubo([ponte_a + Vector((-0.02, 0, 0)), ponte_b + Vector((0.02, 0, 0))], 0.025), aro, nome="oculos_ponte")


def touca(of, cor, theta=62, folga=0.035, aba=None, aba_cor=None, borda_cor=None, orelhas=None, espessura=0.025):
    """Boné/touca/capuz de couro que abraça a cabeça. aba: (comprimento, largura) da
    pala na frente; orelhas: (comprimento) das abas laterais (gorro de aviador)."""
    if orelhas:
        def th(fi):
            # desce sobre as orelhas (fi ~ ±90°) e fica acima da testa na frente
            lado = abs(math.sin(fi)) ** 3
            return theta + orelhas * lado
    else:
        th = theta
    bm = of.casca(th, folga=folga)
    of.peca(bm, cor, nome="touca", espessura=espessura)
    if borda_cor:
        # debrum na borda (anel de tubo seguindo a borda)
        seg = 32
        pts = []
        for k in range(seg + 1):
            fi = 2 * math.pi * k / seg
            t = math.radians(th(fi) if callable(th) else th)
            d = Vector((math.sin(t) * math.sin(fi), -math.sin(t) * math.cos(fi), math.cos(t)))
            pts.append(of.toque(d, None, folga + 0.02)[0])
        of.peca(tubo(pts, 0.045, seg=6), borda_cor, nome="touca_borda", sub=0)
    if aba:
        comp, larg = aba
        t = math.radians(th(0.0) if callable(th) else th)
        d = Vector((0, -math.sin(t), math.cos(t)))
        p, _ = of.toque(d, None, folga)
        cont = [(-larg / 2, 0)] + [(larg / 2 * math.cos(a), comp * math.sin(a)) for a in
                                   [math.radians(x) for x in range(0, 181, 15)]][::-1] + [(larg / 2, 0)]
        cont = [(x, y) for x, y in cont]
        bm = chapa(cont[1:-1], 0.04, curva=-0.6, chanfro=0.012)
        xf(bm, Matrix.Translation(p + Vector((0, 0.04, -0.02))) @ M(rot=(-12, 0, 180)) @ M(rot=(0, 0, 0)))
        of.peca(bm, aba_cor or cor, nome="touca_aba")


def headset(of, arco="#26262b", concha="#ffd23c", mic="#26262b"):
    zc = of.centro.z + 0.05
    pts = []
    for k in range(13):
        a = math.pi * k / 12
        d = Vector((math.cos(a), 0.05, math.sin(a)))
        pts.append(of.toque(d, Vector((0, of.centro.y + 0.02, zc)), 0.07)[0])
    of.peca(tubo(pts, 0.035, seg=8), arco, nome="headset_arco")
    for lado in (-1, 1):
        p, n = of.toque((lado, 0.05, -0.05), Vector((0, of.centro.y + 0.02, zc - 0.1)), 0.0)
        c = lathe([(0, 0), (0.15, 0), (0.17, 0.03), (0.17, 0.09), (0.14, 0.12), (0, 0.12)], seg=18)
        of.peca(xf(c, Matrix.Translation(p) @ _alinhar(Vector((lado, 0, 0)))), concha, nome="headset_concha")
        if lado == 1:
            q = p + Vector((0.08, 0, 0))
            haste = [q, q + Vector((0.02, -0.25, -0.12)), q + Vector((-0.05, -0.47, -0.2)),
                     q + Vector((-0.2, -0.55, -0.22))]
            of.peca(tubo(haste, 0.022, seg=6), mic, nome="headset_haste")
            bola = xf(esfera((0.05, 0.05, 0.05), 1), M(haste[-1]))
            of.peca(bola, mic, nome="headset_mic")


def mochila_entrega(of, cor="#d8443c", faixa="#ffd23c", alca="#2f3a4f"):
    """Bolsa térmica de entregador nas costas (caixa acolchoada com faixa e logo)."""
    c = Vector((0, 0.52, 0.98))
    of.peca(xf(caixa((0.78, 0.42, 0.72), 0.08, 3), M(c)), cor, osso="chest", nome="bolsa")
    of.peca(xf(caixa((0.82, 0.44, 0.1), 0.03, 2), M(c + Vector((0, 0, 0.12)))), faixa, osso="chest", nome="bolsa_faixa")
    of.peca(xf(caixa((0.8, 0.46, 0.1), 0.04, 2), M(c + Vector((0, 0, 0.36)))), alca, osso="chest", nome="bolsa_tampa")
    raio = lathe([(0, 0), (0.12, 0), (0.12, 0.03), (0, 0.03)], seg=16)
    of.peca(xf(raio, M(c + Vector((0, 0.21, -0.1)), (-90, 0, 0))), faixa, osso="chest", nome="bolsa_logo")
    for lado in (-1, 1):
        # alças: só por cima dos ombros, coladas ao corpo
        pts = [Vector((lado * 0.2, 0.33, 1.2)), Vector((lado * 0.22, 0.12, 1.3)), Vector((lado * 0.24, -0.12, 1.27)),
               Vector((lado * 0.25, -0.3, 1.16))]
        of.peca(xf(tubo(pts, 0.045, seg=6), M(esc=(1, 1, 1))), alca, osso="chest", nome="bolsa_alca")


def aquario(of, vidro_cor="#d8f3ff", aro="#e9eef2", areia="#f2d79b", pedras=("#ff8a6b", "#8fd0ff", "#ffe16b"),
            alga="#3fbf6a", quepe="#f7f7f2", quepe_aba="#1d1f2b", quepe_faixa="#1f3f73", emblema="#f2c14e"):
    """Cabeça-aquário do Capitão Maré: caixa de vidro com moldura, água (material de
    água do jogo), areia, pedrinhas, algas, tubo de ar e quepe de capitão. Os peixes
    e bolhas são do TrajeFx (nadam por cima, no osso Head)."""
    L, P, A = 0.92, 0.72, 0.86        # largura, profundidade, altura (escala KayKit)
    z0 = 1.25
    c = Vector((0, 0, z0 + A / 2))
    # base e tampa (molduras grossas) e colunas
    of.peca(xf(caixa((L + 0.08, P + 0.08, 0.12), 0.03, 2), M((0, 0, z0 + 0.06))), aro, nome="aq_base")
    of.peca(xf(caixa((L + 0.06, P + 0.06, 0.08), 0.025, 2), M((0, 0, z0 + A - 0.04))), aro, nome="aq_tampa")
    for sx in (-1, 1):
        for sy in (-1, 1):
            of.peca(xf(caixa((0.07, 0.07, A - 0.1), 0.02, 2), M((sx * L / 2, sy * P / 2, c.z))), aro, nome="aq_coluna")
    # vidro (casca fina) e água (um pouco menor, até 85% da altura)
    of.peca(xf(caixa((L - 0.02, P - 0.02, A - 0.12), 0.0), M(c)), vidro_cor, nome="aq_vidro",
            material="M_vidro_ventania", gradiente=False)
    agua_h = (A - 0.16) * 0.86
    of.peca(xf(caixa((L - 0.06, P - 0.06, agua_h), 0.0), M((0, 0, z0 + 0.12 + agua_h / 2))), "#3fb3e8",
            nome="aq_agua", material="M_agua_ventania", gradiente=False)
    # fundo: areia ondulada e pedrinhas
    of.peca(xf(caixa((L - 0.08, P - 0.08, 0.08), 0.03, 2), M((0, 0, z0 + 0.15))), areia, nome="aq_areia")
    import random
    rnd = random.Random(7)
    for i in range(9):
        x, y = rnd.uniform(-L / 2 + 0.1, L / 2 - 0.1), rnd.uniform(-P / 2 + 0.1, P / 2 - 0.1)
        r = rnd.uniform(0.035, 0.06)
        of.peca(xf(esfera((r * 1.3, r, r * 0.7), 1), M((x, y, z0 + 0.2), (0, 0, rnd.uniform(0, 180)))),
                pedras[i % len(pedras)], nome="aq_pedra")
    # algas (fitas onduladas)
    for x, y, h in ((-0.3, 0.18, 0.5), (-0.22, 0.24, 0.36), (0.32, 0.2, 0.42)):
        pts = [Vector((x + 0.04 * math.sin(t * 7), y, z0 + 0.18 + t)) for t in [h * k / 6 for k in range(7)]]
        of.peca(tubo(pts, [0.03 * (1 - k / 7) + 0.008 for k in range(7)], seg=5), alga, nome="aq_alga")
    # tubo de ar (bolhas saem dele no TrajeFx)
    of.peca(tubo([(0.34, -0.2, z0 + 0.16), (0.34, -0.2, z0 + 0.3)], 0.03, 8), "#9aa6ad", nome="aq_tubo")
    # quepe de capitão
    zt = z0 + A
    copa = lathe([(0, zt + 0.02), (0.36, zt + 0.02), (0.38, zt + 0.12), (0.5, zt + 0.25), (0.52, zt + 0.3),
                  (0.46, zt + 0.34), (0, zt + 0.35)], seg=28, rx=1.0, ry=0.92)
    of.peca(copa, quepe, nome="quepe_copa")
    of.peca(lathe([(0, zt + 0.02), (0.385, zt + 0.02), (0.385, zt + 0.12), (0, zt + 0.12)], seg=28, ry=0.92),
            quepe_faixa, nome="quepe_faixa")
    cont = [(math.cos(a) * 0.38, math.sin(a) * 0.3) for a in [math.radians(x) for x in range(200, 341, 10)]]
    bm = chapa(cont + [(0.3, -0.12), (-0.3, -0.12)][::-1][:0] + [], 0.03, curva=0.0, chanfro=0.008)
    xf(bm, M((0, -0.08, zt + 0.04), (-14, 0, 0)))
    of.peca(bm, quepe_aba, nome="quepe_aba")
    ancora = chapa([(0, 0.08), (0.05, 0.03), (0.07, -0.05), (0.0, -0.08), (-0.07, -0.05), (-0.05, 0.03)], 0.03,
                   chanfro=0.008)
    of.peca(xf(ancora, M((0, -0.37, zt + 0.08), (90, 0, 0))), emblema, nome="quepe_emblema")


def escafandro(of, latao="#e0a63a", cobre="#c98b3a", vidro="#7fd6ff", grade="#6b4a2a"):
    """Capacete de mergulho de latão: cúpula, gola com parafusos, vigia frontal com
    grade e vigias laterais."""
    z0 = 1.22
    domo = lathe([(0, z0 + 1.02), (0.22, z0 + 1.0), (0.4, z0 + 0.92), (0.5, z0 + 0.75), (0.53, z0 + 0.52),
                  (0.5, z0 + 0.32), (0.42, z0 + 0.2), (0.4, z0 + 0.15), (0, z0 + 0.15)], seg=32)
    of.peca(domo, latao, nome="esc_domo", sub=1)
    gola = lathe([(0, z0), (0.6, z0), (0.66, z0 + 0.04), (0.66, z0 + 0.12), (0.58, z0 + 0.18), (0, z0 + 0.18)],
                 seg=32, ry=0.92)
    of.peca(gola, cobre, nome="esc_gola")
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        p = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6 * 0.92, z0 + 0.13))
        of.peca(xf(esfera((0.04, 0.04, 0.035), 1), M(p)), "#8a5a2b", nome="esc_parafuso")
    # vigia frontal: aro, vidro e grade
    zc = z0 + 0.58
    T = Matrix.Translation((0, -0.47, zc)) @ M(rot=(90, 0, 0))
    aro = lathe([(0.2, -0.03), (0.3, -0.03), (0.32, 0.03), (0.3, 0.08), (0.24, 0.1), (0.2, 0.06)], seg=24,
                fechado=True)
    of.peca(xf(aro, T), cobre, nome="esc_vigia_aro")
    of.peca(xf(lathe([(0, 0.02), (0.22, 0.02), (0.22, 0.05), (0, 0.06)], seg=24), T), vidro, nome="esc_vigia_vidro",
            gradiente=False)
    for dx in (-0.1, 0.0, 0.1):
        of.peca(xf(caixa((0.035, 0.035, 0.44), 0.01, 1), Matrix.Translation((dx, -0.55, zc))), grade, nome="esc_grade")
    for k in range(6):
        a = 2 * math.pi * k / 6
        of.peca(xf(esfera((0.03, 0.03, 0.03), 1), T @ M((math.cos(a) * 0.27, math.sin(a) * 0.27, 0.09))), "#8a5a2b",
                nome="esc_parafuso_vigia")
    for lado in (-1, 1):
        T2 = Matrix.Translation((lado * 0.5, -0.05, zc + 0.02)) @ M(rot=(0, lado * 90, 0))
        of.peca(xf(lathe([(0.12, -0.03), (0.18, -0.03), (0.19, 0.03), (0.17, 0.06), (0.12, 0.04)], seg=20,
                         fechado=True), T2), cobre, nome="esc_lateral_aro")
        of.peca(xf(lathe([(0, 0.0), (0.13, 0.0), (0.13, 0.03), (0, 0.035)], seg=20), T2), vidro,
                nome="esc_lateral_vidro", gradiente=False)
    # válvula no topo e mangueira atrás
    of.peca(xf(cilindro(0.07, 0.1, 12, chanfro=0.01), M((0, 0.1, z0 + 1.0))), cobre, nome="esc_valvula")


def cabeca_tv(of, caixa_cor="#ffcc33", tela="#1d2333", olho="#7fe9ff", parafuso="#8fa3b3", capacete="#ff8a2a",
              lampada="#fff6b0"):
    """Cabeça de robô do Faz-Tudo: monitor amarelo com tela, rosto em pixels,
    orelhas de parafuso, antena e capacete de obra com lanterna."""
    z0 = 1.24
    L, P, A = 0.98, 0.78, 0.8
    c = Vector((0, 0, z0 + A / 2 + 0.04))
    of.peca(xf(caixa((L, P, A), 0.1, 3), M(c)), caixa_cor, nome="tv_caixa")
    of.peca(xf(caixa((L * 0.78, 0.06, A * 0.68), 0.04, 2), M(c + Vector((0, -P / 2 + 0.005, -0.02)))), tela,
            nome="tv_tela", gradiente=False)
    # olhos e sorriso (blocos de pixel saltados da tela)
    for lado in (-1, 1):
        of.peca(xf(caixa((0.1, 0.03, 0.16), 0.012, 1), M(c + Vector((lado * 0.18, -P / 2 - 0.035, 0.06)))), olho,
                nome="tv_olho", gradiente=False)
    for i, (x, z) in enumerate(((-0.17, -0.1), (-0.11, -0.15), (-0.04, -0.17), (0.04, -0.17), (0.11, -0.15),
                                (0.17, -0.1))):
        of.peca(xf(caixa((0.065, 0.03, 0.05), 0.008, 1), M(c + Vector((x, -P / 2 - 0.035, z)))), olho,
                nome="tv_boca", gradiente=False)
    # orelhas de parafuso
    for lado in (-1, 1):
        T = Matrix.Translation(c + Vector((lado * L / 2, 0, 0))) @ M(rot=(0, lado * 90, 0))
        of.peca(xf(cilindro(0.15, 0.08, 16, chanfro=0.02), T), parafuso, nome="tv_orelha")
        of.peca(xf(cilindro(0.07, 0.13, 6, chanfro=0.01), T), "#5d6b77", nome="tv_porca")
    # pescoço
    of.peca(xf(cilindro(0.2, 0.12, 16), M((0, 0, z0 - 0.04))), "#5d6b77", nome="tv_pescoco")
    antena_giroflex(of, luz=lampada if lampada != "#fff6b0" else "#ff8a2a", topo_z=c.z + A / 2 - 0.02)


def saco_espantalho(of, saco="#d8b27a", costura="#3a2a20", botao1="#5b8fd6", botao2="#ff8a3c", palha="#f2c14e",
                    faixa="#d8443c", corda="#a8692c"):
    """Cabeça de saco do Espantalho: estopa amarrada no pescoço, olhos de botão
    com costura em X, boca costurada, palha saindo e chapéu de palha de aba larga."""
    z0 = 1.22
    cab = esfera((0.5, 0.46, 0.5), 3)
    for v in cab.verts:
        # saco: base mais estreita (amarrada), topo achatado, leve irregularidade
        t = (v.co.z + 0.5) / 1.0
        k = 0.72 + 0.28 * min(1.0, t * 1.6)
        v.co.x *= k
        v.co.y *= k
        v.co.z *= 0.92 if v.co.z > 0 else 1.0
        v.co += v.co.normalized() * 0.012 * math.sin(v.co.x * 23 + v.co.z * 17)
    xf(cab, M((0, 0, z0 + 0.52)))
    of.superficie([of.peca(cab, saco, nome="saco_cabeca", angulo=60)])
    of.peca(xf(lathe([(0.27, -0.04), (0.33, -0.03), (0.34, 0.03), (0.28, 0.05)], seg=20, fechado=True),
               M((0, 0, z0 + 0.12))), corda, nome="saco_corda")
    # olhos de botão (com 4 furos e X de linha)
    for lado, cor in ((-1, botao1), (1, botao2)):
        p, n = _no_rosto(of, lado * 0.19, z0 + 0.62, 0.0)
        T = Matrix.Translation(p) @ _alinhar(n)
        of.peca(xf(cilindro(0.13, 0.05, 18, chanfro=0.015), T), cor, nome="saco_botao")
        for ang in (45, -45):
            of.peca(xf(caixa((0.2, 0.03, 0.03), 0.008, 1), T @ M((0, 0, 0.055), (0, 0, ang))), costura,
                    nome="saco_x")
    # boca costurada: zigue-zague
    for i in range(7):
        x = -0.24 + i * 0.08
        z = z0 + 0.36 - 0.05 * math.cos((x / 0.24) * math.pi / 2) * -1 + 0.0
        p, n = _no_rosto(of, x, z - 0.02 * (1 - (x / 0.24) ** 2), 0.0)
        T = Matrix.Translation(p) @ _alinhar(n)
        of.peca(xf(caixa((0.03, 0.12, 0.025), 0.008, 1), T @ M((0, 0, 0.0), (0, 0, 20 if i % 2 else -20))), costura,
                nome="saco_boca")
    of.peca(xf(caixa((0.5, 0.025, 0.022), 0.008, 1), Matrix.Translation(_no_rosto(of, 0, z0 + 0.36, 0.0)[0]) @
               _alinhar(_no_rosto(of, 0, z0 + 0.36)[1])), costura, nome="saco_linha")
    # palha saindo do pescoço
    import random
    rnd = random.Random(3)
    for k in range(10):
        a = 2 * math.pi * k / 10 + rnd.uniform(-0.2, 0.2)
        base = Vector((math.cos(a) * 0.26, math.sin(a) * 0.24, z0 + 0.1))
        ponta = base + Vector((math.cos(a) * 0.14, math.sin(a) * 0.14, -0.1 - rnd.uniform(0, 0.08)))
        of.peca(tubo([base, ponta], [0.022, 0.008], 4), palha, nome="saco_palha")
    # chapéu de palha
    zt = z0 + 0.88
    chapeu = lathe([(0, zt + 0.36), (0.26, zt + 0.35), (0.34, zt + 0.25), (0.36, zt + 0.05), (0.78, zt - 0.02),
                    (0.84, zt - 0.06), (0.78, zt - 0.08), (0.36, zt - 0.03), (0, zt - 0.03)], seg=30)
    for v in chapeu.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.5:   # aba ondulada e caída na frente
            ang = math.atan2(v.co.y, v.co.x)
            v.co.z += 0.04 * math.sin(ang * 3) - 0.06 * max(0.0, -math.sin(ang)) * (r - 0.5) / 0.3
    of.peca(chapeu, palha, nome="chapeu_palha", angulo=60)
    of.peca(lathe([(0, zt + 0.05), (0.365, zt + 0.05), (0.37, zt + 0.15), (0, zt + 0.15)], seg=30), faixa,
            nome="chapeu_faixa")


def corvo(of, pena="#26262b", bico="#ffb52e", olho="#ffffff", lado=-1):
    """Corvinho pousado no ombro."""
    n0 = len(of.objs)
    _corvo(of, pena, bico, olho, lado)
    # escala 0,75 em torno do pé
    pe = Vector((lado * 0.36, 0.04, 1.2))
    for o in of.objs[n0:]:
        for v in o.data.vertices:
            v.co = pe + (v.co - pe) * 0.75


def _corvo(of, pena, bico, olho, lado):
    base = Vector((lado * 0.36, 0.04, 1.2))
    of.peca(xf(esfera((0.13, 0.19, 0.14), 2), M(base + Vector((0, 0.02, 0.12)), (20, 0, 0))), pena, osso="chest",
            nome="corvo_corpo")
    of.peca(xf(esfera((0.1, 0.1, 0.1), 2), M(base + Vector((0, -0.12, 0.28)))), pena, osso="chest", nome="corvo_cabeca")
    of.peca(xf(cilindro(0.045, 0.11, 8, r2=0.0), M(base + Vector((0, -0.2, 0.27)), (90, 0, 0))), bico, osso="chest",
            nome="corvo_bico")
    for s in (-1, 1):
        of.peca(xf(esfera((0.025, 0.02, 0.025), 1), M(base + Vector((s * 0.06, -0.19, 0.31)))), olho, osso="chest",
                nome="corvo_olho", gradiente=False)
        of.peca(xf(chapa(folha_contorno(0.24, 0.12), 0.02, chanfro=0.005), M(base + Vector((s * 0.12, 0.0, 0.14)),
                                                                           (100, s * 10, 180))), pena,
                osso="chest", nome="corvo_asa")
    of.peca(xf(chapa(folha_contorno(0.2, 0.16), 0.02), M(base + Vector((0, 0.18, 0.06)), (-60, 0, 0))), pena,
            osso="chest", nome="corvo_cauda")
    for s in (-1, 1):
        of.peca(tubo([base + Vector((s * 0.04, 0.0, 0.0)), base + Vector((s * 0.04, -0.03, -0.06))], 0.012, 4), bico,
                osso="chest", nome="corvo_pe")


def remendos(of, cores=("#ffd23c", "#6bbf59", "#d8443c")):
    """Remendos costurados na roupa (perna, joelho, peito)."""
    lista = [("upperleg.l", (0.2, -0.13, 0.38), 0.13, cores[0]), ("lowerleg.r", (-0.15, -0.14, 0.2), 0.11, cores[1]),
             ("chest", (0.2, -0.35, 1.05), 0.12, cores[2])]
    for osso, p, t, c in lista:
        of.peca(xf(caixa((t, 0.03, t * 0.85), 0.01, 1), M(p, (0, 8, 0))), c, osso=osso, nome="remendo")


def gorro_aviador(of, couro="#8a5a2b", pelo="#f2ead8", aro="#ffcc33", lente="#9fe8ff"):
    touca(of, couro, theta=78, folga=0.03, orelhas=38, borda_cor=pelo, espessura=0.03)
    oculos(of, aro=aro, lente=lente, tira=couro, inclinar=55, raio=0.17, sep=0.22)


def cachecol(of, cor="#f7f3ea", ponta=None):
    pts = []
    for k in range(25):
        a = 2 * math.pi * k / 24
        pts.append(Vector((math.sin(a) * 0.3, -math.cos(a) * 0.29 + 0.02, 1.22 + 0.03 * math.cos(a))))
    of.peca(tubo(pts, 0.065, 8), cor, osso="chest", nome="cachecol")
    cont = [(-0.07, 0), (0.07, 0), (0.08, -0.3), (0.0, -0.34), (-0.08, -0.3)]
    of.peca(xf(chapa(cont, 0.035, chanfro=0.01), M((0.17, -0.33, 1.2), (90, 0, -12))), ponta or cor, osso="chest",
            nome="cachecol_ponta")


def coroa_folhas(of, folha="#59b84a", folha2="#3f8f3a", flor="#ffd23c", miolo="#ff8a3c", n=11):
    z = of.lo.z + (of.hi.z - of.lo.z) * 0.8
    for k in range(n):
        fi = 2 * math.pi * k / n
        d = Vector((math.sin(fi), -math.cos(fi), 0.25))
        p, nrm = of.toque(d, Vector((of.centro.x, of.centro.y, z)), 0.0)
        bm = chapa(folha_contorno(0.36, 0.2), 0.03, curva=1.2, chanfro=0.006)
        # folha deitada para fora e para cima
        R = _alinhar(nrm) @ M(rot=(-55, 0, 0))
        of.peca(xf(bm, Matrix.Translation(p) @ R @ M((0, -0.05, 0))), folha if k % 2 else folha2, nome="coroa_folha")
    # flor-estrela no topo
    p, n_ = of.toque((0.15, -0.1, 1), None, -0.02)
    T = Matrix.Translation(p) @ _alinhar(n_)
    for k in range(5):
        of.peca(xf(chapa(folha_contorno(0.3, 0.2), 0.035, curva=0.8), T @ M((0, 0, 0.12)) @ M(rot=(0, 0, 72 * k)) @
                   M(rot=(-25, 0, 0))), flor, nome="flor_petala")
    of.peca(xf(cilindro(0.03, 0.14, 6), T), "#3f8f3a", nome="flor_cabo")
    of.peca(xf(esfera((0.08, 0.08, 0.05), 1), T @ M((0, 0, 0.15))), miolo, nome="flor_miolo")


def cogumelos_ombro(of, chapeu="#e0503c", pinta="#fff6e0", talo="#f2e6c9"):
    for lado, osso in ((1, "upperarm.l"), (-1, "upperarm.r")):
        p = Vector((lado * 0.36, 0.0, 1.27))
        cap = lathe([(0, 0.2), (0.12, 0.19), (0.22, 0.13), (0.27, 0.04), (0.26, 0.0), (0, 0.02)], seg=20)
        of.peca(xf(cap, M(p, (0, lado * -18, 0))), chapeu, osso=osso, nome="cogumelo", sub=1)
        for k, (a, r) in enumerate(((0, 0.12), (130, 0.17), (240, 0.1), (300, 0.19), (60, 0.2))):
            aa = math.radians(a)
            q = Vector((math.cos(aa) * r, math.sin(aa) * r, 0.0))
            q.z = 0.2 - 0.6 * (r ** 2) * 2.2 + 0.015
            of.peca(xf(esfera((0.04, 0.04, 0.015), 1), M(p) @ M(rot=(0, lado * -18, 0)) @ M(q)), pinta, osso=osso,
                    nome="cogumelo_pinta")


def folhas_corpo(of, folha="#59b84a", cipo="#3f8f3a"):
    """Cipó em diagonal no peito com folhinhas."""
    pts = [Vector((0.34, -0.33, 1.2)), Vector((0.15, -0.38, 1.05)), Vector((-0.08, -0.38, 0.88)),
           Vector((-0.3, -0.34, 0.68))]
    of.peca(tubo(pts, 0.03, 6), cipo, osso="chest", nome="cipo")
    for i, p in enumerate(pts[:-1]):
        q = (p + pts[i + 1]) / 2
        of.peca(xf(chapa(folha_contorno(0.13, 0.08), 0.02, curva=1.0), M(q + Vector((0, -0.03, 0)),
                                                                          (90, 0, 40 if i % 2 else -60))),
                folha, osso="chest" if q.z > 0.95 else "spine", nome="cipo_folha")


def planeta(of, corpo="#3c4fd6", mancha="#3fd0c9", anel="#ffd23c", branco="#ffffff", iris="#ffb52e",
            pupila="#1d1f2b", bochecha="#ff8fb0", lua="#e9e4d8"):
    """Cabeça-planeta do Astrônomo: esfera com continentes, anel inclinado, olhos
    grandes, bochechas e uma luazinha."""
    z0 = 1.24
    R = 0.52
    c = Vector((0, 0, z0 + R))
    cab = esfera((R, R, R), 3)
    xf(cab, M(c))
    of.peca(cab, corpo, nome="planeta", angulo=80)
    # continentes: calotas da própria esfera, um pouco saltadas
    for d, r in (((0.6, 0.3, 0.75), 0.2), ((-0.7, 0.4, -0.2), 0.24), ((0.1, 0.9, 0.3), 0.26), ((-0.3, 0.2, 0.9), 0.14)):
        d = Vector(d).normalized()
        cal = esfera((R + 0.015, R + 0.015, R + 0.015), 3)
        apagar = [v for v in cal.verts if v.co.normalized().angle(d) > r * 1.6]
        bmesh.ops.delete(cal, geom=apagar, context="VERTS")
        xf(cal, M(c))
        of.peca(cal, mancha, nome="planeta_mancha", espessura=0.02)
    # anel
    anel_bm = lathe([(0.66, -0.02), (0.86, -0.02), (0.88, 0.0), (0.86, 0.02), (0.66, 0.02), (0.64, 0.0)], seg=40,
                    fechado=True)
    of.peca(xf(anel_bm, M(c + Vector((0, 0, 0.05)), (14, -10, 0))), anel, nome="planeta_anel", angulo=60)
    # olhos
    for lado in (-1, 1):
        d = Vector((lado * 0.36, -1, 0.16)).normalized()
        p = c + d * R
        T = Matrix.Translation(p) @ _alinhar(d)
        of.peca(xf(esfera((0.15, 0.17, 0.05), 2), T), branco, nome="olho_branco", gradiente=False)
        of.peca(xf(esfera((0.1, 0.11, 0.04), 2), T @ M((lado * -0.015, -0.01, 0.025))), iris, nome="olho_iris")
        of.peca(xf(esfera((0.055, 0.06, 0.03), 1), T @ M((lado * -0.02, -0.01, 0.05))), pupila, nome="olho_pupila",
                gradiente=False)
        of.peca(xf(esfera((0.025, 0.025, 0.015), 1), T @ M((lado * -0.05, 0.04, 0.07))), branco, nome="olho_brilho",
                gradiente=False)
        db = Vector((lado * 0.52, -1, -0.2)).normalized()
        of.peca(xf(esfera((0.09, 0.06, 0.02), 1), Matrix.Translation(c + db * R) @ _alinhar(db)), bochecha,
                nome="bochecha", gradiente=False)
    # sorriso (arco de tubo na superfície)
    pts = []
    for k in range(9):
        a = math.radians(-35 + 70 * k / 8)
        d = Vector((math.sin(a) * 0.55, -1, -0.32 - 0.12 * math.cos(a * 2.2))).normalized()
        pts.append(c + d * (R + 0.005))
    of.peca(tubo(pts, 0.022, 6), pupila, nome="sorriso")
    # luazinha presa ao anel
    of.peca(xf(esfera((0.09, 0.09, 0.09), 2), M(c + Vector((0.78, -0.3, 0.32)))), lua, nome="lua")


def raio_contorno(larg=0.22, alt=0.7):
    """Contorno de um raio em zigue-zague (base em y=0, ponta em y=alt)."""
    w = larg
    return [(-w * 0.2, 0), (w * 0.45, alt * 0.42), (w * 0.05, alt * 0.45), (w * 0.5, alt), (-w * 0.45, alt * 0.5),
            (-w * 0.05, alt * 0.47), (-w * 0.5, alt * 0.05)]


def nuvem(of, centro, tam, cor, osso, nome="nuvem"):
    """Tufo de nuvem: bolotas fundidas (várias esferas suaves sobrepostas)."""
    for dx, dy, dz, r in ((0, 0, 0, 1.0), (0.7, 0.1, -0.15, 0.75), (-0.7, 0.05, -0.15, 0.78), (0.2, -0.45, -0.1, 0.7),
                          (-0.25, 0.45, -0.05, 0.7), (0.1, 0.1, 0.45, 0.62)):
        of.peca(xf(esfera((r * tam, r * tam, r * tam * 0.85), 2), M(Vector(centro) + Vector((dx, dy, dz)) * tam)), cor,
                osso=osso, nome=nome, angulo=80)


def guardiao(of, ouro="#ffd23c", visor="#7fe9ff", nuvem_cor="#f2f6ff"):
    """Guardião da Tempestade: viseira em T acesa, crista de raio e ombreiras de
    nuvem carregada."""
    zf = of.lo.z + (of.hi.z - of.lo.z) * 0.33
    n = FRENTE
    p = Vector((0, -0.62, zf))
    T = Matrix.Translation(p) @ _alinhar(n)
    placa = esfera((0.46, 0.3, 0.36), 3)
    of.peca(xf(placa, M((0, -0.3, zf))), "#1d2333", nome="visor_placa", gradiente=False, angulo=80)
    of.peca(xf(caixa((0.5, 0.1, 0.06), 0.025, 2), T @ M((0, 0.07, 0.0))), visor, nome="visor_t", gradiente=False)
    of.peca(xf(caixa((0.12, 0.3, 0.06), 0.025, 2), T @ M((0, -0.08, 0.0))), visor, nome="visor_t", gradiente=False)
    # crista: raio grande em pé no topo (de frente para trás) e dois menores nas laterais
    q, _ = of.toque((0, 0.1, 1), None, -0.06)
    of.peca(xf(chapa(raio_contorno(0.5, 0.75), 0.07, chanfro=0.015), Matrix.Translation(q) @ M(rot=(90, 0, 0))),
            ouro, nome="crista_raio")
    for lado in (-1, 1):
        q, _ = of.toque((lado, 0.1, 0.35), None, -0.03)
        of.peca(xf(chapa(raio_contorno(0.3, 0.42), 0.05, chanfro=0.012),
                   Matrix.Translation(q) @ M(rot=(0, lado * -55, 0)) @ M(rot=(90, 0, 90))), ouro, nome="raio_lateral")
    # ombreiras de nuvem
    for lado, osso in ((1, "upperarm.l"), (-1, "upperarm.r")):
        nuvem(of, (lado * 0.4, 0.0, 1.3), 0.16, nuvem_cor, osso, "nuvem_ombro")


def capacete_moto(of, casco="#d8443c", viseira="#1d2333", reflexo="#9fd8ff", faixa="#ffd23c"):
    """Capacete fechado do Entregador: casco arredondado, viseira escura com reflexo,
    queixeira e faixa."""
    z0 = 1.22
    c = Vector((0, 0, z0 + 0.5))
    cas = esfera((0.56, 0.55, 0.54), 3)
    apagar = [v for v in cas.verts if v.co.z < -0.36]
    bmesh.ops.delete(cas, geom=apagar, context="VERTS")
    bmesh.ops.holes_fill(cas, edges=[e for e in cas.edges if e.is_boundary])
    xf(cas, M(c))
    of.peca(cas, casco, nome="moto_casco", angulo=70)
    # viseira: retalho do elipsoide com cantos arredondados (superelipse)
    bm = bmesh.new()
    na, ne = 20, 6
    grade = []
    for ia in range(na + 1):
        az = math.radians(-58 + 116 * ia / na)
        u = abs(az) / math.radians(58)
        meia = math.radians(17) * (1 - u ** 4) ** 0.25 + 0.0001
        linha = []
        for ie in range(ne + 1):
            el = math.radians(2) - meia + 2 * meia * ie / ne
            d = Vector((math.sin(az) * math.cos(el) * 0.585, -math.cos(az) * math.cos(el) * 0.58, math.sin(el) * 0.56))
            linha.append(bm.verts.new(c + d))
        grade.append(linha)
    for A, B in zip(grade, grade[1:]):
        for k in range(ne):
            bm.faces.new((A[k], B[k], B[k + 1], A[k + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if (f.calc_center_median() - c).dot(f.normal) < 0:
            f.normal_flip()
    of.peca(bm, viseira, nome="moto_viseira", espessura=0.035, gradiente=False, angulo=80)
    ref = chapa([(-0.13, 0.0), (0.13, 0.04), (0.12, 0.08), (-0.14, 0.04)], 0.02, chanfro=0.006)
    d = Vector((0.33, -1, 0.17)).normalized()
    of.peca(xf(ref, Matrix.Translation(c + Vector((d.x * 0.6, d.y * 0.6, d.z * 0.58))) @ _alinhar(d)), reflexo,
            nome="moto_reflexo", gradiente=False)
    # faixa central de frente para trás
    pts = []
    for k in range(13):
        a = math.radians(30 + 140 * k / 12)
        pts.append(c + Vector((0, -math.cos(a) * 0.565, math.sin(a) * 0.545)))
    bmf = tubo(pts, 0.07, 8)
    bmesh.ops.scale(bmf, vec=(1.0, 1.0, 1.0), verts=bmf.verts[:])
    for v in bmf.verts:
        # achata o tubo contra o casco
        r = v.co - c
        v.co = c + r.normalized() * min(r.length, 0.575)
    of.peca(bmf, faixa, nome="moto_faixa")
    for lado in (-1, 1):
        of.peca(xf(cilindro(0.08, 0.05, 14, chanfro=0.01), Matrix.Translation(c + Vector((lado * 0.55, -0.12, 0.0))) @
                   M(rot=(0, lado * 90, 0))), "#26262b", nome="moto_parafuso")


def antena_giroflex(of, haste="#5d6b77", luz="#ff8a2a", base_cor="#3a3f47", topo_z=2.12):
    of.peca(xf(cilindro(0.1, 0.06, 14, chanfro=0.015), M((0.22, 0.05, topo_z))), base_cor, nome="antena_base")
    of.peca(tubo([(0.22, 0.05, topo_z + 0.05), (0.24, 0.06, topo_z + 0.32)], 0.025, 6), haste, nome="antena_haste")
    of.peca(xf(lathe([(0, 0), (0.09, 0), (0.1, 0.05), (0.09, 0.14), (0.05, 0.18), (0, 0.19)], seg=16),
               M((0.24, 0.06, topo_z + 0.3))), luz, nome="giroflex", gradiente=False)
    of.peca(xf(cilindro(0.11, 0.035, 16, chanfro=0.01), M((0.24, 0.06, topo_z + 0.29))), base_cor, nome="giroflex_base")


def mochila_helice(of, corpo="#c98b3a", metal="#8fa3b3", helice="#f2f6ff", alca="#6b4027"):
    """Mochila-hélice do Explorador das Nuvens: tanque de latão, motorzinho e hélice
    de três pás atrás da cabeça."""
    c = Vector((0, 0.5, 0.98))
    of.peca(xf(caixa((0.6, 0.34, 0.66), 0.14, 3), M(c)), corpo, osso="chest", nome="mh_tanque")
    for z in (-0.18, 0.18):
        of.peca(xf(caixa((0.64, 0.38, 0.06), 0.02, 2), M(c + Vector((0, 0, z)))), alca, osso="chest", nome="mh_cinta")
    eixo = c + Vector((0, 0.2, 0.36))
    of.peca(xf(cilindro(0.12, 0.2, 16, chanfro=0.02), Matrix.Translation(eixo) @ M(rot=(-90, 0, 0))), metal,
            osso="chest", nome="mh_motor")
    cubo = eixo + Vector((0, 0.22, 0))
    of.peca(xf(esfera((0.07, 0.07, 0.07), 2), M(cubo)), "#ff8a3c", osso="chest", nome="mh_cubo")
    for k in range(3):
        pa = chapa(folha_contorno(0.4, 0.14, ponta=1.0), 0.03, curva=0.0, chanfro=0.008)
        xf(pa, Matrix.Translation(cubo) @ M(rot=(-90, 0, 0)) @ M(rot=(0, 0, 120 * k + 30)) @ M(rot=(0, 18, 0)))
        of.peca(pa, helice, osso="chest", nome="mh_pa")
    for lado in (-1, 1):
        pts = [Vector((lado * 0.2, 0.33, 1.2)), Vector((lado * 0.22, 0.12, 1.3)), Vector((lado * 0.24, -0.12, 1.27)),
               Vector((lado * 0.25, -0.3, 1.16))]
        of.peca(tubo(pts, 0.04, 6), alca, osso="chest", nome="mh_alca")


def telescopio(of, latao="#e0a63a", couro="#6b4027", lente="#9fe8ff"):
    """Telescópio de latão em diagonal nas costas."""
    a, b = Vector((-0.42, 0.42, 0.62)), Vector((0.5, 0.42, 1.62))
    d = (b - a).normalized()
    R = _alinhar(d)
    perfil = [(0, 0), (0.1, 0), (0.1, 0.42), (0.085, 0.44), (0.085, 0.78), (0.07, 0.8), (0.07, 1.1), (0.095, 1.12),
              (0.1, 1.3), (0, 1.3)]
    of.peca(xf(lathe(perfil, seg=16), Matrix.Translation(a) @ R), latao, osso="chest", nome="tele_tubo", angulo=50)
    of.peca(xf(cilindro(0.09, 0.02, 16), Matrix.Translation(a + d * 1.3) @ R), lente, osso="chest", nome="tele_lente",
            gradiente=False)
    for t in (0.25, 0.95):
        of.peca(xf(cilindro(0.115, 0.06, 16, chanfro=0.01), Matrix.Translation(a + d * t) @ R), couro, osso="chest",
                nome="tele_anel")
    pts = [Vector((0.3, 0.3, 1.32)), Vector((0.28, -0.3, 1.2)), Vector((-0.1, -0.38, 0.9)), Vector((-0.34, -0.28, 0.66)),
           Vector((-0.36, 0.3, 0.76))]
    of.peca(tubo(pts, 0.035, 6), couro, osso="chest", nome="tele_alca")


def castelinho(of, cor="#f2b8a0", teto="#d8443c", z0=1.4, pos=(-0.22, 0.14)):
    x, y = pos
    of.peca(xf(caixa((0.2, 0.2, 0.24), 0.015, 1), M((x, y, z0 + 0.12))), cor, nome="castelo")
    for dx in (-0.1, 0.1):
        of.peca(xf(cilindro(0.06, 0.34, 10, chanfro=0.008), M((x + dx, y, z0))), cor, nome="castelo_torre")
        of.peca(xf(cilindro(0.075, 0.12, 10, r2=0.0), M((x + dx, y, z0 + 0.34))), teto, nome="castelo_teto")
    of.peca(xf(caixa((0.07, 0.02, 0.1), 0.01, 1), M((x, y - 0.1, z0 + 0.06))), "#3a2a20", nome="castelo_porta")


def peitoral_rebitado(of, placa="#c98b3a", rebite="#8a5a2b"):
    c = Vector((0, -0.36, 1.08))
    cont = [(-0.26, -0.15), (0.26, -0.15), (0.3, 0.1), (0.2, 0.17), (-0.2, 0.17), (-0.3, 0.1)]
    bm = chapa(cont, 0.06, curva=0.9, chanfro=0.02)
    of.peca(xf(bm, Matrix.Translation(c) @ M(rot=(-90, 0, 0)) @ M(rot=(0, 0, 0))), placa, osso="chest", nome="peitoral")
    for x, z in ((-0.22, -0.09), (0.22, -0.09), (-0.24, 0.08), (0.24, 0.08), (-0.08, 0.12), (0.08, 0.12),
                 (-0.08, -0.11), (0.08, -0.11)):
        of.peca(xf(esfera((0.028, 0.02, 0.028), 1), M(c + Vector((x, -0.035 + 0.9 * x * x, -z)))), rebite, osso="chest",
                nome="rebite")


PECAS = {
    "oculos": oculos, "touca": touca, "headset": headset, "mochila_entrega": mochila_entrega, "aquario": aquario,
    "escafandro": escafandro, "cabeca_tv": cabeca_tv, "saco_espantalho": saco_espantalho, "corvo": corvo,
    "remendos": remendos, "gorro_aviador": gorro_aviador, "cachecol": cachecol, "coroa_folhas": coroa_folhas,
    "cogumelos_ombro": cogumelos_ombro, "folhas_corpo": folhas_corpo, "planeta": planeta, "guardiao": guardiao,
    "capacete_moto": capacete_moto, "antena_giroflex": antena_giroflex, "mochila_helice": mochila_helice,
    "telescopio": telescopio, "castelinho": castelinho, "peitoral_rebitado": peitoral_rebitado,
}
