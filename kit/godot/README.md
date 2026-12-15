# Projeto-modelo Godot 4: arena de combate

Um jogo pequeno e jogável, escrito do zero, que lê o que o kit gera (PNGs em `assets/`, JSONs em `data/`) e aplica o
método inteiro em tempo real: herói sem inércia, 5 armas com tempos do `weapons.json`, 3 inimigos com telegraph,
efeitos do `vfx.json` em camadas, hit-stop por ator, tremor e câmera em pixel inteiro, flash em degraus, sombra de
contato, restos dos mortos e HUD desenhado pixel a pixel.

E um **cenário feito por semente** (método em `references/cenario-e-props.md`): chão em tiles, caminho de terra e
lago em grade dupla (água rasa e funda animadas), parede de 47 peças com face frontal, enfeites no chão, e árvores,
pedras e moitas que bloqueiam, apanham e quebram. A árvore range e tomba (tronco girando em torno da base, copa que varre e achata) e
deixa toco e tora com galhos; a pedra vira cascalho; a moita some em capim. Machado rende o dobro em madeira e maça o dobro em
pedra. A copa se dissolve em xadrez quando o herói passa atrás dela e a água rasa esconde os pés sob uma linha de
espuma.

![Arena](../../exemplos/arena_godot.gif)

![Cenário: derrubar, quebrar, vadear, passar atrás da copa](../../exemplos/cenario_godot.gif)

**Para um jogo novo, comece copiando este projeto**, não de uma cena vazia. Ele já resolve as partes que mais dão
errado (escala inteira, filtro, câmera, separação regra × apresentação, eventos → efeitos). Troque arena, ondas e
inimigos pelo seu jogo; a arquitetura fica.

## Rodar

Requer Godot 4 (testado só no 4.7.2) e o Python do kit.

```bash
cd kit
python3 -I examples/build_all.py --topdown godot      # gera godot/assets, godot/data e o manifesto; deve dar VALIDATION OK
godot --path godot                          # joga (ou abra a pasta godot/ no editor e aperte F5)
```

No Windows use `python` e o executável do Godot que você tiver. Rode o `build_all.py --topdown godot` de novo **sempre** que
mudar arte, paleta ou JSON: o jogo lê a cópia em `godot/`, não `kit/data/`.

Controles: WASD ou setas movem; o mouse mira; botão esquerdo, J ou espaço atacam (segurar repete); 1 a 5 trocam a
arma. Sem mouse, o herói mira para onde anda.

## Gravar um GIF (sem jogar)

```bash
godot --path godot --fixed-fps 50 -- --demo --shots=/tmp/arena --seconds=12
python3 -I examples/shots_to_gif.py /tmp/arena out/arena.gif --scale 2
```

`--demo` liga um jogador automático: antes da luta ele derruba a árvore mais perto com o machado, quebra a pedra mais
perto com a maça, entra na água rasa e para atrás de uma copa; depois anda até o inimigo mais perto, ataca e troca de
arma a cada 2,6 s. `--shots` salva cada quadro na resolução nativa (320×180) e imprime `impact frame=N` e
`prop frame=N prop.fall` (e `creak`, `break`, `shred`), úteis para recortar o instante certo.
Precisa de janela: no modo `--headless` nada é desenhado. A simulação é determinística: a mesma gravação sai igual.

## Como está organizado

| Arquivo | Papel |
|---|---|
| `scripts/sim.gd` | **regras** (sem nós nem desenho): movimento com deslize, ataque por fases, acerto por alcance e arco, dano, hit-stop nos dois atores, IA, objetos de cenário (vida, bloqueio, tabela `vs`, queda), eventos |
| `scripts/arena_map.gd` | o mapa por semente: paredes, lago (raso e fundo), caminho, onde nascem objetos e enfeites; compõe o chão estático numa imagem só |
| `scripts/prop_view.gd` | desenha um objeto pelo estado da regra: de pé (estágio de dano), caindo (quadros espelhados), toco e tora, cascalho |
| `scripts/scenery.gdshader` | vento por deslocamento inteiro de linha (fase por objeto), copa em xadrez, flash em degrau |
| `scripts/char_view.gd` | desenha um ator: corpo por folha, arma separada pelas mãos do JSON, flash em degraus, recuo, telegraph, morte e restos |
| `scripts/fx.gd` | evento → receita → camadas (`p`, `s`, `l`, `k`, `f`, `snd`), tremor somado em pixel inteiro, luzes, flash de tela |
| `scripts/fx_layer.gd` | uma camada de efeitos (chão, mundo, topo): sprites de efeito e partículas de pixel (porta de `particles.py`) |
| `scripts/hud.gd` | vida em segmentos, número da onda, as 5 armas; dígitos 3×5 desenhados em código |
| `scripts/main.gd` | cena: SubViewport nativo, escala inteira, chão, água animada, enfeites, sombras, câmera, entrada, ondas, demo, gravação |
| `scripts/kit_data.gd` | leitura dos JSON e PNG gerados, cores da paleta por nome, orientação em 8 direções |
| `scripts/flash.gdshader` | flash 0 / 0,55 (xadrez de 1 px) / 1, sem misturar cores |

Regras que o código segue e que valem para qualquer jogo feito a partir dele:

- **A cena é desenhada em 320×180** num `SubViewport` e mostrada no maior múltiplo **inteiro** que cabe na janela
  (bordas pretas sobram, nada estica). Posições de atores, câmera e tremor passam por `round()`.
- **Regras × apresentação**: `sim.gd` decide tudo e emite eventos (`swing`, `impact`, `telegraph`, `death`); views e
  efeitos só leem. Mudar a sensação é editar `vfx.json`; mudar o combate é editar `weapons.json` ou `enemies.json`.
- **Hit-stop por ator**: só o atacante e o alvo congelam; os relógios de animação deles param junto, então o quadro
  do impacto fica na tela. O mundo e as partículas seguem.
- **Passo da regra ≤ 1/120 s**, fatiado dentro do quadro: entrada → passo → desenho no mesmo ciclo. Herói sem rampa:
  velocidade cheia no primeiro passo, zero ao soltar.
- **O impacto nasce na borda de contato** (`alvo − direção × 5`), não no centro do alvo, para o clarão não esconder quem
  apanhou.
- **Luz aditiva só em cena escura.** A arena é de dia, então `fx.lights_enabled = false`: de dia a luz lava a tela e cria
  centenas de cores fora da paleta (medido: 1 051 cores com luz, 89 sem). Para caverna ou noite, ligue e escureça a cena
  (por exemplo com `CanvasModulate`).

- **Cenário é regra, não enfeite**: árvore, pedra e moita estão em `data/props.json` (vida, raio, material, se cai)
  e vivem em `sim.gd`; o estado (de pé, caindo, toco, cascalho) é da regra, a arte só escolhe o quadro. Um golpe acerta
  no máximo um objeto, o mais perto no alcance e no arco. O dano é multiplicado pela tabela `vs` da arma.
- **Ordem por base**: atores e objetos ficam na mesma camada com `y_sort`; a posição de cada um é o pé (ou a base do
  tronco), então quem está atrás é desenhado antes. Toco, tora e cascalho descem para baixo dos atores.
- **Custo do cenário**: o chão (tiles, terra, margem, parede) é composto **uma vez** numa imagem; os enfeites são
  desenhados uma vez; só a água redesenha, e só quando o quadro dela muda (6 por segundo).

## Limites conhecidos

- **Sem som**: as camadas `snd` só são registradas em `fx.sounds`. Tocar áudio é o próximo passo.
- Os PNG são lidos do disco com `Image.load_from_file`, sem importação: ótimo para desenvolver, mas um jogo exportado
  precisa importar os PNG (filtro nearest, sem compressão com perda) ou empacotar a pasta `assets/`.
- Do cenário: a tora não bloqueia (só o toco), nada se coleta (não há inventário), objetos não renascem e os inimigos
  só deslizam ao redor dos obstáculos (não há busca de caminho). O lago tem um tamanho só; para mapas grandes, troque
  a imagem única do chão por pedaços (veja a seção 9 da referência).
- Esquiva, projéteis, chefe e salvar/carregar não existem; os números de vida, dano e velocidade são **pontos de partida**.
