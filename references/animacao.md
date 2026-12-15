# Animação de personagem em pixel nativo

Kit: `pxkit/rig.py`, `pxkit/weapons.py`, `pxkit/runtime.py`, `examples/hero_anims.py`, `examples/peek.py`.

## Modelo: personagem por peças, quadro por quadro

Cada quadro 16×16 é **composto** de peças desenhadas à mão (`kit/art/parts/*.px`: cabeça, tronco, pernas de
frente/costas e de lado) em deslocamentos inteiros, mais braços de 1–2 px em Bresenham. Nada é escalado: é um
"paper-doll" de pixel; a pose muda os deslocamentos, não o desenho das peças.

- `Rig`: quais peças, `remap` de cores (variantes sem redesenhar), cores de braço/luva, alturas `head_top`, `torso_top`, `legs_top`.
- `Pose`, **relativa à direção do olhar** (uma definição serve às 4 direções):

| Campo | Significado |
|---|---|
| `leg` | quadro de pernas (`idle`, `stepL`, `stepR`) |
| `lean` | px que cabeça/tronco se inclinam para a frente (negativo = para trás) |
| `head`, `torso`, `legs` | (dx, dy) extra em px de tela; `dy=1` nas poses de passo é a "pisada" |
| `hand_r`, `hand_l` | mão em (frente, direita, cima) a partir do ombro; braço limitado a 5 px |
| `weapon` | `(orientação, dx, dy, frente?)`; orientação relativa 0–7 ou bússola absoluta `"N"` |
| `grip` | `r`, `l` ou `both` (machado a duas mãos) |
| `dur` | ms por quadro, para ciclos |

- Direções: **S, N, W desenhadas; E = espelho exato de W** (`mirror`; depois X da arma e da mão vira `15−x` e a
  orientação `(8−o)%8`). Custo: luz e mão da arma trocam de lado no leste. Documente isso; se o orçamento permitir,
  desenhe E à mão. Diagonais: desenhe SW e NW e espelhe SE e NE (mesma ideia).
- Camadas: braço longe atrás do tronco (vista de lado); braço perto sobre o tronco; arma na frente ou atrás do corpo
  conforme `front` (`"auto"` = na frente, exceto quando aponta para cima da tela).
- Linha dos pés estável: todo quadro termina na mesma linha para a sombra de contato ficar certa. Luva e arma que
  descem abaixo dos pés são defeito de pose (o validador acusa).

## A arma não faz parte do desenho

O compositor só **informa** onde está a mão e para onde a arma aponta (`info["weapon"] = {orient, x, y, front}`); o
jogo desenha um sprite separado nessa posição. Trocar de arma = trocar a textura. Durante um ataque, derive a arma
**do ataque em curso**, nunca da equipada (senão a troca rápida mostra a arma errada por um quadro).

Armas (`weapons.py`): lista de amostras `(ao longo, atravessado, cor[, "d"])` com origem no punho; para cada uma das 8
bússolas só passos inteiros (cardinal ou diagonal exata). Na diagonal cada amostra reivindica também o vizinho horizontal
(escada sólida); `"d"` pula pixels de sombreado que só virariam ruído. Folha: 8 colunas de 32×32, punho em (16,16);
linhas extras = variantes (chama/faísca, corda do arco esticando).

## Fases de ataque: antecipação → impacto → recuperação

`ch.attack("slash", windup=[(pose, peso)…], active=[…], recover=[…])`. Os **pesos** dividem o tempo dentro da fase; a
**duração da fase vem dos dados da arma** (`windup/active/recovery`, em segundos), então animação e mecânica usam os
mesmos números. O build grava `hero.json` com `phases`, `hands` e `weapon` por direção e quadro.

Em tempo de execução (`runtime.py`): `attack_frame(anim, windup, active, recovery, t)` → `(quadro, fase)`;
`cycle_frame(anim, t_ms)` para idle/walk/run com `dur` por quadro.

Regras de timing que funcionam:

- **Antecipação legível e curta para arma rápida, longa para pesada**: o machado puxa para cima em 4 quadros e o último
  afunda 1 px; a espada rápida tem 2.
- **Um único quadro `active`** = o instante do golpe. Dano e efeitos disparam no **início** do `active` (no núcleo),
  nunca quando a animação "termina".
- **Recuperação com acomodação**: 2–3 quadros voltando à postura. É onde o golpe pesado ganha peso. O peso mora nos
  dois lados do impacto, não só nele.
- Inimigos: `telegraph` = a antecipação inteira + piscar de cor de alerta a ~16 Hz depois de 45% dela; depois
  `attack` e `recover`. Dar tempo de esquivar é o que torna o combate justo. Se o golpe não tem aviso, o erro é do
  telegraph, não do feedback.

## Ciclos (idle, walk, run)

- idle: 3–4 quadros com respiração (+1 px em cabeça/tronco); durações **desiguais** (ex. 520/130/300/130 ms) para não parecer metrônomo.
- walk: contato–passagem–contato–passagem, mãos opostas aos pés; run: inclinação, base larga.
- A velocidade do ciclo acompanha a velocidade real (ex. walk `v/52` com limite 0,45–1,5).
- **O relógio do ciclo para durante o hit-stop** (senão o personagem "anda" congelado).
- Passo gera evento `footstep` no quadro de contato → partícula/som do terreno (`vfx.md`).
- O ciclo de pernas começa numa passada ao sair do repouso (quadro de passagem parece parado).

## Esquiva (rolagem)

~6 quadros: agachar → impulso → 3–4 quadros de bola → pouso. A bola é uma peça de 2 quadros alternados que gira em
**quartos de volta exatos** (`turn90`), desce 1 px nos quadros ímpares e mantém a base na linha dos pés. Poeira e
rastro ficam por conta dos efeitos. Invulnerabilidade é regra do núcleo, não da animação.

## Reações (proceduais, em pixel inteiro — `pxkit/feel.py`)

- **Flash** do sprite em degraus 0 / 0,55 / 1 por `0,05 + 0,07·poder` s. No kit offline: 1 = tudo `glint`, 0,55 = `glint`
  em xadrez (continua na paleta). No motor, um shader que mistura para a cor de flash nos mesmos degraus.
- **Recuo**: `round(dir · clamp(round(1+3·poder),1,4))` px que cai em degraus (100% → 50% → 0) por `0,09+0,07·poder` s.
- **Tremor** de 1 px alternando a 60 Hz por `0,04+0,1·poder` s.
- Tudo isso some no modo "básico": só troca de pose. Esse modo é o lado esquerdo da comparação "básico × polido"
  (`demo_combat.py` gera os dois lado a lado).

## Morte

2 poses de queda + 2–3 quadros de pilha/resto (a mesma arte do prop, com `remap` por variante); quadros de queda curtos e
um último quadro longo que permanece. O estado "morto/derrubado" vive no núcleo, não num temporizador da apresentação.

## Checklist de uma animação nova

1. Escreva as poses (relativas à direção) e rode `python -I examples/build_all.py`.
2. `python -I examples/peek.py <anim> <arma> out/x.png 8` e olhe S, N, W, E; E espelhado precisa ler bem.
3. Mãos: braço nunca "macarrão" (limite 5 px) e a mão da arma bate com o punho.
4. Quadro `active`: o primeiro em que o golpe "acerta" é o que dispara dano e efeitos.
5. Validador (pés na linha, só paleta, alfa binário) e **veja a ação em GIF** com hit-stop ligado.
