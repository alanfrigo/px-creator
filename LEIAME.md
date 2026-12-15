# pixel-anim-vfx-kit

Skill do Claude Code + kit de código para fazer **animação, VFX e game feel em pixel art nativo** (sem ampliar,
sem antialias, sem alfa parcial), com um validador que impede os erros mais comuns.

## Instalar

1. Instale Python 3.10+ e rode `pip install pillow`.
2. Copie esta pasta inteira (`pixel-anim-vfx-kit`) para uma destas:
   - **todos os projetos**: `C:\Users\<seu usuário>\.claude\skills\pixel-anim-vfx-kit\` (macOS/Linux: `~/.claude/skills/`)
   - **um projeto só**: `<seu projeto>\.claude\skills\pixel-anim-vfx-kit\`
3. Abra o Claude Code e escreva `/pixel-anim-vfx-kit` seguido do pedido, por exemplo:
   `/pixel-anim-vfx-kit faça um golpe de maça pesado com impacto em pedra`.
   A skill também é acionada sozinha quando o pedido fala de animação/VFX em pixel art.

## Conferir que está tudo certo (2 minutos)

```
cd pixel-anim-vfx-kit/kit
python -I examples/build_all.py        # deve terminar em VALIDATION OK
python -I tests/test_validator.py      # deve terminar em DEFECTS CAUGHT 18/18
python -I examples/demo_combat.py      # gera out/combat_polished.gif e out/combat_basic_vs_polished.gif
```

Abra o `out/combat_basic_vs_polished.gif`: à esquerda o golpe "só funciona", à direita o mesmo golpe com hit-stop,
tremor, flash em degraus, faíscas, cavacos, rastro e anel de choque. Essa diferença é o que a skill ensina a produzir.

## Usar num jogo seu

Copie `kit/` para o seu projeto e troque, nesta ordem: `kit/data/palette.json` (sua paleta, em rampas),
`kit/art/parts/*.px` (suas peças de cabeça/tronco/pernas), `kit/data/weapons.json` e `kit/data/vfx.json`.
Os geradores, o validador e as regras não mudam. A integração no motor (Godot, Unity, GameMaker...) está
descrita em `references/integracao-motor.md`: o kit gera os PNG e JSON; o seu jogo lê e toca.

## O que é e o que não é

- É um método com uma implementação de referência que roda. Paleta, personagem, armas e números são **exemplos originais**.
- Não vem com jogo, motor nem áudio. Os tempos são pontos de partida a testar jogando.
- O kit offline não desenha luz nem flash de tela (registra em `fx.log` o que o motor deve fazer).

## Exemplos prontos

A pasta `exemplos/` tem o resultado esperado: `combat_basic_vs_polished.gif` (esquerda sem feedback, direita com tudo) e `compare_stills.png` (cinco instantes lado a lado).
