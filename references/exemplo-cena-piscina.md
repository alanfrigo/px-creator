# Exemplo aprovado: cena de piscina (ambiente calmo, criatura de quatro patas, splash)

Uma cena, não um jogo: casal tomando sol, cachorro caramelo atrás de uma bolinha e uma bola de criança que cai na água.
Foi feita a partir de dois pedidos curtos:

> "gera uma cena de um casal tomando banho de sol em uma piscina, e com um cachorro caramelo correndo atrás de uma bolinha
> vermelha ao lado"
>
> "adicione uma bola grande colorida de criança caindo na piscina causando efeito splash na agua (bola pode vir de fora da cena)"

![cena](../exemplos/cena-piscina.gif)

Momentos-chave: [folha de contato](../exemplos/cena-piscina.png) · [splash quadro a quadro](../exemplos/cena-piscina-splash.png).

```bash
python -I examples/scene_pool.py    # de dentro de kit/: gera a arte, valida, simula, grava o GIF e checa a composição
```

Saída em `kit/out/sideview/scene_pool/`. Tela nativa 192×112, loop de 6 s a 25 fps, GIF ampliado 4×.

## De onde vem cada parte

| Parte | Arquivo |
|---|---|
| Montador de quadrúpede e medida de pata deslizando | `pxkit/creature.py` |
| Peças do cachorro e bola vermelha | `art/creature/*.px`, `art/pool/ball.px` |
| Poses (galope, bote) | `examples/dog_anims.py` |
| Deck, piscina, espreguiçadeiras, casal, mesa, palmeiras, boia, bola de praia | `examples/pool_art.py` |
| Linha do tempo, camadas e conferências | `examples/scene_pool.py` |
| Coroa e anéis de água | `pxkit/vfxart.py` (`water_crown`, `water_ripple`) |
| Receitas (`step.deck`, `ball.*`, `pool.glint`, `splash.big/small`) | `data/vfx.json` |

## O que copiar

**Cachorro correndo (galope em 6 poses de 80 ms).** Patas da frente pousam → peso na frente → patas de trás pousam sob a
garupa → empurrão → voo esticado → voo recolhido. O corpo avança 7 px no início de cada pose e fica parado enquanto ela é
mostrada (87,5 px/s; 42 px por ciclo). Pata no chão recua exatamente 7 px na célula de uma pose para a outra: deslize 0.

**Bote com três tempos.** Agacha (80 ms, corpo parado) → salta de boca aberta (120 ms) → fecha a boca no ar, com 2 quadros de
hit-stop (só cachorro e bola) → pousa na primeira pose do galope, e o ciclo continua sem emenda. O plano é resolvido **de trás
para frente** a partir do instante da mordida, para a boca encontrar a bola.

**Bolinha com física.** Gravidade, quiques que perdem altura (1,00 · 1,59 · 1,98 · 2,23 s), um quadro amassado no contato e
sombra que encolhe com a altura. A mordida acontece na descida depois do 4º quique.

**Splash em camadas**, na ordem em que o olho lê:
1. sombra na água que cresce antes da queda (avisa onde vai bater);
2. um quadro amassado no contato e a bola afundando (o que está abaixo da linha d'água não é desenhado);
3. coroa de jatos na **borda** do anel, com alturas e inclinações diferentes e o centro baixo;
4. gotas que sobem e caem, dois anéis que se abrem, espuma na linha d'água;
5. a bola volta à tona (segundo splash, menor), balança, deriva e a boia responde quando a onda chega.

**Ambiente calmo que não distrai.** Deck quase liso, água e respiração com período que divide o loop, um gole do homem no
meio da cena, palmeiras com 1 px de balanço. O cachorro e a bolinha são a coisa mais movimentada da tela.

**Loop sem emenda.** Nada some de repente: o cachorro entra e sai pela borda, a bola de praia vem de fora e pula para fora.

## Medidas da versão aprovada

| Item | Medido |
|---|---|
| Validador | 64 imagens, 0 erros, 0 avisos |
| Deslize das patas apoiadas | 0 px (correr, carregar, bote) |
| Composição na mordida: altura do cachorro | 15 px (13,4% da tela; mínimo 6,25%) |
| Composição na mordida: borda com contraste | cachorro 95%, bola 100%, casal ≥ 96% (aviso abaixo de 70%) |
| Ruído do chão | 0,115 (aviso acima de 0,12) |
| Contraste do splash com o que está embaixo | 64% (aviso abaixo de 60%) |

## Defeitos da primeira versão e como apareceram

| Sintoma | Como foi achado | Conserto |
|---|---|---|
| Cachorro com cara de hamster | folha de contato ampliada | focinho mais longo, corpo fino, pernas compridas |
| Patas apoiadas "patinando" | contas de posição quadro a quadro | avanço do corpo preso à pose (`adv`); virou regra do validador |
| Pernas somem no deck claro | recorte ampliado sobre o chão real | pernas um degrau mais escuro, patas em tinta |
| Poeira com cor de pedra ou invisível | recorte no chão da cena | preset `deck_dust`, tons de terra mais escuros que o piso |
| Sprites com 9–10 cores | validador (aviso) | redução para ≤ 8 |
| Coroa do splash parecia uma cerca | GIF em movimento | jatos na borda, abertos, alturas diferentes, centro baixo |
| Splash com 49% de contraste | checagem de composição | jatos mais claros e vale escuro no anel (64%) |
| Bola de praia sumiria na emenda do loop | quadro da emenda | deriva até a borda e pula para fora |
| Poeira do chão desenhada sobre os atores | quadro ampliado | efeitos separados em camada de baixo e de cima |

## Limites deste exemplo

- Criatura em **vista lateral, virada para um lado** (o outro é espelho). Não há 4 nem 8 direções, voadores ou chefes.
- A checagem de composição roda em **dois quadros** (mordida e splash), não no loop inteiro.
- Os sons são só eventos registrados (`snd` nas receitas): não há áudio.
- É simulada em Python; os scripts do modelo Godot não tocam esta cena.
- Movimento e leitura foram aprovados **no olho**, em cima do GIF; o validador não mede isso.
