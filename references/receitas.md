# Receitas (passo a passo, com os arquivos do kit)

Depois de **qualquer** receita: `python -I examples/build_all.py` (valida), `python -I tests/test_validator.py` se mexeu no
validador, **grave um GIF da ação e olhe** (`verificacao.md`). Se o validador reclamar, corrija a fonte, não o validador.

Separação a manter em qualquer projeto: mecânica (`weapons.json`) ≠ apresentação (`vfx.json`) ≠ arte (`art/` + geradores) ≠
código de apresentação ≠ núcleo.

## A. Nova arma ou golpe
1. **Mecânica** em `data/weapons.json`: `id, kind, windup, active, recovery, damage, hitstop, power, range, arc, anim, sprite, trail`.
   Se o `kind` for novo, o comportamento entra no núcleo (com testes).
2. **Sprite da arma** em `pxkit/weapons.py`: função que devolve a lista `(ao longo, atravessado, cor[, "d"])` com origem no punho;
   cadastre em `SHAPES`. Gera 8 orientações 32×32 com punho em (16,16).
3. **Pose de ataque** em `examples/hero_anims.py` (ou reaproveite `slash/heavy`): três listas `windup/active/recover` de `(Pose, peso)`;
   `ch.attack("nome", ...)`. Mais peso na antecipação de arma pesada; **um** quadro `active`.
4. **Rastro (opcional)** em `pxkit/vfxart.py: all_sheets()` com `slash_sheet(célula, quadros, raio, abertura, largura)`.
5. **Efeitos** em `data/vfx.json`: `swing.<id>` e `impact.weapon.<id>` (flash + faíscas + luz + tremor + flash de tela fraco + som),
   seguindo a intensidade por peso do golpe (`game-feel.md`).
6. `build_all.py` e `peek.py <anim> <arma> out.png 8`; GIF do golpe (`demo_combat.py` mostra o encadeamento).

Critério: dá para **identificar a arma só pelo som e pelo quadro de impacto**? Se não, falta contraste de timing (antecipação, hit-stop ou tremor).

### A.1 Família com combo, habilidade e item na mão esquerda
Tudo em dados, sem `if` por arma no código: `steps` (combo: registros que partem de uma cópia da família e listam só o que muda;
apertar de novo dentro de `combo_window` vai ao próximo e dá a volta), `skill` (outro ataque, com `cooldown`, não uma variação),
`kind` novo (`dash`: avança e atravessa corpos sem ser atingido; `guard`: escudo à frente, os primeiros `parry` s apara e atordoa),
`hits`+`interval` (vários golpes), `shots`+`spread` (leque), `pierce`, `backstab`, `offhand`. Efeitos: `swing.<id>.<n>` (passo n) e
`swing.<id>.<habilidade>` têm precedência; camadas aceitam `hit: N`, `spin`, `sway`. Eventos novos (`backstab`, `parry`, `block`,
`skill_denied`) têm cada um a própria chave. Testes do núcleo para cada comportamento **e** um teste que compara o núcleo com o JSON.

## B. Nova receita de efeito para um evento
1. Descubra a chave do evento. Evento novo: o **núcleo** o emite (tipo, pos, dir, power, material, tag) e o despachante ganha o `Fx.play(...)`.
2. `vfx.json → effects["minha.chave"]`: camadas **independentes** — 1 sprite curto (3–5 quadros, 28–40 fps) ou nenhum; 1–3 presets de
   partículas; 1 luz curta (0,07–0,2 s) se emite luz; 1 tremor se for "pesado" (`dir: true` para golpe direcional); 1 flash de tela
   fraco (alfa ≤ 0,2) só em evento marcante; 1 som com `pitch` em intervalo.
3. Cada camada deve dar certo **sozinha**; teste desligando uma por vez. Verifique de dia/noite e em Subtle e Cinematic.

## C. Novo preset de partículas
Em `vfx.json → particles`, copie o mais parecido e ajuste: `count`, `shape` (`cone` jorros/faíscas, `area` poeira, `ring` choque, `point`
brasas, `line` rastros), `speed`, `up`, `gravity` (**negativo sobe**), `drag`, `life`, `colors` (≤ 4: claro → escuro, só da paleta),
`size0 → size1`, `bounce`, `wind`, `flicker`. Chame por `{"p": "novo", "dir": "hit", "n": 1.0}`; marcas no chão vão em `"layer": "ground"`.
Ajuste ao vivo num laboratório (sliders) antes de gravar os valores finais.

## D. Novo sprite de efeito gerado por código
1. Em `pxkit/vfxart.py`: função que devolve uma folha (`strip` ou `grid` para 8 orientações); por quadro, `blank` + primitivas
   (`disc`, `ring`, `line_points`, `put`). Pertinência por pixel, cor da paleta, **nenhuma** escala, rotação livre ou antialias.
2. Cadastre em `all_sheets()` com a célula `(folha, w, h)`; o build grava o PNG e o manifesto.
3. Em `vfx.json`: `{"s": "nome", "fps": 24, "layer": "top"}`; com 8 orientações, `"orient": true`.
4. O validador confere RGBA, alfa binário, paleta, grade. **Veja em movimento** e refaça se parecer parado ou "grudado".

## E. Novo material de impacto
`impact.material.<m>` = partículas características (detritos pesados + poeira/névoa leve), 1 som, e luz/anel só se o material reflete
(metal). Dê o material aos alvos no núcleo; teste com **cada arma** e olhe se o resultado difere por arma *e* por material.

## F. Novo personagem animado (humanoide por peças)
1. Peças em `art/parts/*.px` (cabeça, tronco, pernas de frente/costas `legs_sn` e de lado `legs_w`): 16×16, ≤ 8 cores por quadro, pés na linha 14.
2. `Rig(nome, head=..., remap={...})`; variantes por **remap**.
3. Poses em `hero_anims.py`: `ch.add("idle"/"walk"/"hurt", ...)`, `ch.attack(...)`, morte terminando em quadro de repouso.
4. Inimigo: um registro em JSON (`char`, `weapon`, vida, massa, aggro/leash, tempos de telegraph) + `telegraph.<id>`, `enemy_swing.<id>`, `death.<id>` no `vfx.json`.
5. `build_all.py`, `peek.py` para cada animação, validador, GIF da luta. Criatura de quatro patas: `personagens-e-criaturas.md`.

## G. Novo objeto de cenário com sombra de contato
Arte em `.px` ou gerador. **Meça a borda inferior** e posicione a elipse de modo que **toque** a base. Se balança ao vento: shader de
sway com fase própria. Se reage ao jogador (arbusto, tufo): troque quadros por distância em px inteiros. Se emite luz: cor, raio, energia, cintilação.
Capture em zoom 3 e confira com recorte 4×/5× que a sombra toca o objeto.

## H. Nova demonstração, vídeo e GIF
Copie `examples/demo_combat.py`: um cronograma `[(tempo, ação)]`, passo fixo (`DT=0.02`), eventos impressos, `save_gif`. Leia a sequência de
eventos antes de olhar o GIF; confira o 1º, o do meio e o último quadro; gere a versão básico × polido.

## I. Tela nova (resolução, câmera, HUD, fonte), antes de desenhar o resto
1. Meça a altura opaca do ator principal e fixe a **altura nativa ≤ 16×** esse valor; escolha a largura 16:9 e confira a escala
   inteira nos monitores-alvo (tabela em `composicao-e-legibilidade.md`). Precisa ver longe? Câmera com antecipação + indicadores
   de borda, ou atores maiores desenhados: nunca encolher.
2. Chão: tons no meio da faixa de claridade, degraus vizinhos da rampa, detalhe em ≤ 10% dos tiles. Atores com contorno escuro e
   realce claro.
3. HUD: barras finas nas bordas, ícone + número, centro livre; fonte bitmap com maiúscula ≥ 7 px e contorno de 1 px sobre a cena.
4. Monte uma tela de teste em camadas no quadro de pico de um impacto (copie `examples/composition_check.py`) e rode
   `check_composition`: de dia, de noite e com o chão cheio de marcas. Corrija a fonte até ficar verde, **depois** produza o conteúdo.

## J. Nova ação de ambiente (vento, luz, ruído de fundo)
Comportamento no cliente, nunca no núcleo, respeitando `rules.ambient`/`rules.sway`. Partículas de ambiente: preset com `wind`, vida longa,
poucos pixels, `flicker` para brasas; taxa × `ambient` × fator de hora. Meça o p99 do quadro nos cenários de ambiente e pior caso.

## K. Criatura de quatro patas correndo (vista lateral)
1. Peças em `art/creature/<nome>_{body,head,ear,tail}.px`; monte com `Creature` e `QPose` (`pxkit/creature.py`).
2. Desenhe primeiro o apoio (quais patas estão no chão em cada pose), depois o voo. Escolha o avanço por pose (`adv`) e
   faça cada pata apoiada recuar o mesmo tanto na célula.
3. `examples/dog_anims.py` gera a folha de contato das poses; olhe ampliado sobre o chão onde ela vai correr.
4. No jogo, mova o corpo `adv` px quando a pose começa (nunca velocidade contínua), some `lift` na altura e desenhe a
   sombra no chão. `foot_slip` no JSON precisa ser 0.

## L. Algo caindo na água (splash)
1. Avise antes: sombra na água crescendo sob o objeto.
2. No contato: um quadro amassado; depois ele afunda (recorte o que está abaixo da linha d'água).
3. Receita `splash.big`: coroa (`water_crown`), dois anéis (`water_ripple`, o segundo atrasado), gotas (`splash_drops`).
4. Se boia: volta à tona com `splash.small`, balança, e o que está perto reage quando a onda chega.
5. Rode a composição no quadro da coroa mais alta: água clara sobre água clara precisa de um vale escuro no anel.
   Cena completa: `exemplo-cena-piscina.md`.
