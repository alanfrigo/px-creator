# VFX em pixel nativo

Kit: `pxkit/fx.py`, `particles.py`, `vfxart.py`, `feel.py`, `data/vfx.json`.

## Arquitetura: evento → receita → camadas

```
núcleo (sem motor) --evento--> Fx.play(chaves, ctx) --chave--> vfx.json "effects"[chave] --camadas--> partículas / sprite / luz / tremor / flash / som
```

- O núcleo decide **o que aconteceu** (golpe, material, direção, poder 0..1) e empilha eventos. O `Fx` só lê:
  **nenhum efeito decide dano, tempo ou colisão**. Dá para desligar/escalar qualquer feedback sem mudar o jogo.
- Uma receita é uma lista de **camadas independentes**. Golpe de espada = flash em sprite + faíscas + detritos do material
  + luz curta + impulso de câmera + flash de tela fraco + som. Em camadas, cada uma pode ser ligada/desligada no laboratório.
- Chaves compostas tocam juntas: `impact.weapon.<arma>` + `impact.material.<material>` (+ `impact.tag.<tag>`),
  `swing.<arma>`, `death.<tag>`, `telegraph.<tag>`, `step.<material>`, `collect.<tag>`, `door.<tag>`, e únicas
  (`explosion`, `level_up`, `dodge`, `land`, `respawn`). Evento novo = chave nova no JSON **e** um `play(...)` no ponto
  do código que o emite. **Chave ausente é ignorada em silêncio**: valide as referências (`validate.py`).

## Camadas

| Chave | Camada | Campos |
|---|---|---|
| `p` | partículas | `p` preset, `dir` (`hit`, `face`, `back`, `up`, `none`), `n` multiplicador, `off` [x,y], `layer` (`ground`, `world`, `top`), `delay` |
| `s` | sprite de efeito | `s` folha, `fps`, `orient` (usa a linha de 8 orientações), `off`, `layer`, `loop`, `hold`, `delay` |
| `l` | luz | cor hex, `e` energia, `r` raio, `dur`, `flicker` (o motor aplica) |
| `k` | tremor | `k` amplitude, `dur`, `dir` (true = no eixo do golpe) |
| `f` | flash de tela | cor, `a` alfa (**≤ 0,3**), `dur` |
| `snd` | som | nome, `vol`, `pitch` [min,max] |

Toda camada aceita `delay`. O `power` do evento escala quantidade (`0,6+0,8·p`) e velocidade (`0,85+0,3·p`).

## Partículas (`particles.py`, presets em `vfx.json → particles`)

Campos: `count_min/max`, `shape` (`point`, `cone`, `ring`, `area`, `line`), `radius`, `spread` (graus), `along`,
`speed_min/max`, `up_min/max`, `z0`, `gravity` (**positivo cai, negativo sobe**: fumaça, poeira), `drag`, `life_min/max`,
`colors` (**até 4**, em ordem da vida: do mais claro ao mais escuro), `size0`→`size1` (troca em 55% da vida), `bounce`,
`wind`, `flicker`, `dissolve`.

Comportamento (tudo em pixel inteiro):

- Cada partícula é **um quadrado de 1–3 px** em `floor(x), floor(y − z)`. `z` é a altura do chão: faísca sobe e cai
  mesmo numa vista de cima.
- O plano do chão é **encurtado**: `vy × 0,8`; anéis/áreas usam `oy × 0,7`.
- Cor por **estágio de vida**, nunca interpolada: brilho → âmbar → brasa em degraus.
- **Dissolução em xadrez** depois de 80% da vida, alternando a cada 2 quadros (cintila, não "pisca"); `flicker` descarta
  pixels ao acaso (fogo/tocha).
- Com gravidade, quicam (`bounce`, perdem 30% do movimento lateral) e depois **repousam** até acabar a vida.
- `cone` sem direção = **três cones a 120°** (explosão para todos os lados).
- Avanço explícito `step(dt)`, não pelo callback de quadro do motor: pausa, câmera lenta e passo de quadro só
  multiplicam `dt`.
- **Orçamento**: ~2500 por camada; acima disso descarta e conta `dropped`. Remoção por troca (swap-and-pop) no motor.

Números que funcionaram: faíscas 8–12, vida 0,18–0,38 s, 4 cores (brilho → âmbar escuro), gravidade 420, quique 0,3;
cavacos 6–10, vida 0,4–0,8 s, tamanho 2→1; poeira 5–7, `area` raio 5, gravidade **−18**, vida 0,35–0,75, tamanho 3→2;
brasas de ambiente com `flicker`.

## Matriz de materiais

O núcleo informa o material do alvo (`flesh, bone, wood, stone, metal, water, soil, grass`); `impact.material.<m>` soma o
que *aquele* material faz, independente da arma: carne → sangue; osso → fragmentos + poeira; madeira → cavacos + farpas;
pedra → lascas + poeira + faíscas fracas; metal → faíscas fortes + anel + luz; água → gotas para cima; solo → torrões;
grama → cortes. Resultado: **espada em madeira ≠ em pedra ≠ em osso** sem código novo por combinação.
`step.<material>` faz o mesmo para passos (poeira e pegadas proporcionais ao poder da pisada).

## Sprites de efeito gerados por código (`vfxart.py`)

Cada forma é **um teste de pertencimento por pixel** com cor da paleta. Nunca antialias, nunca escala.

- `slash_frame/slash_sheet`: crescente que varre `span_deg` com cabeça brilhante e cauda afinando (`espessura = largura·u^0,55`);
  bandas de cor com **costura em xadrez**; cauda fina some em xadrez; 8 orientações × N quadros.
- `ring_sheet`: anel de choque no plano do chão (`ry_scale`), cresce e afina, último quadro dissolve em xadrez.
- `water_crown` (coroa de jatos na borda do anel de espuma; a linha d'água é a linha `cell_h − 6`, toque com
  `off [0, −6]`) e `water_ripple` (anel na água com vale escuro). Uso em camadas na receita `splash.big`.
- `hit_flash` (estrela → anel com raios → fagulhas), `smoke_puff` (contorno ondulado), `sparkle`; `draw_bolt` (raio).
- Regras: 3–5 quadros curtos para golpes (28–40 fps), 12–18 fps para ambiente; o último quadro quase vazio (saída suave
  sem alfa); **veja o efeito em movimento antes de aprovar** (um feixe pode parecer um poste parado).
- O efeito nasce **na ponta da arma**/no ponto do acerto, não na borda da célula; uma folha por alcance.

## Raio

Polilinha irregular por subdivisão do ponto médio (`bolt_path`): deslocamento perpendicular `jag×0,55` a cada nível, **mais
forte no meio e zero nas pontas**, extremidades inteiras, mais uma bifurcação curta. **Re-sorteie a cada ~2 quadros** (semente
nova) para crepitar. Cor: núcleo `glint` + halo escuro até 55% da vida, depois esfria (sem alfa). Desenhe com Bresenham,
nunca com a linha do motor (suaviza).

## Luz, tremor e flash

- **Luz**: `PointLight2D`/equivalente com textura radial; no máximo ~10 de efeito (reusa a **mais antiga**); energia cai com
  `k^1,4` e é multiplicada por `0,2 + 0,8·noite` (luz soma sobre a cor ambiente; de dia sumiria ou estouraria).
- **Tremor** (`feel.Shake`): soma de impulsos (máx. 6), amplitude `a·k²`, sinal alternando a 40 Hz, **limite 7 px**, `round()`.
- **Flash de tela**: alfa **≤ 0,3** em degraus de 0,04; 0 com "reduzir flashes".
- **Hit flash do sprite**: degraus 0 / 0,55 / 1, nunca fade.

## Predefinições e acessibilidade (só apresentação)

| Preset | partículas | tremor | luz | flash |
|---|---|---|---|---|
| Subtle | 0,55 | 0,33 | 0,7 | 0,5 |
| Balanced | 1,0 | 0,65 | 1,0 | 1,0 |
| Cinematic | 1,5 | 1,0 | 1,3 | 1,4 |

Reduzir flashes → flash ×0; reduzir tremor → ×0,25; reduzir movimento → partículas ×0,6. Chaves `on_particles/on_shake/
on_flash/on_light/on_sound` ligam/desligam cada categoria. **Hit-stop é o único dial de tempo** e só um menu/laboratório
o altera; os presets nunca mexem nele. (Estes números são ponto de partida: o tremor "Cinematic" a 1,5 já foi sentido como demais.)
