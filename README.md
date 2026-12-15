# pixel-anim-vfx-kit

Skill do Claude Code + kit de código para criar **animação, VFX e game feel em pixel art nativo** (16×16 e 24×24, sem
ampliar, sem antialias, sem alfa parcial), com um validador que impede os erros mais comuns.

> **Estado:** o validador (0 erros) e o teste de defeitos (32 de 32: arte, dados, movimento, opções de personagem, captura e composição da tela) passam,
> e o projeto-modelo Godot roda e foi gravado no Godot 4.7.2 no Windows com o jogador automático. **Não verificado:**
> jogar com teclado e mouse, o macOS, qualquer som (as receitas só têm nomes de som).

O objetivo é que o Claude, ao receber um pedido como *"faça um golpe de maça pesado com impacto em pedra"*, siga um
método testado (antecipação → impacto → recuperação, hit-stop, partículas por dados, materiais, paleta fechada) e
entregue arte e efeitos que passam por validação automática, em vez de um sprite que "só funciona".

![Cinco instantes de dois golpes: à esquerda sem feedback, à direita com feedback completo](exemplos/compare_stills.png)

*À esquerda o golpe só funciona (o alvo nem reage). À direita é o mesmo golpe com hit-stop, flash em degraus, rastro,
anel de choque, faíscas e cavacos. Gerado por `kit/examples/demo_combat.py`; o GIF animado está em
[`exemplos/combat_basic_vs_polished.gif`](exemplos/combat_basic_vs_polished.gif).*

## A tela inteira precisa se ler, não só o sprite

Um sprite pode passar no validador e o jogo ainda ser ilegível: ator pequeno demais para a tela, contorno sumindo no chão
escuro, chão mais agitado que os personagens, efeito da cor do chão, HUD comendo a área de jogo, texto fino demais.
`kit/pxkit/compose.py` mede a tela em camadas (tamanho do ator, contraste de claridade, ruído do chão, efeito, marcas no
chão, HUD e texto) com limites numéricos, e `references/composicao-e-legibilidade.md` explica cada regra e a correção.

![Mesma tela de teste: limpa e com um defeito de composição plantado por vez](exemplos/composicao.png)

*Gerado por `kit/examples/composition_check.py`: a tela limpa passa e cada variação planta um defeito, que a medição pega.*

## Uma cena pedida em uma frase

Casal tomando sol, cachorro caramelo correndo atrás de uma bolinha e uma bola de criança caindo na piscina: galope com
patas que não patinam, quiques com gravidade, mordida com antecipação e hit-stop, splash em camadas e loop sem emenda.
O que foi decidido, medido e corrigido está em [`references/exemplo-cena-piscina.md`](references/exemplo-cena-piscina.md).

![Cena de piscina: casal ao sol, cachorro atrás da bolinha e bola caindo na água](exemplos/cena-piscina.gif)

*Gerado por `kit/examples/scene_pool.py`.*

## Criador de personagem 24×24

Homem ou mulher, cabelo, detalhe, tronco, pernas e cores, com preview que gira e mostra parado e andando. Uma folha por
peça, montada em tempo real; as 868 combinações de peças são conferidas e uma opção que não muda nada na tela reprova.
Como foi feito, o que ficou fraco e o que não foi testado:
[`references/personagem-modular.md`](references/personagem-modular.md).

![Criador de personagem 24×24 em Godot: troca de peças e cores, giro, parado e andando](exemplos/criador-24px.gif)

*Gravado pelo próprio projeto `kit/godot_creator/` (gere antes com `python -I examples/creator24.py`).*

## Um jogo que já usa tudo isso

`kit/godot/` é uma **arena de combate jogável em Godot 4**, escrita do zero, que lê o que o kit gera: herói sem
inércia, 5 armas, esqueleto, goblin e cavaleiro com telegraph, hit-stop, tremor, partículas, flash, restos dos mortos e
HUD em pixel, num cenário feito por semente (árvores que tombam, pedras que viram cascalho, lago com água rasa e
funda, parede de 47 peças). É o ponto de partida recomendado para qualquer jogo novo (veja `kit/godot/README.md`).

![Arena de combate em Godot, gravada pelo próprio projeto](exemplos/arena_godot.gif)

![Cenário: derrubar, quebrar, vadear, passar atrás da copa](exemplos/cenario_godot.gif)

## O que tem aqui

| Parte | Conteúdo |
|---|---|
| `SKILL.md` | a skill: regras inegociáveis, fluxo de trabalho, comandos do kit |
| `references/` | o método, em PT-BR: arte nativa, composição e legibilidade da tela, cenário e props, animação, VFX, game feel, personagens e criaturas, integração com o motor, verificação, lições e receitas |
| `kit/` | implementação de referência em Python + Pillow, independente de motor |
| `exemplos/` | o resultado esperado, para comparar com o que você gerar |

O kit traz um herói e três inimigos de exemplo (esqueleto, goblin, cavaleiro, com silhueta e cor próprias, telegraph e restos), 6 armas em 8 orientações (espada, machado, maça, lança, adaga, cajado), 50 receitas de efeito e 20 presets de partícula. Além disso: personagem montado por peças com poses relativas à direção (leste = espelho exato de oeste), fases de ataque
com pesos, armas em 8 orientações, partículas orientadas por dados, receitas evento → camadas (partículas, sprite, luz,
tremor, flash, som), montador de quadrúpede em vista lateral, hit-stop por ator, matriz de materiais, validador e GIFs de demonstração.

## Requisitos

- Claude Code (terminal) **ou** outro modo de usar a skill (veja "Instalar").
- Python 3.10 ou mais recente e Pillow (`pip install pillow`).

> **Windows × macOS/Linux:** os comandos abaixo usam `python3`. No Windows use `python` no lugar.

## Instalar

### Claude Code no terminal (recomendado)

Clone direto na pasta de skills. **O nome da pasta precisa ser `pixel-anim-vfx-kit`** (igual ao `name` do `SKILL.md`):

```bash
# macOS / Linux
git clone https://github.com/lucasrodriguesdev/px-creator.git ~/.claude/skills/pixel-anim-vfx-kit

# Windows (PowerShell)
git clone https://github.com/lucasrodriguesdev/px-creator.git "$env:USERPROFILE\.claude\skills\pixel-anim-vfx-kit"
```

Isso vale para todos os seus projetos. Para um projeto só, clone em `<projeto>/.claude/skills/pixel-anim-vfx-kit`.
Depois, **feche e abra o `claude`**: ele só lê as skills ao iniciar. Dentro dele, `/skills` deve listar
`pixel-anim-vfx-kit`.

### App Claude Desktop

O app **não** lê a pasta `~/.claude/skills`; as skills dele são enviadas pelas configurações (seção de Skills), como um
`.zip` com a pasta da skill dentro. Isso **não foi testado com este repositório**. Se tentar, o zip precisa conter uma
pasta `pixel-anim-vfx-kit/` com o `SKILL.md` na raiz dela.

## Conferir que está tudo certo (2 minutos)

```bash
cd ~/.claude/skills/pixel-anim-vfx-kit/kit      # ou onde você clonou
pip3 install pillow
python3 -I examples/build_all.py        # deve terminar em: VALIDATION OK
python3 -I tests/test_validator.py      # deve terminar em: DEFECTS CAUGHT 34/34
python3 -I tests/test_iso.py            # deve terminar em: ISO OK
python3 -I tests/test_fast_paths.py # deve terminar em: FAST PATHS OK
python3 -I tests/test_iso_terrain.py # deve terminar em: TERRAIN OK
python3 -I tests/test_iso_rides.py # deve terminar em: RIDES OK
python3 -I tests/test_iso_scenery.py # deve terminar em: SCENERY OK
python3 -I tests/test_iso_parking.py # deve terminar em: PARKING OK
python3 -I examples/demo_combat.py      # gera out/combat_basic_vs_polished.gif
python3 -I examples/iso_park.py         # gera out/iso_park.png, .gif e iso_park_cam0..3.png (estilo Roller Coaster Tycoon)
python3 -I examples/gallery.py          # gera out/gallery.html: todos os exemplos numa página só
```

Os arquivos gerados vão para `kit/out/` (ignorado pelo git). Compare o GIF gerado com o de `exemplos/`. Se o
`pip3` reclamar de "externally managed environment" (Python do Homebrew), use um ambiente virtual:
`python3 -m venv ~/.venvs/px && source ~/.venvs/px/bin/activate && pip install pillow`.

## Usar

No Claude Code, dentro de qualquer projeto:

```
/pixel-anim-vfx-kit faça um golpe de maça pesado com impacto em pedra
/pixel-anim-vfx-kit crie um inimigo esqueleto com ataque telegrafado e animação de morte
/pixel-anim-vfx-kit adicione partículas de poeira e faíscas ao passo do personagem na pedra
```

A skill também é acionada sozinha quando o pedido fala de animação ou VFX em pixel art.

**Dica:** para o Claude rodar os scripts sem sujar a pasta da skill, peça que ele copie `kit/` para o seu projeto e
trabalhe lá. Os geradores, o validador e as regras não mudam; o que você troca é a paleta e a arte.

## Usar num jogo seu

Copie `kit/` para o seu projeto e troque, nesta ordem:

1. `kit/data/palette.json`: sua paleta, em rampas (claro → escuro);
2. `kit/art/parts/*.px`: suas peças de cabeça, tronco e pernas (1 caractere = 1 pixel);
3. `kit/data/weapons.json` e `kit/data/vfx.json`: seus tempos e receitas de efeito.

O kit gera PNG e JSON; o seu jogo lê e toca. Em Godot, comece pelo projeto-modelo `kit/godot/`; em outro motor,
porte os scripts dele. A integração está descrita em `references/integracao-motor.md`.

## Estrutura

```
SKILL.md                  a skill
references/               o método (leia a partir de receitas.md se tiver pressa)
kit/
  pxkit/                  px.py  draw.py  rig.py  creature.py  weapons.py  runtime.py
                          particles.py  vfxart.py  fx.py  feel.py  world.py  layers.py  validate.py  compose.py  preview.py
                          iso.py (isométrico 2:1 estilo RCT: tiles, objetos em 4 vistas)
  data/                   palette.json  weapons.json  vfx.json  enemies.json  props.json
  art/                    parts/*.px  props/*.px  creature/*.px  pool/*.px  char24/*.px
  examples/               build_all.py  demo_combat.py  peek.py  peek_sheet.py  hero_anims.py  world_preview.py
                          shots_to_gif.py  composition_check.py  dog_anims.py  pool_art.py  scene_pool.py
                          creator24.py  creator24_parts.py
                          iso_park.py  gallery.py  iso_terrain.py  iso_rides.py  iso_scenery.py  iso_parking.py
  tests/                  test_validator.py (planta 34 defeitos e exige que todos sejam pegos)
                          test_iso.py  test_fast_paths.py  test_iso_terrain.py  test_iso_rides.py
                          test_iso_scenery.py  test_iso_parking.py
  godot/                  projeto-modelo Godot 4 (arena jogável); scripts/ é a porta do pxkit para o motor
  godot_creator/          tela de criar personagem 24×24 (lê o que examples/creator24.py gera)
exemplos/                 resultado esperado (combate, elenco, composição da tela, cena de piscina, criador 24×24)
```

## O que é e o que não é

- É um método com uma implementação de referência que roda. Paleta, personagem, armas e números são **exemplos originais**,
  feitos para serem trocados.
- Os tempos, tremores e quantidades de partículas são **pontos de partida**: só o teste de jogo os confirma. Nada de áudio
  foi ouvido (os sons são só nomes nas receitas).
- O kit offline **não desenha luz nem flash de tela** (registra em `fx.log`); o projeto Godot desenha os dois, mas
  ainda **não toca som**.
- O projeto Godot foi testado só no Godot 4.7.2 no Windows, e só com o jogador automático: a jogabilidade com teclado
  e mouse é o seu teste.
- O quadrúpede de exemplo é de vista lateral, virado para um lado. Não há exemplo pronto de personagem em 8 direções,
  quadrúpede em vista de cima, voador nem chefe; a técnica está descrita nas referências, sem código.
- Testado no Windows com Python 3.12 e Pillow 13. Em outros sistemas deve funcionar (só usa `pathlib` e Pillow), mas a
  primeira execução é o teste.

