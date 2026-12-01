"""Gera os personagens v2: escultura -> malha -> pesos -> UV -> textura ->
esqueleto -> animações -> .blend + .glb (com checagem de orçamento).

Uso (venv com bpy, numpy, scikit-image, scipy e pillow; ver docs/assets/PIPELINE.md):
    .venv-bpy/bin/python tools/assets/personagens_v2/gerar.py [id ...] [--sem-anim] [--voxel 0.005]
"""

import argparse
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "tools", "assets", "blender"))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import escultura as es  # noqa: E402
import esqueleto as esq  # noqa: E402
import skins  # noqa: E402

ALVO_TRIS = 8000


def _limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.render.fps = 30


def gerar(asset_id, voxel=0.005, anim=True, so_textura=False):
    t0 = time.time()
    _limpar()
    c, spec, estilo = skins.SKINS[asset_id]()
    print(f"[{asset_id}] formas: {len(c.esc.formas)}")
    V, F = es.malha_do_volume(c.esc, voxel)
    print(f"[{asset_id}] marching cubes: {len(F)} tris ({time.time() - t0:.1f}s)")

    def preservar(P):
        f = np.zeros(len(P))
        for centro, raio in c.preserva:
            d = np.linalg.norm(P - centro, axis=1)
            f = np.maximum(f, np.clip(1.0 - d / raio, 0, 1) ** 0.5)
        return f
    o = es.objeto_blender(asset_id, V, F, ALVO_TRIS, preservar)
    print(f"[{asset_id}] reduzido: {len(o.data.polygons)} tris ({time.time() - t0:.1f}s)")
    P = np.array([v.co for v in o.data.vertices])
    W, nomes = es.pesos(c.esc, P, c.ossos)
    es.aplicar_pesos(o, W, nomes)
    eh_rosto = es.uv(o, c.rosto)
    img = es.assar(o, c.esc, spec, eh_rosto, c.rosto)
    pasta_tex = os.path.join(RAIZ, "assets_src", "personagens", "texturas")
    os.makedirs(pasta_tex, exist_ok=True)
    png = os.path.join(pasta_tex, f"{asset_id}.png")
    es.salvar_png(img, png)
    print(f"[{asset_id}] textura: {png} ({time.time() - t0:.1f}s)")
    mat = es.material_blender(f"MP_{asset_id}", png)
    o.data.materials.append(mat)
    arm = esq.criar_blender(c.p, [s for s in getattr(c, "secundarios", [])] or _secs(c), "esqueleto_v2")
    o.parent = arm
    mod = o.modifiers.new("esqueleto", "ARMATURE")
    mod.object = arm
    o["traje"] = asset_id
    o["versao_personagem"] = 2
    if anim:
        import animacao
        animacao.animar(arm, c, estilo)
        print(f"[{asset_id}] animações ({time.time() - t0:.1f}s)")
    caminho = os.path.join(RAIZ, "assets_src", "personagens", f"{asset_id}.blend")
    for im in bpy.data.images:
        if im.filepath:
            im.filepath = bpy.path.relpath(im.filepath, start=os.path.dirname(caminho))
    bpy.ops.wm.save_as_mainfile(filepath=caminho, compress=True, relative_remap=True)
    _exportar(asset_id)
    print(f"[{asset_id}] pronto em {time.time() - t0:.1f}s")


def _secs(c):
    """Cadeias secundárias a partir dos ossos do Corpo."""
    out = {}
    for n, cab, cau, pai in c.ossos:
        if n.startswith("Sec_"):
            base = n.rsplit("_", 1)[0][4:]
            out.setdefault(base, {"pts": [], "pai": None})
            if not out[base]["pts"]:
                out[base]["pai"] = pai
                out[base]["pts"].append(cab)
            out[base]["pts"].append(cau)
    return [(k, v["pts"], v["pai"]) for k, v in out.items()]


def _exportar(asset_id):
    import json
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


def main():
    a = argparse.ArgumentParser()
    a.add_argument("ids", nargs="*")
    a.add_argument("--sem-anim", action="store_true")
    a.add_argument("--voxel", type=float, default=0.005)
    args = a.parse_args()
    for i in args.ids or list(skins.SKINS):
        gerar(i, args.voxel, not args.sem_anim)


if __name__ == "__main__":
    main()
