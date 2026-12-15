# Cenário e props em pixel nativo (vista de cima)

Como fazer chão, árvores, pedras, paredes, água e enfeites que **leem bem**, deixam os atores em destaque e
aguentam milhares de objetos na tela, sem quebrar nenhuma regra da skill: pixel nativo, paleta fechada, nada de
ampliar, girar em ângulo livre, suavizar ou usar alfa parcial na arte. Os números abaixo são **pontos de partida**;
confira cada um numa captura do jogo.

## 1. Quando usar

Qualquer pedido que tenha um lugar: campo, floresta, cidade, masmorra, praia, arena, fazenda. Também quando o
jogo "parece vazio" ou "parece protótipo": quase sempre falta cenário, não personagem.

## 2. Regras de leitura

| Regra | Como |
|---|---|
| Chão × atores | chão **calmo e de contraste baixo**; atores, itens e perigos com contraste alto. Um chão movimentado compete com o herói |
| Contorno | tinta escura em atores e props; **tiles de chão sem contorno** |
| Luz | de cima e da esquerda em tudo: brilho no canto superior esquerdo, sombra embaixo e à direita |
| Parede | ocupa a célula inteira, em duas camadas: **tampa** (clara, em cima) e **face** (mais escura, embaixo). É a face que faz a parede "subir" |
| Densidade | árvore 32×48, pedra 24×24, objeto pequeno 16×16: tamanhos diferentes, **mesma densidade de pixel**, nunca escalados |
| Grade | toda folha tem largura e altura múltiplas de 8. Se o desenho tem 20 de altura, ponha as linhas vazias **no topo** (a base continua no chão) e some o mesmo valor ao deslocamento de desenho |
| Cor | escolha a cor de um bicho ou item **contra o chão onde ele vai estar**, iluminado como no jogo, não contra o fundo da folha de contato. Marrom em chão marrom some |

## 3. Chão

- **Variações de tile**: umas 5 lisas e 3 com um detalhe raro (pedrinha, tufo). Com 3 variações só, a repetição
  vira grade, principalmente no escuro.
- **Ruído determinístico e sem estado**: `noise(x, y, semente)` por hash inteiro. A mesma posição sempre dá o mesmo
  tile, em qualquer ordem de geração.
- **Manchas grandes** (terra mais clara, capim mais alto): ruído de valor lento (células de 20 a 30 px), limiar alto
  para ficarem **raras**, e a borda como uma faixa de **xadrez** de 1 a 2 px em vez de mistura de cor. Guarde o
  tom mais escuro da rampa para as sombras de contato: se o chão usa esse tom, a sombra some.
- **Transição de terreno** (grama → terra, areia → água rasa): 8 sobreposições por tipo (4 lados + 4 cantos),
  copiadas pixel a pixel sobre a célula vizinha. Borda irregular, nunca reta.
- **Enfeite sem função** (flor, tufo, folha, seixo): 16×16, 4 variantes cada, espalhados com espaçamento mínimo.
  Comece com pouco: enfeite demais é o defeito mais comum na primeira captura.
- **Nada de camada de tela inteira com dither** (névoa, poeira): uma matriz de Bayer de densidade baixa vira uma
  grade regular de pontos sobre o terreno. Atmosfera se faz com cor da hora, luz e partículas espalhadas.
- **Marca no chão** (pegada, capim amassado, queimadura) precisa contrastar com o chão de verdade. Um teste que só
  conta marcas não vê que elas são invisíveis: olhe a captura.

## 4. Props desenhados por código

Toda forma é **teste de pertinência**: para cada pixel, "pertence à forma?" → uma cor da paleta ou nada. Linhas por
Bresenham. Sem cobertura parcial nem alfa intermediário.

- **Copa de árvore por aglomerados**: espalhe alguns centros de maço de folhas dentro da silhueta; cada pixel
  pertence ao centro mais próximo e é sombreado pela normal **desse maço** (luz de cima/esquerda), escurecendo perto
  da borda do maço. Lê como folhagem; um disco sombreado inteiro lê como bola chapada.
- **Tronco** afunilado, com raiz alargada embaixo: lado esquerdo claro, direito escuro.
- **Estágios de dano** como quadros desenhados: 3 estágios (intacto, rachado, quase quebrando) × 2 aparências.
  O estado vem da regra do jogo; a arte só escolhe o quadro. Pedra racha com traço de tinta e um tom claro ao lado.
- **O que sobra**: árvore derrubada deixa toco e tronco caído; pedra deixa entulho. Isso é estado da regra (um
  objeto que respawna por perto não pode ressuscitar o tronco).
- **Queda de árvore sem girar a imagem**: nunca incline o sprite inteiro por cisalhamento de linhas: sai um recorte
  de papel, com a silhueta esticada e a copa sumindo de uma vez no fim. Monte cada quadro por partes: o **tronco** é
  uma barra grossa que gira em torno da base (cada pixel pergunta: a distância dele ao longo e ao lado do eixo cabe no
  tronco? a cor vem do lado, claro à esquerda), o **toco** fica no lugar, e a **copa**, que é quase redonda, **não
  gira**: muda de centro e achata, e os cachos de folha são redistribuídos em volta do novo centro (a luz segue vindo
  de cima/esquerda em cada cacho). Só a copa de pinheiro, que é um cone, tem o desenho dos cachos girado. A copa nunca
  afunda abaixo do chão. A tora deitada fica **apoiada** no chão, não enterrada. São 6 quadros de tombo (5° a 84°) numa
  célula mais larga, mais três de repouso: deitada com a copa, copa em xadrez, e só a tora com galhos quebrados (a
  copa nunca some de uma vez). O quadro acelera: `quadro = int(t^1.5 · 6)`. Termine num impacto (poeira, folhas, tremor).
  Cada quadro leva o toco junto, para a base ficar sempre na mesma linha.
- **Objetos pequenos** (graveto, cogumelo, moita com e sem frutas): 16×16, 2 a 4 aparências.
- **Ícone de item se julga na cena**: no chão, ao lado do que já existe. Uma carne redonda e vermelha com pontos
  claros lê como cogumelo; o que resolve é forma (mais larga que alta, osso saindo), não cor.

## 5. Paredes, pisos e encaixe automático

- **Conjunto de 47 peças (blob)**: a máscara dos 8 vizinhos escolhe a peça. Monte as 47 por código a partir de
  alguns pedaços desenhados (cantos, lados, miolo); não desenhe as 47 à mão.
- **Parede e piso precisam se distinguir de longe**: parede com tampa clara e textura forte, mais a face frontal
  **só quando não há parede ao sul**; piso com contraste baixo e linhas compridas. Na dúvida, teste os dois lado a
  lado numa captura reduzida.
- **Porta conta como parede** para a máscara dos vizinhos. Porta numa parede norte–sul precisa de quadros próprios
  vistos de cima, não do quadro de frente.
- **A prévia de construção mostra o encaixe** (calcule a máscara como se a peça já existisse).
- **Rocha que não quebra não pode parecer alvenaria**: blocos em fiadas leem como muro construído. Use pedras
  grandes e irregulares.

## 6. Água e margens

- **Grade dupla**: a peça de margem não fica no tile, e sim **no canto onde quatro tiles se encontram** (deslocada
  meio tile). Os quatro tiles dão uma máscara de 16 formas. Cantos arredondados (superelipse, expoente perto de
  1,4) e a ondulação da borda zerada nas pontas, para emendar. Margem desenhada no próprio tile lê como escada,
  mesmo com 47 peças.
- **Camadas**: barro da margem; água rasa recuada 2 px, com uma linha de espuma animada (4 quadros); água funda
  recuada mais 1 px, com borda em xadrez. Sob o barro, pinte o chão do vizinho.
- **Funda barra, rasa se anda**: a regra garante uma faixa rasa entre margem e fundo, para ninguém ficar preso.
  Fundo só em poça grande; em poucos tiles ele desenha um losango duro.
- **Pés na água sem arte nova**: recorte as 3–4 linhas de baixo do sprite, tire a sombra de contato e desenhe uma
  linha de espuma. Serve para todos os personagens e direções.
- **Sob luz quente, a água fria vira barro**: tinja a camada da água (mais azul) em vez de redesenhar.

## 7. Profundidade e ordem de desenho

- **Ordem por camada fixa**: água < chão < marcas no chão < paredes < **entidades ordenadas pela base** (y-sort) <
  efeitos acima do mundo < interface. A âncora de cada sprite é a linha da base, não o centro.
- **Sombra de contato**: meça a última linha opaca de cada sprite e encoste a elipse nela. Sombra posicionada pelo
  centro fica 3–4 px abaixo e faz tudo flutuar. O que vira mancha no chão (morto, poça) perde a sombra.
- **Copa que esconde quem está atrás**: quando o herói está atrás de uma árvore (base dela abaixo na tela e perto),
  a copa se dissolve em **xadrez** e o tronco continua sólido. A faixa que decide isso é **mais larga que o herói**
  (umas duas larguras dele), senão um alvo ao lado fica escondido sob a copa vizinha e o golpe parece bater no nada.
- **Telhado** de cômodo fechado: some ao entrar com uma dissolução em xadrez por blocos inteiros, e quem está ao
  norte fica atrás dele.

## 8. Vento e vida

- **Balanço por linhas inteiras**: cada fileira da copa desloca 0 ou 1 px conforme a altura; o tronco fica parado.
  Nunca rotação nem deformação suave.
- **Um material compartilhado com parâmetros por instância** (fase, intensidade, rajada): todas as árvores com o
  mesmo shader, cada uma com sua fase. Tudo balançando em sincronia lê como falso.
- **Vento global com rajada** que varia devagar; a amplitude vem da predefinição (sutil, equilibrado, cinematográfico).
- **Contorno de seleção no mesmo shader** que desloca o sprite, senão silhueta e contorno se separam.

## 9. Milhares de objetos

- **A regra guarda o mundo; a tela só desenha o perto**: a cada fração de segundo, peça à regra os objetos de um
  retângulo um pouco maior que a tela e crie nós só para eles. O resto não tem nó.
- **O streaming reage a "o mundo mudou", não só a "a câmera andou"**: senão um objeto recém-construído pode ficar
  invisível até o jogador se mexer.
- **Enfeites em blocos**: um nó por bloco de chão (ex. 256 px) que desenha todos os seus enfeites com comandos de
  desenho guardados (`draw_texture_rect_region` no Godot). Nenhum script por enfeite por quadro, e o motor pula o
  bloco fora da tela.
- **Meça** o tempo de quadro (média e pior) com o cenário cheio antes de dizer que está leve. Se os draw calls
  pesarem, junte as folhas num atlas.

## 10. Mapa gerado por semente

- **Mesma semente = mesmo mapa**, sempre. Teste: gere duas vezes e compare.
- **Traçado global, conteúdo por bloco**: terreno, zonas e caminhos saem no início (é barato); árvores, objetos e
  criaturas nascem por bloco quando o jogador chega perto. O conteúdo de um bloco é **função pura de semente +
  posição**. Teste: gerar os blocos em ordem inversa e comparar.
- **Desbaste por prioridade da posição** ("não ponha dois troncos colados"), nunca pela ordem de inserção: com
  blocos, a ordem muda conforme o caminho do jogador.
- **Defina todas as zonas antes de preencher**: abrir uma clareira depois de plantar deixa árvores dentro dela.
- **Caminhos que convidam a explorar**: uma clareira por região; uma árvore geradora ligando todas (tudo
  alcançável), algumas ligações extras (voltas) e ramais curtos sem saída até um lugar escondido (recompensa).
  Trilha é zona que proíbe árvore.
- **Densidade só se percebe com aberturas**: tirar uma fração dos objetos por igual mal aparece, porque as copas se
  sobrepõem. Um segundo ruído, mais lento, abrindo trechos do tamanho da tela, é o que se lê.
- **Repetição vista de cima vira grade**: um ruído largo no tamanho das salas ou clareiras desfaz o padrão. Olhe o
  mapa inteiro revelado, não só a tela.

## 11. O que sobra das ações

- **Teste repetindo**: uma árvore derrubada fica bonita; quarenta troncos no chão parecem itens, cobrem o mapa e
  impedem construir. Antes de entregar algo destrutível, faça 40 de uma vez e olhe o resultado.
- **O estado do que sobra mora na regra** (caído, limpo, colhido), não num temporizador da tela: nós criados e
  destruídos por proximidade perdem esse estado.

## 12. Verificar

- **Emenda**: repita cada tile 3×3 numa folha ampliada e procure a linha da emenda.
- **Captura no lugar real**: a cor do bicho, do item e da marca no chão se julga sobre o chão do jogo, iluminado.
- **Antes e depois na mesma posição, lado a lado**, para densidade, manchas e enfeites.
- **De longe**: reduza a captura (sem filtro) e veja se parede, piso, água e caminho ainda se separam.
- **Movimento**: vento e copa que dissolve só se julgam em GIF ou vídeo.
- **Desempenho**: tempo de quadro médio e pior com o cenário cheio, no pior lugar do mapa.
