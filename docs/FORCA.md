# Força para quem corre (Saúde.ia, ciclo 97)

- 5 treinos sem equipamento, de 4 a 9 minutos, guiados por voz e sem internet: Primeira força, Quadril firme, Tronco firme, Pés e panturrilhas, Soltar depois da corrida.
- Biblioteca com 14 exercícios: passo a passo, o que evitar, versão mais fácil e mais difícil, figura animada própria.
- O treino feito entra nas atividades (musculação ou yoga e alongamento) e conta nas metas. Com menos de 1 minuto, nada é salvo.
- Sair do app pausa o treino. Não começa durante uma gravação por GPS.
- A sugestão de 2 vezes por semana segue a orientação da OMS para adultos: fortalecimento muscular em 2 ou mais dias por semana.
- Movimento reduzido: a figura fica parada na posição do exercício.

Os exercícios e as falas são gerais e **não foram revisados por um profissional de educação física**.

## Boneco em 3D (ciclo 390)

- Os 14 exercícios e os 5 treinos mostram um boneco em 3D no lugar da figura simples: gira com o dedo, tem vistas de frente, lado e costas, câmera lenta, pausa e corpo de homem ou de mulher. O músculo trabalhado aparece em laranja.
- No treino guiado, ele segue o lado pedido, troca de lado sozinho onde há alternância e para junto com a pausa.
- Tudo é desenhado no aparelho (WebGL, sem biblioteca e sem internet) e soma cerca de 140 KB ao app. Só um desenho fica ativo por vez, a no máximo 30 quadros por segundo.
- Sem WebGL, ou se o desenho falhar, volta a figura simples. Com movimento reduzido, o boneco fica parado na posição do exercício.
- Malha: MakeHuman, em CC0 (`docs/licencas/MakeHuman-CC0.txt`), gerada por `tools/gen_boneco3d.py`. As posições (`K3`) são nossas.
- Para incluir um exercício: texto em `EX` e duas posições em `K3`. O teste `boneco3d` confere apoio das mãos e dos pés e se nada atravessa o chão.

As posições **não foram revisadas por um profissional de educação física**.

## Musculação com o boneco (ciclo 480)

- Os exercícios sugeridos na ficha (`EX150.G`) também têm boneco, com barra, halteres, bancos, cabos e máquinas simplificadas, músculo em laranja, "Como fazer" e "Evite".
- Aparece na ficha (miniatura), em "Ver como fazer" no treino do dia e em Exercícios › Musculação, por grupo.
- O nome escrito pela pessoa leva ao boneco quando é igual, ignorando acentos e ligações, ou quando é um apelido comum (`APE`). Na dúvida, não mostra nada.
- Para incluir um exercício: uma chamada `g(nome, músculos, como fazer, evite, posições)`. A mão pode ser dada pelo que segura: `g` ponto fixo, `gv` a partir do ombro, `c` presa ao peito, `h` presa ao quadril.

Textos e posições também **não foram revisados por um profissional de educação física**.

## Explicação falada (ciclo 481)

- Fala pedida por botão usa `A64.ouve(texto)`, e não `A64.say`: tocar de novo recomeça (não enfileira), e trocar de tela, fechar ou sair do app cala.
- `A64.say` é para os avisos do treino. Eles interrompem a explicação e não são cortados pela troca de tela.
