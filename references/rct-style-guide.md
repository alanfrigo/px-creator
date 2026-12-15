# Direção de arte para um parque isométrico 2:1

**Meta:** a 1×, distinguir o que se visita, por onde se entra e o que se move, mesmo sem ler uma placa. Para pedir uma peça, use o [modelo de pedido](prompt-assets.md). Para a implementação, consulte a [referência de geometria](iso-rct.md).

## Originalidade

Crie nome genérico, silhueta, proporções, decoração e combinação de cores próprios. Estude princípios, não desenhos. Não baixe, guarde, trace, amostre cores nem incorpore imagens de outros jogos. Não reproduza atrações específicas, sprites, personagens, mascotes, placas, marcas, logotipos ou interfaces existentes. Sem texto de marcas ou jogos na arte. Para uma loja, desenhe primeiro o volume e a abertura de serviço; escolha depois um símbolo geométrico original para o produto.

## Referências e limites da comparação

**Verificado** indica o que a fonte diz ou o código faz. **Leitura** é inferência de composição; **meta** é decisão para este kit, não medida histórica.

| Verificado | Leitura para o parque |
|---|---|
| No [jogo de 1999](https://atari.com/pages/rollercoaster-tycoon), a maioria dos gráficos veio de modelos 3D pré-renderizados na escala de jogo, segundo [Chris Sawyer](https://chrissawyergames.com/feature3.htm). Na [entrevista ao Atari Club](https://medium.com/atari-club/interview-with-rollercoaster-tycoons-creator-chris-sawyer-684a0efb0f13), Sawyer descreve os testes de Simon Foster com modelagem e renderização, a luz consistente e os sucessivos ajustes. A [FAQ de produção](https://www.chrissawyergames.com/faq3.htm) cita também ferramentas de pintura. | Modele uma vez, renderize todas as vistas e corrija o modelo olhando o resultado pequeno. Não presuma retoque manual de cada pixel nem uma direção histórica exata da luz. |
| [Car Park Capital na Steam](https://store.steampowered.com/app/3031880/Car_Park_Capital/) propõe converter bairros em estacionamentos com tráfego simulado e construção em altura. Entre as etiquetas dos usuários: `Isometric`, `Pixel Graphics`, `Management`, `Retro`. [Hilko Janssen](https://en.gamespark.jp/article/2026/12/06/3037.html) cita a influência visual dos dois primeiros RollerCoaster Tycoon. | Pelas [descrições das capturas oficiais](https://colouredstaticpress.com/car-park-capital-indie-spotlight/), veículos e painéis disputam espaço com grandes superfícies e estruturas de vários andares. A [sequência de construção da Rock Paper Shotgun](https://www.rockpapershotgun.com/car-park-capitals-cities-are-utopias-of-public-transport-networks-and-green-living-or-they-were-before-i-got-done-with-them) separa parque, asfalto, vagas e lote pronto. Transponha essa hierarquia: piso contínuo, unidades repetidas legíveis, uma estrutura alta como referência. Não deduza paleta nem dimensões dessas imagens. |
| [Parkitect](https://store.steampowered.com/app/453090/Parkitect/) distingue o fluxo de abastecimento das lojas e as áreas de funcionários da experiência dos visitantes. | Deixe óbvia a fachada pública; simplifique fundos e laterais sem repetir o balcão nas quatro faces. |
| No OpenTTD, [`TILE_SIZE` vale 16](https://github.com/OpenTTD/OpenTTD/blob/master/src/tile_type.h) e [`RemapCoords`](https://github.com/OpenTTD/OpenTTD/blob/master/src/landscape.h) usa `2*(y-x)` e `x+y-z` antes do fator de zoom. | A diagonal no chão também é 2:1, mas a unidade de mundo não é a nossa. Compare o ritmo dos degraus, não transfira coordenadas. |
| O [tutorial de Roman Gurbanov](https://pixelart.school/learn/isometric-pixel-art) constrói a caixa em passos 2:1 e separa faces, luz e brilho de aresta. [Skeddles](https://lospec.com/articles/pixel-art-outlines-part-2-using-color) compara contornos coloridos em fundos diferentes; [Derek Yu](https://www.derekyu.com/makegames/pixelart.html#dithering) explica a alternância de dois tons. | Resolva primeiro os planos grandes. Use contorno para separar do fundo e textura só onde acrescentar informação. |

## Grade e escala

**Verificado — OpenRCT2.** [`Translate3DTo2DWithZ`](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/interface/Viewport.cpp) gira o ponto e calcula `(y-x, ((x+y) >> 1)-z)`. Os [passos de mundo](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/world/MapLimits.h) são 32 em XY, 8 em Z e 16 para um desnível de terreno.

**Kit.** [`to_screen`](../kit/pxkit/iso.py) usa divisão por 2, preservando frações: `(y-x, (x+y)/2-z)` após a rotação. Em vista 0, um tile em +x desloca `(-32,+16)` px; em +y, `(+32,+16)` px. O quadrado de **32×32 unidades de mundo (u)** projeta um losango de **64×32 px**. Cada +1 u em z sobe 1 px; `Z_STEP=8`, `LAND_STEP=16`. No piso plano, as larguras ocupadas são `2, 6, 10, …, 62, 62, …, 6, 2` px; confira os [testes de projeção e cobertura](../kit/tests/test_iso.py).

**Metas de escala**, calibradas nos [modelos de `iso_park.py`](../kit/examples/iso_park.py). `footprint` é a reserva no mapa em tiles; a geometria pode ocupar menos. A altura declarada em [`Model`](../kit/pxkit/iso.py) serve ao enquadramento, não à colisão.

| Peça de referência | Reserva | Medidas de desenho em u | Como conferir |
|---|---|---|---|
| Visitante (`guest`) | 1×1 | 32×32 de base lógica; corpo central de ~9 de largura com braços; altura de referência 25 | Pés em z=0, centro em (16,16); distinguir cabeça, camisa e pernas. |
| Porta (`toilets`) | parte da fachada | largura 6, altura alvo ~14; o exemplo pinta até `z < 13` | Porta simbólica, menor que o visitante. Para mostrar passagem real, deixe vão livre de pelo menos 25 ou oculte a transição. |
| Árvore e pinheiro (`tree`, `pine`) | 1×1 | copa principal com diâmetro 22 na árvore; topo em 41 e 53, respectivamente; alturas declaradas 46 e 54 | Diferenciar copa arredondada e ponta mesmo sem cor. |
| Barraca (`stall`) | 1×1 | corpo 22×22×18; toldo 26×26; conjunto até z=37, altura declarada 38 | Vão escuro de 14×7 sob o toldo, visível de frente. |
| Atração pequena (`carousel`) | 2×2 | base lógica 64×64; plataforma de diâmetro 54; cobertura até z=48; ornamento até z=51 | Para uma peça nova, reserve altura para o ponto mais alto de todo o ciclo, inclusive o ornamento. |

## Luz, contorno e cor

**Kit — [renderizador](../kit/pxkit/iso.py) e [testes das faces](../kit/tests/test_iso.py).** A luz fica acima e à esquerda da câmera. Com normal unitária na vista, o tom de referência é `5 − (2nx + ny + 3nz)`. Sem deslocamento de material, use **topo 2, esquerda (+x da vista) 3, direita (+y da vista) 4**. O material recebe ponto e normal no modelo e o tom já calculado na vista. Faça a janela girar com a parede, não com a luz.

- **Contorno:** em objetos, `outline=True` escurece em dois níveis o pixel com vizinho transparente nas quatro direções cardeais, dentro da própria rampa. A borda superior sobre a lateral da mesma peça clareia um nível antes do contorno. Para terreno contínuo, use `tile(paint)` ou `outline=False` como nos [blocos e rampas](../kit/examples/iso_park.py). Não desenhe uma moldura preta em cada parte.
- **Textura:** o [renderizador](../kit/pxkit/iso.py) já alterna tons em parte das curvas de `Cylinder` e `Ellipsoid`. Meta: nenhum xadrez extra em rostos, portas ou faixas finas. Em terra ou folhas, comece com uma variação de um tom em até 10% das células de textura, usando `h` com semente fixa e coordenadas do modelo. Não sorteie ruído por quadro.
- **Paleta:** escolha na [paleta local](../kit/data/palette.json) rampas de seis tons, de 1 (claro) a 6 (escuro). Terreno: `turf`, `soil`, `tar`, `lake`; estrutura e vegetação: `wood`, `foliage`, `cream`, `iron`, `snow`; acentos: `red`, `blue`, `yellow`, `pink`, `purple`, `orange`, `teal`. Meta: 3–4 tons principais por material; reserve extremos para brilho, recorte e contato.
- **Remapeamento:** o [OpenRCT2 usa blocos de 12 entradas](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/Drawing.Sprite.cpp). Aqui [`scheme("red", "teal")`](../kit/pxkit/iso.py) troca `red1…red6` por `teal1…teal6` em toda a folha. Isole a cor personalizável: se o telhado muda, não use a mesma rampa em um fruto que deve continuar vermelho. Não remapeie `skin`, que tem [três tons](../kit/data/palette.json).
- **Metas de saturação e brilho:** para o meio-tom de uma estrutura neutra, busque HSV `S ≤ 25%` e `V = 45–80%`; para o acento principal, `S ≥ 65%` e `V ≥ 75%`. Cálculo a partir da [paleta do kit](../kit/data/palette.json): `V = 100 × máximo RGB / 255`, `S = 100 × (máximo − mínimo) / máximo` para máximo positivo. `tar3` dá ~20%/56% e `red3` ~88%/88%. São alvos de seleção, não filtros: não altere RGB para alcançá-los. Reserve o brilho fixo de [`glow`](../kit/pxkit/iso.py) para fontes de luz.
- **Entrega:** RGBA, alfa 0 ou 255, só RGB da paleta nos pixels visíveis. O [validador](../kit/pxkit/validate.py) conta por **célula** de `kind: "iso"`: aviso acima de 24 cores, erro acima de 32. Meta mais estrita desta coleção: **até 24 RGB opacos distintos na união da folha inteira**, contando quadros e vistas.

## Movimento e integração no motor

**Referência técnica.** O OpenRCT2 guarda `width`, `height`, `xOffset` e `yOffset` por [imagem G1](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/G1Element.h). Na [animação de paleta](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/Palette.cpp), atualiza grupos de cinco entradas para ondas e cinco para reflexos, a partir dos [índices 230 e 235](https://github.com/OpenRCT2/OpenRCT2/blob/develop/src/openrct2/drawing/PaletteIndex.h). Esses comprimentos não são contagens de quadros do kit.

**Kit — [folhas](../kit/pxkit/iso.py), [exemplos e cena](../kit/examples/iso_park.py), [teste de ciclo](../kit/tests/test_iso.py).**

1. Use 1 quadro para peça estática, 4 para caminhada ou água e 8 como ponto de partida para movimento mecânico. A água local troca linhas RGBA; não altere a paleta global. As 16 linhas de `tile_path` são máscaras de vizinhança, não animação.
2. Exporte `0…N−1`. Gere também `N` no teste: deve ser idêntico a `0` em cada vista, sem linha final duplicada. Exija mudança visível em outro quadro e confira o salto de `N−1` para `0`. Para uma roda com módulos repetidos, só encerre o ciclo quando forma, cor e fase vertical coincidirem.
3. Use 4 vistas para peça assimétrica e 1 apenas se a rotação não mudar a leitura nem as conexões. Mantenha `w`, `d` e `height` fixos durante todo o ciclo. `sheet(frames[0], rotations, frames=frames, remap=remap)` devolve `(imagem, cell, origin)`; cada linha é um quadro, cada coluna uma vista. A folha mede `(cell[0] × rotations, cell[1] × N)` em pixels.
4. No [manifesto `iso.json`](../kit/examples/iso_park.py), leia `cell`, `origin`, `rotations`, `frames` e `footprint`. `origin` é o deslocamento em pixels, dentro da célula, até o canto traseiro da base na vista. Piso plano: `(32,0)`. Não centralize pela caixa de pixels opacos nem recorte cada quadro separadamente.
5. Para uma base já orientada no mapa, em tiles, calcule `cx, cy = footprint_corner(i, j, fw, fd, cam)`; `sx, sy = to_screen(cx, cy, z)` **sem girar de novo**. Desenhe na posição da câmera mais `(sx−ox, sy−oy)`, com `(ox,oy) = origin`; coluna `(orient + cam) % rotations`. Se a orientação da peça retangular trocar os eixos, troque antes as dimensões locais para obter `fw, fd`. Pinte o chão primeiro; a [cena de exemplo](../kit/examples/iso_park.py) ordena objetos por soma das coordenadas do centro na vista, depois por z. Teste oclusões nas quatro câmeras.

## Faça / evite — revisão a 1×

Metas de aprovação, usando [grama, piso, visitantes e cena](../kit/examples/iso_park.py) como gabarito:

| Faça | Evite |
|---|---|
| Compare a silhueta sem cor lado a lado com duas peças da mesma classe. Exija uma diferença de forma reconhecível. | Depender só de um remapeamento para identificar produtos diferentes. |
| Veja a peça sobre grama e calçada; em cada vista frontal, encontre o balcão ou a entrada sem ampliar. | Fundir vão, parede e toldo num único tom ou esconder o acesso atrás de um poste. |
| Monte uma grade 3×3 para pisos e conectores. Confira cada junta e gire a câmera quatro vezes. | Filete transparente, linha dupla ou degrau de 1 px no encontro. |
| Passe dois ciclos a 1×; procure pés que deslizam, bases que saltam e detalhes que piscam. Amplie 3× por vizinho mais próximo só para localizar o defeito. | Aprovar só pela ampliação, suavizar pixels ou mover a origem para compensar um quadro. |

## Diagnóstico do conjunto atual

**Observação visual e propostas, em ordem de prioridade.** Recorte: [cena demonstrativa de `iso_park.py`](../kit/examples/iso_park.py), quadro 0, não o catálogo inteiro. Para reproduzir na raiz, use uma pasta de saída nova, pois o [exemplo reutiliza `iso.json` existente](../kit/examples/iso_park.py):

```sh
cd kit && /tmp/pxvenv/bin/python -I examples/iso_park.py /tmp/orca-px/research
```

Leitura dos cinco PNGs na escala nativa: `iso_park.png` reduzido por 3 e `iso_park_cam0.png` a `iso_park_cam3.png` por 2, sem interpolação.

1. **Desobstruir a circulação.** Na câmera 3, a cobertura do carrossel esconde quase todo o visitante de vermelho atrás dela; na 1, a ponta do pinheiro cobre a frente da barraca amarela. Na [disposição da cena](../kit/examples/iso_park.py), afaste os volumes altos da passagem ou troque o pinheiro por vegetação baixa. Confira se cabeça e camisa ficam visíveis no trecho crítico.
2. **Diferenciar as lojas.** Em 0 e 3, os fundos lisos e os toldos quase iguais das [três barracas](../kit/examples/iso_park.py) deixam a cor como pista dominante. Para produtos distintos, varie a linha do telhado e use um volume identificador acima da cobertura. Preserve a janela apenas no lado de serviço. Teste em tons de cinza.
3. **Separar passageiros, hastes e plataforma.** Nas vistas 0 e 2 do [carrossel](../kit/examples/iso_park.py), os pequenos volumes claros se confundem com o mastro e a madeira sob a saia. Escureça a faixa interna da plataforma em um tom e alongue o perfil das montarias. Confira os oito quadros antes de aumentar o detalhe.
4. **Integrar o lago.** Nas câmeras 0 e 2, o [lago de quatro tiles](../kit/examples/iso_park.py) termina em cortes retos contra a grama e repete as mesmas cristas. Use margem de 1–2 px só nas bordas sem água vizinha e varie a fase por coordenada contínua, preservando a junta central nos quatro quadros.
5. **Reduzir o ruído do gramado.** Nas áreas livres das câmeras 0 e 1, a [grama](../kit/examples/iso_park.py) repete pontos claros e escuros de alto contraste. Reduza pela metade a frequência de pontos isolados antes de mexer nas touceiras; compare a leitura dos pés e dos bancos sobre os dois fundos.
