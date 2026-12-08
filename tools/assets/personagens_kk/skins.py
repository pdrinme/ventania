"""Skins sobre a base KayKit (CC0, Kay Lousberg).

pecas: "Personagem:Parte" (Knight, Rogue, Rogue_Hooded, Mage, Barbarian; partes
Head, Body, ArmLeft, ArmRight, LegLeft, LegRight, Cape, Helmet, Hat, Head_Hooded).
cores: {personagem ou textura de prop: {(coluna, linha): "#rrggbb"}} sobre a paleta
8x4 (linha 0 no topo). Faixas de cada personagem-base (as principais):
  todos:     (0,0) pele, (2,0) olhos
  Rogue:     (1,0) cabelo, (0,1) jaqueta, (1,1) lenço/capa/punhos, (5,2) luvas,
             (5,0) cinto, (6,0) correias, (7,1) calça, (3,2) botas, (3,0) metal
  Mage:      (1,0) cabelo, (0,1) túnica, (1,1) chapéu, (2,1) capa, (5,0) faixa/cinto,
             (4,0) punhos, (7,1) calça, (3,2) botas, (2,2) gema, (7,2) mãos
  Barbarian: (1,0) barba/sobrancelha, (0,1) camisa, (1,1) mangas, (2,1) pelo claro,
             (7,0) pelo escuro/capa/chapéu, (6,0) couro, (7,1) calça, (3,2) botas
  Knight:    (1,0) cabelo, (3,0) armadura, (7,0) armadura 2, (7,1) malha escura,
             (6,0) couro, (0,1) capa e rosa do peito, (2,1) placas, (4,0) juntas
props: acessórios KayKit presos a um osso (ver converter.props).
acessorios: peças modeladas de identidade (acessorios.py), [(nome, {args})].

Cada skin segue o próprio conceito desde a 1.7 (descrições da loja e do passe):
só o acabamento mudou, o personagem continua o mesmo.
"""

CORPO = ["Body", "ArmLeft", "ArmRight", "LegLeft", "LegRight"]
PELE = {"clara": "#f6c9a4", "media": "#dda077", "morena": "#b07650", "escura": "#7d4f35"}


def _de(base, partes):
    return [f"{base}:{p}" for p in partes]


SKINS = {
    # Recruta: o herói padrão. Cabelo castanho, óculos de proteção na testa,
    # camiseta ciano com gola coral, jeans e tênis.
    "recruta_base_01": {
        "pecas": ["Knight:Head"] + _de("Rogue", CORPO),
        "cores": {"Knight": {(1, 0): "#6b3a1f", (0, 0): PELE["media"]},
                  "Rogue": {(0, 1): "#2ec4d6", (1, 1): "#ff7a6b", (7, 1): "#3a5fa8", (3, 2): "#f2f2f2",
                            (5, 2): "#8a5a2b", (6, 0): "#6b4027", (5, 0): "#6b4027", (0, 0): PELE["media"]}},
        "acessorios": [("oculos", {"aro": "#7d8a99", "lente": "#8fe3ff", "tira": "#3a2a20"})],
    },
    # Brisa: a outra recruta. Cabelo castanho, óculos na testa, blusa lilás com
    # gola turquesa, calça verde-oliva.
    "recruta_brisa_01": {
        "pecas": ["Rogue:Head"] + _de("Rogue", CORPO),
        "cores": {"Rogue": {(1, 0): "#7a4524", (0, 0): PELE["clara"], (0, 1): "#a77cf0", (1, 1): "#2ec4c4",
                            (7, 1): "#6b8a3a", (3, 2): "#9b6ef0", (5, 2): "#8a5a2b", (6, 0): "#6b4027",
                            (5, 0): "#6b4027"}},
        "acessorios": [("oculos", {"aro": "#7d8a99", "lente": "#8fe3ff", "tira": "#3a2a20"})],
    },
    # Capitão Maré: onde deveria haver uma cabeça, há um aquário (peixinhos, bolhas
    # e um castelinho) com quepe de capitão; o resto é robô de metal e rebite.
    "capitao_mare_01": {
        "pecas": _de("Knight", CORPO),
        "cores": {"Knight": {(3, 0): "#eef1f5", (7, 0): "#2c4f96", (2, 1): "#f2c14e", (7, 1): "#9aa6ad",
                             (6, 0): "#2c4f96", (0, 1): "#f2c14e", (4, 0): "#c9d2da"}},
        "acessorios": [("aquario", {}), ("castelinho", {})],
    },
    # Entregador: capacete fechado vermelho, mochila térmica gigante, tênis de corrida.
    "entregador_01": {
        "pecas": _de("Rogue", CORPO),
        "cores": {"Rogue": {(0, 1): "#d8443c", (1, 1): "#ffd23c", (7, 1): "#8a8f99", (3, 2): "#f7f3ea",
                            (5, 2): "#26262b", (6, 0): "#26262b", (5, 0): "#26262b", (0, 0): PELE["escura"]}},
        "acessorios": [("capacete_moto", {}), ("mochila_entrega", {})],
    },
    # Escafandro: capacete de latão com três vigias, peitoral rebitado, roupa de
    # lona e botas de chumbo.
    "escafandro_01": {
        "pecas": _de("Knight", CORPO),
        "cores": {"Knight": {(3, 0): "#efe3c2", (7, 0): "#d8c8a0", (2, 1): "#c98b3a", (7, 1): "#5d6b77",
                             (6, 0): "#6b4a2a", (0, 1): "#c98b3a", (4, 0): "#8a5a2b"}},
        "acessorios": [("escafandro", {}), ("peitoral_rebitado", {})],
    },
    # Faz-Tudo: robô de manutenção com cara de monitor e giroflex na antena.
    "faz_tudo_01": {
        "pecas": _de("Knight", CORPO),
        "cores": {"Knight": {(3, 0): "#b8c4cc", (7, 0): "#ffcc33", (2, 1): "#ffcc33", (7, 1): "#5d6b77",
                             (6, 0): "#3a3f47", (0, 1): "#ff8a2a", (4, 0): "#5d6b77"}},
        "acessorios": [("cabeca_tv", {})],
    },
    # Espantalho: saco de estopa costurado, chapéu de palha, camisa vermelha,
    # jardineira remendada e um corvo que não sai do ombro.
    "espantalho_01": {
        "pecas": _de("Rogue", CORPO),
        "cores": {"Rogue": {(0, 1): "#d8443c", (1, 1): "#d8b27a", (7, 1): "#3a5fa8", (3, 2): "#6b4027",
                            (5, 2): "#d8b27a", (6, 0): "#6b4027", (5, 0): "#6b4027", (0, 0): "#d8b27a"}},
        "acessorios": [("saco_espantalho", {}), ("corvo", {}), ("remendos", {})],
    },
    # Explorador das Nuvens: gorro de aviador, óculos enormes, gola de pelúcia e
    # mochila-hélice. Jaqueta vermelha e jeans.
    "explorador_01": {
        "pecas": ["Knight:Head"] + _de("Rogue", CORPO),
        "cores": {"Knight": {(1, 0): "#6b3a1f", (0, 0): PELE["morena"]},
                  "Rogue": {(0, 1): "#c8453a", (1, 1): "#f2ead8", (7, 1): "#3a5fa8", (3, 2): "#6b4027",
                            (5, 2): "#8a5a2b", (6, 0): "#6b4027", (5, 0): "#6b4027", (0, 0): PELE["morena"]}},
        "acessorios": [("gorro_aviador", {}), ("cachecol", {}), ("mochila_helice", {})],
    },
    # Botânico: madeira, musgo, cogumelos nos ombros e uma flor de vento na cabeça.
    "botanico_01": {
        "pecas": ["Knight:Head"] + _de("Barbarian", CORPO),
        "cores": {"Knight": {(0, 0): "#a8703c", (1, 0): "#4f9a3a", (2, 0): "#2f6b2a"},
                  "Barbarian": {(0, 0): "#a8703c", (7, 2): "#a8703c", (0, 1): "#8a5a2b", (1, 1): "#6b8a3a",
                                (2, 1): "#7fb84a", (7, 0): "#4f9a3a", (6, 0): "#6b4027", (7, 1): "#7a5230",
                                (3, 2): "#5a3a22"}},
        "acessorios": [("coroa_folhas", {}), ("cogumelos_ombro", {}), ("folhas_corpo", {})],
    },
    # Astrônomo: a cabeça é um planetinha com anel e lua; casaco roxo com dourado
    # e um telescópio de latão nas costas.
    "astronomo_01": {
        "pecas": _de("Mage", CORPO),
        "cores": {"Mage": {(0, 1): "#8a5ad8", (1, 1): "#8a5ad8", (2, 1): "#f2c14e", (5, 0): "#f2c14e",
                           (4, 0): "#f2c14e", (2, 2): "#7df9ff", (7, 1): "#1f8a8a", (3, 2): "#3a3fa8",
                           (0, 0): "#f7f3ea", (7, 2): "#f7f3ea"}},
        "acessorios": [("planeta", {}), ("telescopio", {})],
    },
    # Guardião da Tempestade: armadura azul de nuvem carregada, viseira em T acesa,
    # crista de raio e ombreiras de nuvem.
    "guardiao_01": {
        "pecas": _de("Knight", CORPO + ["Helmet"]),
        "cores": {"Knight": {(3, 0): "#3c4fd6", (7, 0): "#2c3a96", (6, 0): "#ffd23c", (0, 1): "#ffd23c",
                             (2, 1): "#5d74ff", (7, 1): "#24306e", (4, 0): "#ffd23c"}},
        "acessorios": [("guardiao", {})],
    },
}
