# Dados e percurso na foto (Saúde.ia, ciclo 92)

Na atividade: "Colocar os dados na foto".

- Números e percurso são blocos separados: um dedo move, dois dedos aumentam. Também há controle de tamanho e setas do teclado.
- Dados: distância, ritmo, tempo, subida, calorias, FC média e data.
- Até 3 pessoas na mesma foto: a sua atividade, dados digitados ou arquivo GPX (traz o percurso).
- Formatos: story (1080 × 1920), post (1080 × 1350) e original.
- "Sem fundo" gera um PNG transparente para colar sobre vídeo ou story.
- Calorias: estimativa de 1,036 kcal por kg e km correndo e 0,75 caminhando, com o último peso registrado. Sem peso, o dado não aparece.
- A foto escolhida no editor não é guardada no app nem enviada a servidor. No Android 10 ou mais novo, a imagem vai para a galeria (Imagens/MR) e abre a lista de apps. Em versões antigas, a pessoa escolhe onde salvar.
- O percurso mostra só o desenho, sem mapa nem nomes de ruas.
- O percurso sai sem o começo e o fim, para não mostrar onde a pessoa mora. "Esconder começo e fim" mostra inteiro só naquela imagem.

## Compartilhar (ciclo 123)

- Antes, o botão Compartilhar abria no Android a janela de salvar arquivo e, ao mesmo tempo, o WhatsApp só com o texto: a imagem não ia.
- Agora abre uma prévia com quatro caminhos: enviar a imagem (lista de apps), usar uma foto, enviar só o texto no WhatsApp ou salvar. Nada sai antes do toque.
- No Android 9 ou mais antigo, a pessoa escolhe onde salvar a imagem.
- A imagem traz a data por extenso e deixa de fora números vazios (subida zero, distância em yoga ou musculação). O percurso continua sem o começo e o fim.

## Colagem e mais dados (ciclo 158)

- Aba Fotos: 1, 2, 3 ou 4 fotos na mesma imagem, com 11 modelos de colagem. Escolher várias fotos de uma vez monta o modelo sozinho; os quadros vazios recebem as outras fotos já guardadas na atividade.
- Tocar em um quadro escolhe, troca, tira ou muda a foto de lugar. Cada foto tem o próprio enquadramento e zoom. Borda: nenhuma, fina ou larga, com cor.
- "Foto por cima": até 4 fotos soltas, com moldura, que se movem, aumentam e inclinam, sobre uma foto ou sobre um modelo.
- Com quadro vazio, a imagem não é compartilhada: o app diz quantas fotos faltam.
- Dados novos, desligados até a pessoa escolher: tempo total, melhor km, altitude máxima, FC máxima, passos por minuto, esforço, soma da semana e do mês, horário. Há também gráfico de altitude e uma frase livre.
- Estilo: coluna, linha, grade ou destaque; faixa escura ou clara atrás dos números; com ou sem o nome de cada dado.
- Números, percurso e frase ficam sempre inteiros dentro da imagem. Antes, dava para arrastar o bloco até sair cortado.
- Formato quadrado (1080 × 1080). "Original" vale só para uma foto.
- As fotos da colagem não são guardadas no app nem enviadas a servidor. FC máxima, como FC média e calorias, bloqueia o print de tela.

## Sem fundo na primeira tela (ciclo 362)

- Compartilhar mostra os modelos lado a lado: Com fundo (a imagem de antes, com o avatar), Percurso e números, Números, Em linha e Só o percurso. Os quatro últimos são PNG transparente, para pôr sobre a foto no Stories. Atividade sem percurso mostra só os de números.
- Letra clara, com sombra leve, ou escura, para foto clara. O modelo e a cor escolhidos ficam lembrados no aparelho.
- O percurso continua sem o começo e o fim em todos os modelos.
- **Copiar imagem:** no Android 10 ou mais novo, a imagem vai para a galeria (Imagens/MR) e o endereço dela para a área de transferência. Sem permissão nova. Onde não dá para copiar, o botão não aparece. Cada app decide se aceita colar imagem.
- Teste: bloco `modelos_sem_fundo` em `tests/test_regressoes.py`.
