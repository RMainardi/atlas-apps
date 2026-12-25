# Temas de datas importantes (Ciclo 380)

O app muda sozinho em datas importantes: enfeite no topo de todas as abas e um quadro no Início. As datas são calculadas no aparelho e valem sem internet. A pessoa esconde o quadro da vez no ✕ ou desliga tudo em Aparência › Temas de datas.

## Datas

| Tema | Quando |
|---|---|
| Natal | 18 a 25/12 |
| Ano Novo | 30/12 a 2/1, com contagem regressiva no dia 31 |
| Carnaval | do sábado à Quarta de Cinzas (calculado pela Páscoa) |
| Dia da Mulher | 8/3 |
| Páscoa | da sexta ao domingo |
| Dia Mundial da Corrida | primeira quarta-feira de junho |
| São João | 12 a 29/6 |
| 7 de Setembro | 7/9 |
| Outubro Rosa e Novembro Azul | enfeite no mês inteiro, quadro nos 7 primeiros dias |
| Dia das Crianças | 12/10 |

No Ano Novo, a abertura fica dourada, o avatar aparece de branco, a imagem de compartilhar ganha moldura e a primeira atividade do ano dá a medalha "Largada de 2027" (e assim por diante a cada ano).

## Maiores provas

O quadro mostra a cidade de dois dias antes até as 14h do último dia. A data vem do calendário de corridas; a lista de provas é `GR`, em `web/saude.html`. São desenhos próprios, sem logos nem marcas das provas. No dia 30/12 o Ano Novo fica na frente, com um botão para a São Silvestre.

## Mudar sem publicar versão

Edite `data/temas.json` e rode `python3 tools/corridas/coletar.py --so-temas`. Quando `data/corridas.json` chega à `main`, o app baixa junto com o calendário (a cópia do aparelho vale até 12 horas).

```json
{"temas":[
 {"id":"aniversario-sm","tema":"prova","cidade":"sm","de":"2027-05-17","ate":"2027-05-17","titulo":"Parabéns, Santa Maria!","texto":"Que tal um treino pela cidade?"},
 {"id":"patria","fora":true}
]}
```

- `tema` e `cidade` precisam existir no app (`TE` e `CI`). Desenho novo exige versão nova.
- O mesmo `id` de um tema do app troca esse tema; `fora: true` tira. `provas` com `fora: true` tira os quadros de todas as provas.
- Título até 40 caracteres, texto até 120. Entrada com erro é ignorada pelo app.
