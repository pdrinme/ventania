"""Gera itens coletáveis originais: munição e consumíveis.

  municao_01          caixa de munição (faixa amarela)
  curativo_01         rolo de atadura (+vida pequena)
  kit_cura_01         maleta com coração coral (+vida grande)
  celula_escudo_p_01  cápsula azul pequena (+escudo pequeno)
  celula_escudo_g_01  cilindro azul grande (+escudo grande)
  estouro_01          granada Estouro (fase 3)
  entrega_aerea_01    caixote da entrega aérea com balão (fase 3)

Uso: python tools/assets/kit/blender/gerar_itens.py [id ...]
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_comum as k  # noqa: E402


def municao_01():
    """Caixa de munição: lata verde com tampa de trava, alça, faixa amarela e
    cartuchos aparecendo por cima."""
    p = [
        k.caixa("caixa", (0.34, 0.22, 0.18), (0, 0, 0.09), "verde_militar", bevel=0.022),
        k.caixa("tampa", (0.35, 0.23, 0.04), (0, 0, 0.19), "metal_escuro", bevel=0.012),
        k.caixa("faixa", (0.345, 0.225, 0.05), (0, 0, 0.10), "amarelo_sol", bevel=0.005),
        k.caixa("trava", (0.05, 0.03, 0.07), (0.12, -0.12, 0.17), "metal_claro", bevel=0.008),
        k.caixa("alca", (0.12, 0.025, 0.02), (0, 0, 0.225), "preto", bevel=0.006),
    ]
    for i in range(4):
        x = -0.13 + i * 0.04
        p.append(k.cilindro("cartucho", 0.013, 0.06, (x, 0.07, 0.235), "dourado", lados=8))
        p.append(k.esfera("ponta", 0.013, (x, 0.07, 0.268), "coral", segmentos=6, aneis=4))
    o = k.unir(p, "municao_01")
    k.marcador("mao", (0, 0, 0.10), pai=o)   # onde a mão segura


def curativo_01():
    """Rolo de atadura com uma fita solta e um alfinete."""
    p = [
        k.cilindro("rolo", 0.07, 0.12, (0, 0, 0.07), "branco", lados=14, rot=(0, 90, 0)),
        k.cilindro("miolo", 0.03, 0.125, (0, 0, 0.07), "pele_1", lados=8, rot=(0, 90, 0)),
        k.cilindro("listra", 0.071, 0.02, (0, 0, 0.07), "coral", lados=14, rot=(0, 90, 0)),
        k.caixa("ponta", (0.10, 0.12, 0.012), (0, -0.09, 0.005), "branco", rot=(4, 0, 6)),
        k.caixa("alfinete", (0.04, 0.008, 0.008), (0.02, -0.12, 0.014), "metal_claro"),
    ]
    o = k.unir(p, "curativo_01")
    k.marcador("mao", (0, 0, 0.07), pai=o)   # onde a mão segura


def kit_cura_01():
    """Maleta de cura: branca e redonda, com fechos, alça e o coração do jogo."""
    p = [
        k.caixa("maleta", (0.36, 0.26, 0.16), (0, 0, 0.08), "branco", bevel=0.035),
        k.caixa("emenda", (0.365, 0.265, 0.015), (0, 0, 0.11), "cinza_tecido"),
        k.caixa("alca", (0.14, 0.03, 0.05), (0, 0, 0.18), "cinza_tecido", bevel=0.01),
        k.caixa("fecho_e", (0.04, 0.02, 0.05), (-0.12, -0.13, 0.11), "metal_claro", bevel=0.006),
        k.caixa("fecho_d", (0.04, 0.02, 0.05), (0.12, -0.13, 0.11), "metal_claro", bevel=0.006),
        # coração (símbolo próprio do jogo para cura)
        k.esfera("coracao_e", 0.04, (-0.025, -0.135, 0.07), "coral", escala=(1, 0.4, 1), segmentos=8, aneis=6),
        k.esfera("coracao_d", 0.04, (0.025, -0.135, 0.07), "coral", escala=(1, 0.4, 1), segmentos=8, aneis=6),
        k.caixa("coracao_ponta", (0.055, 0.02, 0.055), (0, -0.133, 0.04), "coral", rot=(0, 45, 0)),
        k.esfera("brilho", 0.012, (-0.035, -0.15, 0.085), "branco", segmentos=5, aneis=3),
    ]
    o = k.unir(p, "kit_cura_01")
    k.marcador("mao", (0, 0, 0.18), pai=o)   # onde a mão segura


def _celula(nome, r, h, faixa):
    p = [
        k.cilindro("vidro", r, h, (0, 0, h / 2 + 0.02), "azul_ceu", lados=12),
        k.cilindro("liquido", r * 0.8, h * 0.85, (0, 0, h / 2 + 0.02), "lente", lados=10),
        k.cilindro("tampa_b", r * 1.1, 0.03 + r * 0.1, (0, 0, 0.015), "metal_escuro", lados=12),
        k.cilindro("tampa_t", r * 1.1, 0.03 + r * 0.1, (0, 0, h + 0.03), "metal_escuro", lados=12),
        k.cilindro("bico", r * 0.4, 0.03, (0, 0, h + 0.06), "metal_claro", lados=8),
        k.esfera("bolha", r * 0.16, (r * 0.35, -r * 0.5, h * 0.6), "branco", segmentos=6, aneis=4),
    ]
    for a in range(3):
        ang = a * math.tau / 3
        p.append(k.caixa("haste", (0.012, 0.012, h), (math.cos(ang) * r * 1.02, math.sin(ang) * r * 1.02, h / 2 + 0.02), "metal_escuro"))
    if faixa:
        p.append(k.cilindro("faixa", r * 1.04, 0.03, (0, 0, h / 2 + 0.02), "teal", lados=12))
    o = k.unir(p, nome)
    return o


def celula_escudo_p_01():
    o = _celula("celula_escudo_p_01", 0.05, 0.14, False)
    k.marcador("mao", (0, 0, 0.09), pai=o)   # onde a mão segura


def celula_escudo_g_01():
    o = _celula("celula_escudo_g_01", 0.09, 0.26, True)
    k.marcador("mao", (0, 0, 0.16), pai=o)   # onde a mão segura


def estouro_01():
    """Granada Estouro (fase 3): bola teal com cinta amarela e o redemoinho de vento
    do jogo, tampa de metal com alavanca e argola."""
    p = [
        k.esfera("bola", 0.075, (0, 0, 0.08), "teal", segmentos=14, aneis=10),
        k.cilindro("cinta", 0.077, 0.03, (0, 0, 0.08), "amarelo_sol", lados=14),
        k.toro("redemoinho", 0.035, 0.008, (0, -0.07, 0.1), "branco", rot=(90, 0, 0), seg=10, seg_menor=3),
        k.esfera("olho_redemoinho", 0.012, (0, -0.077, 0.1), "branco", segmentos=6, aneis=4),
        k.cilindro("tampa", 0.035, 0.04, (0, 0, 0.165), "metal_escuro", lados=10),
        k.caixa("alavanca", (0.02, 0.03, 0.1), (0.035, 0, 0.13), "metal_claro", bevel=0.006, rot=(0, -18, 0)),
        k.toro("argola", 0.022, 0.006, (-0.04, 0, 0.18), "amarelo_sol", rot=(0, 90, 0), seg=10, seg_menor=3),
    ]
    o = k.unir(p, "estouro_01")
    k.marcador("mao", (0, 0, 0.08), pai=o)   # onde a mão segura


def entrega_aerea_01():
    """Entrega aérea (fase 3): caixote de suprimentos com faixas de vento, preso a um
    balão listrado por quatro cordas. O balão é a parte "balao" (o jogo esconde ao pousar)."""
    p = [
        k.caixa("caixote", (0.9, 0.9, 0.7), (0, 0, 0.35), "azul_tormenta", bevel=0.06),
        k.caixa("faixa_x", (0.92, 0.2, 0.72), (0, 0, 0.35), "amarelo_sol", bevel=0.03),
        k.caixa("faixa_y", (0.2, 0.92, 0.72), (0, 0, 0.35), "amarelo_sol", bevel=0.03),
        k.caixa("tampa", (0.94, 0.94, 0.08), (0, 0, 0.72), "teal", bevel=0.03),
        k.cilindro("emblema", 0.16, 0.02, (0, -0.465, 0.38), "branco", lados=16, rot=(90, 0, 0)),
        k.toro("emblema_vento", 0.09, 0.02, (0, -0.48, 0.38), "teal", rot=(90, 0, 0), seg=14, seg_menor=4),
    ]
    for sx in (1, -1):
        for sy in (1, -1):
            p.append(k.esfera("canto", 0.07, (sx * 0.44, sy * 0.44, 0.74), "metal_claro", segmentos=6, aneis=4))
    k.unir(p, "entrega_aerea_01")
    b = [k.esfera("balao", 0.9, (0, 0, 3.2), "coral", escala=(1, 1, 1.15), segmentos=12, aneis=8)]
    for i in range(4):
        a = math.radians(i * 90 + 45)
        b.append(k.cilindro("gomo", 0.905, 0.18, (0, 0, 3.2), "branco" if i % 2 else "amarelo_sol", lados=12,
                            rot=(0, 90, i * 45)))
        th = math.degrees(math.atan2(0.2, 1.44))
        b.append(k.cilindro("corda", 0.012, 1.46, (math.cos(a) * 0.32, math.sin(a) * 0.32, 1.48), "madeira_clara",
                            lados=4, rot=(th * math.sin(a), -th * math.cos(a), 0)))
    b.append(k.cilindro("boca_balao", 0.25, 0.12, (0, 0, 2.2), "madeira_media", lados=12))
    k.unir(b, "balao")


GERADORES = {f.__name__: f for f in (municao_01, curativo_01, kit_cura_01, celula_escudo_p_01, celula_escudo_g_01,
                                     estouro_01, entrega_aerea_01)}


def main():
    for asset_id in sys.argv[1:] or list(GERADORES):
        k.nova_cena()
        GERADORES[asset_id]()
        k.salvar("baus_coletaveis", asset_id)


if __name__ == "__main__":
    main()
