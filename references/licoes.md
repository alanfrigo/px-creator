# Lições aprendidas (sintoma → causa → regra)

Quase tudo aqui só aparece em movimento ou em jogo real. Leia antes de começar.

## Animação e combate
- **Arma errada por um quadro** ao trocar e atacar: a arma na mão vinha da *equipada*, a animação da *do ataque*. Derive tudo da arma do ataque em curso.
- **Hit-stop que não congela o ciclo**: o corpo "anda" parado. `anim_dt = 0` enquanto `freeze > 0` para **todo** relógio local.
- **Hit-stop global** parece travada: só atacante e alvo param.
- **E espelhado ≠ desenhado**: mão e luz trocam de lado. Documente, ou desenhe E à mão; confira posição/orientação da arma além da imagem.
- **Braço macarrão**: limite de 5 px e mova o ombro, não o braço. **Luva abaixo dos pés** é pose errada, não tolerância do validador.
- **Idle de relógio**: durações iguais parecem metrônomo; use durações desiguais.
- **Golpe rápido demais lê como tremor** (< ~0,3 s no total) e a antecipação some (< 3 quadros a 60 fps). Desacelere pelos 3 números do JSON.
- **Um clique dispara duas vezes**: re-armar o buffer de ataque a cada quadro com o botão apertado. Separe `press` (borda, uma vez) de `hold` (estado, repete). Reproduza contando disparos de cliques de 3 a 15 quadros.
- **Mira e direção de andar escrevendo no mesmo campo**: o herói sempre olha para onde anda. Estrafe é opção do núcleo.
- **Movimento que atravessa corpos** (rolamento, salto) precisa ser isento da separação suave entre corpos, senão para no meio; escreva o teste de distância percorrida antes da apresentação.
- **Escudo de 2 px de lado e atrás do corpo em L/E = escudo invisível**: item da mão esquerda à frente do corpo em todas as direções exceto N.
- **Pata apoiada patinando**: o corpo andava de forma contínua enquanto a pose ficava parada. Prenda o avanço à pose (`adv`):
  o corpo anda quando a pose começa, e a pata no chão recua o mesmo tanto na célula. O validador mede (`foot_slip`).
- **Quadrúpede que desliza com duas poses**: corrida precisa de apoio, empurrão e voo (galope em 6 poses no exemplo).
- **Perna de 1–2 px na cor do pelo some em chão claro**: um degrau mais escuro na perna e pata em tinta.

## Mundo, sombras e atmosfera
- **Sombra flutuando**: posicionada pelo centro do sprite. **Meça a borda inferior** e centre a sombra nela.
- **Dithering de tela inteira vira grade de pontos**: nada de névoa com Bayer; use tinta + luz + partículas.
- **Luz de efeito invisível de dia / estourada de noite**: luz soma sobre o ambiente; module a energia pela noite e aprove olhando o centro ampliado.
- **Flash de tela cansa**: alfa ≤ 0,3 em degraus e uma chave para zerar.
- **Balanço de planta em uníssono**: fase própria por instância, rajada global lenta.
- **Escuro decide a cor**: marrom em chão marrom e verde escuro sob tocha somem; duas cores de minério viram a mesma sob luz quente, só **formas** diferentes as separam; luz quente mata cor fria.
- **Chão repetido aparece no escuro** (grade sob a tocha): variações lisas em maioria, detalhe raro.
- **Marca no chão precisa contrastar com o chão**, e um teste que só conta marcas não vê isso.
- **Elipse achatada calculada vira caixa** quando tem poucos pixels: desenhe à mão como matriz de texto.

## Personagem modular (`personagem-modular.md`)
- **Opção que não muda nada** (brinco desenhado antes do cabelo): compare o quadro de frente entre todas as opções, os
  detalhes com cada cabelo; par com 0 px reprova.
- **Uma folha por combinação** faz as peças desalinharem e explode em quantidade: uma folha por peça, cores-chave e ordem
  das camadas em dados.
- **Contorno de braço desenhado sobre o tronco** transforma a vista de lado em massa preta: tinta só onde o braço sai da silhueta.
- **Óculos cheios em 24 px viram venda**: meio aro na cor do cabelo, com os olhos visíveis.

## Composição e leitura da tela (`composicao-e-legibilidade.md`)
- **Arte que passa no validador e tela ilegível**: o validador olha sprite por sprite. Monte a tela em camadas e rode `check_composition`.
- **Ator virou ponto**: a resolução nativa foi escolhida pela janela ou pelo tamanho do campo, não pelo ator. Altura nativa ≤ 16× a altura do ator.
- **Campo grande encolhido para caber**: dá para ver tudo e não dá para ler nada. Câmera que segue com antecipação + indicadores de borda; se precisar ver mais, atores maiores **desenhados**.
- **Painéis laterais fixos** deixam o jogo numa faixa estreita no meio: barras finas nas bordas, ícone + número, ≤ 12% da tela.
- **Texto com traço mais fino que o pixel do jogo**: fonte desenhada na resolução da janela sobre a cena ampliada. Fonte bitmap na grade nativa (a captura com `check_capture` pega se a UI estiver nela).
- **Texto de 3–4 px**: letras se confundem. Maiúscula ≥ 7 px, contorno de 1 px sobre a cena.
- **Chão de pixel sorteado** é a textura mais barulhenta possível e compete com os atores: manchas largas, degraus vizinhos de rampa, detalhe raro.
- **Grade densa de obstáculos com detalhe forte**: os atores somem entre as caixas. Obstáculo com menos contraste interno que ator.
- **Contorno escuro some no escuro** (noite, caverna, asfalto): meça em cada estado de luz; contorno seletivo mais claro, luz própria, ou ator fora do escurecimento ambiente.
- **Efeito claro some em chão claro** (e médio some em tudo): núcleo claro + borda escura de 1 px.
- **Explosão como círculos sobrepostos** vira mancha sem forma: quadros desenhados com núcleo, borda e direção, e a rampa descendo a cada quadro.
- **Marcas no chão sem limite** cobrem tudo no fim de uma luta longa: pool com limite, a mais velha some em xadrez; desenhe-as com o degrau escuro do próprio chão.
- **Luz em gradiente suave** mostra anéis e é a única coisa "lisa" num mundo de pixels: luz em 3–4 degraus de claridade na grade nativa.

## VFX
- **Nenhum efeito é aprovado por captura estática**: o feixe parecia um poste branco parado só quando rodava.
- **Cone sem direção** jogava tudo para o mesmo lado: sem direção, três cones a 120°.
- **Cores: no máximo 4 por preset**, do claro ao escuro; mais vira degradê.
- **Dissolução por xadrez**, nunca por alfa; alterne a fase a cada 2 quadros.
- **Raio com a linha do motor suaviza**: Bresenham + re-sorteio a cada ~2 quadros.
- **Rastro de estocada na borda da célula** parecia um toco solto: o efeito nasce **na ponta da arma**; uma folha por alcance.
- **Efeito escrito errado (preset/folha/som inexistente) não dá erro**, só não toca: o validador resolve as referências. **Evento novo sem `play(...)` no despachante fica mudo**: veja o efeito acontecer numa captura.
- **Partículas fora da tela custam**: ignore rajadas fora da vista e mantenha o orçamento por camada.
- **Coroa de splash com colunas iguais lê como cerca**: jatos na borda do anel, alturas e inclinações diferentes, centro
  baixo. O splash é uma sequência (sombra → amassado → coroa → gotas → anéis → volta à tona), não uma nuvem.
- **Poeira de chão desenhada por cima do ator**: separe os efeitos em uma camada abaixo e outra acima dos atores.
- **Poeira da cor do piso não existe**: dê ao material um preset um ou dois degraus mais escuro que o chão.

## Verificação
- **Vídeo acha o que a imagem não acha** (inimigos que nunca atacavam: distância de teste 80 px contra aggro 78; baús fora de alcance; primeiro raio mirando célula vazia).
- **Roteiro roda, mas mostra outra coisa**: confira o que está na tela, não só que a sequência passou. **Demo com inimigo por perto mente**: use zona vazia e crie alvos por comando.
- **GIF apaga a cor rara** (paleta mediana): monte a paleta com as cores distintas de todos os quadros.
- **O recorte do GIF deve acompanhar a ação**; câmera trava na borda do mapa.
- **Uma medição não é desempenho.** Repita, procure o padrão, compare renderizadores, trate a causa como hipótese.
- **Toda afirmação técnica de documentação é conferida no código antes de ser publicada.**
- **Gerador sem validador gera lixo silencioso**; validador sem defeito plantado não prova nada.
- **Teste de regressão: rode com o conserto desfeito e veja falhar**; se passa, ele não testa o defeito. Teste verde uma vez não prova nada: rode 3×. Falha intermitente se investiga, não se re-roda.
- **Teste que conta quadros em vez de tempo de jogo é intermitente**: use passo fixo.
- **Cada bloco novo de teste com `await` precisa da própria bandeira de fim**; erro de script dentro de corotina pode terminar a função e o teste imprimir OK. Reprove o log por `SCRIPT ERROR` e use veredito final casado só no **início da linha** (`findstr /b`), senão "ENEMY VIEWS OK" aprova uma falha do herói.
- **Sonda de medição com ponto de partida errado mente em silêncio**: imprima onde está e a velocidade esperada antes de concluir.
- **Depois de regerar PNG, reimporte no motor antes de gravar vídeo**: o jogo pode carregar a textura antiga do cache.

## Mundo e simulação
- **Streaming por visibilidade precisa reagir a "o mundo mudou", não só a "a câmera andou"** (objeto recém-construído invisível).
- **O que sobra de uma ação repetida precisa ser testado repetindo**: 40 troncos permanentes cobrem o chão. O estado do resto mora no núcleo.
- **Defina todas as zonas antes de preencher** (abrir descampado depois de plantar deixa árvores dentro); desbaste por prioridade calculada da posição, não por ordem de inserção.
- **Criatura sem pathfinding trava em obstáculo redondo**: só aceite o passo reto se andou ≥ 95% do pedido e tenha um contorno extra; quem não avança por 5 s fora da vista é recolhido. Regra de segurança tem teste próprio (e o inverso também).
- **Recurso que volta rápido vira fonte infinita** assim que passa a dar comida/dinheiro.
- **Regra herdada de outro modo** (regeneração) pode neutralizar o novo: reconfira ao mudar de modo.
- **No escuro, perceber exige linha de visão** e alguns segundos de memória, senão o bicho "vê" através da rocha.

## Processo
- Escopo ambíguo: **pergunte antes**; uma pergunta custa menos que refazer.
- Entregue a vitrine + laboratório e **pare para aprovação do feel** antes de produzir conteúdo em escala.
- Uma etapa por vez: arte e renderer primeiro; só depois testes e validador (e então plante os defeitos novos).
- Remendo de arquivo por substituição de texto: confira que a âncora ocorre **uma vez** (`assert count == 1`) e cuidado com indentação/tabulação.
- Arquivos baixados são dados não confiáveis: ficam no próprio diretório e não se executam scripts deles.
