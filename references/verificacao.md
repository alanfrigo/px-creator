# Verificação: provar que está bom, não só que compila

Regra: **só afirme o que viu e mediu**. Imagem parada esconde bug de movimento; vídeo esconde bug de pixel; número de uma
execução esconde travada intermitente. Use os três.

## O ciclo

```
1. build        python -I examples/build_all.py    gera a perspectiva escolhida, grava o manifesto e VALIDA
2. teste        python -I tests/test_validator.py  planta defeitos; todos precisam ser pegos
3. olhar parado python -I examples/peek.py / peek_sheet.py   folhas de contato ampliadas (só para revisão)
4. olhar andando python -I examples/demo_combat.py           GIF da cena inteira + comparação básico × polido
5. medir        orçamento de partículas/sprites/luzes e tempo de quadro (se mudou)
```

## 1. Validador automático (`pxkit/validate.py`)

- **Paleta**: sem cores duplicadas; toda cor opaca de toda imagem existe nela.
- **Imagem**: RGBA, **alfa só 0 ou 255**, grade de células inteira, quadro vazio (exceto folha de VFX), **orçamento de cor**
  por quadro (aviso > 8, erro > 10), **arte ampliada** (todo bloco 2×2 uniforme), **pés na linha certa** em personagem.
- **Movimento** (JSON de criatura com `anims[*].foot_slip`): pata apoiada que desliza mais de 1 px é erro; 1 px é aviso.
- **Manifesto**: todo arquivo em `assets/` precisa constar em `art_manifest.json` (PNG sem fonte = erro) e vice-versa.
- **Efeitos** (`vfx.json`): toda camada tem tipo conhecido; preset de partícula, folha de sprite e cor **existem**; presets com
  1–4 cores só da paleta e faixas válidas (`min ≤ max`); flash de tela `a ≤ 0,3`. *Um nome errado não dá erro no jogo: só não toca.*
- **Armas** (`weapons.json`): id único, `windup/active/recovery > 0` (aviso se antecipação < 0,05 s), animação existente e com as
  3 fases (aviso se não houver exatamente **um** quadro ativo), folha de rastro existente, `swing.<id>` e `impact.weapon.<id>` presentes.
- **Captura de tela** (`check_capture(png, escala)`): cada pixel nativo é um bloco N×N uniforme (pega bilinear e escala fracionária).

Estenda o validador a cada regra nova. **Um validador que não foi testado contra falha não prova nada**: acrescente o defeito
correspondente em `tests/test_validator.py` e veja-o ser pego (o teste também exige que o build limpo passe).

## 1b. Composição da tela (`pxkit/compose.py`)

O validador aprova cada sprite; `check_composition` aprova a **tela**: tamanho do ator para a resolução nativa, contraste de
claridade entre ator e chão, ruído do chão, efeito no pico contra o que está embaixo, área e contraste das marcas no chão, área da
HUD e centro livre, tamanho e contraste do texto. Entra a tela **em camadas** no tamanho nativo (como capturar: seção 8 de
`composicao-e-legibilidade.md`). `examples/composition_check.py` planta um defeito por regra e o teste de defeitos os exige.
Rode no quadro de pico, em cada estado de luz, em cada tipo de chão e na tela mais cheia.

## 2. Olhar parado (o que o validador não vê)

- `peek.py <anim> <arma> out.png 8`: uma linha por direção, arma incluída. **Olhe W/E e N**, não só S: é onde as articulações quebram.
- `peek_sheet.py <folha> out.png 4`: folha de VFX/arma sobre xadrez.
- **Meça em vez de achar**: onde fica a última linha opaca do sprite? Isso decide a sombra.
  ```python
  from PIL import Image
  a = Image.open(path).convert("RGBA").getchannel("A")
  bottom = max(y for y in range(a.height) for x in range(a.width) if a.getpixel((x, y)) > 0)
  ```
- Ampliações só para revisão (Pillow `NEAREST`); nenhuma entra no jogo. Julgue **cor e contraste no lugar onde a coisa vive**
  (chão iluminado, sob a tocha), não na folha de fundo neutro: ícone, bicho e marca no chão enganam fora do contexto.

## 3. Olhar em movimento (obrigatório)

`demo_combat.py` simula a cena a 50 fps (tempo exato de GIF), com hit-stop por ator, e grava:
`combat_polished.gif` e `combat_basic_vs_polished.gif` (esquerda sem feedback, direita completo).

Num motor real, grave uma sessão com entrada roteirizada ([segundos, comando, args…] chamando funções reais do núcleo, sem
caminho especial), imprima os **eventos** (`swing/impact/parry...` com tempo) e **leia a sequência**: o golpe sincroniza com a
faísca? o hit-stop é perceptível? a luz some rápido? o personagem fica parado durante o freeze? algo atravessa o cenário? O vídeo
sozinho engana: a demo pode mostrar outra coisa (um inimigo interrompe a habilidade; a "carne" no espeto era um cogumelo). Confira
**o que** está na tela e no inventário, não só se o roteiro rodou. Roteiro que depende da taxa de quadros não é determinístico: use passo fixo.

## 4. GIFs (`pxkit/preview.py: save_gif`)

- Paleta montada com **cada cor distinta de todos os quadros** (pixel art tem poucas); a mediana corta a cor rara (o âmbar da chama
  vira marrom). Sem dither, ampliação nearest. Confira o GIF, não os PNGs.
- **O recorte acompanha a ação**: confira o 1º, o do meio e o último quadro (herói cortado, baú ausente, câmera travada na borda do mapa).
- Curto (1–2 s) em laço, 15–25 fps no jogo; ≤ ~4 MB. Para mostrar um número (barra), cole o recorte da HUD real embaixo do recorte do mundo.
- Gere páginas de comparação (básico × polido) como material de aprovação.

## 5. Medição de desempenho

Cenários (ambiente, mundo, construção, combate, pior caso) em zoom 2/3/4, **V-Sync desligado**, aquecimento de 2 s, tempo de quadro por
**relógio real**: FPS médio, p50/p95/p99, máximo e contagens > 16,7/33 ms. Orçamentos, nesta ordem: partículas por camada, sprites de
efeito, luzes, vozes de áudio, chamadas de desenho.

**Limites que devem constar no relatório**: uma máquina só (e se ela está bem acima do jogador médio); nada medido em hardware fraco;
travadas raras só aparecem repetindo (≈1 em 4–6 execuções); uma execução não prova nada; compare com projeto de controle e outro
renderizador antes de culpar o código; anote a arma/estado ativo durante a travada; hipótese é hipótese.

## 6. O que a máquina não prova

- **Som**: sintetizado e validado por forma de onda não foi ouvido. Peça escuta humana.
- **Sensação de jogo** (entrada, latência, peso): só um humano com o jogo na mão julga. Entregue com um jeito de rodar e uma lista do que avaliar.
- **Hardware fraco**: diga que não foi medido.
- **Os números de timing/tremor/partículas são propostas.** Escreva na entrega o que não foi verificado em vez de omitir.
