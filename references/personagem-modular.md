# Personagem modular por camadas (criador ou seletor de personagem, 24×24)

Exemplo aprovado: tela de criar personagem, homem ou mulher, com cabelo, detalhe de rosto ou cabeça, tronco, pernas e cores,
e um preview que gira o personagem e mostra **parado** e **andando**. Vale para qualquer tamanho de célula; foi o primeiro
teste do método em 24 px. O pedido era curto: *"um criador de personagem em pixel art 24×24, modular, com opções de cabeça,
tronco e pernas para homem e mulher, e um preview ao lado que gira o personagem e mostra idle e walk"*.

![criador de personagem](../exemplos/criador-24px.gif)

Todas as peças, frente, lado e costas: [folha de opções](../exemplos/criador-24px-pecas.png).

```bash
python -I examples/creator24.py --sheets      # de dentro de kit/: gera as camadas, confere tudo, folhas em out/creator24/
godot --path godot_creator                    # a tela (setas, Q/E girar, espaço andar, R sortear, Enter salvar, F11)
python -I examples/creator24.py --verify <godot> 60     # o jogo monta os mesmos pixels que o gerador conferiu
```

## De onde vem cada parte

| Parte | Arquivo |
|---|---|
| Empilhar camadas, trocar cores-chave, comparar opções (genérico) | `pxkit/layers.py` |
| Opções, rampas, ordem das camadas, pernas e braços por código | `examples/creator24_parts.py` |
| Cabeça, cabelos, detalhes e troncos desenhados | `art/char24/*.px` |
| Geração, conferências, folhas de contato | `examples/creator24.py` |
| Tela do criador e montagem em tempo real | `godot_creator/creator.gd` |

## Como montar (o que copiar)

- **Uma folha por peça, nunca por combinação.** Cada folha tem 8 colunas (parado 4, andando 4) e 4 linhas (frente, costas,
  esquerda, direita). O custo é a soma das peças, não o produto, e uma peça não tem como desalinhar entre combinações.
- **Cores-chave.** As peças são pintadas com 2 tons de pele, 2 de cabelo, 2 de tronco e 2 de pernas; a escolha do jogador
  troca cada par por uma rampa da paleta, cor exata por cor exata (nunca tingir por multiplicação).
- **Ordem das camadas por direção**, em dados. Frente: cabelo de trás, pernas, tronco, braços, cabeça, detalhe, cabelo,
  detalhe por cima. De lado: braço de longe primeiro e braço de perto por último. Direita = espelho da esquerda.
- **Duas camadas que só alguns itens usam:** *cabelo de trás* (a massa atrás dos ombros do cabelo longo) e *detalhe por
  cima* (laço e brinco, desenhados depois do cabelo).
- **Peças paradas em `.px`, membros por código.** Cabeça (12×10), tronco (12×7) e cabelo (16×16) são desenhados; pernas e
  braços mudam a cada pose e saem de código.
- **Pés na linha 22** de uma célula de 24, declarada no manifesto (`"feet": 22`); folhas de camada são `"kind": "layer"`,
  onde quadro vazio é normal (a barba não existe de costas).
- **Caminhada:** 4 poses de 130 ms, 3 px por pose. O pé apoiado recua exatamente 3 px na célula. No preview o personagem
  fica no lugar e o **piso** anda esses 3 px no início de cada pose.
- **Preview:** não amplie só o personagem (densidades de pixel misturadas); se ele parece pequeno, use tela cheia.

## O que muda em relação a 16 px

- **Nada se amplia.** Todas as peças foram desenhadas em 24.
- **Linha dos pés** é do projeto, não do kit: o validador lê `feet` no manifesto (padrão 14).
- **Orçamento de cor aperta.** Contorno + pele, cabelo, tronco e pernas em 2 tons + sapato já dá 9 a 10 cores por quadro:
  o validador avisa (meta 4–8) e só reprova acima de 10. Um acessório com cor própria estoura; use a cor do cabelo ou do
  tronco.
- `pxkit/rig.py` tem posições de 16×16 e não serve aqui; as camadas o substituem.

## Cada opção precisa mudar o que se vê

Uma versão saiu com o brinco escondido sob o cabelo: a opção existia no menu e não fazia nada. O build agora compara, no
quadro de frente, todas as opções de cada categoria (os detalhes com **cada** cabelo) e reprova par com 0 px de diferença;
o teste do validador planta esse defeito.

A medida acha opção morta, **não** prova que o jogador distingue duas opções: casaco e camiseta diferem por 13 a 15 px e
ainda parecem a mesma roupa; pares com 4 px (calça e bermuda, por exemplo) passam e leem mal. Isso se julga no olho.

## Medidas da versão aprovada

| Item | Medido |
|---|---|
| Validador | 37 imagens, 0 erros, 64 avisos (9–10 cores) |
| Combinações de peças | 868 × 32 quadros = 27 776; pés fora da linha: 0; máximo 10 cores |
| Composição no piso do preview | 46 variações de cor, 0 apontamentos |
| Deslize do pé apoiado (lado) | 0 px |
| Jogo × gerador | 60 personagens, 0 diferentes |
| Opções mais parecidas | 4 px (nenhuma com 0) |

## Defeitos das primeiras versões e como apareceram

| Sintoma | Como foi achado | Conserto |
|---|---|---|
| Tronco de lado virou massa preta | folha de contato | sem tinta do braço sobre o tronco |
| Pernas de lado viraram um borrão | folha de contato | quadril de 1 linha, perna de 3 linhas e sapato |
| Barba cheia parecia máscara | folha de contato | nariz e boca ficam na pele |
| Linha do cabelo cruzava o rosto em diagonal | folha de contato | vertical, atrás da orelha |
| Cabelo longo de trás escondia o corpo | folha de contato | massa mais estreita e curta |
| Rabo de cavalo parecia um graveto solto | folha de contato | mais grosso e ligado à cabeça |
| Pé levantado sumia atrás do outro | folha de contato | 1 px para o lado na pose de passagem |
| Óculos pareciam venda | folha de opções | meio aro na cor do cabelo, olhos visíveis |
| Casaco parecia camisa xadrez | folha de opções | cor chapada e uma linha de fecho |
| Brinco invisível sob o cabelo | folha de opções | camada depois do cabelo; virou conferência do build |

## Limites deste exemplo

- **Arte fraca em alguns itens:** óculos ainda lembram sobrancelhas grossas; casaco quase igual à camiseta; calça, bermuda e
  botas diferem por poucos pixels; na pele mais escura os olhos contrastam pouco.
- A direita é espelho: rabo de cavalo e luz trocam de lado.
- O pé preso ao piso foi medido só na caminhada de lado.
- Só parado e andando, em 4 direções. Sem ataque, ferramenta, diagonais ou corrida.
- Testado no Windows com Godot 4.7.2, por roteiro automático: teclado, mouse e tela cheia não foram testados por uma pessoa.
