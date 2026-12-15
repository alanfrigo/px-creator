# pixel-anim-vfx-kit

Skill do Claude Code + kit de código para criar **animação, VFX e game feel em pixel art nativo** (16×16, sem
ampliar, sem antialias, sem alfa parcial), com um validador que impede os erros mais comuns.

O objetivo é que o Claude, ao receber um pedido como *"faça um golpe de maça pesado com impacto em pedra"*, siga um
método testado (antecipação → impacto → recuperação, hit-stop, partículas por dados, materiais, paleta fechada) e
entregue arte e efeitos que passam por validação automática, em vez de um sprite que "só funciona".

![Cinco instantes de dois golpes: à esquerda sem feedback, à direita com feedback completo](exemplos/compare_stills.png)

*À esquerda o golpe só funciona (o alvo nem reage). À direita é o mesmo golpe com hit-stop, flash em degraus, rastro,
anel de choque, faíscas e cavacos. Gerado por `kit/examples/demo_combat.py`; o GIF animado está em
[`exemplos/combat_basic_vs_polished.gif`](exemplos/combat_basic_vs_polished.gif).*

## O que tem aqui

| Parte | Conteúdo |
|---|---|
| `SKILL.md` | a skill: regras inegociáveis, fluxo de trabalho, comandos do kit |
| `references/` | o método, em PT-BR: arte nativa, animação, VFX, game feel, personagens e criaturas, integração com o motor, verificação, lições e receitas |
| `kit/` | implementação de referência em Python + Pillow, independente de motor |
| `exemplos/` | o resultado esperado, para comparar com o que você gerar |

O kit traz um herói e três inimigos de exemplo (esqueleto, goblin, cavaleiro, com silhueta e cor próprias, telegraph e restos), 6 armas em 8 orientações (espada, machado, maça, lança, adaga, cajado), 38 receitas de efeito e 17 presets de partícula. Além disso: personagem montado por peças com poses relativas à direção (leste = espelho exato de oeste), fases de ataque
com pesos, armas em 8 orientações, partículas orientadas por dados, receitas evento → camadas (partículas, sprite, luz,
tremor, flash, som), hit-stop por ator, matriz de materiais, validador e GIFs de demonstração.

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
python3 -I tests/test_validator.py      # deve terminar em: DEFECTS CAUGHT 18/18
python3 -I examples/demo_combat.py      # gera out/combat_basic_vs_polished.gif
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

O kit gera PNG e JSON; o seu jogo (Godot, Unity, GameMaker...) lê e toca. A integração está descrita em
`references/integracao-motor.md`.

## Estrutura

```
SKILL.md                  a skill
references/               o método (leia a partir de receitas.md se tiver pressa)
kit/
  pxkit/                  px.py  draw.py  rig.py  weapons.py  runtime.py
                          particles.py  vfxart.py  fx.py  feel.py  validate.py  preview.py
  data/                   palette.json  weapons.json  vfx.json
  art/                    parts/*.px  props/*.px
  examples/               build_all.py  demo_combat.py  peek.py  peek_sheet.py  hero_anims.py
  tests/                  test_validator.py (planta 18 defeitos e exige que todos sejam pegos)
exemplos/                 resultado esperado (combate, elenco de personagens)
```

## O que é e o que não é

- É um método com uma implementação de referência que roda. Paleta, personagem, armas e números são **exemplos originais**,
  feitos para serem trocados.
- Os tempos, tremores e quantidades de partículas são **pontos de partida**: só o teste de jogo os confirma. Nada de áudio
  foi ouvido (os sons são só nomes nas receitas).
- O kit offline **não desenha luz nem flash de tela**: registra em `fx.log` os valores que o motor deve aplicar.
- Não há exemplo pronto de personagem em 8 direções, criatura de quatro patas, voador nem chefe; a técnica está descrita
  nas referências, sem código.
- Testado no Windows com Python 3.12 e Pillow 13. Em outros sistemas deve funcionar (só usa `pathlib` e Pillow), mas a
  primeira execução é o teste.

