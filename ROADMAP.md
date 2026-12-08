# Roadmap — Projeto Ventania

Legenda: ✅ concluído e testado · 🟡 em andamento · ⬜ não iniciado.
**Nada é marcado ✅ sem teste executado.**

## Marcos

- **M1 — "Jogável com amigos"** (Etapas 1–7): partida Battle Royale em servidor dedicado, com 2–4 humanos e bots, combate, construção e Tormenta. Esse é o primeiro objetivo real.
- **M2 — "Jogo completo"** (Etapas 8–11): lobby real, contas, grupos, progressão, passe e loja.
- **M3 — "Distribuível"** (Etapa 12): builds para Windows, Linux e Android, além do guia para os amigos.
- **M4 — "Com estilo"** (Etapa 13): os primeiros cosméticos originais, equipáveis e visíveis na partida.
- ✅ **v1.0.0** (Etapa 12): M3 entregue: pacotes do jogo e do servidor completo, com os guias.
- ✅ **v1.1.0** (Etapa 13): M4 entregue: 9 trajes originais novos, picareta-âncora, 2 planadores, animações de entrada e loja com imagens reais e visualizador 3D.
- ✅ **v1.4.2**: correções do teste em partida — baú (a tampa abaulada saía chata e flutuando), "X" atrás dos personagens (eram as sobrancelhas, presas na origem do modelo desde a 1.3; agora arcos de verdade no rosto), pernas girando junto com a câmera parado (giro no lugar: tronco e arma seguem a mira, pernas ficam plantadas e alcançam com passinhos), pose de queda só depois de 0,15 s realmente no ar e "grudar" no chão logo após uma lombada. Testes novos de encostas e de regressão (geometria abaixo do chão, tampa do baú).
- ✅ **v1.4.1**: revisão de todas as skins — mãos inteiras (palma com tamanho real, dedos encostados, pulso entrando na luva), sola que segue a forma do calçado (sem "tábua"), botas esculpidas no Capitão e no Escafandro, chapéu do Espantalho assentado na cabeça, cabelo cobrindo as têmporas do Recruta. Antes/depois em `docs/art/correcao_skins_1.4.1.jpg`.
- ✅ **v1.4.0** (personagens e animação): modelos remodelados (proporções cartum, membros com forma, mãos/pés, roupas soltas, cabelo na nuca), animações novas pose a pose no Blender (caminhar/corrida/sprint, pulo, queda, aterrissagem, agachado, eliminação, reações de tiro/recarga/troca) e som do Ônibus dos Ventos. Detalhes abaixo.
- ✅ **v1.3.0** (revisão de arte): personagens e as 11 skins remodelados, animações com mais peso, vegetação e rochas novas em grupos, terreno e céu, casas pintadas e levemente tortas, 5 marcos surreais, armas/itens/baú remodelados, loot com coluna de luz e efeitos por perfil gráfico. Antes/depois em `docs/art/comparacao_1.3.0.jpg`; detalhes abaixo.
- ✅ **v1.2.1**: correção das paredes com janela/porta invisíveis na 1.2.0.
- ✅ **v1.2.0** (revisão de qualidade): IA e navegação, escadas reais e interiores mobiliados, rampas, mapa com regiões, tela de resultado, mira no celular e desempenho. Medido antes e depois; detalhes abaixo.

## Ajuste proposto à ordem original (aguarda aprovação)

| Mudança | Motivo |
|---|---|
| A partir da **Etapa 2**, o gameplay roda como servidor autoritativo em processo (loopback ENet), mesmo jogando sozinho. | Adaptar rede depois força reescrever personagem, armas, construção e bots. Com o caminho de rede desde o início, a Etapa 7 vira endurecimento em vez de reescrita. |
| A **Etapa 1** inclui o esqueleto do meta-servidor (health check, versão, conta de teste). | "Estrutura de comunicação com o servidor" precisa de um servidor real para ser testada. É um esqueleto, não o lobby. |
| Cada etapa de gameplay termina com uma **medição de desempenho** na cena de benchmark. | A otimização é prioridade desde o início, não um polimento final. |

## Etapas

### Etapa 0 — Auditoria e planejamento ✅
- ✅ Auditoria: diretório vazio, sem código anterior e sem repositório git.
- ✅ Engine verificada: Godot 4.7.2-stable baixado e executado em modo headless.
- ✅ Teste técnico: conexão ENet cliente-servidor em loopback com sucesso.
- ✅ Documentos: README, ARCHITECTURE, GAME_DESIGN, ROADMAP e ASSET_LICENSES.
- ✅ Código versionado em github.com/pdrinme/ventania (privado).

### Etapa 0.5 — Pipeline de assets ✅
- ✅ Estrutura `references/` (local, fora do git), `assets_src/` e `game/assets/`, com 8 categorias.
- ✅ `export_glb.py`, testado com o Blender 5.3 (módulo bpy): exporta .blend → GLB com checagem de orçamento.
- ✅ `validate_glb.py` e `catalog.py` (só stdlib), com 12 testes unitários passando.
- ✅ Godot: `project.godot` mínimo (Compatibility, compressão ETC2/S3TC, `[importer_defaults]`) e `post_import.gd`. O teste headless de importação passa.
- ✅ Asset de teste original `caixote_exemplo_01` percorreu toda a cadeia (60 tris, 1 material, textura 128², colisão).
- ✅ Docs: `docs/assets/PIPELINE.md`, `IMPORTACAO_GODOT_E_OTIMIZACAO.md` e `REFERENCIAS.md`.
- ⛔ Não feito (por decisão de licenciamento): guia de extração de builds do Fortnite com FModel ou ferramentas de porting. Ver `docs/assets/REFERENCIAS.md`.
- ⬜ Pendente: o esqueleto padrão de personagem fica para a Etapa 2. Orçamentos ainda não validados em hardware real.

### Etapa 0.6 — Kit visual cartunesco original ✅
- ✅ Paleta única de 40 cores (`tools/assets/kit/paleta.json`) → atlas 256² gerado só com stdlib.
- ✅ Shader cartoon `toon_paleta.gdshader` (2 faixas, sombra azulada, rim) e material compartilhado, trocado na importação pelo `post_import.gd`.
- ✅ 18 assets originais gerados por código: 12 peças de construção (parede, piso, rampa, teto × madeira, pedra, metal), 4 props de cenário, o baú com tampa animada e o personagem-base com esqueleto humanoide padrão (20 ossos) e as animações `idle` (loop) e `acenar`.
- ✅ Todos dentro do orçamento, importados na Godot e registrados no catálogo (estado `importado`).
- ✅ Vitrine renderizada na Godot (Compatibility): Quality com 58 draw calls e ~17,6k primitivas, Performance com 29 draw calls e ~8,8k.
- ✅ `docs/art/GUIA_DE_ESTILO.md`.
- ⬜ Pendente: validar o visual e o FPS em hardware real (Android e GPU integrada), usar MultiMesh para as peças repetidas (Etapas 4/5), e criar armas, mochilas, trajes variantes e casas.

### Etapa 1 — Fundação ✅
- ✅ Estrutura do projeto: `autoload/`, `core/`, `ui/`, `scenes/`, `world/`, `tests/`, além de `backend/`.
- ✅ Gerenciamento de cenas com carregamento em segundo plano e tela de carregamento (`SceneManager`, `AsyncLoader`).
- ✅ Configurações: 3 perfis (Desempenho, Equilibrado, Qualidade) e opções independentes, validadas por esquema e salvas de forma atômica em `user://settings.json`. São aplicadas na janela, nas sombras, na distância de visão (com neblina de profundidade) e no áudio.
- ✅ Áudio: barramentos Master, Música, Efeitos e Interface, com sons de interface originais.
- ✅ Entrada: 28 ações com teclado, mouse e controle, remapeamento com detecção de conflito e detecção de dispositivo.
- ✅ Estrutura de dados do jogador (`PlayerProfile`, um cache validado; a fonte da verdade fica no servidor) e salvamento seguro (`SafeFile`).
- ✅ Comunicação com o servidor: `MetaApi` (HTTP/JSON com timeout e checagem de protocolo) e meta-servidor em Python stdlib (`/v1/health`, `/v1/compat`, SQLite com migrações).
- ✅ Interface: tema próprio (fonte Fredoka OFL) e menu com o personagem 3D. A tela de configurações tem layout diferente no PC e no celular.
- ✅ Vitrine e teste de desempenho (20 s, com resultado em JSON/CSV e cópia do resumo) para hardware real.
- ✅ Testes: 12 de assets, 8 do backend, 24 unitários na Godot, fumaça do jogo completo e integração cliente↔servidor (`tools/run_tests.sh`). A build Linux exportada também passa no teste de fumaça.
- ✅ Exportação: builds de Windows e Linux geradas.
- ⚠️ Não testado: a build de Windows (não há Windows nem Wine no ambiente de desenvolvimento).
- ⬜ Pendente: APK Android (depende do Android SDK e do aceite da licença do Google, ver `docs/TESTE_EM_HARDWARE.md`), medições em hardware real, e layout de toque (Etapa 2).

### Medições em hardware real
| Data | Aparelho | Perfil | FPS médio / 1% pior | Observação |
|---|---|---|---|---|
| 2026-11-16 | i5-2415M + Intel HD Graphics 3000, Linux (v0.1.0) | Desempenho | 30 / 30 | Preso no limite de 30 FPS do perfil |
| 2026-11-16 | idem | Equilibrado | 60 / 60 | Preso no limite de 60 / vsync |
| 2026-11-16 | idem | Qualidade | 39,6 / 37,8 | Limitado pela GPU (sombras altas + MSAA 2x + 100%) |

| 2026-11-16 | i5-2415M + HD Graphics 3000, Linux (v0.1.1, sem limite) | Desempenho | 105,9 / 90,3 | Folga grande |
| 2026-11-16 | idem | Equilibrado | 69,9 / 51,3 | No limite; "1% pior" abaixo de 60 |
| 2026-11-16 | idem | Qualidade | 38,1 / 35,0 | Limitado pela GPU |

**Decisões:** no PC, o perfil Desempenho passa a limitar em 60 FPS (no celular continua em 30). O padrão do PC continua Equilibrado por enquanto, mas deve ser revisto quando o gameplay existir: se máquinas como esta caírem abaixo de 60, o padrão vira Desempenho, ou entra uma detecção automática de perfil no primeiro uso.
**Pendente:** densidade 2×2 e 3×3, e o celular.

### Etapa 2 — Personagem e gameplay básico ✅
- ✅ Personagem em terceira pessoa com a câmera por cima do ombro (mira com zoom, colisão da câmera com paredes, troca suave de altura ao agachar).
- ✅ Movimento: andar 4,5 m/s, correr 6,5 m/s (só para a frente), agachar 2,5 m/s (sem levantar embaixo de teto), pulo de ~1,4 m e rampas de 45°.
- ✅ Animações originais: idle, andar, correr, agachado, agachado andando, no ar e acenar, escolhidas pelo estado e com velocidade do ciclo ajustada.
- ✅ **Rede desde o início**: servidor autoritativo (ENet, 30 Hz, snapshots a 15 Hz). O cliente prevê o próprio movimento e reconcilia a cada snapshot. Os outros jogadores são interpolados ~150 ms atrás.
- ✅ Treino local (servidor no mesmo processo, num mundo físico separado), "Entrar em servidor" (IP:porta) e servidor dedicado (`-- --servidor`) no mesmo executável.
- ✅ Controles de PC (teclado/mouse com mouse capturado, controle) e de toque (joystick flutuante, olhar arrastando, Pular, Agachar, corrida ao empurrar o joystick até a borda), com tamanho ajustável.
- ✅ Campo de treino: cabana, torre de 8 m com rampas, caixa de metal, túnel baixo e 40 props, todos com colisão.
- ✅ HUD (mira, ping, jogadores, dicas por dispositivo) e pausa (Esc, Start ou botão voltar do Android).
- ✅ Testes:
  - 38 unitários, incluindo o protocolo e o movimento (determinismo, altura do pulo, teto);
  - fumaça jogando de verdade: andar, pular, predição sem correções, servidor sem perder entradas, 2º jogador entra e sai;
  - servidor dedicado em outro processo com 2 clientes;
  - desempenho do servidor: 24 jogadores em ~1 ms por tick (3% do orçamento).
- ⚠️ Não validado em hardware real: o FPS jogando no seu notebook e no celular (o APK ainda depende do SDK).
- ⬜ Pendente para etapas futuras: as animações ainda são provisórias e rígidas, não há suavização visual das correções (até agora não foram necessárias) e não há escolha de servidor por lista (só IP:porta).

**Problemas encontrados e resolvidos nesta etapa:**
1. O ENet limitava os pacotes não confiáveis a ~1/32 depois de 1 s (o ajuste de banda por host). Corrigido com `bandwidth_limit(0, 0)` nos dois lados e o throttle por conexão desligado.
2. O "grudar no chão" nativo do CharacterBody3D depende de estado interno que não viaja pela rede e quebrava a predição. Agora o snap é feito manualmente e é determinístico.
3. O servidor inventava passos quando uma entrada atrasava. Agora ele espera até ~200 ms e processa duas entradas por tick para recuperar o atraso.
4. O HUD tinha tamanho zero (`set_anchors_preset` preserva o tamanho) e não herdava o tema dentro de CanvasLayer. Corrigido.

### Etapa 3 — Combate e inventário ✅
- ✅ 5 armas originais: Rajada (fuzil), Trovão (escopeta, 10 projéteis), Zumbido (submetralhadora), Faísca (pistola) e Gavião (precisão, exata quando mirando). Modelos próprios, que aparecem na mão do personagem, com animações de locomoção "segurando arma".
- ✅ 5 raridades (Comum → Lendário) que aumentam o dano e reduzem o tempo de recarga. Os dados ficam em `data/itens.json`, para balancear sem mexer no código.
- ✅ Disparo **decidido no servidor**: o raio passa pela mira, a dispersão é determinística (cliente e servidor calculam os mesmos traçantes) e varia ao mirar, mover, agachar e estar no ar. As paredes bloqueiam o tiro, e há bônus na cabeça.
- ✅ **Compensação de latência**: o servidor testa o tiro contra onde o alvo estava na tela de quem atirou (até 400 ms), com hitboxes analíticas iguais para todos os trajes.
- ✅ Munição de 4 tipos (reserva separada), recarga (manual e automática com o pente vazio), armas automáticas e semiautomáticas.
- ✅ Vida 100 e escudo 100 (o escudo absorve primeiro). Consumíveis: curativo (+15 até 75), kit de cura (+100), célula pequena (+25 de escudo até 50) e grande (+50 até 100), com tempo de uso.
- ✅ Inventário de 5 espaços: troca pelo espaço selecionado quando cheio, consumíveis empilham e a munição é coletada ao passar por cima.
- ✅ Baús (segurar Interagir por 0,5 s), loot no chão sorteado por raridade e itens largados ao ser eliminado. No treino, os baús reabastecem e o jogador reaparece em 4 s com uma pistola.
- ✅ Bonecos de treino (alvos com escudo, que se regeneram).
- ✅ HUD: vida e escudo, 5 espaços com a cor da raridade, munição, barra de recarga/uso, aviso de interação, feed de eliminações, tela de eliminado, marcador de acerto (amarelo na cabeça), números de dano, flash de dano e nome sobre os jogadores. Controles de toque: Atirar (arrastar o dedo nele também mira), Recarga, Pegar e toque nos espaços.
- ✅ Testes:
  - 53 unitários (itens, inventário, vida/escudo, hitbox, dispersão, protocolo v2, loot e baús);
  - fumaça atirando num boneco;
  - **jogador contra jogador no servidor dedicado** (3 acertos, 72 de dano confirmados).
- ⚠️ Não validado em hardware real: o celular (APK 0.3.0 gerado), o tiroteio com latência real de internet e o Windows.
- ⬜ Pendente:
  - sons de tiro e de acerto (Etapa 12);
  - o ângulo da arma na mão e animações de disparo/recarga;
  - o efeito da distância no dano;
  - lista de "quem me acertou" (direção do dano).

**Problemas encontrados e resolvidos:** o tamanho da mensagem de tiro estava errado (os traçantes dos outros eram descartados); o executor contava como aprovado um teste interrompido por erro de script (agora qualquer `SCRIPT ERROR` reprova); a arma pedida antes do visual ficar pronto era ignorada; e o atalho de interagir no controle colidia com o de recarregar (agora é o Y).

### Etapa 3 — Revisão e polimento (v0.3.1) ✅
| Problema relatado | Causa encontrada | Correção |
|---|---|---|
| Arma solta/estranha na mão | A arma ficava presa ao osso da mão e seguia uma pose fixa dos braços, sem relação com a empunhadura real. | Sistema novo: o **ItemRig** coloca o item na pose da categoria e **IK nos dois braços** (TwoBoneIK3D) leva as mãos aos marcadores do modelo (`grip_r`, `grip_l`). As armas longas ficam junto ao corpo, porque o braço (0,58 m) não alcançava o guarda-mão. |
| Tampa do baú solta, flutuando | No gerador do Blender, juntar peças herdava a origem da primeira peça, e a tampa ficava 0,59 m deslocada do próprio pivô. | `unir()` grava a origem no mundo e `origem_em()` move a origem da tampa para a dobradiça. Medição: a tampa vai de 0,50 a 0,68 m fechada e gira presa. |
| Colisões das construções | O mesmo erro de origem desalinhava visual e colisão (até 1,7 m). As colisões eram malhas ocas (`-colonly`), o telhado era uma placa sob uma pirâmide de 1,6 m, e o personagem travava na emenda rampa→piso. | Peças refeitas com padrões de grade (piso com topo a 0,10 m; parede de 0,24 m com detalhes dentro; rampa de topo a topo; telhado em pirâmide). Colisões **convexas sólidas** iguais ao visual e bordas do piso chanfradas. |
| Animações rígidas | Ciclos simples com poucas chaves e sem transições. | Animações refeitas (passada com contato e empurrão, quadril, giro do tronco, braços com atraso; corrida; pulo, queda e aterrissagem; idle com peso e respiração), com AnimationTree (misturas sincronizadas e one-shots), tronco e cabeça seguindo a mira, e ações procedurais (recarga por categoria, uso de consumíveis, troca, recuo e clarão, alcance do baú). |
| Nomes genéricos | Só o nome próprio. | "Rifle de Assalto Rajada", "Espingarda Trovão", "Submetralhadora Zumbido", "Pistola Faísca" e "Rifle de Precisão Gavião" em todo o jogo (`ItemDB.display_name`). |
| Inventário pouco legível | Botões de texto. | Miniaturas renderizadas dos modelos, fundo em degradê por raridade, Mítico animado, espaço selecionado ampliado e o nome completo na cor da raridade. |
| *(achado na verificação)* Build de release travava ao **fechar o jogo** depois de uma partida | O clarão do cano ficava **fora da árvore de cena** quando o personagem estava sem arma (ou ao trocar). Esse nó nunca era liberado e deixava uma instância no servidor de renderização depois que o mundo 3D sumia. Isolado por bissecção na build de release (modo remoto sem personagens: 4/4 limpos; local: travava). | O clarão é sempre filho do personagem e só acompanha o cano. Teste novo de encerramento (exit code) na bateria. Fumaça na release: exit 0. |
| Baú sem interação física | Abria sozinho. | Destaque pulsante, balão com tecla e anel de progresso, a mão alcançando a alça e acompanhando a tampa, partículas e som, itens saltando do baú e um jogador por vez. |

**Também incluído:** 22 efeitos sonoros originais sintetizados (tiros por categoria, recarga, baú, coleta, acerto, dano, escudo e cura) e o protocolo v3, com mira, item na mão e ação/progresso, para os outros jogadores verem as mesmas animações.

**Testado:**
- 63 unitários, incluindo 7 de construções com física real: subir piso e rampa nos 3 materiais, descer colado, não atravessar parede nem quina, telhado sólido e props.
- Fumaça: o tiro, o baú aberto pela interação e o IK ativo.
- Servidor dedicado com PvP.
- Capturas dentro do jogo de todas as situações: `game/tests/capturar_polimento.gd`.

**Ainda precisa de atenção:**
- A mira para cima/baixo dos outros jogadores é quantizada em 0,75°.
- Não há IK de pés em rampas (os pés podem afundar alguns centímetros na inclinação).
- O personagem remoto alcança o baú mais próximo, não necessariamente o exato.
- O custo de CPU do visual em celular não foi medido no aparelho.

### Etapa 3 — Traçantes visíveis (v0.3.2) ✅
| Problema | Causa | Correção |
|---|---|---|
| Rastro das balas quase invisível | Caixa fixa de 3 cm que piscava por 0,09 s; mistura aditiva que some contra o céu claro; saía do ombro, e não do cano; sem impacto. | Traçante que **viaja** a 190 m/s do **cano** até o alvo: faixa voltada para a câmera, cabeça brilhante, cauda que esmaece e largura que cresce com a distância. Mistura com transparência (âmbar com miolo branco) e rastro curto que some em 0,28 s. **Impactos:** faíscas e clarão no cenário, vermelho no jogador. A previsão local para o traçante no inimigo. |
| Faixa torta (ia para o lado do alvo) — achado na verificação | `Basis.scaled()` escala nos eixos do mundo. | Escala no eixo local (`base * Basis.from_scale`). |

**Verificado** com capturas dentro do jogo (`game/tests/capturar_tracantes.gd`): rifle nos bonecos, alvo a 25 m, leque da espingarda com impactos e vista lateral saindo do cano.

### Etapa 3 — Preparação final: picareta e inventário completo (v0.3.3) ✅
**Diagnóstico antes de implementar:** já existiam os 5 espaços, a munição separada com máximo, as pilhas de consumíveis, os baús e o loot, o ItemRig com IK e as miniaturas. Faltavam a picareta (nada existia), as operações de inventário pedidas pelo cliente (não havia mensagem para isso), a tela de inventário e o material do que é atingido. A coleta com inventário cheio **trocava em silêncio** pelo item selecionado (corrigido). Nada foi refeito: tudo foi construído sobre `Inventory`, `LootServer`, `CombatServer`, `ItemRig`, `ItemSlot` e `CombatFx`.

**Implementado:**
- **Picareta permanente** (`picareta_01`, modelo original de 532 triângulos, pelo pipeline: gerador Blender → `export_glb.py` → `validate_glb.py` → catálogo → importação na Godot). Fica no 1º espaço à esquerda da barra (picareta → 1 → 2 → 3 → 4 → 5), não ocupa espaço, não é largada, trocada nem perdida ao morrer, e é o item inicial de todo jogador. Seleção por F, ► no controle, toque no espaço e no ciclo da roda/LB-RB.
- **Animações** no ItemRig e no IK existentes (sem segundo sistema): segurar, correr, sacar e guardar (por cima do ombro), golpe A (de cima, na diagonal) e golpe B (horizontal), que se alternam nos golpes seguidos, com o tronco acompanhando. A troca de **qualquer** item agora guarda o anterior antes de sacar o próximo.
- **Golpe no servidor:** impacto num quadro definido (passo 8 de 19), um único impacto por golpe, alcance e cadência validados, material (madeira, pedra, metal ou terra), 20 de dano em jogadores e bonecos, previsão no cliente e confirmação para todos (`S_MELEE`). Os outros jogadores veem a picareta e o golpe.
- **Efeitos:** lascas, poeira ou faíscas por material, clarão no impacto e 9 sons novos sintetizados: corte de ar, impactos em madeira, pedra, metal e terra, sacar, largar, erro e mover.
- **Inventário completo e autoritativo:**
  - tela própria (Tab / Select / botão Mochila no toque) com os 5 espaços, a picareta, munição, materiais, itens próximos e detalhes do item;
  - mover (arrastar, ou "Mover" e o destino), dividir e largar com escolha de quantidade, pegar e substituir escolhendo o espaço;
  - limites de pilha vindos dos dados; o item largado vira loot para todos;
  - inventário cheio avisa e nunca troca nem pega em silêncio;
  - protocolo v4 (`C_INV`, `S_INV_RESULT`, `S_MELEE`, picareta na seleção e materiais no status).
- **Preparado para a Etapa 5, sem sistema provisório:** o sinal `melee_hit` no servidor, `dano_construcao`/`recursos_por_golpe` nos dados e os materiais já no inventário e no status.

**Testado (executado):**
- 84 unitários (21 novos): picareta permanente; troca e seleção; limites de pilha; coleta parcial sem perda; substituição explícita; divisão; largar quantidades; conservação; protocolo v4. Com o mapa real: impacto no quadro certo, um por golpe, cadência, madeira/pedra/metal, fora de alcance, boneco, operações recusadas e picareta ao morrer.
- Fumaça (pela rede): seleção dedicada, destaque no 1º espaço, golpe com impacto previsto e confirmado (3 de 3), **jogador remoto visto com a picareta golpeando**, abrir e fechar a tela, largar, recusar a picareta e pegar de volta pela lista de próximos.
- Servidor dedicado com 2 clientes, encerramento limpo (exit 0) e desempenho do servidor: 24 jogadores a 0,96 ms/tick (antes ~1,0).
- Capturas: `game/tests/capturar_picareta.gd` (fases do golpe, impactos por material, barra e tela de inventário).
- Benchmark visual (`perf_visual`, 16 personagens, agora com a picareta golpeando): 6,90 ms por quadro, **igual à v0.3.2**. Esse valor é o limite de quadros do modo headless, então o método só mostra que não houve regressão grande. A medição real é no seu notebook.

**Pendente / não validado:**
- Teste em hardware real (notebook e celular) e uso com controle físico (a navegação por foco foi feita, mas não testada com um controle de verdade).
- Vida das construções, rachaduras, destruição e coleta: Etapa 5 (ver abaixo).

### Etapa 4 — Mapa e sistemas Battle Royale ✅ (v0.4.0; falta a medição no seu hardware)
Começou automaticamente depois da picareta e do inventário validados, como pedido.

**Implementado:**
- **Mapa genérico** (`Mapa`): o servidor anuncia o mapa e o cliente o monta. Servidor, loot e cliente deixaram de depender do campo de treino.
- **Ilha Ventania** (~600 m, área jogável de 524 m): relevo determinístico (igual no servidor e no cliente), praias e mar, morro central.
  - 6 POIs originais feitos com as peças do kit: Vila Brisa, Pedreira Cinza, Porto Ferrugem, Fazenda Girassol, Mirante do Vento e Acampamento Coral.
  - 12 cabanas espalhadas, ~365 árvores, pedras e arbustos.
  - 37 baús e 102 pontos de loot.
  - Desenhada com MultiMesh por região e colisão com formas compartilhadas.
- **Loot pelo inventário novo:** baús e chão usam o mesmo `LootServer`/`Inventory` da v0.3.3 (pegar, trocar, largar). O loot é sorteado de novo a cada partida, e os baús não reabastecem no BR.
- **Partida (`PartidaBR`):**
  - espera (Mirante, sem dano), contagem, jogo, fim e nova partida;
  - cada jogador aparece num ponto da ilha só com a picareta;
  - eliminação definitiva com colocação e tela de resultado;
  - espectador (segue quem eliminou; Atirar troca, Esc volta ao menu);
  - vitória do último vivo (sozinho: sobreviver à Tormenta);
  - desconectar conta como eliminação; quem entra no meio assiste.
- **Tormenta:** 7 fases em `data/partida.json`, zona seguinte sempre dentro da atual e em terra, dano só na vida, desempate quando todos morreriam juntos. Parede roxa animada, aviso e tela roxa dentro dela, tempo e fase no HUD.
- **HUD da partida:** vivos/total, fase e tempo, minimapa gerado do relevo e mapa completo (M) com os POIs e as zonas atual e próxima.
- **Servidor dedicado:** roda partidas BR seguidas por padrão (`--modo=treino` para o campo, `--min-jogadores`, `--config`). No menu: **Battle Royale: Ilha Ventania** (local) e **Campo de treino**.
- **Protocolo v5:** `S_MATCH`, `S_STORM`, `S_RESULT` e material no loot.

**Aceite — executado:**
- **Partida completa com clientes simulados**, nos dois modos:
  - no processo, 6 clientes por ENet: espera → contagem → jogo → fim → nova partida; 5 de 6 pegaram arma, atiraram e eliminaram; vencedor único; colocações 1–6 sem repetição; todos receberam o resultado; a Tormenta fechou;
  - num **servidor dedicado em outro processo**, 4 clientes: partida completa com vencedor e colocações 1–4.
  Os clientes simulados (`tests/integration/cliente_simulado.gd`) jogam só com o que o servidor envia; não são os bots da Etapa 6.
- 90 unitários (6 novos: fases e zonas aninhadas em 5 sementes, fechamento, dano só na vida, mensagens, ilha determinística, mapa pelo nome). Fumaça do BR local: mapa vindo do servidor, contagem, início só com a picareta, Tormenta, HUD, loot, fim e resultado.
- **Benchmark do mapa nos 3 perfis** (`--benchmark-ilha` ou botão na tela de desempenho): rota pelos POIs com 16 personagens e a Tormenta. Aqui só há renderização por software (llvmpipe, sem GPU), então **o FPS daqui não vale para o seu aparelho**. As chamadas de desenho e primitivas não dependem da GPU:

| Perfil | Draw calls | Primitivas | Orçamento (ARCHITECTURE §9) | FPS no llvmpipe (só referência) |
|---|---|---|---|---|
| Desempenho | 73 | 57 mil | ≤ 150 / ≤ 100 mil | 26,4 (1% pior 18,9) |
| Equilibrado | 161 | 127 mil | ≤ 300 / ≤ 250 mil | 16,4 (12,4) |
| Qualidade | 191 | 158 mil | ≤ 600 / ≤ 600 mil | 7,7 (5,3) |

- **Servidor:** 24 jogadores na ilha a 3,8 ms/tick em média (11% do tick; picos de até 19 ms), contra 1,0 ms no campo de treino. O custo vem do relevo e dos ~760 corpos de colisão. Cabe no orçamento, mas é o primeiro ponto a otimizar se o PC do servidor for fraco.
- Capturas: `game/tests/capturar_ilha.gd` (vista aérea, os 6 POIs, chão, Tormenta, mapa e resultado).

**Pendente / não validado:**
- **FPS do mapa no seu notebook e no celular:** rode o Benchmark da Ilha e me mande o resultado. É o último item do aceite.
- Partida com pessoas de verdade pela rede (só clientes simulados até agora).
- As construções do mapa ainda não são destrutíveis (Etapa 5). Não há ônibus nem paraquedas (não fazia parte do plano da Etapa 4). Os bots (IA) são a Etapa 6.

### Etapa 4 — Revisão complementar (v0.5.1): ilha, cidades, Ônibus de Batalha e Tormenta 🟡
**Diagnóstico:**
- **Ilha quadrada:** o litoral era um rebaixamento por `max(|x|,|z|)`, com malha e paredes quadradas.
- **Terreno e cidades:** o terreno era só cor por vértice, sem estradas, e as casas ficavam espalhadas sem ruas.
- **Entrada na partida:** não havia ônibus; os jogadores apareciam direto no chão.
- **Tormenta:** os valores conferiam com o Game Design, mas a 1ª fase ficava 60 s sem nenhum aviso. Ela começava junto com o aparecimento e o centro das zonas era limitado por um quadrado.

**Implementado:**
- **Silhueta real:** o litoral é uma função de raio por ângulo, com cabos, enseadas, penínsulas e praias de larguras variadas (raio de ~190 a 288 m), e garante os 6 POIs em terra (Porto e Coral junto ao mar). O relevo, a malha visual (sem os quadrados do fundo do mar) e o limite de movimento (anel de colisão a ~9 m da costa) seguem esse mesmo litoral. As paredes quadradas foram removidas.
- **Geografia:** Serra Cinza (norte), morro do Mirante, colinas, Vale do Vento e praias.
- **Terreno com shader próprio** (grama em dois tons, areia, rocha e terra), com transições suaves.
- **Estradas:**
  - asfalto com bordas brancas e faixa central amarela tracejada;
  - ruas de bairro com calçadas, meio-fio e faixas de pedestres;
  - caminhos de terra;
  - o terreno é aplainado sob a pista.
- **Cidades planejadas:** a Vila Brisa tem avenida e rua cruzando, quarteirões, lojas com vitrine, um prédio de 3 andares e uma praça. Portas, janelas e portões usam ladrilhos da Etapa 5, recortados da malha do kit e com moldura: tudo continua destrutível.
- **Ambientação:** 15 assets novos originais (postes, bancos, lixeiras, cercas, placas, 3 contêineres, tronco, girassol, silo, carrinho de mina, barraca, Ônibus dos Ventos e planador). A vegetação é distribuída por regiões (bosques densos e campos abertos).
- **Loot:** exatamente 37 baús e 102 pontos de loot, com cotas para dentro de construções, área externa dos POIs e natureza.
- **Ônibus de Batalha:**
  - rota sorteada pelo servidor, atravessando a ilha a 120 m de altitude;
  - portas abertas só sobre terra; Pular salta, cada um no seu momento;
  - quem fica é ejetado antes de o ônibus sair da ilha;
  - queda livre e planador automático abaixo de 38 m, com controle de direção;
  - sem dano entre jogadores durante a fase do ônibus;
  - HUD com o estado da entrada e a rota no minimapa e no mapa.
- **Tormenta:**
  - começa quando o ônibus sai;
  - faixas e som em cada mudança (zona marcada, avançando, zona final);
  - zonas validadas em terra e longe do mar (sem o limite quadrado);
  - balanceamento original preservado.
- **Protocolo v7** (`S_BUS`, estado de queda no snapshot).

**Testado (executado):**
- Capturas aéreas antes/depois (`docs/art/ilha_topo_0.5.1.png`): silhueta irregular confirmada.
- Fumaça completa: ônibus, salto, queda livre, planador, pouso e Tormenta.
- Partida BR completa com 6 clientes simulados: os 6 saltaram em momentos diferentes e todos abriram o planador; a Tormenta só começou depois do ônibus; houve vencedor e colocações 1–6.
- 103 unitários anteriores passando com a nova ilha.

**Não executado nesta entrega (a pedido, para sair a versão):**
- os novos unitários de `test_ilha_revisao.gd` (silhueta, costa com física, rotas do ônibus, queda, tabela da Tormenta);
- a bateria completa (`run_tests.sh`), incluindo a partida no servidor dedicado e a construção em rede com o mapa novo;
- o benchmark da ilha nos 3 perfis comparado com a v0.5.0.
Ficam para a próxima rodada, antes da Etapa 6.

**Atualização (v0.6.0):** os 8 unitários de `test_ilha_revisao.gd` rodaram.
- Encontraram **1 erro real:** o platô da Pedreira Cinza invadia a Enseada do Norte e levantava o fundo do mar além do litoral. Corrigido: o platô some ao chegar na costa.
- Mais 2 expectativas erradas do próprio teste:
  - ao bater na barreira, o personagem desliza ao longo dela;
  - a Tormenta do Game Design soma 470 s (~8 min), ~9–10 min com espera e ônibus; o balanceamento foi mantido.
- Os 111 unitários passam, e a bateria completa foi executada junto com a Etapa 6 (abaixo).
- **Benchmark da Ilha** depois da revisão (renderização por software; o FPS daqui não vale para o seu aparelho):

| Perfil | Chamadas de desenho | Primitivas | v0.5.0 (antes) |
|---|---|---|---|
| Desempenho | 76 | 55 mil | 67 / 56 mil |
| Equilibrado | 156 | 113 mil | 136 / 116 mil |
| Qualidade | 182 | 131 mil | 165 / 139 mil |

  As estradas, as calçadas e a ambientação somaram 9–20 chamadas de desenho por perfil, todas dentro do orçamento (150 / 300 / 600), e as primitivas caíram. Não é uma regressão que exija correção, mas fica registrada.
- **Bateria completa:**
  - a 1ª execução falhou em 3 grupos, todos por causa das mudanças novas:
    - as partidas com clientes simulados passaram a ser completadas com bots (a configuração de teste agora pede 0 bots);
    - o local fixo do teste de construção em rede caiu sobre uma casa da ilha nova (o teste agora procura terreno livre);
  - corrigidos e reexecutados: partida BR no processo, partida no servidor dedicado (outro processo) e construção em rede, todos OK.

### Etapa 5 — Construção ✅ (v0.5.0; falta testar com pessoas e no seu hardware)
Parede, piso, rampa e teto, com grade, edição, destruição, desabamento sem apoio e materiais, tudo sincronizado.

**Implementado:**
- **Grade de 4 m alinhada ao mundo** (`Grade`): slots por tipo (parede em dois planos, piso, rampa em 4 direções, teto em pirâmide). As peças se conectam por arestas da grade e se ancoram ao tocar o terreno. A escolha do slot segue o olhar (parede na borda da frente, piso à frente ou sob os pés, rampa subindo para onde se olha, teto em cima, um nível acima olhando para cima).
- **As casas da ilha são peças do mesmo sistema:** os platôs e as casas foram alinhados à grade. São 466 peças do mapa, destrutíveis, nas quais dá para construir encostado, restauradas a cada partida e geradas iguais no servidor e no cliente (ids 1..466).
- **Construção autoritativa** (`BuildServer`, `C_BUILD`):
  - o servidor valida alcance (9 m), slot livre, apoio, material (10) e limite de peças;
  - a peça nasce com 15% da vida e cresce até o máximo (madeira 150 em 1 s, pedra 300 em 1,6 s, metal 500 em 2,4 s);
  - segurar Atirar constrói em sequência (até 15 peças/s).
- **Edição** (`C_EDIT`): ladrilhos 3×3 na parede e 2×2 no piso (portas, janelas, cantos). Só o dono edita; o servidor valida a máscara. A colisão e o visual seguem os ladrilhos.
- **Vida e destruição:**
  - tiros danificam a peça atingida e a picareta tira 50;
  - rachaduras progressivas (shader, por instância) e escurecimento com o dano;
  - fragmentos e som por material ao destruir;
  - quem perde o apoio **desaba** (busca de conexão até uma âncora, em lotes de 40 por tick);
  - tudo sincronizado (`S_PIECE`, `S_PIECE_GONE`, `S_PIECES_HP` em lote a cada 3 ticks, `S_BUILD_RESET`).
- **Coleta:** a picareta tira material de árvores e arbustos (madeira 7), rochas (pedra 6) e casas do mapa (4 do material da peça, +10 ao derrubar). Construções de jogadores não dão material. Os materiais vão para o inventário (máximo 999, com descarte como os outros itens; no chão aparecem como uma placa do material). O treino dá 300 de cada.
- **Visual leve:** peças inteiras em MultiMesh dinâmico por (malha, região de 64 m), com dados por instância (dano e obra) lidos pelo shader do kit; peças editadas desenhadas por ladrilhos. São 24 grupos de desenho para 1200 peças.
- **Controles:**
  - Q / B / botão Construir: modo construção;
  - 1–4 ou roda/LB-RB: peça; Recarregar: material; Atirar: colocar;
  - G / ▼ / botão Editar: editar (Atirar troca o ladrilho, G confirma, Recarregar restaura, Esc cancela).
  Prévia azul ou vermelha com o motivo, barra de peças e materiais no HUD. Andar, pular e correr continuam funcionando no modo construção.
- **Protocolo v6.**

**Aceite — executado:**
- **Grade e conectividade:** 13 unitários novos. Cobrem arestas, desabamento de torre, ponte com dois pilares, apoio para colocar, ladrilhos, escolha do slot, e que as casas do mapa não começam flutuando nem têm slots repetidos. Também cobrem o protocolo e, com a física real, as regras do servidor, o crescimento da vida, o desabamento em lotes, a coleta, a edição só do dono e a porta deixando passar no meio.
- **2 clientes construindo e editando sem divergência** (`test_construcao_rede.gd`), por ENet, cada um no próprio mundo físico:
  - A construiu 5 peças e B construiu 3; slot ocupado recusado; materiais descontados;
  - A abriu uma porta e B não pôde editar a parede de A;
  - houve dano, desabamento e coleta numa casa do mapa;
  - **servidor, A e B iguais peça a peça** (tipo, slot, rotação, material, ladrilhos e vida);
  - **um terceiro cliente que entrou depois** ficou igual; depois do reset da partida, todos voltaram ao mapa original.
- Fumaça pelas teclas reais: Q, tecla 2, piso sob os pés, parede à frente, G e porta, picareta derrubando a parede, sem disparar a arma no modo construção.
- **Limite de peças medido** (`perf_construcao.gd`; servidor com 24 jogadores andando entre as peças):

| Peças de jogadores | Criar (por peça) | Tick médio / pior | Derrubar torre de 6 andares (25 peças) | Grupos de desenho |
|---|---|---|---|---|
| 600 | 0,10 ms | 1,7 / 3,1 ms | pior tick 2,4 ms | 16 |
| 1200 | 0,04 ms | 1,9 / 4,8 ms | pior tick 1,9 ms | 24 |
| 2500 | 0,05 ms | 2,7 / 11,3 ms | pior tick 2,2 ms | 48 |
| 4000 | 0,05 ms | 3,9 / 15,5 ms | pior tick 2,2 ms | 72 |

  **Limite escolhido: 1200 peças de jogadores por partida** (além das 466 do mapa), com folga para um PC de servidor fraco e para o celular. Achado da medição: a contagem e o crescimento da vida percorriam todas as peças; agora usam contador e um conjunto das peças em obra, e o custo por peça ficou constante.
- Capturas: `game/tests/capturar_construcao.gd` (prévia, obra, pronta, rachaduras, porta, grade de edição, desabamento).
- **Benchmark da Ilha repetido** (as casas agora são desenhadas pelo sistema de construção): chamadas de desenho 67 / 136 / 165 e primitivas 56 / 116 / 139 mil (Desempenho / Equilibrado / Qualidade). Na v0.4.0 eram 73 / 161 / 191 e 57 / 127 / 158 mil: **melhorou nos três perfis**. O FPS por software aqui continua sem valor para o seu aparelho.

**Pendente / não validado:**
- Construir com outra pessoa de verdade (só clientes simulados) e o FPS com muitas construções no notebook e no celular.
- As peças editadas usam caixas simples coloridas, e não a textura das peças inteiras.
- Não há edição de rampa nem de teto.
- O personagem não tem animação própria de construir.
- O apoio considera só arestas compartilhadas (uma rampa encostada só pela lateral diagonal não segura nada).
- Props (árvores e rochas) dão material, mas não são destruídos.
**Requisitos registrados na preparação da picareta (v0.3.3):**
- vida individual por peça de construção;
- dano progressivo da picareta (`dano_construcao` em `itens.json`);
- feedback de deterioração e rachaduras progressivas;
- efeitos de impacto por material (a base já existe);
- fragmentos e partículas na destruição, e destruição completa com vida zero;
- deterioração e destruição sincronizadas entre jogadores;
- coleta de materiais na destruição e por golpe (`recursos_por_golpe`) e integração ao inventário (os materiais já existem lá).
- O ponto de ligação é o sinal `GameServer.melee_hit`. *(Todos implementados na v0.5.0, acima.)*
**Aceite:** testes de grade e conectividade, 2 clientes construindo e editando sem divergência, e o limite de peças medido.

### Etapa 6 — Inteligência artificial ✅ (v0.6.0)
Navegação, exploração, saque, coleta, combate, cura, fuga da Tormenta e dificuldades, com LOD de IA.
**Aceite:** a simulação headless com 23 bots termina a partida sem travar, há métricas por dificuldade, e o custo de CPU por bot fica medido.

**Implementado:**
- **Bots do servidor:** cada bot é um `GameServer.Cliente` sem conexão. O `BotCerebro` só gera `InputCmd` e tudo passa pelos mesmos sistemas dos humanos (movimento, combate com compensação, inventário, baús, construção, ônibus e queda), sem atalhos de física nem de regras. Para os clientes, eles são jogadores remotos comuns, com nome e dificuldade.
- **Decisão por utility scoring** a 5 Hz entre combater, curar, fugir da Tormenta, abrir baú, saquear, coletar material e explorar. **LOD de IA:** bots a mais de 120 m de qualquer humano decidem a 1 Hz.
- **Percepção:** cone de visão com raio de visibilidade (orçamento de 24 raios por tick para todos), audição de tiros (70 m) e reação ao levar dano.
- **Navegação:** `NavGrade`, uma grade de 4 m alinhada à grade de construção, com A* de 8 vizinhos e orçamento de 2 caminhos por tick.
  - As paredes são arestas bloqueadas, com portas abertas pelos ladrilhos; obstáculos grandes e degraus de relevo também bloqueiam.
  - A grade é atualizada na hora quando peças são construídas, editadas ou destruídas.
  - Em movimento: desvio local de árvores e postes, pulo quando trava e novo caminho quando não sai do lugar.
  - **Desvio do Game Design:** não usa NavigationServer3D/navmesh. Assar uma navmesh de 600 m com centenas de peças custaria segundos no servidor fraco e precisaria ser refeita a cada construção.
- **Ônibus:** cada bot escolhe um destino (POI ou baú), salta quando passa perto dele e direciona a queda.
- **Combate:**
  - escolhe a arma pela distância e mira com o erro da dificuldade (maior contra alvo em movimento);
  - movimento lateral e semiautomáticas no ritmo certo;
  - recarrega, usa a picareta sem arma e mira com o fuzil de precisão.
- **Cura:** usa vida e escudo abaixo do limite da dificuldade, quando não há inimigo perto.
- **Tormenta:** urgência cresce fora da zona que importa (a próxima, se já está fechando ou falta pouco).
- **Dificuldades** (`data/bots.json`), por tempo de reação, erro de mira, alcance e campo de visão, distância de combate, limite de cura, coleta e construção:
  - Fácil: reação 0,9 s, erro 6°;
  - Médio: reação 0,55 s, erro 3,2°, coleta material;
  - Difícil: reação 0,3 s, erro 1,6°, coleta, e levanta uma parede quando leva tiro.
  Mistura padrão: 1 Fácil, 2 Médios e 1 Difícil.
- **Partidas preenchidas com bots** até 16 jogadores (BR local e servidor dedicado; configurável). Eles são removidos entre partidas.

**Aceite — executado** (`tests/integration/test_bots.gd`, 23 bots, nenhum humano, mapa real):

| Tormenta | Duração | Resultado | Eliminações | Saques | Curas | CPU dos cérebros | Tick inteiro |
|---|---|---|---|---|---|---|---|
| Real (Game Design) | 335 s de jogo | vencedor, 23/23 saltaram | 19 | 122 | 40 | 0,021 ms/bot/tick | 4,6 ms (14% do orçamento) |
| Encurtada (bateria) | 74 s de jogo | vencedor, 22 saltaram + 1 ejetado | 5 | 70 | 8 | 0,036 ms/bot/tick | 5,5 ms |

Métricas por dificuldade, com a Tormenta real (médias por bot):

| Dificuldade | Colocação | Eliminações | Saques | Curas | Dano causado | Dano da Tormenta | Tempo vivo | Paredes |
|---|---|---|---|---|---|---|---|---|
| Fácil (6) | 13,7 | 0,33 | 4,0 | 1,0 | 101 | 0 | 125 s | 0 |
| Médio (12) | 12,9 | 0,92 | 4,9 | 1,1 | 131 | 12 | 144 s | 0 |
| Difícil (5) | **7,8** | **1,20** | **7,8** | **4,2** | **240** | 17 | **230 s** | 19 |

Os bots saem da Tormenta (quase nenhum dano dela com os tempos reais), saqueiam, curam e combatem, e o Difícil é claramente mais forte. A bateria completa (`tools/run_tests.sh`) roda a versão encurtada a cada execução.

**Pendente / não validado:**
- Jogar contra os bots com pessoas de verdade.
- Bots não sobem andares por rampas internas, então ignoram loot e baús acima do térreo.
- Não usam cobertura de propósito, além da parede do Difícil, e não constroem rampas.
- Não fazem predição de alvo (miram onde o alvo está).
- A grade considera só paredes do térreo.

### Etapa 7 — Multiplayer e servidores ✅ (parte automática) · ⏳ teste físico com 2 PCs + Android
Servidor dedicado (export headless), salas, reconexão, validação e antimanipulação, relevância (interest management) e testes de banda e latência simulada.
**Aceite:** 2 PCs e 1 Android na mesma partida com bots, a reconexão funciona, e o uso de banda por cliente fica medido.

- ✅ **Servidor dedicado exportável:** presets "Servidor Linux" e "Servidor Windows" (`dedicated_server=true`, sem gráficos).
- ✅ **Salas:** `--salas=N` roda N partidas independentes num processo (portas consecutivas, cada uma com mundo físico próprio). Também: `--max-jogadores`, `--bots` e `--relatorio=S` (banda e tick no log).
- ✅ **"Sala cheia"** recusa com mensagem e indica as outras salas.
- ✅ **Reconexão (protocolo v8):**
  - o servidor entrega uma ficha de sessão no WELCOME;
  - quem cai no ônibus ou em jogo fica parado no lugar por 60 s;
  - o HELLO com a ficha devolve o mesmo personagem (id, inventário, posição, partida) e reenvia o estado completo;
  - o cliente tenta sozinho, com a mensagem "Conexão perdida — reconectando…";
  - sair pelo menu manda uma despedida (`C_BYE`), e quem saiu de propósito sai na hora.
- ✅ **Antimanipulação de rede:**
  - acima de 240 pacotes/s o excesso é ignorado; acima de 900/s o cliente é expulso;
  - 40 pacotes malformados também expulsam;
  - os desempacotadores foram testados com 3000 pacotes aleatórios.
- ✅ **Relevância:**
  - o snapshot leva o próprio jogador sempre, os outros até 250 m, e os que estão a mais de 120 m em metade dos snapshots;
  - eliminados (espectadores) recebem tudo;
  - tiros só vão para quem está a até 320 m, golpes até 160 m.
- ✅ **Banda medida:**
  - por cliente no servidor (relatório) e no cliente (canto da tela: `↓ ↑ kbit/s`);
  - simulador de rede ruim no cliente: `--lag`, `--jitter` e `--perda`.

| Medição (3 clientes + 13 bots, localhost, 20 s de jogo) | Valor |
|---|---|
| Descida por cliente (carga útil) | 44–56 kbit/s |
| Subida por cliente | ~4,3 kbit/s |
| Entidades por snapshot (de 16) | 9,4–12,5 |
| Cliente com 120 ms ± 30 e 2% de perda | sincronizado (4–6 ticks atrás) |

- ✅ Testes:
  - `test_rede.gd`: 2 salas, sala cheia, queda e reconexão, banda, relevância, rede ruim, lixo e inundação, e expiração da janela de reconexão;
  - unitários: protocolo v8, relevância e fuzz;
  - suíte: servidor dedicado com `--salas=2`.
- ⏳ **Falta (só com hardware real):** a partida com 2 PCs + 1 Android, conforme o roteiro em `docs/TESTE_EM_HARDWARE.md` §2.2.

### Etapa 8 — Lobby e social ✅ (+ redesign da interface)
Login, identidade, lobby com o personagem em destaque, grupos, amigos, convites, seleção de modo, matchmaking com bots, sala privada e entrada na partida.

- ✅ **Contas:**
  - nome (3–16 caracteres) e senha, guardada com PBKDF2-SHA256 (200 mil iterações, salt próprio);
  - sessão por token aleatório (o banco guarda só o hash; validade de 30 dias);
  - limite de 8 tentativas de login por minuto, por nome e por IP;
  - sem e-mail e sem dados pessoais.
- ✅ **Amigos e presença:**
  - pedido pelo nome, aceitar, recusar e remover;
  - situação de cada amigo: no lobby, procurando, em partida ou offline;
  - eventos por long-polling (`/v1/events`), sem WebSocket.
- ✅ **Grupo** de até 4: convite (só para amigos online), aceitar ou recusar, sair, expulsar, passar a liderança. Só o líder escolhe o modo e começa.
- ✅ **Matchmaking com bots:**
  - cada sala do servidor dedicado se anuncia por heartbeat (`--meta`, `--segredo`);
  - o grupo vai para a sala pública em espera, do mesmo modo e com vagas, que tiver mais gente; as vagas ficam reservadas por 90 s;
  - os bots completam a partida.
- ✅ **Ticket de entrada:** HMAC-SHA256 com conta, nome, sala e validade. Sem ticket válido, o servidor recusa. O nome dentro da partida é o da conta, não o que o cliente diz.
- ✅ **Sala privada:** código de 5 letras, outro grupo entra pelo código e a partida só começa quando o dono manda (botão na tela de espera).
- ✅ **Lobby novo:** o personagem e o grupo em 3D com placas de nome (coroa no líder), vagas "+" para convidar, cartão de modo, JOGAR/CANCELAR com o tempo de busca, gaveta de amigos, convites e avisos, login e cadastro, e modos offline sem conta.
- ✅ **Redesign da interface ("adesivo ao vento"):**
  - fundo noturno com rajadas de vento (shader);
  - contorno grosso escuro e sombra dura;
  - botões inclinados, com o amarelo só na ação principal;
  - ícones desenhados por código (nenhuma imagem de terceiros);
  - HUD com barras de vida e escudo numeradas, chips de material longe dos botões de toque, espaços do inventário na nova paleta e botões de toque com "Atirar" em destaque.
- ✅ **Testes:**
  - 10 testes novos do meta-servidor (16 no total);
  - ticket Python ↔ GDScript;
  - `test_lobby.gd`, ponta a ponta com processos reais (meta-servidor + servidor dedicado com 2 salas + 4 contas, 17 verificações).
- ✅ **v0.8.1:** os nomes dos adversários (humanos e bots) ficam ocultos durante o ônibus e o jogo, porque a plaquinha de tamanho fixo entregava a posição de longe. Na espera, no fim e no treino, o nome aparece só a até 25 m.
- ⏳ **Falta:** testar com amigos de verdade (2 PCs + celular) usando o meta-servidor, conforme `docs/TESTE_EM_HARDWARE.md` §2.3. Os cosméticos no lobby chegam com o Armário e a Loja (Etapas 9–11).

### Etapa 9 — Inventário e progressão ✅
Inventário persistente, nível, XP, missões, recompensas, Faíscas (com ledger) e histórico de desbloqueios, tudo validado pelo servidor.

- ✅ **Relatório de partida:**
  - no fim de cada BR, o servidor de partida envia por jogador com conta: colocação, eliminações, tempo vivo, baús, coleta, construções, dano e curas;
  - vai para `/v1/servers/report`, autenticado pelo segredo; o cliente não pode enviar, e sem o segredo o pedido é recusado (403);
  - cada partida é aplicada uma única vez, pelo `match_id`, e o servidor tenta de novo se o meta-servidor estiver fora;
  - os números são limitados a valores plausíveis.
- ✅ **XP e nível:** regras em `backend/config/progressao.json` (participação, tempo vivo, eliminações, top 10/top 5/vitória, baús, coleta, construções). A curva é 800 + 80 por nível, com teto de 3.000. O treino não dá XP.
- ✅ **Faíscas com ledger:**
  - cada mudança grava saldo e motivo numa transação, com uma chave de idempotência única;
  - o saldo nunca fica negativo;
  - ganhos: +50 por nível, bônus nos níveis 5 e 10, e as missões.
- ✅ **Missões** (`backend/config/missoes.json`): 3 diárias e 5 semanais, sorteadas com semente pela data (iguais para todos). Os 10 tipos contam as estatísticas do servidor, e a recompensa (XP + Faíscas) é automática ao concluir.
- ✅ **Inventário persistente:**
  - itens iniciais (traje, picareta, planador) e o emote Aceno como recompensa do nível 2;
  - histórico de desbloqueios com a origem e a data;
  - itens equipados por espaço, e só equipa quem tem o item;
  - a configuração é validada ao subir o servidor; se estiver inválida, ele não sobe.
- ✅ **Interface:**
  - chip de nível, barra de XP e Faíscas no topo do lobby;
  - tela de Missões com o progresso e quando trocam;
  - Perfil com Coleção (equipar), Desbloqueios, Faíscas (extrato) e Partidas;
  - a tela de resultado mostra o XP detalhado que o meta-servidor concedeu.
- ✅ **Estatísticas novas no servidor de partida:** baús, coleta e construções (as dos bots também).
- ✅ **v0.9.1 — primeiro traje: Recruta Brisa** (variante feminina do personagem principal, para testar o inventário):
  - gerado por script no mesmo pipeline (`gerar_personagem.py`, tabela `TRAJES`), com o mesmo esqueleto, as mesmas animações e a mesma hitbox;
  - rabo de cavalo ao vento, franja, cílios, brincos, blusa roxa, cachecol verde-água e calça verde-militar;
  - 3.500 triângulos, 1 material;
  - presente para todas as contas, inclusive as antigas (`presentes` em `progressao.json`), equipável no Perfil → Coleção;
  - o traje equipado vai no ticket assinado e chega aos outros pelo `S_PLAYER_INFO` (protocolo v10); o lobby mostra o traje de cada integrante;
  - sem ticket, o servidor usa o traje padrão; a partida local veste o traje da conta; os bots variam entre os dois trajes.
- ✅ **Testes:**
  - 10 novos no meta-servidor (26 no total): idempotência, limites, níveis, ledger, missões e troca de dia, equipar, segredo e configuração inválida;
  - `test_lobby.gd` agora vai até o fim da partida e confere o XP no evento, no perfil e no histórico (22 verificações).

### Etapa 10 — Passe de batalha ✅
Temporadas via JSON, níveis, interface de progressão, recompensas gratuitas, desafios e ferramenta de validação de temporadas.

- ✅ **Temporada 1 "Primeiros Ventos"** (`backend/config/seasons/t1.json`): de 17/11/2026 a 05/01/2027, 50 níveis de 1.450 XP, **100% gratuita**.
  - O XP de partidas, missões e desafios ganho durante a temporada sobe o passe.
  - Cada nível entrega a recompensa na hora: o nível 1 assim que o jogador abre o passe, e Faíscas ou trajes nos demais, registrados no extrato e no histórico de desbloqueios.
  - Os itens ficam para sempre.
- ✅ **Recompensas:** 3.440 Faíscas (passe + desafios) e 4 trajes novos gerados no pipeline, todos no mesmo esqueleto e com a mesma hitbox:
  - Recruta Tormenta (raro, nível 8);
  - Brisa Aurora (raro, nível 18);
  - Recruta Ouro-de-Sol (épico, nível 30);
  - Brisa Meia-Noite (lendário, nível 50).
- ✅ **Desafios da temporada:** 8, cumulativos ao longo dela (partidas, eliminações, baús, vitórias, top 10, construções, dano, coleta), com XP e Faíscas.
- ✅ **Ferramenta de validação** (`tools/validar_temporada.py`), também usada ao subir o servidor; temporada inválida impede o início. Ela confere:
  - datas e sobreposição entre temporadas;
  - níveis 1..N com uma recompensa cada;
  - itens no catálogo, sem repetir e sem dar o que já é de todo mundo;
  - trajes com visual no jogo e desafios válidos.
  - Também estima as horas até o nível máximo. Ela pegou o primeiro balanceamento (2,8 h); o atual dá **27,5 h**, dentro da meta de 25–30 h.
- ✅ **Interface:**
  - botão Passe no lobby: nível, barra de XP e tempo até o fim;
  - trilha horizontal dos 50 níveis com a cor da raridade, OBTIDO/ATUAL e rolagem até o nível atual;
  - lista dos desafios;
  - a tela de resultado mostra "PASSE NÍVEL N" ao subir.
- ✅ **Testes:**
  - 7 novos no meta-servidor (35 no total): nível 1 na hora, traje no nível 8 com a origem `passe:t1:8`, Faíscas sem repetir, fora da temporada não sobe, desafio cumulativo, validação de erros e a ferramenta;
  - os tetos por partida do relatório ficaram mais realistas;
  - `test_lobby.gd` confere que o XP de uma partida real sobe o passe.

#### Ajuste do matchmaking (depois da Etapa 10)
- ✅ Sala do matchmaking (`--meta`):
  - a espera começa quando chega o primeiro humano;
  - se a sala encher de pessoas, começa na hora;
  - se o matchmaking não encontrar mais ninguém em 30 s (`espera_lobby_s`), a partida começa com quem estiver e os **bots completam as vagas**;
  - grupos com vaga reservada que ainda estão entrando seguram a espera até 60 s (o meta-servidor informa as reservas pendentes no heartbeat).
- ✅ Tela de espera: "Procurando jogadores (N) · Sem mais ninguém, os bots completam a partida em 0:25".
- ✅ Testado de ponta a ponta: a sala espera, ninguém chega, os bots completam e a partida começa.

### Etapa 11 — Loja rotativa ✅
Catálogo, categorias, preços, pré-visualização, compra atômica, temporizador, rotação (agenda e sorteio determinístico) e uma ferramenta de administração do catálogo.

- ✅ **Itens à venda:** 8 trajes gerados no pipeline (mesmo esqueleto e hitbox), separados dos do passe:
  - Recruta Coral, Recruta Floresta e Brisa Oceano (incomum, 300 Faíscas);
  - Brisa Pôr-do-Sol, Recruta Neve e Brisa Cacto (raro, 600);
  - Recruta Vulcão (épico, 900);
  - Brisa Relâmpago (lendário, 1.500).
  - Os preços por raridade ficam em `backend/config/shop/loja.json`, e um item pode ter preço próprio.
- ✅ **Seções:** Destaques (2 itens, trocam toda segunda-feira) e Diária (4 itens, trocam à meia-noite UTC), com temporizador.
- ✅ **Rotação:**
  - a agenda explícita (`agenda.json`) manda quando houver entrada;
  - sem agenda, sorteio determinístico com semente pela data, igual em qualquer servidor;
  - a Diária não repete os Destaques da semana e traz primeiro o que não apareceu ontem;
  - itens do passe só voltam se `itens_do_passe_voltam` estiver ligado.
- ✅ **Compra atômica** (`/v1/shop/buy`):
  - confere se o item está na loja agora, se o preço é o que o jogador viu, se ele já tem o item e o saldo;
  - debita no extrato e desbloqueia (origem "loja") numa única transação;
  - chave de idempotência do cliente: repetir o pedido depois de uma queda de rede não cobra duas vezes;
  - só com Faíscas, sem dinheiro real.
- ✅ **Ferramenta de administração** (`tools/admin_loja.py`):
  - `listar` (catálogo com origem e preço), `validar`, `prever --dias N` (a rotação dos próximos dias);
  - `agendar` e `desagendar`;
  - `conceder` (Faíscas pelo extrato, para testes e eventos).
  - A configuração da loja também é validada ao subir o servidor.
- ✅ **Interface:**
  - botão Loja no lobby: saldo, seções com o tempo até a troca e cartões na cor da raridade com preço ou "JÁ É SEU";
  - pré-visualização com o traje em 3D girando, descrição, compra com confirmação em dois toques e "Equipar agora";
  - topo compacto (só ícones) no celular e em telas estreitas.
- ✅ **Testes:**
  - 8 novos no meta-servidor (43 no total): rotação determinística, agenda, compra sem saldo, compra repetida não cobra, preço errado, item fora da loja ou do passe, compras simultâneas não passam do saldo, configuração e ferramenta;
  - `test_lobby.gd` confere a loja pela API.

### Etapa 12 — Polimento e distribuição ✅ (v1.0.0)
UI final, áudio, animações, otimizações, tratamento de erros, testes multiplayer, exportações para Android, Windows e Linux, e o guia de instalação e de hospedagem para os amigos.

- ✅ **Distribuição** (`tools/empacotar.sh` → `builds/release-<versão>/`):
  - jogo para Windows, Linux e Android;
  - **servidor completo** para Linux e Windows: servidor de partida + meta-servidor + `iniciar`/`parar` (`.sh` e `.bat`), que criam o segredo, ligam tudo e mostram o endereço e as portas;
  - ferramentas de administração e guia no pacote;
  - `SHA256SUMS.txt`.
- ✅ **Guias:** `docs/GUIA_INSTALACAO.md` (jogadores: instalar, primeira vez, modos, controles, problemas comuns) e `docs/GUIA_HOSPEDAGEM.md`, que cobre:
  - ligar o servidor e os amigos chegarem (mesma rede, VPN, roteador, VPS com systemd);
  - firewall, administração, backup e atualização;
  - segurança: HTTP só em rede privada ou VPN, ou atrás de HTTPS.
- ✅ **Teste do pacote como um amigo usaria** (`tools/testar_pacote.sh`): extrai o zip numa pasta vazia, liga com `./iniciar.sh` e roda o teste multiplayer completo do lobby (28 verificações).
  - Resultado: **PACOTE_OK**.
  - Medido: cerca de 140 MB de memória para 2 salas e tick de 1 a 1,3 ms.
- ✅ **Correção encontrada pelo teste do pacote:** a versão exportada não descarregava o log, que ficava preso quando gravado em arquivo. Agora usa `run/flush_stdout_on_print=true`.
- ✅ **Áudio:** sons originais sintetizados para compra, subir de nível, recompensa, partida encontrada e notificação (convite/pedido).
- ✅ **Animações:** janelas com "pop", avisos deslizando e a busca de partida pulsando.
- ✅ **Erros:**
  - tela "Servidor offline" com o endereço, "Tentar de novo" e "Mudar endereço";
  - "O servidor não respondeu" lembra da porta UDP no firewall;
  - origem legível no histórico de desbloqueios.
- ✅ **Windows:** o servidor exporta também o `.console.exe` (o log funciona no `iniciar.bat`).
- ⏳ **Falta (só com pessoas e aparelhos reais):** a partida de aceite com 2 PCs + celular (`docs/TESTE_EM_HARDWARE.md` §2.2 e §2.3).

### Etapa 13 — Primeiros cosméticos ✅ (v1.1.0)
Criação dos primeiros cosméticos originais do jogo, com modelagem própria no pipeline de assets (Blender por script), registro no catálogo, exibição no lobby e dentro da partida. Os cosméticos não alteram hitbox, tamanho, visibilidade nem valores de gameplay (ARCHITECTURE §8).

- ✅ **Trajes como personagens novos, não recoloridos** (`tools/assets/kit/blender/gerar_skins.py`): silhueta, cabeça, roupa, materiais e paleta próprios; esqueleto e animações compartilhados. As 12 variações só de cor da versão anterior foram removidas.

| Traje | Raridade | Origem | Conceito |
|---|---|---|---|
| **Capitão Maré** | Lendário | loja (1500) | cabeça de aquário (vidro, água, 3 peixes nadando, bolhas, castelinho) sobre corpo de robô de metal com placas, juntas e rebites |
| Escafandro | Épico | loja | mergulhador de capacete de latão com visores redondos |
| Entregador | Raro | loja | capacete de moto com viseira e mochila térmica |
| Faz-Tudo | Raro | loja | robô de manutenção, cabeça-monitor, cinto de ferramentas e rodinhas |
| Espantalho | Incomum | loja | saco de estopa costurado, chapéu de palha e um corvo no ombro |
| Explorador das Nuvens | Raro | passe nv 8 | aviador de óculos e cachecol |
| Botânico | Incomum | passe nv 18 | cabeça-vaso com broto e cipós |
| Astrônomo | Épico | passe nv 30 | cabeça-planeta com anel |
| Guardião da Tempestade | Lendário | passe nv 50 | armadura com raio no capacete |

- ✅ **Âncora de Coleta** (picareta, Épico, loja): mesmos marcadores da picareta padrão; o servidor nunca lê o id da picareta para gameplay.
- ✅ **Planadores** Arraia (Raro, loja) e Folha ao Vento (Raro, passe nv 25).
- ✅ **Efeito do aquário** (`TrajeFx`): peixes nadando, bolhas e água reagindo ao movimento (shader com parâmetro por instância). Peixes e bolhas só são desenhados a até 30 m.
- ✅ **Rede:** protocolo 11. O `player_info` leva traje, picareta e planador; o meta-servidor põe os três no ticket assinado e o servidor valida os ids.
- ✅ **Animações de entrada** no esqueleto compartilhado: preparar na porta do ônibus, saltar, queda livre, curvas com inclinação, mergulho (até 38 m/s), abertura do planador, planar, aterrissagem pesada e recuperação. São replicadas pelo estado de queda, sem sincronizar quadro a quadro.
- ✅ **Loja:**
  - imagens geradas dos modelos reais (`game/tests/gerar_imagens_loja.gd` → `game/assets/ui/loja/<id>.png`) com fundo na cor da raridade, usadas nos cartões da loja, no passe e na coleção;
  - detalhes com visualizador 3D do modelo real (arrastar para girar; Corpo/Rosto/Costas), categoria, raridade, descrição e preço;
  - tela de confirmação com a imagem, o preço e o saldo depois da compra, depois "Equipar agora".
- ✅ **Testes executados:**
  - `test_picareta_cosmetica.gd`: âncora contra padrão na mesma parede, 6 golpes → 6 impactos e 42 de madeira nas duas;
  - `capturar_loja.gd` (LOJA_OK): detalhes de todos os 16 cosméticos, compra pela interface de cada item da loja do dia, saldo conferido e equipar;
  - `capturar_entrada.gd` com Capitão Maré + Arraia + Âncora, Guardião + Folha e Espantalho: as 9 fases da entrada numa partida real;
  - tiras de animação das 11 skins (queda livre, mergulho, planador, aterrissagem, correr);
  - `test_lobby.gd` (LOBBY OK) e a suíte completa (`tools/run_tests.sh`).
- ✅ **Desempenho** (`game/tests/medir_trajes.gd`, 24 personagens animados):

| Traje | Chamadas de desenho a 14 m | Chamadas de desenho a 45 m |
|---|---|---|
| Recruta | 24 | 24 |
| Capitão Maré | 168 | 72 |

  - O tempo de quadro foi medido em renderização por software (sem GPU no ambiente). Ele só vale como comparação: 26 ms contra 40 ms a 14 m, e 27 contra 32 ms a 45 m.
- ⬜ **Não incluído nesta etapa:** mochilas, novos emotes, acessórios avulsos, trilhas de queda e som das bolhas do aquário.
- ⏳ **Falta (só com pessoas e aparelhos reais):** ver as skins de outro jogador numa partida com 2 PCs + celular, e medir em GPU real (`docs/TESTE_EM_HARDWARE.md`).

### Revisão de qualidade — gameplay, IA, construções, mapa, interface e desempenho ✅ (v1.2.0)

Feita sobre o código existente, sem reconstruir sistemas. Primeiro auditei e medi; depois corrigi a causa de cada problema e medi de novo. Linha de base da IA: o código anterior rodando com a física real do jogo.

**Problemas reais encontrados**

| Área | Causa |
|---|---|
| Bots presos | A navegação só conhecia o chão. Encostas acima de 29° viravam paredes (o personagem sobe até 50°). Os contêineres fechavam os corredores do Porto. O bot cortava a quina das portas. Travado, pulava e recalculava a MESMA rota para sempre. A rota era refeita a cada decisão (5 Hz), então o travamento nem era percebido. |
| Testes de bots | `time_scale` 4 distorcia a física (passo de 0,13 s); agora `--fixed-fps 30`. |
| Rampas lentas | `move_and_slide` projetava a velocidade no plano da rampa e o "grudar no chão" ainda empurrava contra ela: 47% da velocidade numa rampa de 45°. |
| Escadas | As casas tinham uma rampa de construção de 45° no lugar da escada. |
| Vitória exigia Esc | No PC, o mouse continuava capturado quando o resultado aparecia. |
| Desempenho | As paredes com janela/porta (quase todas as das casas) eram desenhadas em até 9 pedaços + molduras: 2/3 das chamadas de desenho da ilha. |

**1. IA e navegação ✅**
- Navegação em vários níveis, com recuperação de travamento (monitor de progresso que distingue esperar de estar preso: manobra → evitar a aresta e recalcular → desistir do alvo).
- Percepção com memória; o tiro ouvido vira investigação; o dano revela só a direção.
- Estados novos: cobertura, recuar, perseguir, investigar.
- Mira que assenta, rajadas, distância preferida por arma.
- Loot pelo valor para o inventário; exploração de edifícios.
- Dificuldade muda a qualidade das decisões. Detalhes em GAME_DESIGN §8 e ARCHITECTURE §8.2.
- `test_navegacao` (um bot vai até cada baú e ponto de loot do mapa, partindo de 30 m):

| | Antes | Depois |
|---|---|---|
| Destinos alcançados | 93% | **99%** (138/139) |
| Em andares de cima | 0 de 7 | **6 de 6** |
| Tempo preso somado | 122 s | **3 s** |

- `test_bots` (partida completa, 23 bots, física do jogo):
  - tempo preso (> 3 s sem progresso): de 3,9–10,4% do tempo vivo (58 episódios) para **0,09%**;
  - comportamentos usados: cobertura 11×, perseguir/investigar 26×, 155 s em andares de cima, Tormenta, cura, saque e combate;
  - colocação média por dificuldade: Difícil 9,6 · Médio 11,5 · Fácil 15,0 (eliminações 2,2 · 0,8 · 0,2);
  - custo: cerca de 0,04 ms por bot por tick; tick médio de 4,8 ms (de 33 ms).
- ⬜ **Limitação:** uma cabana numa encosta íngreme do sudeste. Partindo do sul, o desvio passa do limite de 40 s do teste.

**2. Escadas reais ✅**
- Escada em U com degraus em todos os 7 edifícios de vários andares: madeira (casas), concreto (lojas/prédios), metal (galpões). Gerador `gerar_interiores.py`.
- Colisão pelo meio dos pisos; guarda-corpo do vão só no último andar.
- `test_escadas`: 14/14 subidas e descidas (andando e correndo); tranco máximo de 4 mm por passo; subida andando a 4,26 m/s (95% do plano).
- Os bots usam as escadas (andares 6/6 no `test_navegacao`).
- ⬜ **Não incluído:** escadas externas; as torres da Pedreira e do Mirante continuam rampas.

**3. Rampas ✅**
- `floor_constant_speed`, com o mesmo código no servidor e na predição.
- `test_rampas`, velocidade ao longo da rampa em relação ao plano:

| Inclinação | Antes | Depois |
|---|---|---|
| 10° | 93% | 99% |
| 20° | 83% | 98% |
| 30° | 70% | 97% |
| 45° | 47% | 96% |

- Plano inalterado; descida inalterada (no chão o tempo todo), sem escorregar e sem salto no topo.

**4. Interiores ✅**
- 24 móveis novos no pipeline, distribuídos por tipo de cômodo, com regras de passagem.
- `test_interiores`: 265 móveis em 149 cômodos, todos os modelos usados. Nenhum atravessa parede, nenhum sobreposto, todos no piso, meio de todos os cômodos livre.
- Baú encostado na parede e loot em cima de mesas e balcões.

**5. Mapa ✅**
- Cor e contorno por região (derivados das construções), nomes no mapa completo e no minimapa, chip da região atual.
- `capturar_mapa` (PC e celular simulado): região detectada certa nos 6 POIs, nenhuma fora deles.

**6. Tela de resultado ✅**
- Jogar de novo / Voltar ao lobby / Assistir; mouse livre; foco para teclado e controle; personagem e estatísticas do servidor (protocolo 12).
- `capturar_resultado`: eliminado e vitória numa partida local real; clique de mouse e Enter funcionam sem Esc.

**7. Botão Mirar no celular ✅**
- `capturar_mira_celular`: segurar e soltar, FOV, BTN_AIM, apagado com a picareta; sem sobreposição em 16:9, 19,5:9, 20:9, 4:3 e 960×540.

**8. Desempenho ✅ (medido sem GPU — ver limitação)**
- `perf_categorias` (câmera parada na Vila Brisa, perfil Médio): as construções caíram de 219 para 86 chamadas de desenho (a geometria é a mesma; só foi juntada).
- `bench_mapa`, v1.1.0 → v1.2.0 (com a correção da 1.2.1), mesma máquina:

| Perfil | Rota | Chamadas de desenho | Primitivas | FPS médio |
|---|---|---|---|---|
| Baixo | por fora | 98 → 70 | 61 mil → 62 mil | 24,5 → 27,6 |
| Baixo | por dentro | 117 → 81 | 82 mil → 80 mil | 23,2 → 24,9 |
| Médio | por fora | 193 → 141 | 114 mil → 113 mil | 17,1 → 16,8 |
| Médio | por dentro | 268 → 191 | 180 mil → 185 mil | 14,3 → 13,2 |
| Alto | por fora | 303 → 206 | 145 mil → 143 mil | 7,0 → 7,9 |
| Alto | por dentro | 276 → 224 | 201 mil → 215 mil | 5,4 → 4,9 |

  - Carga do mapa: 2,29 → 2,12 s.
  - Memória estática: 80,7 → 85,4 MB (+4,7 MB de mobília e escadas). Memória de vídeo: 22–34 MB, igual.
  - Na renderização por software o custo é de preenchimento de pixels, e o FPS fica praticamente igual. A redução de chamadas de desenho (−25% a −32%) é o que pesa em GPUs modestas e celulares; isso ainda precisa ser medido em hardware real.
- **Correção na v1.2.1:** na 1.2.0, a malha única das paredes editadas perdia os ladrilhos ao juntar malhas indexadas (molduras) e não indexadas (ladrilhos). Paredes com janela ou porta ficavam invisíveis, mas com colisão.
  - Os números publicados na 1.2.0 tinham sido medidos com esse erro e foram refeitos acima.
  - Novo teste unitário `test_malha_editada_tem_todos_os_ladrilhos`.
- Perfis Baixo/Médio/Alto ganharam "Detalhes do cenário": distância de detalhe, densidade da vegetação decorativa e partículas.
- Mobília só a até 40 m e sem sombra.
- IA escalonada (2,5–7 Hz, 1 Hz longe de humanos; orçamentos de raios e de A* por tick).
- ⏳ **Limitação:**
  - os FPS foram medidos com renderização por SOFTWARE (sem GPU no ambiente) e só servem para comparar versões; não houve teste em celular nem em PC modesto reais;
  - o pior quadro oscila entre execuções no software;
  - fica para o teste em hardware (`docs/TESTE_EM_HARDWARE.md`).
  - Occlusion culling não foi usado: as peças são destrutíveis, e os oclusores teriam de acompanhar cada destruição.

**Testes executados:** suíte completa (`tools/run_tests.sh`), com os testes novos `test_rampas`, `test_escadas`, `test_interiores` e `test_navegacao` (≥ 97%); as capturas citadas acima; `bench_mapa` na v1.1.0 e na v1.2.0.

## Riscos conhecidos

| Risco | Impacto | Mitigação |
|---|---|---|
| Não há dispositivo Android nem GPU no ambiente de desenvolvimento | O desempenho real é desconhecido | Builds de teste para o grupo a partir da Etapa 2, com um benchmark que gera CSV |
| Hospedagem atrás de NAT | Amigos não conseguem conectar | VPN mesh, redirecionamento de portas ou VPS (ARCHITECTURE §13) |
| Escopo grande para um projeto pessoal | Sistemas pela metade | Marcos M1, M2 e M3, e nenhuma etapa avança sem aceite |
| Assets originais exigem produção artística | Visual simples por muito tempo | Placeholders geométricos originais primeiro e assets CC0 verificados depois |
| Contêiner de desenvolvimento efêmero | Perda de trabalho | Repositório git remoto antes da Etapa 1 |

## v1.3.0 — revisão de arte

Direção: cartum caprichoso e levemente torto, original (ver `docs/art/GUIA_DE_ESTILO.md`).
Gameplay, rede (protocolo v12), hitboxes e regras não mudaram.

- ✅ Personagens: biblioteca `estilo_personagem.py` (corpo contínuo com pesos suaves, roupas em cascas, rosto completo, cabelo em mechas); as 11 skins refeitas uma a uma.
- ✅ Animação: idle com contrapposto, andar/correr com mais giro e impulso; inclinação nas curvas e arrancadas (`PawnVisual.ground_lean`, testada).
- ✅ Vegetação: 12 modelos, distribuição em grupos, manchas de outono; árvores e pedras novas entram na coleta e no desvio dos bots.
- ✅ Terreno: grama em 4 tons, encostas, flores, areia molhada, estratos de rocha, beira de caminho.
- ✅ Casas do mapa: pintura por casa e envergadura no shader (colisão inalterada; construções do jogador retas).
- ✅ Marcos: cata-vento gigante (hélice gira), farol torto, girassol gigante, cogumelos gigantes, pedras equilibradas.
- ✅ Armas, itens e baú remodelados com os mesmos marcadores; loot com anel pulsante e coluna de luz por raridade.
- ✅ Luz: céu em degradê, 3 faixas de luz, oclusão ambiente assada, tonemap/brilho por nível de detalhe.
- ✅ Desempenho: efeitos por pixel, céu, ajuste de cor e LOD controlados pelo perfil. `bench_mapa` (render por software) 1.2.1 → 1.3.0: Desempenho 29,2 → 25,2 FPS (1% pior 16,9 → 16,3), Equilibrado 18,1 → 13,5, Qualidade 9,2 → 4,9. O custo extra nos perfis altos vem dos personagens mais detalhados com sombra.
- ✅ Imagens da loja regeneradas; catálogo e licenças dos 14 assets novos (todos originais).
- ⬜ Detalhes de fachada presos às peças (chaminés, toldos, floreiras) — precisam sumir junto com a parede destruída.

## v1.4.0 — personagens, animação e som da entrada

- ✅ Personagens: novo grafo do corpo (deltoide, bíceps, antebraço, coxa, panturrilha, canela, peitoral, trapézio) suavizado; cabeça +10%; mãos e calçados maiores; roupas com folga por região; cabelo cobre a nuca; nariz menor. Skins revisadas uma a uma (capacetes grandes sem escala extra, Botânico encorpado com casca na nuca, mangueira do Escafandro como tubo, nuca do Espantalho costurada, luvas de couro do Recruta).
- ✅ Animações pose a pose (`animacoes.py`): spline entre poses, atraso por osso, espelho automático. Novos: caminhar, corrida e sprint distintos, idle com personalidade, agachado, pulo, queda, aterrissagem, eliminação; reações aditivas de tiro, recarga e troca só no tronco (a arma segue o peito; as mãos continuam no IK).
- ✅ Eliminação visível para todos (cópia com o traje cai e o vento leva), disparada pelo evento já replicado; nenhuma mudança de protocolo.
- ✅ Som do Ônibus dos Ventos (`AudioEntrada`): motor turboélice e vento 3D presos ao ônibus com Doppler, cabine a bordo, buzina de aviso 3 s antes das portas, chiado + campainha ao abrir, buzina de última chamada, vento de altitude na queda livre/planador; fades e eventos uma vez por partida (quem entra no meio não ouve eventos velhos). Prévia: `docs/audio/previa_onibus_1.4.wav`.
- ✅ Testes novos: `test_animacoes` (clipes em todos os trajes, estados pela velocidade, coice aditivo comparado com gêmeo, eliminação) e `test_audio_onibus` (fades, cabine, eventos, entrar no meio, silêncio no fim, Doppler).

## v1.5.0 — redesign, fase 1: sensação de jogo

Primeira fase do redesign (direção escolhida: cartum vibrante com contorno; a arte nova vem na fase 2).
Protocolo 13 (nova flag de estado `F_SLIDING` e flag de acerto `HIT_SHIELD_BREAK`): cliente e servidor precisam ser da mesma versão.

- ✅ Movimento: deslizar (agachar correndo, acelera ladeira abaixo, pulo com embalo), escalar bordas baixas no ar, "Correr sempre" no PC. A física continua a mesma no servidor e na predição (`Movement`), e o estado novo viaja nas flags.
- ✅ Câmera: FOV de corrida/deslize, coice visual dos tiros, tremor no dano (desligável), afundar no pouso. A câmera ganhou um pivô dentro do SpringArm para o tremor não brigar com ele.
- ✅ Combate: escudo quebrado (som + estilhaços), eliminação (som, X vermelho, faixa com contagem), setas de direção do dano (o servidor já mandava a origem; o cliente ignorava).
- ✅ Sons novos (síntese original): `escudo_quebrou`, `eliminou`, `deslizar`.
- ✅ Teste novo `test_deslizar`: entrada e fim do deslize, sem atalho de velocidade repetindo, ladeira, pulo com embalo, borda de 1,8 m escalada, parede de 4 m não, determinismo.
- Base de desempenho para comparar as próximas fases (`bench_mapa`, render por software, 8 s por rota):

| Perfil | Rota | FPS médio | 1% pior | Chamadas de desenho | Primitivas |
|---|---|---|---|---|---|
| Baixo | fora | 23,3 | 5,6 | 83 | 52 mil |
| Baixo | dentro | 22,6 | 14,2 | 88 | 74 mil |
| Médio | fora | 12,0 | 3,7 | 191 | 156 mil |
| Médio | dentro | 10,2 | 6,9 | 223 | 218 mil |
| Alto | fora | 4,4 | 3,4 | 332 | 347 mil |
| Alto | dentro | 3,8 | 3,5 | 263 | 376 mil |

## v1.6.0 — redesign, fase 2: cartum vibrante com contorno

Só visual: regras, rede (protocolo 13), hitboxes e colisão não mudaram. Detalhes em `docs/art/GUIA_DE_ESTILO.md` §0.

- ✅ Contorno de desenho: fino e recuado nos personagens, armas, itens, baús e marcos; gêmeo de contorno nos grupos de cenário e construções até 120 m. Opção nova em Gráficos (Tudo / Só personagens e itens / Desligado).
- ✅ Céu com nuvens chapadas e sol com halo; mar com raso, espuma na praia e brilhos; cores mais vivas.
- ✅ Prints: `docs/art/comparacao_1.6.0.jpg`, `docs/art/antes_1.6/`, `docs/art/depois_1.6/` (`tests/capturar_visual.gd`).
- ✅ Suíte completa passou.
- Custo (`bench_mapa`, render por software, 8 s por rota; na 1.5.0 → 1.6.0):

| Perfil | Rota | FPS médio | Chamadas de desenho | Primitivas |
|---|---|---|---|---|
| Baixo (contorno só em personagens) | fora | 23,3 → 20,8 | 83 → 108 | 52 → 75 mil |
| Baixo | dentro | 22,6 → 18,1 | 88 → 126 | 74 → 107 mil |
| Médio (contorno em tudo) | fora | 12,0 → 10,1 | 191 → 275 | 156 → 256 mil |
| Médio | dentro | 10,2 → 8,2 | 223 → 338 | 218 → 352 mil |
| Alto | fora | 4,4 → 3,8 | 332 → 455 | 347 → 581 mil |
| Alto | dentro | 3,8 → 3,7 | 263 → 402 | 376 → 632 mil |

  O contorno dobra os vértices do que tem contorno; no software isso pesa mais do que numa GPU de verdade. A primeira tentativa (contorno como segunda passada do material, no mapa inteiro) custava 191 → 362 chamadas no Médio; os gêmeos com alcance de 120 m baixaram para 275. Se o celular sofrer, "Contorno de desenho → Desligado" volta ao custo da 1.5.0.
- ⬜ Faltam para fases seguintes: efeitos (rastro de vento correndo/deslizando, poeira de pouso) e HUD repaginado.

## v1.7.0 — redesign: skins novas

Só visual: regras, rede (protocolo 13), esqueleto, animações e hitboxes não mudaram. Os ids dos trajes são os mesmos, então quem já tem uma skin continua com ela.

- ✅ Corpo base mais cartum: cabeça 26% maior, ombros, braços e pernas mais fortes, mãos e pés maiores; olhos maiores com brilho, rosto mais redondo, cabelo mais volumoso.
- ✅ As 11 skins refeitas por cima da base nova (todas dentro de 8.500 triângulos):
  - Recruta e Recruta Brisa: tênis brancos com biqueira colorida.
  - Capitão Maré: farda azul-marinho com dragonas e botões dourados e quepe de capitão por cima do aquário.
  - Entregador: agora tem rosto (antes era um capacete fechado), boné virado para trás e fone com microfone.
  - Escafandro: dois cilindros de ar vermelhos nas costas.
  - Faz-Tudo: capacete de obra laranja com giroflex e sorriso de pixels na tela.
  - Espantalho: olhos de botão (um de cada cor), sorriso costurado e girassol no chapéu.
  - Explorador das Nuvens: jaqueta vermelha, calça azul, cachecol amarelo e hélice maior.
  - Astrônomo: anel do planeta passa por baixo do rosto (antes cobria os olhos), bochechas e estrelinhas orbitando.
  - Guardião da Tempestade: frisos dourados, aletas de vento no elmo e capa mais longa.
- ✅ Nenhum detalhe solto: a geração empurra cada peça que não encosta no corpo até encostar (`_encostar`), e os detalhes pequenos colados na pele usam os pesos da pele (`_colar_pesos`), então acompanham joelho, ombro e cintura ao correr. `GAPS=0.008 gerar_skins.py <id>` lista o que ainda ficou solto. Astrônomo: capa virou casca das costas com abas (a placa reta se descolava).
- ✅ Imagens da loja regeradas (`tests/gerar_imagens_loja.gd`); prints em `docs/art/skins_1.7.0.jpg` e `docs/art/loja_skins_1.7.0.jpg` (`tests/capturar_skins.gd`).

## v1.8.0 — redesign, fase 3: explosivos, vento e entregas aéreas

Rede: protocolo 14 (S_THROW, S_BOOM, S_DROP; índice da picareta mudou com o item novo). Detalhes em `GAME_DESIGN.md` (fase 3).

- ✅ Granada **Estouro** (`gameplay/combat/explosivos.gd`, `scenes/game/explosivos_visual.gd`): voo com gravidade e quiques, explosão com queda de dano e linha de visada, dano em construções, bola de fogo, anel de choque e fumaça. Modelo `estouro_01`, ícone e sons novos (`explosao`, `granada_arremesso`).
- ✅ **Correntes de vento** (`Movement.in_wind_current`, `Mapa._criar_areas_corrente`, `world/ilha/corrente_vento_visual.gd`): 11 no mapa, lançam planando; a física é a mesma no servidor e no cliente.
- ✅ **Entregas aéreas** (`gameplay/match/entregas.gd`, `scenes/game/entregas_visual.gd`): caixote `entrega_aerea_01` com balão, feixe de luz, aviso na tela e loot raro.
- ✅ Testes novos: `test_granada`, `test_corrente`, `test_entrega`. Prints: `docs/art/fase3_1.8.0.jpg` (`tests/capturar_fase3.gd`).
- ⬜ Reanimação de aliado: depende de equipes (fase 5).
- ✅ Bots arremessam granadas e procuram entregas aéreas: feito na v1.11.0.


## v1.9.0 — redesign, fase 4: otimização para Android

Medido no mesmo PC, renderização por software (os números só servem para comparar). O que mais pesava: os personagens (metade das primitivas com 12 na tela, `tests/perf/raio_x.gd`) e, no celular, a resolução fixa.

- ✅ **LOD de animação** (`PawnVisual`): a AnimationTree e os modificadores do esqueleto são avançados à mão; até 28 m todo quadro, até 60 m 1 a cada 2, depois 1 a cada 4, fora da tela 1 a cada 8 (com o tempo acumulado: a animação não fica lenta). Os personagens se revezam entre os quadros. Escondidos (ônibus, eliminados) não animam. CPU da AnimationTree com 24 personagens espalhados: 116 → 49 ms em 240 quadros (−58%, `perf_visual.gd -- 24 partida`).
- ✅ **Contorno só onde se vê**: personagem e o que ele segura trocam para o material sem contorno além de 35 m (detalhes baixos), 60 m (médios) ou 90 m (altos), com folga de 5 m para não piscar (`ArteContorno.set_far`).
- ✅ **Resolução dinâmica no celular** (`core/settings/escala_dinamica.gd`, opção "Resolução dinâmica", ligada por padrão): quando o aparelho não segura o limite de FPS, a resolução 3D desce 5% por segundo até 50%; com folga, volta a subir até a "Resolução 3D" escolhida (cada tentativa que falha espera o dobro). O HUD fica sempre nítido.
- ✅ Ferramentas novas: `tests/perf/raio_x.gd` (custo por categoria), `tests/perf/perf_partida.gd` (CPU do cliente numa partida com bots; `--scripts` mede cada script), `bench_mapa.gd -- 8 espalhados` (24 personagens espalhados, como numa partida).

Bench `espalhados` (8 s por rota):

| Perfil / rota | FPS antes → depois | Chamadas de desenho | Primitivas |
|---|---|---|---|
| Desempenho, fora | 24,1 → 25,3 | 101 → 92 | 39,3k → 38,8k |
| Desempenho, dentro | 23,1 → 25,1 | 103 → 93 | 57,9k → 53,8k |
| Equilibrado, fora | 11,5 → 12,0 | 263 → 256 | 111,8k → 110,8k |
| Equilibrado, dentro | 8,6 → 9,2 | 328 → 323 | 210,3k → 212,4k |

O bench antigo (12 personagens todos perto, na frente da câmera) não muda, como esperado: o ganho vem de quem está longe ou fora da tela. A resolução dinâmica não aparece aqui (sem GPU o gargalo é a CPU); num celular de verdade é o que mais segura o FPS.
- ✅ Print: `docs/art/fase4_1.9.0.jpg`.
- ⬜ Medir num Android de verdade (FPS, temperatura e bateria em 10 min de partida).

## v1.10.0 — redesign, fase 5: equipes, derrubado e reanimação

Rede: protocolo 15. Detalhes em `GAME_DESIGN.md` (fase 5).

- ✅ **Duplas e quartetos** (`gameplay/match/equipes.gd`, `PartidaBR`): equipes sorteadas no início (humanos juntos, bots completam), sem fogo amigo, vitória e colocação por equipe. Lobby offline: "Battle Royale em dupla" e "em quarteto". Servidor dedicado: `--equipe=2|4`.
- ✅ **Derrubado**: rasteja, não atira nem constrói, sangra 4/s. A equipe inteira caída é eliminada junto.
- ✅ **Reanimação**: segurar Interagir perto do colega por 4 s (levanta com 30 de vida). Balão "Reanimar" com anel de progresso.
- ✅ **HUD da equipe** (`ui/hud/equipe_hud.gd`), nomes dos colegas sempre à mostra, pose de bruços (`PawnVisual.set_downed`), quem cai assiste um colega.
- ✅ **Bots em equipe**: não atacam colegas, rastejam até um colega quando derrubados e vão reanimar.
- ✅ Teste novo: `test_equipes` (pacotes, sorteio, fogo amigo, derrubar, rastejar, sangrar, reanimar, equipe caindo junto, vitória, solo igual, bot reanimando). Prints: `docs/art/fase5_1.10.0.jpg` (`tests/capturar_fase5.gd`).
- ⬜ Matchmaking online por modo (fila de duplas no meta-servidor e grupo do lobby na mesma equipe). Hoje a sala online usa o tamanho de equipe do servidor dedicado.
- ✅ Bots arremessam granadas e procuram entregas aéreas: feito na v1.11.0.

## v1.11.0 — bots com granadas e entregas aéreas

- ✅ **Granadas** (`BotCerebro._granada`): em combate, com o inimigo a 7..20 m escondido (fora da vista), agachado ou parado, o bot troca para a Estouro, mira e arremessa. A chance vem da dificuldade (`granadas` em `data/bots.json`: 0,15 / 0,35 / 0,6), com um sorteio a cada 2,5 a 4 s e 7 a 11 s entre granadas. A mira (`aim_simulated`) parte da balística e corrige a distância simulando o voo de verdade, com quiques e rolagem; erra menos de 1 m de 10 a 19 m.
- ✅ **Entregas aéreas**: um bot sem tiroteio por perto vai até uma entrega pousada a até 120 m e segura Interagir até abrir.
- ✅ Teste novo: `test_bots_granada`. Print: `docs/art/bots_granada_1.11.0.jpg` (`tests/capturar_bots_granada.gd`).

## v1.12.0 — redesign: efeitos e HUD

- ✅ **Bússola** (`ui/hud/bussola.gd`) no topo: pontos cardeais (N, NE, L, SE, S, SO, O, NO), marcas a cada 15°, rumo em graus. Marcadores para colegas (bolinha azul com a inicial; vermelha se derrubado), entregas aéreas fechadas (losango dourado) e zona segura (círculo branco, só fora dela), com a distância. Fora do campo, o marcador encosta na borda do lado certo. No celular fica à direita do ping.
- ✅ **Vida e escudo** com ícone (cruz e escudo) e divisões a cada 25. **Munição** num selo, que some com a picareta na mão.
- ✅ **Números de dano** com "pulo" de desenho animado: nascem grandes e assentam. Na cabeça, maiores.
- ✅ Dica de teclas e mensagens descem para dar lugar à bússola. Teste novo: `tests/unit/test_bussola.gd`. Print: `docs/art/hud_1.12.0.jpg`.

## v1.13.0 — redesign: fila online por modo

- ✅ **Modos online**: Battle Royale solo, em dupla e em quarteto. O líder escolhe no lobby e o grupo vê na hora; quem não é líder acompanha o modo do líder.
- ✅ **Cada sala tem o seu modo**: o servidor de partida fixa o tamanho da equipe por sala (`--equipes=1,2,4`, em rodízio) e anuncia `br`, `br_duplas` ou `br_quartetos` ao meta-servidor. O pacote do servidor sobe 3 salas (solo, duplas e quartetos) por padrão (`SALAS`, `EQUIPES`).
- ✅ **Grupo junto**: o ticket leva o id do grupo (`grp`); no início da partida, `Equipes.distribute_groups` põe cada grupo inteiro na mesma equipe e completa as vagas com outros jogadores sozinhos e bots.
- ✅ **Grupo grande demais**: a fila recusa um grupo maior que a equipe do modo (ex.: 3 pessoas em duplas), e o lobby avisa em amarelo antes de tocar em JOGAR. Sem sala do modo no servidor, a busca avisa.
- ✅ Testes: `tests/unit/test_fila_modos.gd`, `test_fila_separa_os_modos` (meta-servidor) e o teste de ponta a ponta do lobby agora em duplas, conferindo que Ana e Bia ficam na mesma equipe. Print: `docs/art/fila_1.13.0.jpg` (`tests/capturar_fila.gd`).

## v1.14.0 — redesign: personagens refeitos (etapa 1 de 3)

Plano completo no doc "Ventania: auditoria e plano de reconstrução dos personagens". Esta etapa troca a base inteira e refaz os 3 primeiros trajes; os outros 8 vêm na 1.15 e a polidez final (rastejar derrubado, interagir, reação de dano) na 1.16.

- ✅ **Pipeline novo** (`tools/assets/personagens_v2/`): esculpido por código com volumes suaves, pesos calculados do volume, textura pintada com tecido, costuras, desgaste e linhas de tinta. Nada do gerador antigo é reaproveitado.
- ✅ **Esqueleto v2**: tronco com `UpperChest`, dedos de verdade, ponta do pé e cadeias secundárias com mola (cachecol do Recruta, rabo de cavalo da Brisa, capa e pluma do Guardião). Os nomes dos ossos do jogo continuam, então armas, mira e hitbox não mudam.
- ✅ **Animações refeitas**: IK de perna com pés plantados (sem patinar), corrida com chute do calcanhar, peso no quadril, atraso entre as partes, estilo por traje (o Guardião anda pesado, a Brisa com ginga) e 2 variações de idle por traje (alongar, pulinhos, bater no peito, olhar em volta) que tocam sozinhas quando o jogador fica parado.
- ✅ **Rosto vivo**: pisca sozinho, faz careta ao tomar dano, cara de esforço na corrida e de dor ao ser eliminado (4 expressões na textura, trocadas pelo shader).
- ✅ **Dedos** fecham no cabo da arma; vento da corrida empurra cachecol, cabelo e capa.
- ✅ Trajes: **Recruta** (corta-vento, cachecol, bermuda cargo), **Brisa** (bomber curta, legging, joelheiras, rabo de cavalo) e **Guardião** (armadura colossal, viseira com olhos que brilham, capa e pluma).
- Prints: `docs/art/personagens_antes_depois_1.14.0.jpg`, `docs/art/animacoes_1.14.0.jpg`.

## v1.14.1 — polimento dos personagens refeitos

- ✅ **Rostos**: olhos maiores e mais afastados, mandíbula mais estreita e à frente (sem "papada" de 3/4), nariz menor; Recruta com franja em três mechas e cabelo cobrindo as têmporas.
- ✅ **Capa do Guardião**: painéis em linha reta, emendados sem degrau (quem curva são as molas). Corrigidas as manchas azuis: o Decimate achatava a capa em triângulos enormes e a textura assava pontos da armadura; a capa agora preserva vértices e a reprojeção da textura tem passo limitado.
- ✅ **Rabo de cavalo da Brisa** mais longo e cheio (silhueta de perfil).
- ✅ **Animações**: corrida e trote mais inclinados para a frente; braços do pulo não cruzam mais o rosto.
- Print: `docs/art/personagens_polimento_1.14.1.jpg`.

## v1.15.1 — cada skin de volta ao próprio conceito

A 1.15.0 trocou os personagens por figuras genéricas do pacote KayKit. Agora cada traje volta a ser quem era (visual da 1.7 e descrições da loja e do passe), só com o acabamento novo.

- ✅ **Recruta e Brisa**: óculos de proteção na testa, cores originais (ciano e jeans; lilás e oliva).
- ✅ **Capitão Maré**: cabeça de aquário com vidro, água, areia, pedrinhas, algas, castelinho e quepe; peixes e bolhas do TrajeFx reposicionados para o aquário novo.
- ✅ **Entregador**: capacete fechado com viseira e mochila térmica gigante.
- ✅ **Escafandro**: capacete de latão com três vigias e grade, gola de parafusos e peitoral rebitado.
- ✅ **Faz-Tudo**: cabeça de monitor com rosto em pixels, orelhas de parafuso e giroflex na antena.
- ✅ **Espantalho**: saco de estopa com olhos de botão e boca costurada, chapéu de palha, remendos e o corvo no ombro.
- ✅ **Explorador das Nuvens**: gorro de aviador com debrum de pelúcia, óculos enormes, cachecol e mochila-hélice.
- ✅ **Botânico**: madeira e musgo, cogumelos nos ombros, cipó com folhas e flor de vento na cabeça.
- ✅ **Astrônomo**: cabeça-planeta com continentes, anel, lua e olhos grandes; telescópio de latão nas costas.
- ✅ **Guardião da Tempestade**: armadura azul, viseira escura com T aceso, crista de raio e ombreiras de nuvem.
- Print: `docs/art/skins_fieis_1.15.1.jpg`, `docs/art/skins_fieis_rostos_1.15.1.jpg`, `docs/art/skins_fieis_correndo_1.15.1.jpg`.

## v1.15.0 — personagens sobre base profissional (KayKit CC0)

Os modelos esculpidos por código (1.14) foram descartados: formas primitivas não chegavam no nível pedido.

- ✅ **Base nova**: personagens KayKit Adventurers (Kay Lousberg, CC0), com topologia, rig e paleta feitos por artista, e a biblioteca de animações KayKit (CC0).
- ✅ **11 trajes montados** misturando cabeças, corpos, capas e chapéus dos personagens-base, com cores próprias e props KayKit: abóbora no Espantalho, caixote de entregas no Entregador, tanque (barril) no Faz-Tudo, lanterna no Explorador, cacto no chapéu da Botânica.
- ✅ **Proporção ajustada à hitbox**: pernas +35% e cabeça em 60% do original (cabeça em ~1,62 m, como a hitbox).
- ✅ **Animações de artista**: idle, caminhada, trote e corrida (tempo ajustado à velocidade do jogo), agachado e andar agachado, pulo, queda, pouso, eliminação, aceno, rastejar, interagir, pegar, dano e 2 variações de idle; reações de tiro, recarga e troca somadas ao tronco.
- ✅ Esqueleto com os nomes humanoides que o jogo usa: armas, mira e hitbox continuam iguais.
- ✅ Skills de gamedev (gamedev-skills/awesome-gamedev-agent-skills) instaladas em `.claude/skills`.
- Print: `docs/art/personagens_kaykit_1.15.0.jpg`, `docs/art/animacoes_kaykit_1.15.0.jpg`.

