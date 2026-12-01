"""Escultura por campos de distância (SDF) dos personagens v2. Só numpy.

Um personagem é uma lista de FORMAS. Cada forma tem um tipo (esfera, elipsoide,
cápsula cônica, caixa arredondada, toro, cilindro), uma posição/rotação, um
MATERIAL (região da textura), um OSSO (pesos) e um modo de combinação:
  - "u": união suave com raio `k` (fundem como argila);
  - "s": subtração suave (escava: boca, bolsos, frestas);
  - "i": interseção (corta).
As formas são avaliadas na ordem em que foram adicionadas.

Coordenadas: as mesmas do Blender (Z para cima, frente = -Y, esquerda = +X), metros.
"""

import numpy as np


def _norm(v):
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def rot_euler(rx=0.0, ry=0.0, rz=0.0):
    """Matriz de rotação (graus) aplicada na ordem X, depois Y, depois Z."""
    a, b, c = np.radians([rx, ry, rz])
    mx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    my = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    mz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return mz @ my @ mx


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


class Forma:
    """Uma forma do personagem. `d(p)` devolve a distância assinada (N,)."""

    def __init__(self, tipo, mat, osso, k=0.02, op="u", rigido=False, prioridade=0.0, centro=(0, 0, 0),
                 rot=None, **par):
        self.tipo = tipo
        self.mat = mat
        self.osso = osso
        self.k = k
        self.op = op
        self.rigido = rigido
        self.prioridade = prioridade     # desempate do material (positivo = ganha)
        self.c = np.asarray(centro, dtype=np.float64)
        self.R = np.eye(3) if rot is None else np.asarray(rot, dtype=np.float64)
        self.par = par
        self.nome = par.pop("nome", tipo)
        self.sem_peso = par.pop("sem_peso", False)    # não entra no cálculo de pesos
        self._caixa()

    # ------------------------------------------------------------ limites
    def _caixa(self):
        """AABB no mundo (para avaliar só perto da forma)."""
        t, p = self.tipo, self.par
        if t == "capsula":
            a, b = np.asarray(p["a"], float), np.asarray(p["b"], float)
            r = max(p["ra"], p["rb"])
            lo, hi = np.minimum(a, b) - r, np.maximum(a, b) + r
        else:
            if t == "esfera":
                e = np.array([p["r"]] * 3)
            elif t == "elipsoide":
                e = np.asarray(p["raios"], float)
            elif t == "caixa":
                e = np.asarray(p["meia"], float) + p.get("r", 0.0)
            elif t == "toro":
                e = np.array([p["R"] + p["r"], p["R"] + p["r"], p["r"]])
            elif t == "cilindro":
                e = np.array([p["r"] + p.get("arred", 0), p["r"] + p.get("arred", 0), p["h"]])
            else:
                raise ValueError(t)
            # caixa girada: extensão = |R| @ e
            ext = np.abs(self.R) @ e
            lo, hi = self.c - ext, self.c + ext
        m = abs(self.k) + 0.005
        self.lo, self.hi = lo - m, hi + m

    # ------------------------------------------------------------ distância
    def d(self, P):
        t, p = self.tipo, self.par
        if t == "capsula":
            return _round_cone(P, np.asarray(p["a"], float), np.asarray(p["b"], float), p["ra"], p["rb"],
                               p.get("achatar"), p.get("eixo_achatar"))
        q = (P - self.c) @ self.R          # para o espaço local (R ortonormal)
        if t == "esfera":
            return np.linalg.norm(q, axis=1) - p["r"]
        if t == "elipsoide":
            r = np.asarray(p["raios"], float)
            k0 = np.linalg.norm(q / r, axis=1)
            k1 = np.linalg.norm(q / (r * r), axis=1)
            return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
        if t == "caixa":
            b = np.asarray(p["meia"], float)
            r = p.get("r", 0.0)
            qq = np.abs(q) - b
            fora = np.linalg.norm(np.maximum(qq, 0.0), axis=1)
            dentro = np.minimum(np.max(qq, axis=1), 0.0)
            return fora + dentro - r
        if t == "toro":
            qx = np.linalg.norm(q[:, :2], axis=1) - p["R"]
            return np.sqrt(qx * qx + q[:, 2] ** 2) - p["r"]
        if t == "cilindro":
            ar = p.get("arred", 0.0)
            dx = np.linalg.norm(q[:, :2], axis=1) - (p["r"] - ar)
            dz = np.abs(q[:, 2]) - (p["h"] - ar)
            fora = np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dz, 0) ** 2)
            return np.minimum(np.maximum(dx, dz), 0.0) + fora - ar
        raise ValueError(t)


def _round_cone(P, a, b, r1, r2, achatar=None, eixo=None):
    """Cápsula cônica exata (iq): segmento a-b com raios r1 em a e r2 em b.
    achatar: fator (<1) que achata a seção na direção `eixo` (ex.: antebraço oval)."""
    if achatar is not None:
        e = _norm(eixo)
        ab = _norm(b - a)
        e = _norm(e - ab * np.dot(e, ab))
        c = (a + b) * 0.5
        rel = P - c
        comp = rel @ e
        P = P + np.outer(comp * (1.0 / achatar - 1.0), e)
    ba = b - a
    l2 = float(np.dot(ba, ba))
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = P - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - np.outer(y, ba)
    x2 = np.einsum("ij,ij->i", xv, xv)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    out = np.empty(len(P))
    m1 = np.sign(z) * a2 * z2 > k
    m2 = np.sign(y) * a2 * y2 < k
    out[m1] = np.sqrt(x2[m1] + z2[m1]) * il2 - r2
    mm = m2 & ~m1
    out[mm] = np.sqrt(x2[mm] + y2[mm]) * il2 - r1
    resto = ~(m1 | m2)
    out[resto] = (np.sqrt(x2[resto] * a2 * il2) + y[resto] * rr) * il2 - r1
    if achatar is not None:
        out *= achatar
    return out


class Escultura:
    """Lista ordenada de formas + avaliação em grade e em pontos."""

    def __init__(self):
        self.formas = []

    def add(self, f):
        self.formas.append(f)
        return f

    # atalhos -------------------------------------------------------
    def esfera(self, c, r, mat, osso, **kw):
        return self.add(Forma("esfera", mat, osso, centro=c, r=r, **kw))

    def elipsoide(self, c, raios, mat, osso, rot=None, **kw):
        return self.add(Forma("elipsoide", mat, osso, centro=c, raios=raios, rot=rot, **kw))

    def capsula(self, a, b, ra, rb, mat, osso, **kw):
        extra = {k: kw.pop(k) for k in ("achatar", "eixo_achatar") if k in kw}
        return self.add(Forma("capsula", mat, osso, a=a, b=b, ra=ra, rb=rb, **extra, **kw))

    def caixa(self, c, meia, mat, osso, r=0.01, rot=None, **kw):
        return self.add(Forma("caixa", mat, osso, centro=c, meia=meia, r=r, rot=rot, **kw))

    def toro(self, c, R, r, mat, osso, rot=None, **kw):
        return self.add(Forma("toro", mat, osso, centro=c, R=R, r=r, rot=rot, **kw))

    def cilindro(self, c, r, h, mat, osso, rot=None, arred=0.005, **kw):
        return self.add(Forma("cilindro", mat, osso, centro=c, r=r, h=h, rot=rot, arred=arred, **kw))

    # avaliação -----------------------------------------------------
    def limites(self, folga=0.03):
        lo = np.min([f.lo for f in self.formas if f.op == "u"], axis=0) - folga
        hi = np.max([f.hi for f in self.formas if f.op == "u"], axis=0) + folga
        return lo, hi

    def grade(self, voxel):
        """Campo numa grade regular. Devolve (F[nx,ny,nz], origem, voxel)."""
        lo, hi = self.limites()
        n = np.ceil((hi - lo) / voxel).astype(int) + 1
        F = np.full(n, 1.0, dtype=np.float32)
        eixos = [lo[i] + np.arange(n[i]) * voxel for i in range(3)]
        for f in self.formas:
            i0 = np.clip(np.floor((f.lo - lo) / voxel).astype(int), 0, n - 1)
            i1 = np.clip(np.ceil((f.hi - lo) / voxel).astype(int) + 1, 0, n)
            if np.any(i1 <= i0):
                continue
            gx, gy, gz = np.meshgrid(eixos[0][i0[0]:i1[0]], eixos[1][i0[1]:i1[1]], eixos[2][i0[2]:i1[2]],
                                     indexing="ij")
            P = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1)
            d = f.d(P).reshape(gx.shape).astype(np.float32)
            sub = F[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]
            if f.op == "u":
                sub[...] = smin(sub, d, f.k)
            elif f.op == "s":
                sub[...] = smax(sub, -d, f.k)
            elif f.op == "i":
                sub[...] = smax(sub, d, f.k)
        return F, lo, voxel

    def campo(self, P):
        """Campo em pontos soltos (N,3)."""
        F = np.full(len(P), 1.0)
        for f in self.formas:
            dentro = np.all((P >= f.lo) & (P <= f.hi), axis=1)
            if not dentro.any():
                continue
            d = f.d(P[dentro])
            if f.op == "u":
                F[dentro] = smin(F[dentro], d, f.k)
            elif f.op == "s":
                F[dentro] = smax(F[dentro], -d, f.k)
            else:
                F[dentro] = smax(F[dentro], d, f.k)
        return F

    def distancias(self, P, so_uniao=False):
        """Matriz (N, n_formas) de distâncias de cada forma (inf fora da AABB larga)."""
        D = np.full((len(P), len(self.formas)), np.inf)
        for j, f in enumerate(self.formas):
            if so_uniao and f.op != "u":
                continue
            m = 0.12
            dentro = np.all((P >= f.lo - m) & (P <= f.hi + m), axis=1)
            if dentro.any():
                D[dentro, j] = f.d(P[dentro])
        return D

    def materiais(self, P, D=None):
        """Material de cada ponto da superfície: a forma mais "presente" ali.
        Devolve (indice_forma, folga_ate_a_segunda_de_outro_material)."""
        if D is None:
            D = self.distancias(P)
        S = np.abs(D)
        for j, f in enumerate(self.formas):
            S[:, j] -= f.prioridade
            if f.op == "i":
                S[:, j] = np.inf
        idx = np.argmin(S, axis=1)
        melhor = S[np.arange(len(P)), idx]
        mats = np.array([f.mat for f in self.formas])
        outro = mats[None, :] != mats[idx][:, None]
        S2 = np.where(outro, S, np.inf)
        segunda = np.min(S2, axis=1)
        return idx, segunda - melhor
