# Isométrico no estilo Roller Coaster Tycoon

Como o kit gera tiles e objetos 2:1 no padrão do RCT, o que veio de fonte primária e o que é escolha do kit.
Código em `kit/pxkit/iso.py`; exemplo completo em `kit/examples/iso_park.py`; invariantes em `kit/tests/test_iso.py`.

## O que foi confirmado no código do OpenRCT2

A reimplementação aberta do RCT2 é a fonte mais confiável sobre a geometria. Nenhum gráfico do jogo foi copiado:
só números de projeção e o formato dos metadados.

| Fato | Valor | Fonte |
|---|---|---|
| Projeção | `screen = (y - x, ((x + y) >> 1) - z)` | `Translate3DTo2DWithZ`, [`src/openrct2/interface/Viewport.cpp`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/interface/Viewport.cpp) |
| Lado do tile | 32 unidades de mundo (`kCoordsXYStep`); pela projeção acima, isso dá um losango de 64×32 px (conta do kit) | [`src/openrct2/world/MapLimits.h`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/world/MapLimits.h) |
| Altura | `kCoordsZStep = 8`, degrau de terreno `kLandHeightStep = 16` (1 unidade de z = 1 px) | idem |
| Rotação de câmera | 4 vistas; `rotate(1)` = `(y, -x)`, `rotate(2)` = `(-x, -y)`, `rotate(3)` = `(-y, x)` | `CoordsXY::rotate`, [`src/openrct2/world/Location.hpp`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/world/Location.hpp) |
| Metadado de sprite | `width`, `height`, `xOffset`, `yOffset` por imagem | `G1Element`, [`src/openrct2/drawing/G1Element.h`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/G1Element.h) |
| Recolorir | rampas de remapeamento de 12 entradas | [`src/openrct2/drawing/Drawing.Sprite.cpp`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/Drawing.Sprite.cpp) |

Não foi confirmado: altura exata dos visitantes e das árvores, direção oficial da luz, se os sprites originais
nasceram de render 3D e faixas exatas de ciclo de paleta da água. Tudo isso é **escolha do kit**, descrita abaixo.

## Como o kit desenha

1. **Modelo em unidades de mundo**: caixas (`Box`), elipsoides (`Ellipsoid`), cilindros verticais (`Cylinder`) e
   sólidos convexos (`ramp`, `gable`, `pyramid`), num footprint de 32×32 por tile (ou N×M tiles).
2. **Um raio por pixel** na direção da câmera (1, 1, 1), com teste de profundidade por pixel. Peças sobrepostas
   não precisam de ordenação, e nenhum pixel nasce de escala, rotação livre ou mistura.
3. **Sombreamento pela normal vista pela câmera**: `tom = 5 − (2nx + ny + 3nz)`, o que dá topo 2, esquerda 3,
   direita 4 numa rampa de 6, e valores intermediários para rampas e telhados. A luz fica parada enquanto o objeto
   gira: é o que deixa as 4 vistas coerentes no mapa. Superfícies curvas usam xadrez entre faixas (sem gradiente).
4. **Material avaliado no espaço do modelo**: listras, janelas e placas giram junto com o objeto. Material
   pode devolver `None` para abrir buracos (franja recortada do toldo).
5. **Contorno seletivo**: silhueta 2 tons mais escura na própria rampa (não preto). Tiles e blocos de terreno
   ficam sem contorno, para emendar.
6. **Brilho de aresta**: topo de uma caixa sobre a face lateral dela ganha 1 tom mais claro.
7. **Esquemas de cor**: rampas de 6 tons com o mesmo comprimento (`red`, `blue`, `yellow`...). Trocar esquema é
   troca de nome (`scheme("red", "blue")`), como o remapeamento do RCT, sem redesenhar.

Tiles planos usam o teste de pertinência `0 <= x, y < 32` no centro do pixel. Resultado: linhas de 2, 6, 10... 62
pixels (degrau 2:1 exato) e tiles vizinhos cobrem o plano sem buraco nem sobreposição. O teste
`test_tiles_cover_plane_without_gaps_or_overlaps` prova isso.

## Saída para o motor

`build_all.py --iso` grava `out/iso/assets/iso/*.png` e `iso.json`. Cada folha: colunas = vistas (0..3), linhas = quadros.
`origin` é o pixel onde cai o canto de trás do footprint (mundo 0,0,0). O motor desenha o sprite em
`to_screen(i*32, j*32, z) - origin` e ordena objetos por `i + j` (depois `z`), com o chão antes de tudo.
A água anima trocando de linha (4 quadros), equivalente offline do ciclo de paleta.

O validador trata `kind: "iso"` com orçamento de cor próprio (aviso acima de 24, erro acima de 32): um objeto
isométrico combina 3 a 5 rampas, e o limite de 8 a 10 cores dos sprites 16×16 não se aplica. `origin` é obrigatório.

## Conjunto atual (`examples/iso_park.py`)

Grama, caminho com meio-fio em 16 máscaras de vizinhança (a máscara gira com a câmera), água em 4 quadros, bloco de
terreno, rampa de um degrau, barraca em 3 esquemas de cor, banheiro com telhado de duas águas, árvore, pinheiro,
cerca, banco, poste com luz própria, carrossel 2×2 em 8 quadros (o laço fecha: o quadro 8 é igual ao 0) e
visitantes em 4 quadros de caminhada e 3 cores. Na cena, objetos são desenhados em ordem de `x + y` do centro na
vista (depois `z`); `footprint_corner` acha o canto de trás de um footprint em cada câmera.
Pacotes extras, cada um com `catalogue()` (e `ground()` para tiles planos) e um teste próprio, somados por
`build_iso` via `PACKS` (nome repetido aborta o build; folhas cujas linhas são variantes, não quadros, saem com
`"rows": "variants"` no `iso.json`):
| Pacote | Conteúdo |
|---|---|
| `iso_terrain.py` | terreno com cantos independentes (16 máscaras) e diagonais íngremes, penhascos, margem de água, calçada clara, filas com grade, rampas e escadas |
| `iso_rides.py` | trilho de montanha-russa por peça (reta, subida, transições, curva, estação, corrente) em 4 cores, carrinho, roda-gigante, barco pendular, xícaras, torre de queda, guaritas |
| `iso_scenery.py` | 8 lojas com objeto-símbolo no telhado, portal de entrada, fontes animadas, canteiros, cercas vivas, mobiliário; visitantes sentados, comendo, com balão, acenando (6 cores) e funcionários |
| `iso_parking.py` | ruas e calçadas em 16 máscaras, vagas, faixa de pedestre; 5 veículos em 7 cores, cancela animada, garagem |
`examples/gallery.py` junta tudo em `out/gallery.html` (um card por modelo, esquemas lado a lado) e falha se algum
asset do `iso.json` ficar sem imagem. Regras de estilo e escala: `rct-style-guide.md`; modelo de pedido: `prompt-assets.md`.

## Plano de evolução

1. **Terreno com cantos independentes** (cada canto sobe um degrau) e faces de borda.
2. **Filas de espera e escadas**; paredes por borda e objetos de 1/4 de tile.
3. **Visitantes com mais ações** (sentar, comer, apontar) e direções diagonais.
4. **Montanha-russa**: trilho por segmentos (reta, curva, subida) e carrinho com rotações finas (o OpenRCT2 usa
   32 passos de giro por padrão nos veículos, `CarEntry.h`).
5. **Exportação para motor**: atlas único + JSON compatível com Godot/Unity e teste de ordenação de profundidade
   para objetos maiores que 1 tile.
