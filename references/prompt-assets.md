# Como pedir um novo recurso isométrico a outro agente

Copie o bloco **Pedido** e substitua a ficha inicial por uma das fichas preenchidas ou por uma sua. Envie junto o acesso ao repositório. Escolha uma área ainda livre e um nome globalmente único; se houver conflito, combine outro nome antes de escrever. Os exemplos são propostas originais, não entradas existentes a modificar.

## Pedido

```text
Área: <area em snake_case, sem iso_>
Nome: <area>_<objeto>
Função e forma: <o que reconhecer a 1×; silhueta, frente, detalhe distintivo>
Reserva: <largura × profundidade em tiles>; Model: <w, d, height em unidades de mundo>
Movimento: <quadros N, fase, parte fixa e parte móvel>; vistas: <1 ou 4>
Materiais: <rampas, acento, remap ou None>; conexões: <lado, posição, altura ou nenhuma>
Prova visual específica: <o que deve continuar visível, em qual vista e fundo>

Crie a peça da ficha. Leia references/rct-style-guide.md, references/iso-rct.md,
kit/pxkit/iso.py, kit/examples/iso_park.py e kit/tests/test_iso.py antes de editar.
O contrato abaixo vale também para as fichas de exemplo.

Originalidade: crie desenho, nome, proporções, ornamentos e combinação de cores próprios.
Não baixe, guarde, trace, amostre ou copie arte de jogos. Não reproduza atração específica,
sprite, personagem, mascote, placa, logotipo ou interface de terceiros. Sem marcas ou nomes
reais na arte. Não use imagens externas na prévia.

Escopo: crie somente kit/examples/iso_<area>.py e kit/tests/test_iso_<area>.py.
Não altere o núcleo, a paleta, iso_park.py, build_all.py, gallery.py, validate.py,
README ou SKILL. Não grave em kit/out. O coordenador integra o catálogo. Se faltar
uma rampa, peça ao coordenador; não invente RGB. Com -I, configure os caminhos de
importação relativos a __file__ como nos exemplos e testes do kit.

No módulo, exponha:
  catalogue() -> dict[str, tuple[list[Model], int, tuple[int, int], dict | None]]
  Cada nome aponta para (frames, rotations, footprint, remap).
  frames é uma lista não vazia de Model, inclusive para peça estática.
  footprint = (fw, fd) em tiles locais; Model(32*fw, 32*fd, height, parts, outline=True).
  Só para pisos planos, exponha também ground() -> dict[str, list[Image.Image]]
  com tile(paint) de 64×32 por entrada da lista. Cada linha é quadro OU variante;
  declare qual e em que ordem. Para área só de pisos, catalogue() retorna {}.

Modele em unidades de mundo, com z positivo para cima, passos de altura 8 e desnível 16.
Use Box, Ellipsoid, Cylinder, ramp, gable, pyramid ou Convex conforme a forma.
Um material (p, n, s) recebe ponto e normal no modelo e tom da câmera; devolva
(nome_da_rampa, tom) ou None para um recorte. Para piso, paint(x, y) devolve (rampa, tom).
Use flat para sólidos e glow só para luz própria. Mantenha topo 2, esquerda 3,
direita 4 antes de ajustes. Use h com semente fixa se precisar de textura.
Sem contorno nos encaixes de terreno. Dê 4 vistas a peças assimétricas e 1 às
simétricas sem conexão direcional. Mantenha w, d, height e ancoragem fixos no ciclo;
inclua o ponto mais alto de todos os quadros. Exporte só 0…N−1.

Escolha rampas de kit/data/palette.json e kit/art/iso/ramps.json, 3–4 tons principais por material e no máximo
24 RGB opacos distintos por folha inteira. Alfa só 0 ou 255. Para trocar a cor,
use scheme(src, dst) entre rampas de seis tons; isole a rampa personalizável.
Não suavize, misture cores ou redimensione o sprite de produção.

Em if __name__ == "__main__": crie /tmp/orca-px/<area>/ e grave preview.png nessa pasta.
Para cada entrada, chame img, cell, origin = sheet(frames[0], rotations, frames=frames,
remap=remap). Monte a prancha com todas as vistas em colunas e os quadros em linhas;
inclua os pisos se houver. Mostre também a peça sobre grama e caminho na mesma escala.
Amplie a prancha 3× por vizinho mais próximo. Abra o PNG, reveja a 1× e 3×, corrija
o modelo e gere de novo até passar na prova visual da ficha.

Escreva um teste executável com assert, sem framework, visando menos de 30 s.
Verifique RGBA, alfa binário, paleta, limite de 24 cores na união da folha, células
não vazias, dimensões e origin de cada vista/quadro contra a base prevista. Verifique
um resultado visual próprio da ficha. Havendo animação, renderize N e 0 por vista,
compare os bytes, prove que outro quadro muda e inspecione a passagem de N−1 a 0.
Havendo remap, confirme máscara opaca e origem idênticas, mudança real só na rampa
escolhida e preservação dos índices. Para encaixes, teste dois vizinhos nas quatro
câmeras; para piso contínuo, teste cobertura sem lacunas nem sobreposição.
No sucesso, imprima <AREA> OK, com o nome da área em maiúsculas.

Na raiz, substitua <area> e execute:
  cd kit
  /tmp/pxvenv/bin/python -I examples/iso_<area>.py
  /tmp/pxvenv/bin/python -I tests/test_iso_<area>.py
  /tmp/pxvenv/bin/python -I tests/test_iso.py

Entregue caminhos dos dois arquivos, nome, footprint, vistas, quadros, remap, comandos
e resultados reais, caminho de preview.png, o que viu a 1× e limitações restantes.
```

## Fichas preenchidas

Use cada ficha no lugar das sete primeiras linhas do [pedido](#pedido). As medidas, formas e nomes abaixo são decisões de desenho para esta encomenda.

### Loja — sucos

```text
Área: shop_citrus
Nome: shop_citrus_juice_bar
Função e forma: quiosque de sucos com frente +x, balcão baixo e cobertura escalonada;
no topo, dois gomos de alturas diferentes e uma folha inclinada, sem letras.
Reserva: 1×1; Model: 32, 32, 42. Corpo 22×22×18; gomos até z=40.
Movimento: estático, N=1; vistas: 4.
Materiais: cream nas paredes, wood no vão, orange nos gomos, foliage na folha,
red na faixa do balcão com scheme("red", "teal"); conexões: atendimento em +x,
centrado em y=16, abertura de largura 14 entre z=8 e z=15.
Prova visual específica: nas vistas 0 e 3, distinguir vão escuro e faixa do balcão
sobre calçada; no remapeamento apenas a faixa muda, nunca os gomos ou a folha.
```

### Atração — plataformas de maré

```text
Área: ride_tide
Nome: ride_tide_lifts
Função e forma: duas plataformas arredondadas sob um arco baixo e assimétrico;
três aletas de alturas diferentes no pilar de trás. Frente +x aberta para embarque.
Reserva: 2×2; Model: 64, 64, 58. Centros das plataformas em (32,18) e (32,46),
raio 10; travessa acima de z=44; aleta mais alta até z=56.
Movimento: N=8; mantenha arco, guias e base fixos. Pisos das plataformas em
z=12±8*cos(2π*(f%8)/8), em oposição de fase. Vistas: 4.
Materiais: iron na estrutura, blue nas bases, yellow nos guarda-corpos, cream nos
assentos; remap=None; conexões: nenhuma junta externa, acesso visual pelo lado +x.
Prova visual específica: sobre grama, nas vistas 0 e 2, reconhecer duas plataformas
separadas. Entre os quadros 0 e 4, a mais alta troca de lado sem mover os pés do arco;
o quadro 8 deve reproduzir o 0 e não entrar na folha.
```

### Cenário — floreira de praça

```text
Área: scenery_rosette
Nome: scenery_rosette_planter
Função e forma: floreira circular baixa de dois aros concêntricos, quatro moitas
iguais nos eixos e um botão central arredondado. Sem frente privilegiada.
Reserva: 1×1; Model: 32, 32, 18. Centro (16,16), raio externo 12; botão até z=16.
Movimento: estático, N=1; vistas: 1 por simetria de quarto de volta.
Materiais: cream nos aros, soil na terra, foliage nas moitas, pink no botão;
remap=None; conexões: nenhuma, deixe 4 u livres em cada borda da base.
Prova visual específica: sobre grama a borda clara deve separar a folhagem do chão;
sobre calçada, o botão deve sobressair. Compare as quatro renderizações antes de
exportar uma só coluna; as máscaras opacas devem coincidir.
```

## Checklist de revisão

- [ ] **Contrato:** nome único, área isolada, dimensões em unidades de mundo e reserva em tiles. Conferir [catálogo](../kit/examples/iso_park.py) e [API de geometria, materiais, `tile`, `sheet` e `scheme`](../kit/pxkit/iso.py).
- [ ] **Desenho:** aplicar [originalidade, escala e leitura a 1×](rct-style-guide.md). Conferir frente, oclusão e contraste sobre os dois pisos; inspecionar a prévia, não só o arquivo gerado.
- [ ] **Cor:** validar contra a [paleta](../kit/art/iso/ramps.json). Aplicar o alvo de 24 por folha, além da [verificação por célula](../kit/pxkit/validate.py).
- [ ] **Motor:** [origem e orientação](iso-rct.md) estáveis, sem cortes; distinguir linha de variante de linha de animação. Conferir o ciclo e as juntas quando existirem.
- [ ] **Prova:** teste da área e [testes de referência](../kit/tests/test_iso.py) após o último ajuste. Anexar resultados, localização da prévia e limitações. Não alterar o integrador.
