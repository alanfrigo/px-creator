# Integração no motor (agnóstica; notas de Godot ao final)

O kit gera PNG + JSON e toca efeitos offline. O seu jogo lê esses arquivos e roda as mesmas regras. Estrutura recomendada:

```
núcleo     simulação sem motor (passo fixo ou em fatias ≤ 1/120 s), fila de eventos, dados lidos de JSON
ponte      núcleo → estado/eventos para o motor; partículas (desenham quadradinhos)
apresent.  CharView (anim + arma), Fx (eventos → camadas), Câmera, HUD, Laboratório
dados      weapons.json (mecânica), vfx.json (apresentação), anims/*.json, art_manifest.json
```

O núcleo **nunca** importa o motor (teste-o sem janela). O cliente lê estado e eventos e **só desenha**.

## Pixel-perfeito

- Filtro de textura **nearest**; sem mipmaps; sem compressão com perda; sem pré-multiplicação de alfa; sem "fix alpha border".
- Transformações e vértices **arredondados** para pixel (`snap`), mas arredonde você mesmo: o snap é rede de segurança.
- Fonte bitmap/pixel, sem antialias, hinting nem posição de subpixel.
- **Renderize a cena em resolução baixa**, escolhida pelo tamanho do ator (altura nativa ≤ 16× a altura do ator: atores de
  16 px → 320×180; ver `composicao-e-legibilidade.md`), e amplie **só por inteiro** com nearest (janela 1920×1080 = ×6). Nada
  de janela com resolução livre, viewport fracionário ou câmera com zoom fracionário. `células = int(área / escala)` e centre
  com `floor()`: sobram bordas, nunca pixels esticados. Mouse: dividir pela escala para voltar ao espaço do mundo.
- **Câmera** presa ao pixel arredondado do herói (seguir com suavização faz tremer e atrasar); só o "olhar" da mira é suavizado
  e a posição final **sempre** passa por `round()` junto com o tremor. Limites do mapa trancam a câmera (ou centram, se o
  mapa for menor que a vista). Todas as posições de sprites e luzes usam `round()`.

## Resposta ao controle ("pesado", "com delay")

Meça antes de mexer (sonda: tecla → primeiro pixel do sprite):

- **Sem rampa de aceleração no herói**: velocidade cheia no passo da tecla, zero ao soltar. (Rampa em pixel inteiro dá
  40–50 ms até o primeiro pixel e frenagem que desliza.)
- **O passo da simulação acompanha o quadro**: fatias ≤ 1/120 s que somam `dt`; acumulador fixo deixa quadros parados em
  monitores de 144/180 Hz.
- **Entrada → passo → desenho no mesmo ciclo de quadro.**
- **Diagonal**: alinhe as frações de x e y para virarem de pixel juntos, e corrija a cada passo livre (nunca encostado em
  obstáculo, senão vibra).
- V-Sync desligado (opção para ligar), limite de FPS ≥ 2× a taxa do monitor, entrada sem acúmulo; não aplicar em modo sem janela.
- "Parece FPS baixo" raramente é o FPS: foram colisão que para o herói, câmera com atraso, velocidade fora de múltiplo de 60
  e ciclo de passos.

## Profundidade e sombras

- Entidades ordenadas por y (âncora = base do sprite). Camadas fixas: água < chão < decalques (pegadas, queimaduras) <
  paredes < entidades < efeitos `over` < fantasma de construção < `top` (acima da luz ambiente).
- **Sombra de contato obrigatória**: elipse sob o objeto, **centrada na borda inferior**. **Meça** a última linha opaca de
  cada sprite (Pillow: maior `y` com alfa > 0) antes de posicionar; sombra 3–4 px abaixo faz tudo "flutuar". A elipse **toca** a base.
  (`demo_combat.py: shadow()` mostra o princípio.)

## Iluminação

- Hora do dia = **cor ambiente multiplicativa** com mistura exponencial (`1 − exp(−2,5·dt)`); sem iluminação, o mundo fica branco.
- Luzes de ambiente (tochas, fogueira): limite ~14, as **mais próximas** da tela; energia `e · cintilação · (0,35+0,65·noite)`;
  sem sombras projetadas. Luzes de efeito: pool de ~10, reusa a mais antiga; energia `e·k^1,4·(0,2+0,8·noite)`.
- *Luz soma sobre a cor ambiente*: aprove olhando o **centro** da luz numa captura ampliada, de dia e de noite (energia alta
  estoura a chama e o herói). Luz quente mata cor fria: dê um `modulate` na camada da água em vez de redesenhar.
- **Nunca** use névoa/vinheta nem overlay de tela inteira com dither: vira grade regular de pontos. Atmosfera = tinta + luz + partículas.

## Shaders (só para o que o motor precisa fazer por pixel)

- **flash**: `mix(rgb, cor, amount)` com `amount` escolhido em 0 / 0,55 / 1 pelo script (nunca interpolado no tempo).
- **sway** (vento): deslocamento por **linha**, `floor((onda + rajada)·k + 0,5)` px, `k = ((1 − v − base)/(1 − base))²`;
  `t` é uniform vindo do script; célula fora da textura vira alfa 0.
- **contorno** de seleção (1 px): alargue o quadrado em 1 px no vértice só quando ligado, para a silhueta e o contorno
  nunca se separarem (em shader que também desloca por linha, ficam no mesmo shader).
- Nada de blur, dissolução com ruído suave, distorção sub-pixel ou lookup de gradiente.

## Partículas, sprites e pools

Partículas = um nó que guarda um vetor e desenha quadrados (`draw_rect`/sprite batch), 3 instâncias (chão, mundo, topo) com
os **mesmos** presets. `step(dt)` explícito. Eventos do núcleo chegam em lote por quadro; `Fx.play` os traduz; um dicionário de
regras (preset + acessibilidade + toggles) é lido a cada camada.

| Recurso | Limite sugerido | Ao estourar |
|---|---|---|
| Partículas | 2500 por camada | descarta as novas, `dropped++` |
| Sprites de efeito | ~96 | descarta o novo |
| Luzes de efeito | ~10 | reusa a mais antiga |
| Luzes de ambiente | ~14 | só as mais próximas dentro da tela |
| Vozes de áudio | ~24 | round-robin; ~35 ms de *throttle* por nome |
| Tremor simultâneo | 6 impulsos, 7 px | descarta o mais velho |

Aqueça ~2 s antes de medir (compilação de shaders, pools).

## Notas de Godot 4 (se for o seu caso)

- `rendering/textures/canvas_textures/default_texture_filter = 0`; `2d/snap/snap_2d_transforms_to_pixel` e `..._vertices_...` ligados;
  import com `compress/mode 0`, `mipmaps/generate false`, `process/fix_alpha_border false`, `process/premult_alpha false`.
- Tela: `SubViewportContainer` com `stretch=true`, `stretch_shrink` inteiro e `SubViewport` baixo; a janela deve ser múltiplo exato.
- `:=` com valor vindo de `Dictionary` quebra o parse (declare o tipo); `class_name` novo pede `godot --headless --import`;
  passe a cena explicitamente ao rodar scripts; `Performance.TIME_PROCESS` é o **pico** por segundo, use relógio real por quadro.
- `PointLight2D` é soma, não luz física: ajuste a energia à hora do dia. Com o renderer *compatibility*, escolha a textura da
  luz ao criá-la e segure a referência ao descartar a tela.
- Para gravar vídeo (`--write-movie`) o tempo é fixo (60 fps): não confie em `delta` medido nele. Sempre use `--quit-after`
  em scripts soltos, ou um erro de sintaxe deixa o processo rodando para sempre.
