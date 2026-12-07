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
"""

CORPO = ["Body", "ArmLeft", "ArmRight", "LegLeft", "LegRight"]
PELE = {"clara": "#f6c9a4", "media": "#dda077", "morena": "#b07650", "escura": "#7d4f35"}


def _de(base, partes):
    return [f"{base}:{p}" for p in partes]


SKINS = {
    # Recruta: o herói padrão. Cabelo castanho, corta-vento teal com lenço amarelo,
    # calça cáqui, botas marrons.
    "recruta_base_01": {
        "pecas": ["Knight:Head"] + _de("Rogue", CORPO),
        "cores": {"Knight": {(1, 0): "#7a4524", (0, 0): PELE["media"]},
                  "Rogue": {(0, 1): "#1fa3a3", (1, 1): "#f2c14e", (7, 1): "#c9a66b", (3, 2): "#6b4027",
                            (5, 2): "#36404d", (6, 0): "#6b4027", (0, 0): PELE["media"]}},
    },
    # Brisa: ágil. Rabo de cavalo escuro, jaqueta lilás, calça teal, botas amarelas.
    "recruta_brisa_01": {
        "pecas": ["Rogue:Head"] + _de("Mage", CORPO),
        "cores": {"Rogue": {(1, 0): "#2a1a14", (0, 0): PELE["morena"]},
                  "Mage": {(0, 1): "#9b6ef0", (4, 0): "#ff9a3c", (5, 0): "#ff9a3c", (7, 1): "#1f8a8a",
                           (3, 2): "#ffd23c", (7, 2): PELE["morena"], (0, 0): PELE["morena"]}},
    },
    # Capitão Maré: velho lobo do mar. Barba branca, casaco azul-marinho com capa,
    # botões e faixa dourada.
    "capitao_mare_01": {
        "pecas": ["Barbarian:Head", "Barbarian:Cape"] + _de("Barbarian", CORPO),
        "cores": {"Barbarian": {(1, 0): "#f4f1ea", (0, 1): "#1f3f73", (1, 1): "#1f3f73", (2, 1): "#f2c14e",
                                (7, 0): "#16294d", (6, 0): "#3a2a20", (7, 1): "#e9e4d8", (3, 2): "#2a2026",
                                (0, 0): PELE["clara"]}},
    },
    # Entregador: uniforme vermelho e amarelo e o caixote de entregas nas costas.
    "entregador_01": {
        "pecas": ["Knight:Head"] + _de("Rogue", CORPO),
        "cores": {"Knight": {(1, 0): "#1b1412", (0, 0): PELE["escura"]},
                  "Rogue": {(0, 1): "#d8443c", (1, 1): "#ffd23c", (7, 1): "#2f3a4f", (3, 2): "#f7f3ea",
                            (5, 2): "#ffd23c", (6, 0): "#2f3a4f", (0, 0): PELE["escura"]}},
        "props": [{"arq": "crate.gltf", "osso": "chest", "tam": 0.8, "pos": (0, 0.42, 0.0)}],
    },
    # Escafandro: mergulhador de latão. Capacete fechado de cobre, roupa de lona.
    "escafandro_01": {
        "pecas": _de("Knight", CORPO + ["Head", "Helmet"]),
        "cores": {"Knight": {(3, 0): "#c98b3a", (7, 0): "#a8692c", (2, 1): "#e0b25a", (7, 1): "#6d7f86",
                             (6, 0): "#4a3424", (0, 1): "#3fb3c9", (4, 0): "#7a4f22"}},
    },
    # Faz-Tudo: robô de manutenção amarelo, com tanque (barril) nas costas.
    "faz_tudo_01": {
        "pecas": _de("Knight", CORPO + ["Head", "Helmet"]),
        "cores": {"Knight": {(3, 0): "#8fa3b3", (7, 0): "#ff8a2a", (2, 1): "#c9d6df", (7, 1): "#2a2e36",
                             (6, 0): "#ff8a2a", (0, 1): "#3fe0c9", (4, 0): "#2a2e36"},
                  "dungeon_texture": {}},
        "props": [{"arq": "barrel_small.glb", "tex": "dungeon_texture.png", "osso": "chest", "tam": 0.7, "pos": (0, 0.4, 0.0)}],
    },
    # Espantalho: cabeça de abóbora, roupa de saco remendada.
    "espantalho_01": {
        "pecas": _de("Barbarian", CORPO),
        "cores": {"Barbarian": {(0, 1): "#b5894e", (1, 1): "#8a6a3a", (2, 1): "#e8c66a", (6, 0): "#6b4a2a",
                                (7, 1): "#5d7a3a", (3, 2): "#4a3424", (7, 2): "#c9a66b", (0, 0): "#c9a66b"}},
        "props": [{"arq": "pumpkin_orange_jackolantern.gltf", "osso": "head", "tam": 1.05, "pos": (0, 0, 0.45)}],
    },
    # Explorador: ruivo de lenço, roupa cáqui de expedição, mochila-capa e lanterna no cinto.
    "explorador_01": {
        "pecas": ["Knight:Head", "Rogue:Cape"] + _de("Rogue", CORPO),
        "cores": {"Knight": {(1, 0): "#c2552b", (0, 0): PELE["clara"]},
                  "Rogue": {(0, 1): "#c9a66b", (1, 1): "#8a5a2b", (7, 1): "#7a5a3a", (3, 2): "#4a3424",
                            (5, 2): "#6b4027", (6, 0): "#6b4027", (0, 0): PELE["clara"]}},
        "props": [{"arq": "lantern_hanging.gltf", "osso": "hips", "tam": 0.42, "pos": (0.36, -0.05, -0.12)}],
    },
    # Botânica: chapéu grande verde com um cacto em vaso, túnica verde e avental.
    "botanico_01": {
        "pecas": ["Rogue:Head", "Mage:Hat"] + _de("Mage", CORPO),
        "cores": {"Rogue": {(1, 0): "#c2552b", (0, 0): PELE["media"]},
                  "Mage": {(1, 1): "#7fb84a", (5, 0): "#ff7aa2", (0, 1): "#3f8f5a", (4, 0): "#f7f3ea",
                           (7, 1): "#6b4a2a", (3, 2): "#4a3424", (7, 2): PELE["media"]}},
        "props": [{"arq": "cactus_small_A.gltf", "osso": "head", "tam": 0.38, "pos": (0.22, 0.05, 1.05)}],
    },
    # Astrônomo: chapéu pontudo e manto azul-noite com capa dourada.
    "astronomo_01": {
        "pecas": _de("Mage", CORPO + ["Head", "Hat", "Cape"]),
        "cores": {"Mage": {(0, 1): "#1d2a5c", (1, 1): "#1d2a5c", (2, 1): "#f2c14e", (5, 0): "#f2c14e",
                           (1, 0): "#e9e4d8", (2, 2): "#7df9ff", (7, 1): "#141a33", (0, 0): PELE["clara"],
                           (7, 2): PELE["clara"]}},
    },
    # Guardião: armadura azul-tormenta e dourado, capa vermelha.
    "guardiao_01": {
        "pecas": _de("Knight", CORPO + ["Head", "Helmet", "Cape"]),
        "cores": {"Knight": {(3, 0): "#3c5bd6", (7, 0): "#2c3a96", (6, 0): "#f2c14e", (0, 1): "#d8443c",
                             (7, 1): "#24306e"}},
    },
}
