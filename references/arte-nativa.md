# Arte nativa: como cada pixel nasce

Kit: `kit/pxkit/px.py`, `draw.py`, `palette.py`, `validate.py`.

## Princípio

A fonte de cada asset é **texto ou código**, nunca um PNG pintado:

- Desenho à mão → `.px` (1 caractere = 1 pixel), em `kit/art/`.
- Arte derivada/gerada → script que decide pixel a pixel (`putpixel`, Bresenham, teste de pertinência) e grava o PNG.
- O PNG é saída. O validador recusa PNG que não consta em `art_manifest.json` (bloqueia imagem trazida de fora).

A única ampliação permitida é a de **pré-visualização** (folha de contato, GIF), inteira e *nearest*, gravada fora dos assets.

## Formato `.px`

```
# comentário
size: 16x16            tamanho de UM quadro
legend:
  K = ink              um símbolo por cor da paleta; '.' é transparente
frame: idle            nome do quadro
................       exatamente <altura> linhas de exatamente <largura> caracteres
```

`parse_px` recusa linha de largura errada, quadro de altura errada, símbolo fora da legenda e cor fora da paleta.
A legenda é **por arquivo**: o mesmo símbolo pode ser outra cor em outro arquivo; confira antes de copiar um desenho.
Dois símbolos podem apontar para a mesma cor (útil para reduzir o orçamento sem reescrever o desenho).

## Paleta

- Uma só, em `kit/data/palette.json`, organizada em **rampas** (claro→escuro): `stone1..4`, `earth1..4`, `leaf1..4`...
  Rampa dá realce e sombra sem gradiente: use degraus, nunca mistura.
- **4–8 cores por quadro** (aviso acima de 8, erro acima de 10). Partícula: no máximo 4 cores por preset.
- `write_gpl` exporta a paleta para Aseprite/GIMP: quem desenha à mão usa as mesmas cores.
- Troque a paleta inteira por uma sua; nada no código depende dos nomes de exemplo, só os `.px`, os JSON e as receitas
  citam nomes (o validador acusa os que sumirem).

## Regras de desenho

| Regra | Valor |
|---|---|
| Perspectiva | de cima em três-quartos; escolha uma e não misture |
| Luz | de cima e da esquerda: brilho no canto superior esquerdo, sombra para baixo |
| Contorno | escuro (`ink`) em atores e props; chão sem contorno |
| Pés/base | atores terminam numa linha fixa do quadro (aqui, a 14 de 16); a sombra de contato depende disso |
| Chão × atores | chão calmo e escuro; atores e itens com mais contraste |
| Objetos grandes | 32×48, 48×48...: **na mesma densidade**, nunca um desenho pequeno esticado |

## Gerar arte por código sem trair o pixel

*Geometria só como teste de pertinência.* (`pxkit/draw.py`, `pxkit/vfxart.py`)

- Discos, anéis, arcos, manchas: para cada pixel do canvas pergunte "pertence à forma?" → uma cor da paleta ou nada.
  Sem cobertura parcial, sem alfa intermediário.
- Linhas: Bresenham inteiro (`line_points`). Braços e raios são 1 px com um pixel de sombra ao lado.
- Anel em perspectiva: raio vertical menor (`ry_scale≈0.8`); transparência vira **xadrez** (`dither=True`).
- Quadros derivados da arte-fonte usam **só**: copiar pixels, trocar cor por nome (`remap_colors`), deslocar linhas em
  inteiros (balanço de planta), girar 90° (`turn90`) e espelhar exatamente (`mirror`). Nunca reamostrar.
- Variantes de personagem por `remap` (esqueleto → cavaleiro: osso vira aço) em vez de redesenhar.
- Autotile: máscaras de vizinhança montadas por código a partir de pedaços autorais; transição de terreno por
  sobreposições (4 lados + 4 diagonais) copiadas pixel a pixel.

## O que o validador confere (`kit/pxkit/validate.py`)

RGBA; **alfa só 0/255**; toda cor opaca na paleta; orçamento de cor por quadro; grade de células inteira; quadro vazio;
**arte ampliada** (erro se todo bloco 2×2 alinhado for uniforme); **pés na linha certa** em personagem; PNG sem entrada
no manifesto; e os JSON de dados (ver `verificacao.md`). Para capturas de tela do jogo: `check_capture(png, escala)`
exige que cada pixel nativo seja um bloco N×N uniforme (pega filtro bilinear e escala fracionária).

Limites: pega ampliação limpa, não redução de pintura grande (quem impede isso é "PNG sem fonte"). Leitura,
silhueta e coerência continuam sendo julgamento humano.
