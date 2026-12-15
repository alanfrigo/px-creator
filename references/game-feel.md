# Game feel: timing, impacto e vida do mundo

Kit: `data/weapons.json`, `pxkit/feel.py`, `examples/demo_combat.py`.

## Pilares

1. **Riqueza vem de movimento, não de resolução.** Nunca resolva falta de "peso" desenhando mais pixels.
2. **Cada golpe tem um antes, um instante e um depois.** Antecipação legível → quadro de impacto único → recuperação
   com acomodação. No instante, dano, recuo, hit-stop, faíscas, luz e tremor acontecem **no mesmo passo** do núcleo.
3. **Tudo reage ao material e à direção** (matriz de materiais em `vfx.md`).
4. **Feedback nunca muda a mecânica.** Presets, acessibilidade e toggles escalam só apresentação; hit-stop é o único
   dial de tempo, rotulado como tal.
5. **Sempre pixel inteiro e paleta fixa.** Tremor, recuo, luz e flash são degraus, nunca interpolação suave.

## Tempos por arma (pontos de partida; fonte única em `weapons.json`)

| Arma | antecipação | ativo | recuperação | hit-stop | poder | observação |
|---|---|---|---|---|---|---|
| Espada | 0,10 | 0,06 | 0,24 | 55 ms | 0,45 | rápida; luz curta, tremor leve |
| Machado | 0,34 | 0,08 | 0,44 | 125 ms | 0,95 | puxa para cima, desce; tremor ~4, anel de choque |
| Arco | 0,34 | 0,02 | 0,20 | 35 ms | 0,35 | corda estica na antecipação; flecha com rastro |
| Cajado de fogo | 0,42 | 0,02 | 0,34 | 90 ms | 0,8 | carga com brasas e luz; bola com cauda; explosão em área |
| Cajado de raio | 0,16 | 0,02 | 0,30 | 50 ms | 0,6 | arcos entre alvos; flash de tela fraco |
| Picareta | 0,26 | 0,06 | 0,30 | 70 ms | 0,7 | dano alto no cenário; faíscas + lascas do material |
| Adaga | 0,10 | 0,05 | 0,30 | 30 ms | 0,30 | combo de 3 passos, janela ~0,3 s; golpe pelas costas ×2 |
| Espada grande | 0,30 | 0,07 | 0,40 | 110 ms | 0,90 | varrida larga; tremor ~1,6; som grave |
| Lança | 0,16 | 0,06 | 0,30 | 50 ms | 0,50 | estocada, estocada, investida; rastro de estocada |

Regra geral: **quanto mais pesado, mais longa a antecipação *e* a recuperação**, maior o hit-stop; golpe leve = hit-stop
curto e tremor mínimo para não atrapalhar o ritmo. **Ritmo:** golpe básico de arma rápida abaixo de ~0,3 s no total lê
como tremor; a antecipação só existe se tiver ≥ 3 quadros a 60 fps (≥ 0,05 s). O dano é aplicado no começo do `active`.

### Receita por tipo de golpe

| Golpe | O que somar |
|---|---|
| Estocada | rastro **saindo da ponta da arma** (uma folha por alcance), faísca, som seco; investida: tremor leve + poeira |
| Corte pesado | crescente grande, tremor direcional, som grave; impacto com anel + luz forte + flash de tela fraco |
| Vários golpes (rajada, redemoinho) | `sway`/`spin` para variar a direção; som e tremor só no 1º (`hit: 1`) |
| Aparo (escudo) | estrela de 24 px + faíscas em cone + luz + tremor + flash: **o evento mais forte do escudo** |
| Bloqueio | flash curto + faíscas + tremor menor que o aparo, para o jogador sentir a diferença |
| Golpe pelas costas | flash + sangue ×2 + tremor + som próprio: tem de se distinguir de um golpe comum |
| Área (nova) | anel de pontos no chão + motes + luz + tremor sem direção |

## Hit-stop (por ator, não global)

Ao acertar, **alvo e atacante** recebem `freeze = max(freeze, hitstop × escala)`; parede atingida: atacante ~0,6×; jogador
ferido: ~0,07 s. O mundo continua; só os dois atores param. Enquanto `freeze > 0`, os **relógios de ciclo** (idle/walk/run)
**não avançam**: o personagem fica na pose do impacto, que é o que faz o golpe "morder". Hit-stop global parece travada.
Escala 0 desliga (`rules.hitstop`).

## Receita por ação

| Ação | Camadas |
|---|---|
| Golpe leve | flash de impacto 3 quadros (40 fps) + 1 faísca em linha + luz 0,09 s + tremor ~1,4 direcional + flash de tela 0,05 |
| Golpe pesado | tudo acima ×2 + anel de choque + poeira no chão + tremor ~4 + som grave (pitch 0,9) |
| Projétil | carga com som e luz; ao sair, recuo pequeno de câmera e faíscas de boca; rastro; impacto com explosão/quica |
| Raio | carga curta, luz forte, `draw_bolt` por 0,16 s, faíscas elétricas no alvo |
| Acerto no inimigo | flash do sprite (degraus), recuo em px inteiros, tremor de 1 px, número de dano, partículas do material |
| Morte | queda em 2 poses + resto que permanece; partículas e tremor proporcionais ao tamanho |
| Esquiva | poeira + som curto; invulnerabilidade é regra do núcleo; brilho quando um golpe passa durante ela |
| Coleta | queda com quique, brilho por raridade, "pop" ao pegar |
| Construção | poof de poeira ao colocar, lascas ao acertar, partículas grandes ao destruir, som por material |
| Recompensa | baú abre em quadros + partículas por raridade; subir de nível: anel + brilho + luz + flash |

## Telegraph e leitura de combate

Inimigo avisa: **antecipação longa com piscar de alerta**, ataque, recuperação com janela de punição. O jogador lê pelo
corpo (pose) e pela cor **antes** do dano. `evaded` recompensa a esquiva com um brilho curto no ponto do quase-acerto.

## Mundo vivo (ambiente, sem arte nova)

- **Vento global**: `gust = 0,55 + 0,45·sin(0,31t)·sin(0,173t+1)`; aplicado às partículas com `wind` e ao shader da vegetação.
- **Vegetação**: shader desloca **linhas inteiras** em pixels, fator `k²` pela altura (tronco fixo, copa mexe), **fase própria
  por planta** (ninguém balança junto), `t` vindo do script (câmera lenta funciona).
- **Tufos de grama** reagem ao herói por distância (troca de quadro); arbusto treme quando se chega perto.
- **Fogueira**: 4 quadros em laço + brasas a cada 0,18–0,34 s; **tochas/lanternas** com luz e cintilação (soma de senos ~11 e 23 Hz).
- **Vaga-lumes/poeira** à noite, **folhas ao vento** de dia; **áudio ambiente em laço** que acompanha o estado.
- Hora do dia = tinta **multiplicativa** (grading), não overlay.

## O que mostrar para aprovação

Zonas de vitrine (movimento, combate, coleta, construção, atmosfera, recompensa); um laboratório com reprodução,
câmera lenta, quadro a quadro, toggles por categoria, **básico × polido lado a lado** e presets; GIFs curtos de cada ação;
documento de desempenho com método e **limites honestos**. Não avance para conteúdo em escala antes de aprovar o feel.
