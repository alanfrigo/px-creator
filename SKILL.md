---
name: pixel-anim-vfx-kit
description: Método e kit de código (Python + Pillow, independente de motor) para criar animação, VFX e game feel em pixel art nativo (ex.: 16x16 ou 24x24) para jogos 2D, sem nunca ampliar, girar em ângulo livre, suavizar nem usar alfa parcial. Inclui personagem montado por peças com poses relativas à direção, fases antecipação/impacto/recuperação, criador/seletor de personagem modular por camadas, armas em 8 orientações, partículas de pixel orientadas por dados, receitas evento→camadas (partículas, sprite, luz, tremor, flash, som), hit-stop, matriz de materiais, regras medidas de composição e legibilidade da tela (tamanho do ator pela resolução, contraste com o chão, HUD, texto), validador automático com teste de defeitos plantados, e gravação de GIFs/folhas de contato. Use sempre que o usuário pedir animação em pixel art, efeitos visuais (VFX), partículas, juice/game feel, impacto de golpes, tela ilegível ou poluída, um golpe/arma/efeito/material novo, um criador ou seletor de personagem, ou um personagem/inimigo/criatura animado num jogo 2D de pixel art (Godot, Unity, GameMaker ou outro), mesmo sem citar a palavra "skill". Não use para modelos 3D, nem para ilustração estática livre, nem para números de balanceamento.
---

# Animação, VFX e game feel em pixel nativo (kit de referência)

Pedido do usuário: $ARGUMENTS

Esta skill traz **o método** (`references/`) e **uma implementação de referência que roda** (`kit/`). O kit é
genérico: paleta, peças de arte, armas e receitas de exemplo são só ponto de partida. Para um jogo novo, copie
`kit/` para o projeto e troque a paleta e as peças pelas do seu jogo; o código, o validador e as regras ficam.

## Começar um jogo: parta do projeto-modelo, não do zero

`kit/godot/` é um **jogo pequeno e jogável** (Godot 4, ~1 300 linhas de GDScript) que já aplica o método inteiro:
cena em resolução nativa com escala inteira, regras separadas da apresentação, herói sem inércia, ataque por fases com
tempos do JSON, hit-stop por ator, efeitos do `vfx.json` em camadas, tremor e câmera em pixel inteiro, flash em degraus,
sombra de contato, telegraph, morte com restos, HUD em pixel e gravação de GIF. Tem também um **cenário por semente**
(chão em tiles, terra e lago em grade dupla, parede de 47 peças, árvores, pedras e moitas que bloqueiam, apanham e
quebram, copa em xadrez, água rasa que esconde os pés). Leia `kit/godot/README.md`.

**Quando o pedido for um jogo (de qualquer gênero: fazenda, sobrevivência, masmorra, plataforma vista de cima...):**

1. Copie a pasta `kit/` inteira para o projeto do usuário (por exemplo `<projeto>/kit/`), com `godot/` junto.
2. Rode `python -I examples/build_all.py godot` e abra `godot/`: confirme que a arena roda **antes** de mudar algo.
3. Troque o conteúdo, não a arquitetura: paleta (`data/palette.json`), peças (`art/parts`), armas/ferramentas
   (`data/weapons.json`), efeitos (`data/vfx.json`), e em `sim.gd`/`main.gd` a arena e as ondas pela regra do jogo pedido
   (plantar, colher, minerar...). Ação nova = evento novo em `sim.gd` + receita em `vfx.json` + animação no rig.
4. Grave um GIF com `--demo --shots` (ou um modo de demonstração próprio) e **olhe** antes de entregar.

Em outro motor (Unity, GameMaker, web), porte os scripts de `kit/godot/scripts/` um a um: são curtos e cada um diz no
topo de qual módulo Python ele é a porta.

## Premissa

A arte estática é simples de propósito. A riqueza vem de **movimento, timing, partículas, luz, som e reação do
mundo**, todos na mesma densidade de pixel. Dez ações satisfatórias valem mais que cem medianas: antes de ampliar
conteúdo, polir um punhado de ações até o fim. Falta de "peso" nunca se resolve desenhando mais pixels.

## Regras inegociáveis

1. **1 pixel = 1 decisão.** Nada de ampliar, reduzir, girar em ângulo livre, antialias, gradiente suave, subpixel,
   filtro bilinear ou mistura de densidades. Tudo nasce de matriz de texto, `putpixel`, Bresenham ou teste de
   pertinência a uma forma. Espelhar exatamente e girar de 90° em 90° são permitidos.
2. **Posição, tremor e câmera em pixel inteiro**; filtro *nearest*; escala de tela só inteira (2×/3×/4×).
3. **Quadros desenhados, não deformados.** O procedural só soma deslocamentos inteiros, troca cor por nome e emite
   partículas. "Esmaecer" é **xadrez** que fica mais ralo, nunca alfa.
4. **Mecânica e apresentação separadas.** O núcleo decide dano, tempos e hit-stop e emite **eventos**; os efeitos só
   leem eventos e nunca decidem dano. Som, faísca, tremor e flash saem no mesmo passo do impacto.
5. **Orientado por dados.** Tempos de arma, receitas de efeito e presets de partícula são JSON. Mudar a sensação é
   editar número, não código.
6. **Nada aparece ou some sem feedback**: coletar, abrir, colocar/quebrar, morrer, dano, level-up têm antecipação,
   impacto, reação e recuperação.
7. **Paleta fechada** em rampas (claro→escuro); 4–8 cores por quadro (erro acima de 10); luz de cima/esquerda;
   contorno escuro em atores e props. Cor fora da paleta só nasce na iluminação em tempo de execução, documentada.
8. **Orçamento explícito** (partículas, sprites de efeito, luzes, vozes de áudio) e reaproveitamento de objetos.
9. **Acessibilidade e predefinições** (Subtle/Balanced/Cinematic, reduzir flashes/tremor/movimento) mudam só
   intensidade de apresentação, nunca dano, velocidade ou tempo de combate.
10. **O que não foi visto em movimento não está validado.** Captura estática esconde metade dos defeitos.
11. **A tela se lê antes do sprite.** Resolução nativa escolhida pelo ator (altura nativa ≤ 16× a altura do ator; nunca
    encolher o ator para caber mais mundo), figura separada do chão por **claridade**, chão mais calmo que os atores, efeito
    visível contra o que está embaixo, marcas no chão mais quietas que os atores, HUD ≤ 12% e nas bordas, texto bitmap com
    maiúscula ≥ 7 px e contraste ≥ 4,5:1. Medido em camadas por `pxkit/compose.py`.

## Fluxo

1. **Entender o pedido e escolher a receita** em `references/receitas.md` (golpe novo, efeito, preset de partícula,
   material, personagem, objeto com sombra, demo/GIF). Se o pedido mexer em mecânica, defina os números primeiro
   (`kit/data/weapons.json`) e só depois a apresentação.
2. **Tela, antes de desenhar**: fixe a resolução nativa pelo tamanho do ator, a câmera, onde fica a HUD e a fonte
   (`references/composicao-e-legibilidade.md`). Mudar isso depois obriga a redesenhar.
   **Arte**: `references/arte-nativa.md` (formato `.px`, paleta, geração por código, derivação de quadros).
   Chão, água, paredes, árvores, pedras e o que quebra: `references/cenario-e-props.md` (código em `kit/pxkit/world.py`).
3. **Animação**: `references/animacao.md` (peças + poses relativas à direção, fases com pesos, armas em 8
   orientações, ciclos, esquiva, reações, morte). Humanoides e criaturas de quatro patas:
   `references/personagens-e-criaturas.md`. Criador/seletor de personagem (peças e cores escolhidas pelo jogador):
   `references/personagem-modular.md`.
   Cenário e objetos isométricos (estilo Roller Coaster Tycoon, tiles 64×32, 4 vistas): `references/iso-rct.md`.
   Direção de arte com fontes e escala: `references/rct-style-guide.md`. Pedir um asset novo a outro agente: `references/prompt-assets.md`.
4. **VFX**: `references/vfx.md` (evento → receita → camadas; partículas; sprites por código; raio; matriz de materiais).
5. **Sensação**: `references/game-feel.md` (tempos por arma, hit-stop, receita por ação, mundo vivo, predefinições).
6. **Integração no motor**: `references/integracao-motor.md` (resolução baixa + escala inteira, câmera, sombra de
   contato, luz, shaders, orçamentos, resposta ao controle).
7. **Verificação**: `references/verificacao.md` e `references/licoes.md` (erros que já custaram tempo).

## Usar o kit

Requer Python 3.10+ e `pip install pillow`. Rode a partir de `kit/` com `python -I` (isola o import). No macOS/Linux
o executável costuma ser `python3` (use `python3 -I ...` se `python` não existir):

| Comando | O que faz |
|---|---|
| `python -I examples/build_all.py` | gera personagem, armas e VFX em `out/assets`, escreve o manifesto e **valida** |
| `python -I examples/demo_combat.py` | cena completa (golpe leve e pesado num alvo) → `out/combat_polished.gif` e `out/combat_basic_vs_polished.gif` |
| `python -I examples/peek.py slash sword out/slash.png 8` | folha de contato de uma animação, 4 direções, arma incluída |
| `python -I examples/peek_sheet.py slash_sword out/s.png 4` | olhar uma folha de VFX/arma ampliada sobre xadrez |
| `python -I examples/world_preview.py out/world.png` | cena de teste do cenário (chão, terra, lago, parede, objetos) e as folhas dele |
| `python -I examples/composition_check.py` | tela de teste em camadas + um defeito de composição plantado por regra → `out/composition.png` |
| `python -I examples/scene_pool.py` | cena aprovada como exemplo (ambiente calmo, cachorro em galope, splash) → `out/scene_pool/` |
| `python -I examples/creator24.py --sheets` | criador de personagem 24×24 (camadas, todas as combinações) → `godot_creator/` e folhas em `out/creator24/` |
| `python -I examples/iso_park.py` | parque isométrico estilo RCT (caminhos com meio-fio, água, terreno e rampa, barracas, banheiro, árvores, bancos, postes, carrossel animado, visitantes andando) → `out/iso_park.png`/`.gif` e `iso_park_cam0..3.png` |
| `python -I examples/gallery.py` | gera tudo e monta `out/gallery.html` (imagens embutidas): parque, 4 câmeras, cada asset em todas as vistas, combate/VFX, paleta |
| `python -I tests/test_validator.py` | planta 34 defeitos (arte, dados, movimento, opções, captura, composição e isométrico) e exige que todos sejam pegos (`DEFECTS CAUGHT 34/34`) |
| `python -I tests/test_iso.py` | invariantes isométricos: projeção do OpenRCT2, degrau 2:1, tiles sem emenda, 4 vistas, remapeamento |
| `python -I tests/test_iso_terrain.py` (idem `test_iso_rides.py`, `test_iso_scenery.py`, `test_iso_parking.py`) | um por pacote: paleta/alfa, orçamento de cor, encaixes (terreno, trilhos, ruas), laços de animação, remapeamento |

Elenco de exemplo (`kit/art/parts/*.px`, `FOES` em `examples/hero_anims.py`): herói, esqueleto, goblin e cavaleiro.
Para um inimigo novo, copie as 4 peças de um deles, troque cores e silhueta e registre um item em `FOES`; o
ataque `strike` já traz o telegraph.

Quadrúpede em vista lateral: `pxkit/creature.py` e `examples/dog_anims.py`. A cena que junta criatura, objeto com física,
água e personagens parados está em `references/exemplo-cena-piscina.md`: leia antes de montar uma cena parecida.

Criador de personagem (24×24, homem e mulher): `examples/creator24.py`, `examples/creator24_parts.py`, `art/char24/` e
o projeto `godot_creator/`. Leia `references/personagem-modular.md` antes de montar um seletor ou criador.

Mapa do kit: `pxkit/px.py` (matriz de texto), `draw.py` (primitivas), `rig.py` (personagem por peças e fases, 16×16),
`layers.py` (personagem modular por camadas, qualquer tamanho),
`creature.py` (quadrúpede e medida de pata deslizando),
`weapons.py` (8 orientações), `runtime.py` (escolha de quadro por fase/peso), `particles.py` (partículas),
`vfxart.py` (sprites de efeito), `fx.py` (evento → camadas), `feel.py` (tremor, recuo, flash, hit-stop),
`world.py` (cenário: tiles, grade dupla, blob de 47, árvores, pedras, moitas), `validate.py`, `compose.py`
(composição e legibilidade da tela), `preview.py` (folhas de contato e GIF), `iso.py` (isométrico 2:1: raio por
pixel, 4 vistas, esquemas de cor). Dados em `kit/data/`, peças em `kit/art/`.

## Entrega mínima

- Fonte editável (`.px`, script gerador, JSON), nunca só o PNG. PNG é saída; o validador recusa PNG sem entrada no manifesto.
- Validador verde (cor, alfa binário, grade, pés na linha certa: 14 em 16×16, ou a `feet` do manifesto, orçamento de cor) e, se o validador mudou,
  teste de defeitos plantados.
- Captura nativa **e** ampliada, e **um GIF/vídeo curto** de cada ação nova, olhado de fato (1º, meio e último quadro).
- Composição verde (`check_composition`) no quadro de pico do impacto mais forte, em cada estado de luz e na tela mais cheia.
- Número de desempenho se o orçamento de partículas/luz mudou.
- Relato honesto: o que não foi ouvido, jogado ou medido em hardware fraco. Os números de timing deste kit são
  **pontos de partida**; só o teste de jogo os confirma.

## Limites conhecidos do kit

O kit offline (Python) **não desenha luz** (camada `l`) nem flash de tela (camada `f`): registra em `fx.log`; o
projeto-modelo Godot desenha os dois. O projeto-modelo **não toca som** ainda (as camadas `snd` só são registradas). O quadrúpede de exemplo é só de vista lateral, virado para um lado.
Personagem com 8 direções (diagonais desenhadas), quadrúpede em vista de cima, voadores e chefes grandes não têm exemplo
pronto; a técnica está descrita nas referências. O personagem modular só tem parado e andando em 4 direções, sem ataque.

## Quando perguntar

Só se o pedido não der conceito algum ou se a mudança alterar mecânica/tempo de combate (a skill mexe em
apresentação). Em dúvida visual, produza uma opção boa e mostre; o ajuste vem do GIF.

