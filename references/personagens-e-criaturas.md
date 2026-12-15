# Personagens humanoides e criaturas

Kit: `pxkit/rig.py` (humanoide por peças, 16×16); personagem que o jogador monta: `personagem-modular.md`. Criaturas de quatro patas em vista lateral usam `pxkit/creature.py`;
voadores seguem a mesma filosofia, ainda sem montador pronto.

## Humanoides (classes, NPCs, inimigos)

- **Silhueta primeiro.** O jogador distingue o inimigo pela silhueta e pela animação, não só pela cor. Teste a leitura
  em preto sólido.
- **Cor por papel**: cada papel (herói, aliado, inimigo comum, elite, chefe) ganha uma cor dominante própria e estável;
  evite cores que se confundam com o cenário onde a criatura vive (confira no chão **iluminado do jogo**, não na folha
  de contato de fundo azulado).
- **O que define uma classe**: arma na mão (sprite separado), postura (`lean`, base larga), 1–2 peças de identidade
  (capuz, capa, elmo) e as poses de ataque. Corpo-base e esqueleto de peças ficam iguais; o resto vem de `remap` e das poses.
- **Variante por troca de paleta** (`Rig(remap={...})`): esqueleto → cavaleiro (osso vira aço), soldado → soldado de gelo.
  Barato e coerente; some sozinha se o contraste com o chão falhar, então olhe no cenário.
- **Contrato de inimigo** (registro em JSON, não código): `id`, `char` (qual folha), `weapon` (vazio vale), vida, massa
  (> 0), velocidade, `aggro` e `leash` (`leash ≥ aggro`), tempos de `telegraph/attack/recover`, material, tags de efeito
  (`telegraph.<id>`, `enemy_swing.<id>`, `death.<id>`). Inimigo novo = um registro + poses + três receitas de efeito.
- **Capa/cabelo/acessório que segue o movimento** com atraso é o barato que mais "vende" a velocidade: balanço e rastro
  por pose (`cape=(balanço, rastro, comprimento)` no desenho de referência; este kit não traz capa, adicione como camada
  `back` desenhada antes do corpo, e na frente quando o personagem olha para cima da tela).
- **Item na mão esquerda** (escudo, tocha): mesmo mecanismo de sprite posicionado, à frente do corpo em todas as direções
  menos a de costas; o leste é o oeste espelhado, então o escudo da esquerda também precisa aparecer ao olhar para leste.
  De lado, o escudo precisa de ≥ 3 px de largura com a face visível, senão some.

## Criaturas de quatro patas

- Montador próprio: corpo, cabeça e 4 patas como peças de **interior** (o contorno é gerado automaticamente em volta da
  silhueta), arma vazia. Em vista de cima o ciclo de trote alterna pares diagonais de patas.
- Idle com respiração de 1 px e cauda/orelha em fase própria; ataque = antecipação com recuo do corpo, impulso, recuperação.
- Presa que foge e animais de 24×24 (veado, coelho, urso) usam a mesma célula maior **desenhada**, nunca um 16×16 esticado.
- **Saltador** anda em saltos inteiros: o núcleo só move no ar e a arte usa o mesmo relógio (`hop`); o alvo da patrulha cai
  num múltiplo do salto. **Voador** quebra a regra dos pés: a arte fica `hover` linhas acima do chão e a sombra no chão vende
  o voo; o validador precisa saber do `hover` em vez de ganhar uma exceção.
- Sombra de contato em poça parece disco flutuando: o que vira mancha perde a sombra ao morrer.

### Vista lateral: `pxkit/creature.py` (exemplo: `examples/dog_anims.py`)

- Peças `.px` de corpo (duas silhuetas: esticado e arqueado), cabeça (boca fechada/aberta), orelha e cauda; as 4 patas são
  linhas de Bresenham da junta até o alvo da pata, por pose. Perna de perto com 2 px, de longe com 1 px e mais escura.
- **Avanço preso à pose** (`QPose.adv`): o jogo move a criatura exatamente `adv` px quando a pose começa. Pata no chão
  recua `adv` px na célula até a pose seguinte. `foot_slip()` mede; o validador reprova acima de 1 px e avisa com 1 px.
- **Galope** (6 poses de 80 ms, 7 px por pose): pousam as da frente, peso na frente, pousam as de trás, empurrão, voo
  esticado, voo recolhido.
- **Bote**: agacha parado, salta de boca aberta, fecha a boca no ar (hit-stop), pousa na primeira pose do galope.
- A folha é ancorada na pata mais baixa; a altura no ar vai no JSON (`lift`) e a sombra fica no chão. O JSON também traz
  a posição da boca (objeto carregado é um sprite à parte) e os quadros de contato (poeira e som de passo).
- Montado olhando para a direita; a esquerda é o espelho exato (a luz troca de lado junto).

## Morte e restos

Poses de queda curtas + resto que permanece (pilha de ossos, mancha). O resto é estado do **núcleo**; nada de temporizador
só visual que ressuscite o tronco quando o objeto sai e volta da tela.
