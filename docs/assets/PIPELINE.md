# Pipeline de assets 3D

Da referência visual ao asset otimizado na Godot.

```
 referência visual       autoria original          exportação        importação        jogo
 (references/, local) ─► assets_src/<cat>/*.blend ─► GLB ──────────► game/assets/ ───► cenas
                         Blender                    export_glb.py     Godot +           (Etapas 2+)
                                                    + orçamentos      post_import.gd
                         catálogo: planejado → blockout → modelado → texturizado → exportado → importado → otimizado → aprovado
```

## 1. Estrutura de diretórios

| Pasta | Conteúdo | Versionada? |
|---|---|---|
| `references/<cat>/` | Referências visuais de **estudo** (capturas, fotos, moodboards, anotações) | **Não** (`.gitignore`), só o README |
| `assets_src/<cat>/` | Arquivos de autoria (`.blend`, texturas fonte `.png`/`.kra`) | Sim (Git LFS) |
| `game/assets/<cat>/` | GLB exportados + texturas extraídas + `LICENSES.json` | Sim (Git LFS) |
| `tools/assets/` | Scripts de exportação, validação, catálogo, orçamentos | Sim |
| `game/pipeline/` | Script de pós-importação da Godot | Sim |
| `assets_catalog.json` | Catálogo de todos os assets do jogo | Sim |

Categorias (iguais nas três árvores): `personagens`, `armas`,
`mochilas_acessorios`, `construcoes`, `cenario`, `baus_coletaveis`,
`texturas_materiais`, `animacoes`.

## 2. Formatos

| Uso | Formato | Por quê |
|---|---|---|
| **Troca Blender → Godot** | **GLB (glTF 2.0 binário)** | Padrão aberto, importador nativo e maduro na Godot 4. Carrega malha, materiais PBR, esqueleto, animações e propriedades customizadas em um arquivo só. |
| Autoria | `.blend` | Arquivo fonte editável. A Godot até importa `.blend` direto, mas isso exige o Blender instalado em toda máquina que abre o projeto, por isso não usamos. |
| Texturas fonte | PNG (8 bits), `.kra`/`.psd` opcionais | Sem perda. A Godot recomprime na importação. |
| Texturas na GPU | Geradas pela Godot: S3TC/BPTC (PC), ETC2/ASTC (Android) | Ativado em `project.godot`. Nunca versionar `.dds`/`.ktx` manualmente. |
| Animações | Dentro do GLB do personagem, ou GLB só de animação com o **mesmo esqueleto** | Godot importa como `AnimationLibrary`. |
| Áudio (futuro) | OGG Vorbis (música/ambiente), WAV curto (efeitos) | Suporte nativo. |

**Evitar:**
- **FBX:** a Godot usa um conversor (ufbx). Funciona, mas é menos previsível que o glTF. Use só se um asset licenciado vier apenas em FBX: reexporte para GLB pelo Blender.
- **OBJ:** sem esqueleto, sem animação e sem hierarquia.
- **Draco e meshopt** (`KHR_draco_mesh_compression`, `EXT_meshopt_compression`): **não são lidos pela Godot**. O `export_glb.py` desliga e o `validate_glb.py` rejeita.
- **glTF separado** (`.gltf` + `.bin` + imagens): funciona, mas espalha arquivos. Padronizamos GLB.

## 3. Convenções no Blender

- **Unidade:** metros, escala da cena 1,0. **Escala dos objetos aplicada** (Ctrl+A → Escala). O exportador falha se não estiver.
- **Eixos:** modele com Z para cima e frente em −Y. O exportador converte para o Y-up da Godot.
- **Origem:** na base do objeto (pés do personagem, chão do prop). Para peças de construção, no canto da célula da grade (4 m).
- **Nomes:** `snake_case`. Objeto principal = id do asset (`caixote_exemplo_01`).
- **Sufixos reconhecidos pela Godot:**
  - `-colonly`: vira só colisão (malha simplificada).
  - `-convcolonly`: colisão convexa.
  - `-col`: malha visível + colisão.
  - `-noimp`: não importa.
- **Sufixos do projeto:**
  - `-noexport`: o `export_glb.py` ignora.
  - `-noshadow`: o `post_import.gd` desliga a sombra.
- **Propriedades customizadas** (painel Object → Custom Properties) chegam como metadado `extras` na Godot. Exemplos: `visibilidade_m = 80` (distância máxima de renderização) e `interacao = "abrir"`.
- **Personagens:** um **esqueleto padrão único** para todos os trajes (definido na Etapa 2), com até 60 ossos e pesos de no máximo 4 ossos por vértice.
- **Materiais:** um material por asset, sempre que possível, usando um atlas de textura (ver o documento de otimização).

## 4. Passo a passo de um asset

```bash
python3 tools/assets/catalog.py novo --id barril_01 --nome "Barril" --categoria cenario --origem original --autor "Seu nome" --licenca Original
```

1. Coloque as referências visuais em `references/cenario/` (local, não vai para o git).
2. Modele em `assets_src/cenario/barril_01.blend` e avance o estado no catálogo a cada fase:

```bash
python3 tools/assets/catalog.py estado barril_01 blockout
```

3. Exporte (o script checa os orçamentos antes de exportar):

```bash
blender -b assets_src/cenario/barril_01.blend -P tools/assets/blender/export_glb.py -- --categoria cenario --id barril_01
```

4. Valide e marque no catálogo:

```bash
python3 tools/assets/validate_glb.py --todos
```

```bash
python3 tools/assets/catalog.py estado barril_01 exportado
```

5. Abra a Godot, ou rode a importação headless, e execute o teste de importação:

```bash
godot --headless --path game --import
```

```bash
godot --headless --path game -s res://tests/test_asset_import.gd
```

6. Regenere os `LICENSES.json` e valide o catálogo inteiro:

```bash
python3 tools/assets/catalog.py licencas
```

```bash
python3 tools/assets/catalog.py validar
```

## 5. Catálogo (`assets_catalog.json`)

Campos de cada asset:

| Campo | Descrição |
|---|---|
| `id` | Identificador único (`[a-z0-9_]`), igual ao nome do arquivo |
| `nome` | Nome legível |
| `categoria` | Uma das 8 categorias |
| `origem` | `original` ou `terceiros_licenciado` |
| `autor` | Quem criou |
| `licenca` | `Original`, `CC0-1.0`, `CC-BY-4.0`, `OFL-1.1`, `MIT`… (lista em `tools/assets/budgets.json`) |
| `url_origem`, `atribuicao` | Obrigatórios para assets de terceiros (atribuição só para CC-BY) |
| `arquivo_fonte`, `arquivo_exportado` | Caminhos no repositório |
| `estado` | `planejado` → `blockout` → `modelado` → `texturizado` → `exportado` → `importado` → `otimizado` → `aprovado` |
| `referencias` | Lista de descrições textuais das referências de estudo usadas (não os arquivos) |
| `notas`, `atualizado_em` | Livres / data automática |

O catálogo **só aceita assets que podem ser distribuídos**. Origens
proprietárias ou licenças desconhecidas são rejeitadas pelo validador.

## 6. Ferramentas necessárias

| Ferramenta | Versão testada | Para quê |
|---|---|---|
| Blender | 5.3 (via módulo `bpy` 5.3.0) | Modelagem, UV, rigging, exportação GLB |
| Godot | 4.7.2-stable | Importação e jogo |
| Python | 3.11+ | `validate_glb.py`, `catalog.py`, testes |
| Git + Git LFS | — | Versionar binários (`.gitattributes` já configurado) |

Para rodar o Blender sem interface (CI ou servidor) sem instalá-lo:

```bash
python3.13 -m venv .venv-bpy
```

```bash
.venv-bpy/bin/pip install bpy==5.3.0
```

```bash
.venv-bpy/bin/python tools/assets/blender/export_glb.py --blend <arquivo.blend> --categoria <cat> --id <id>
```

### Personagens v2 (v1.14.0): esculpidos por código

Os trajes refeitos na 1.14 saem de `tools/assets/personagens_v2/` e não de modelagem à mão:

| Arquivo | Papel |
|---|---|
| `sdf.py` | formas com distância assinada (esfera, elipsoide, cápsula, caixa, toro, cilindro) unidas com suavidade; cada forma tem material e osso |
| `esqueleto.py` | esqueleto v2: nomes humanoides da Godot + `UpperChest`, dedos (`Thumb1/2`, `Index1/2`, `Fingers1/2`), `Toes` e cadeias `Sec_<nome>_<i>` (cachecol, rabo, capa, pluma) que a Godot balança com `SpringBoneSimulator3D` |
| `corpo.py` | tipos de corpo (herói, ágil, pesado, magro, colosso) e peças: tronco, cabeça, braços, mãos com dedos, pernas, calçados |
| `escultura.py` | marching cubes → Decimate (rosto e mãos preservados) → pesos calculados do volume → UV com a ilha do rosto no canto → textura assada |
| `textura.py` | padrões (tecido, jeans, tricô, metal, listras…), AO, linhas de tinta e o rosto em 4 expressões (normal, piscando, esforço, dor) |
| `animacao.py` | todos os clipes por código: FK + IK de perna com calcanhar/ponta, pés plantados, curvas Catmull-Rom com atraso por parte do corpo, estilo por skin e variações de idle |
| `skins.py` | uma função por traje: proporções, roupas, rosto, cores e estilo de animação |
| `gerar.py` | gera tudo: `.venv-bpy/bin/python tools/assets/personagens_v2/gerar.py [ids] [--sem-anim]` |

Dependências extras no `.venv-bpy`: `numpy`, `scikit-image`, `scipy`, `pillow`. Cada traje leva ~30 s, sai com ~8 000 triângulos, 1 material (`MP_<id>`) e 1 textura de 1024 px. Na importação, `post_import.gd` troca `MP_*` pelo shader `toon_personagem.gdshader` (contorno como `next_pass`) e o jogo troca a expressão pelo uniform `expressao`. Captura: `tests/capturar_v2.gd`.

## 7. Testes do pipeline

```bash
python3 -m unittest discover -s tools/assets/tests -v
```

Validam o leitor e os orçamentos de GLB, a rejeição de Draco, as regras do
catálogo e a rejeição de origens e licenças não permitidas. O teste
`game/tests/test_asset_import.gd` verifica que todo GLB importa, que o script de
pós-importação rodou e que as texturas foram extraídas (o que permite compressão
na GPU).

O asset `caixote_exemplo_01` (gerado por código em
`tools/assets/blender/make_sample_crate.py`, original) existe só para testar a
cadeia inteira e pode ser apagado quando houver assets reais.

## 8. Cosméticos (trajes, picaretas, planadores) — Etapa 13

A cadeia é: conceito → modelo → materiais → esqueleto → animações → validação → exportação → catálogo → imagem da loja → teste na loja e na partida.

1. **Conceito e modelo:** acrescente uma função em `tools/assets/kit/blender/gerar_skins.py`.
   - Use a classe `Corpo`: as peças são presas aos ossos do esqueleto padrão com skinning rígido.
   - Registre a função em `SKINS` (trajes) ou `ACESSORIOS` (picaretas, planadores, peças avulsas).
   - Um traje novo precisa de silhueta e cabeça próprias, não só de outra cor.
2. **Materiais:**
   - no máximo 3 por personagem (`budgets.json`);
   - `M_paleta_ventania` (cores da paleta);
   - `M_vidro_ventania` e `M_agua_ventania` (`kit_comum.material_especial`), trocados na importação por `post_import.gd`.
3. **Animações:** o mesmo `gerar_personagem.animar()` gera todas as ações em qualquer skin.
4. **Gerar, exportar e validar:**

```bash
python3 tools/assets/kit/blender/gerar_skins.py
```

```bash
python3 tools/assets/validate_glb.py --todos
```

```bash
python3 tools/assets/catalog.py validar
```

5. **Registrar:**
   - `game/data/cosmeticos.json`: id → cena; um efeito opcional entra em `efeitos` e é implementado em `TrajeFx`;
   - o item vai para `backend/config/catalog/` (loja ou passe);
   - o meta-servidor recusa itens sem visual no jogo.
6. **Imagem da loja (renderizada do modelo real):**

```bash
xvfb-run godot --path game --rendering-driver opengl3 --resolution 512x640 -s res://tests/gerar_imagens_loja.gd -- <id>
```

7. **Testar:**
   - na loja: `game/tests/capturar_loja.gd`;
   - na entrada da partida: `game/tests/capturar_entrada.gd -- <pasta> <traje> <planador> <picareta>`;
   - deformação: `game/tests/capturar_animacoes.gd` com o `.glb`;
   - desempenho: `game/tests/medir_trajes.gd -- <traje> [distância]`;
   - picaretas: `tests/integration/test_picareta_cosmetica.gd`.
