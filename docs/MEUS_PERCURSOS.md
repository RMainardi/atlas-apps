# Meus percursos (Saúde.ia, ciclo 157)

Guardar um caminho, dar nome, seguir de novo com seta e voz e mandar para alguém. Abre em **Treinos › Onde treinar › Meus percursos**, para quem corre, caminha, pedala ou faz trilha. Depois do primeiro percurso guardado, ganha uma linha própria na aba Treinos.

- **Entra por três lados:** "Guardar percurso" no detalhe de uma atividade com GPS, um arquivo GPX (gravado ou só desenhado, trilha ou rota) ou um link recebido.
- **Seguir** usa o acompanhamento do ciclo 136. "Seguir ao contrário" inverte a ordem dos pontos.
- **Dados:** `per157`, até 40 percursos com nome, esporte, desenho e origem (`gps`, `gpx` ou `link`). O desenho é simplificado (3 m) e vai sem horários nem ritmo. Entra na cópia de segurança.

## Enviar sem mostrar a casa

- Percurso gravado já vem com "Esconder o começo e o fim" marcado, com o mesmo corte das imagens (`semCasa`). Sobra o maior trecho seguido, sem atalhos que não existem. Rota só desenhada vai inteira, e a pessoa pode marcar a opção.
- Percurso curto, em que não sobram 500 m, só vai inteiro, com aviso na tela.
- O arquivo GPX para o relógio leva o percurso completo, e a tela diz isso.
- O link tem no máximo 2.000 caracteres. Se não couber, o desenho é simplificado mais, até 20 m de diferença (a voz avisa quem se afasta 50 m). Acima disso, o app pede para usar o GPX.

## Receber

O código passa pela mesma conferência dos dados salvos: pontos no mapa, quantidade, tamanho e nome em uma linha. Nada é salvo sem toque, e a tela lembra que o app não sabe se o caminho é seguro ou aberto ao público.

Testes: bloco `meus_percursos` em `tests/test_regressoes.py`.
