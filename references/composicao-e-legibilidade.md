# Composição e legibilidade da tela

Kit: `kit/pxkit/compose.py` (a medição), `kit/examples/composition_check.py` (tela de teste + um defeito plantado por regra).

Sprite limpo não garante tela legível. A arte pode passar no validador e o jogo ainda ser ilegível, com:

- ator pequeno demais para a tela;
- contorno escuro sumindo no chão escuro;
- chão tão agitado quanto os personagens;
- efeito da mesma claridade do chão;
- HUD comendo a área de jogo;
- texto fino demais.

Isso não aparece olhando o sprite sozinho, só olhando a **tela inteira**. Por isso cada regra abaixo tem um número, uma
medida automática e uma correção.

Ordem de leitura que a tela deve impor, do mais forte ao mais fraco:
**jogador e ameaças → efeito de impacto → itens → obstáculos → chão → marcas no chão**. A HUD fica fora dessa disputa, nas bordas.

## Resumo

| Regra | Medida (`compose.py`) | Aviso | Erro | Correção típica |
|---|---|---|---|---|
| Ator grande o bastante | altura do ator ÷ altura nativa | < 1/16 (6,25%) | < 1/24 (4,2%) | baixar a resolução nativa ou desenhar o ator maior, **nunca ampliar** |
| Figura separada do chão | % da borda do ator com ΔL* ≥ 20 contra o pixel de fora | < 70% | < 50% | afastar chão e contorno em claridade |
| Chão calmo | % de pares vizinhos do chão com ΔL* ≥ 12 | > 12% | > 22% | degraus vizinhos de rampa, detalhe raro |
| Chão menos agitado que os atores | ruído do chão ÷ ruído interno dos atores | > 0,6 | — | idem |
| Efeito visível no pico | tamanho ÷ altura do jogador | < 0,5 | — | quadro de pico maior |
| Efeito contra o que está embaixo | % dos pixels com ΔL* ≥ 20 | < 60% | < 35% | núcleo claro + borda escura |
| Marcas no chão contidas | área ÷ área de jogo | > 10% | > 20% | limite por número, saída em xadrez |
| Marcas mais quietas que atores | ΔL* mediano das marcas ÷ ΔL* da borda dos atores | > 0,75 | — | usar o degrau escuro do próprio chão |
| HUD nas bordas | área da HUD ÷ tela | > 12% | > 20% | barras finas, ícone + número |
| Centro livre | HUD dentro do retângulo central (50% × 50%) | > 2% | — | tirar painéis do meio |
| Texto com tamanho | altura da maiúscula, em pixels nativos | < 7 | < 5 | fonte 5×7 ou maior |
| Texto com contraste | razão de contraste WCAG, texto × fundo | < 4,5:1 | < 3:1 | contorno de 1 px ou painel |

ΔL* é a diferença de **claridade CIELAB** (0 = preto, 100 = branco). Usar claridade em vez de "diferença de cor" é de
propósito: o olho separa figura e fundo de relance pela claridade. Duas cores de matiz diferente e mesma claridade se fundem
à distância, em tela pequena e para quem tem deficiência de visão de cores (cerca de 8% dos homens).
**Teste rápido sem ferramenta**: converta a captura para tons de cinza. O que some no cinza some no jogo.

Os limites são uma régua de partida, calibrada assim:
- **Por que 20 de ΔL***: numa rampa de 4 tons, o passo entre tons vizinhos fica perto de 15 a 17 L*. Um vizinho a um passo
  de distância é sombreado; uma **borda** precisa de mais de um passo. É a mesma conta para qualquer paleta em rampas.
- **Ruído do chão**: chão percebido como calmo mede de 8% a 11%. Grama de pixel sorteado ou grade densa de obstáculos mede de
  18% a 40%.

Ajuste por projeto passando `limits={...}`, mas anote o motivo.

## 1. Escolha a resolução nativa pelo tamanho do ator, não pela janela

**Regra**: a altura do ator (a parte opaca, de cabeça a pés) deve ser **≥ 1/16 da altura nativa**. Dito ao contrário:
altura nativa ≤ 16 × altura do ator. O relatório imprime esse teto em `advice.max_native_height`.

Por quê:
- O hardware 2D clássico tinha de 224 a 240 linhas, com personagens de 16 a 32 px: o ator ocupava de 7% a 14% da altura.
- Num monitor de 24–27" a 60 cm, 1/16 da altura dá cerca de 2° de campo visual, o bastante para ler pose e direção.
- Abaixo de 1/24 (cerca de 1,3°), silhueta e pose viram um ponto colorido.

| Ator (px opacos) | Altura nativa máxima | 16:9 que cabem | Escala inteira em 1080p / 1440p / 2160p |
|---|---|---|---|
| 14–16 | 224–256 | 320×180, 384×216 | 320×180: ×6 / ×8 / ×12 · 384×216: ×5 / — / ×10 |
| 20–24 | 320–384 | 480×270, 640×360 | 480×270: ×4 / — / ×8 · 640×360: ×3 / ×4 / ×6 |
| 28–32 | 448–512 | 640×360, 768×432 | 640×360: ×3 / ×4 / ×6 · 768×432: — / — / ×5 |

"—" quer dizer que não há escala inteira. Use a maior escala inteira que couber e preencha a sobra com borda: nunca estique.

O gênero pede ver longe (campo esportivo, veículos rápidos, mapa aberto)? **Não encolha o ator para caber o campo.** Faça
assim:
- câmera que segue com **antecipação** na direção do movimento;
- **indicadores na borda** da tela para o que está fora (seta, ícone);
- um minimapa, se for o caso;
- se precisar de fato de mais área, **desenhe** atores maiores (24–32 px) e suba a resolução junto.

Projéteis e itens podem ser menores que o ator, mas com no mínimo 5–6 px no lado maior e contraste da regra 2.

## 2. Separe figura e chão pela claridade

**Regra**: pelo menos 70% da borda de cada ator deve ter **ΔL* ≥ 20** contra o pixel do chão logo ao lado.

- Ponha o chão no **meio da faixa de claridade** (L* entre ~30 e ~65) e os atores nos extremos: contorno escuro **e** realces
  claros. Assim o ator se separa em qualquer chão claro ou escuro.
- **Contorno escuro some em chão escuro** (noite, caverna, asfalto, mar profundo). Há três saídas:
  - contorno seletivo, mais claro no lado iluminado;
  - luz própria ou de recorte no ator;
  - manter jogador e ameaças fora do escurecimento ambiente, numa camada acima dele, com a luz do mundo agindo só sobre chão
    e cenário.
- **Meça em cada estado de luz** (dia, entardecer, noite, interior). A luz ambiente multiplica chão e ator diferente, e o
  contraste que existia de dia pode sumir à noite.
- Jogador × ameaças: separe por **silhueta** e por temperatura de cor (quente × frio). Os dois precisam estar acima do chão
  pela regra de claridade.
- Obstáculos: menos contraste interno que os atores. Uma grade de caixas cheia de detalhe disputa atenção com quem anda entre elas.

## 3. Chão calmo

**Regras**:
- No máximo 12% dos pares de pixels vizinhos do chão podem saltar ΔL* ≥ 12.
- O chão deve ser no máximo **0,6×** tão agitado quanto o interior dos atores.

Como acalmar:
- Use **degraus vizinhos** da mesma rampa no chão (um passo). Os extremos (mais claro e mais escuro) ficam para os atores.
- Ponha o detalhe em **tiles raros** (≤ 10% dos tiles) e deixe a maioria lisa. Repetição de detalhe vira grade visível.
- Faça **manchas e faixas largas** em vez de pixel sorteado: ruído de 1 px a cada poucos pixels é o padrão mais barulhento que existe.
- Água e chão animado: amplitude de claridade baixa. O que se move no chão chama o olho tanto quanto um ator.

## 4. Efeitos que aparecem

**Regras**, medidas no **quadro de pico** do efeito:
- Tamanho ≥ 50% da altura do jogador para um impacto.
- ≥ 60% dos pixels com ΔL* ≥ 20 contra o que está embaixo (chão, marcas e atores).

- **Núcleo claro + borda escura** (1 px do tom mais escuro da rampa, ou o contorno) funciona em qualquer chão. Efeito só de
  tons claros some em chão claro (areia, neve, piso de pedra clara). Efeito só de tons médios some em quase tudo.
- Ou escolha a rampa **oposta** ao chão: tons claros sobre chão escuro, tons escuros com um ponto de brilho sobre chão claro.
- O quadro de pico pode usar o tom mais claro da paleta por 1–2 quadros. Os seguintes descem a rampa.
- Confira cada efeito sobre **cada chão** do jogo. Um efeito aprovado sobre grama pode sumir na areia.

## 5. Marcas no chão (queimadura, sangue, cratera, pegada)

**Regras**:
- Área ≤ 10% da área de jogo.
- Contraste mediano ≤ 75% do contraste da borda dos atores.

- Desenhe a marca com o **degrau escuro do próprio chão**, não com o contorno nem com uma cor saturada. Uma marca que contrasta
  como um ator vira um objeto, e o jogador tenta desviar dela.
- **Limite por número** (pool): ao chegar no limite, a mais velha some em xadrez que rareia, nunca por alfa.
- Teste o **pior caso**: o fim de uma luta longa, com o chão já cheio de marcas.

## 6. HUD

**Regras**:
- ≤ 12% da tela.
- Retângulo central (metade da largura × metade da altura) livre: ≤ 2% coberto.

- Barras finas nas bordas (6–12 px de altura nativa), **ícone + número** em vez de painel com moldura, nada de colunas laterais fixas.
- Informação de um ator específico (vida do inimigo, nome) fica **perto dele** e só enquanto importa.
- Jogo para TV: mantenha a HUD a pelo menos ~5% de cada borda (área segura de título).
- A HUD é desenhada **na mesma resolução nativa** e ampliada junto com a cena. `check_capture(png, escala)` confirma.

## 7. Texto

**Regras**:
- Fonte bitmap na grade nativa.
- Maiúscula ≥ **7 px** (erro abaixo de 5).
- Contraste ≥ **4,5:1** contra o que está atrás.

- **Nunca fonte vetorial desenhada na resolução da janela** por cima da cena ampliada: o traço fica mais fino que o pixel do
  jogo (densidade misturada, regra 1 da skill). O texto é pixel do jogo como qualquer sprite.
- 5×7 é a menor grade que mantém todas as letras distintas: é o padrão dos displays matriciais. Abaixo disso, M/N/W, B/8 e
  O/0 se confundem.
- Acentos (á, ç, õ) pedem 2 linhas acima da maiúscula: altura de linha ≥ 10 px.
- 4,5:1 é o mínimo da WCAG (nível AA) para texto comum. Sobre a cena, use **contorno de 1 px** escuro ou painel atrás.
  Texto claro sem contorno sobre um chão claro reprova.
- Texto flutuante (+1, dano, nome do prêmio) segue as mesmas regras e não pode cobrir o rosto do ator que o originou.

## 8. Como medir no seu motor

`check_composition` recebe a tela **em camadas**, todas no tamanho nativo (antes da ampliação):

```python
from pxkit.compose import check_composition, print_composition
rep = check_composition(
    ground,                                   # chão + cenário + obstáculos, opaco
    [("decal", "marcas", decals),             # cada camada: RGBA transparente onde vazia
     ("player", "heroi", heroi), ("threat", "inimigo", inimigo), ("item", "moeda", moeda),
     ("vfx", "impacto", efeito_no_pico),
     ("hud", "hud", hud), ("text", "texto", texto)],
    text_cap=7)                               # altura da maiúscula da fonte usada
print_composition(rep, "pico do golpe, noite")
```

Para obter as camadas, capture o **mesmo quadro** várias vezes com camadas escondidas: só o chão; chão + marcas; cada ator sozinho
sobre fundo transparente; o efeito; a HUD; o texto. Outra forma é um viewport baixo com fundo transparente por camada. Em Godot, use
`SubViewport` com `transparent_bg = true` no tamanho nativo e `get_texture().get_image()`. Em motor web, use um canvas por camada.

Capture pelo menos:
- o **quadro de pico** do impacto mais forte;
- cada **estado de luz**;
- a **tela mais cheia** (pior caso de marcas, efeitos e inimigos);
- cada **tipo de chão** do jogo.

`python -I examples/composition_check.py` mostra o fluxo completo numa tela de teste e grava `out/composition.png`: a tela limpa e
uma variação para cada defeito.

## 9. O que a medição não vê

- **Silhueta e pose**: a medida diz que o ator separa do chão, não que dá para saber para onde ele olha. Olhe a folha de contato.
- **Movimento**: um efeito que pisca rápido demais ou um chão animado que distrai só aparecem no GIF.
- **Excesso simultâneo**: dez efeitos legíveis ao mesmo tempo ainda são ilegíveis. Limite pelo orçamento (`integracao-motor.md`) e
  olhe a tela mais cheia em movimento.
- **Cor de equipe**: jogador × aliado × inimigo diferenciados só por matiz falham para quem não distingue cores. Confira a captura em
  cinza e diferencie também por forma.
