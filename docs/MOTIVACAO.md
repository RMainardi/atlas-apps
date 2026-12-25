# Motivação e movimento (Saúde.ia, ciclo 89)

## O que entrou
- **Início (ciclo 124):** a semana em 7 marcas, com a meta e a pista pequena; semanas seguidas; nível, medalhas e a próxima prova perto viram atalhos. Pontos do mês e progresso do nível ficam na tela de medalhas.
- **Missão do dia:** abre a tela quando não há plano, prova na semana nem recuperação. Com o próximo treino em outro dia ou na recuperação, vira uma linha no cartão da semana. Em dia de treino do plano ou na semana da prova, não aparece.
- **Movimento:** luz que percorre a pista, volta que avança com a meta, comemoração de medalha e de meta, respostas ao toque.
- **Aparência:** 8 cores de fundo, tema automático, claro ou escuro, e movimento ligado ou reduzido.
- **Seu ano no Início (ciclo 142):** em dezembro (o ano atual) e janeiro (o ano que passou), um cartão leva à retrospectiva, com pelo menos 3 atividades no ano. "Ocultar" vale até o ano seguinte.
- **Avatar de cada pessoa (ciclo 360):** em Você › Perfil, a pessoa monta o próprio avatar e ele corre o trajeto e comemora as medalhas no lugar do Zippi. As escolhas ficam em `state.av360` e entram na cópia de segurança. A foto de uma camiseta é recortada no aparelho, e só o recorte pequeno é guardado. Tudo está liberado; itens só do PRO ficam para depois.
- **Avatar na imagem e número da prova (ciclo 361):** na tela de compartilhar, o avatar aparece ao lado do trajeto, e "Tirar o avatar" fica lembrado no aparelho. Nos seis dias antes de uma prova salva e no dia dela, ele usa o número de peito com o nome da prova: na imagem, no trajeto, na medalha e nas telas paradas.
- **Zippi em movimento (ciclo 350, teste):** no detalhe de corrida, caminhada, trilha e pedal com trajeto, "Ver o Zippi no trajeto" mostra o mascote percorrendo o mapa em 6 a 12 segundos, no ritmo gravado, sem contar pausas. Ele também se mexe no cartão de medalha, no visual Impacto. É desenhado na hora, no aparelho, sem vídeo, imagem ou internet. Com movimento reduzido, o botão não aparece e a medalha fica parada. Um personagem mais realista fica para depois do teste.

- **Volta ao app (ciclo 370):** só para quem aceita, e tudo se desliga em ☰ › Lembretes.
  - Depois de concluir uma gravação, um convite único para o lembrete, com dias e horário sugeridos. Quem já usa lembretes recebe só a oferta do resumo e do convite para voltar.
  - Na segunda-feira, o resumo da semana que passou vai junto do aviso do dia. Não sai em véspera ou dia de prova, nem depois de semana vazia. No Início, o cartão fica de segunda a quarta, ou até "Entendi".
  - Com 10 e com 21 dias sem abrir o app, um convite leve para voltar. Depois, silêncio até a pessoa abrir de novo.
  - Quem liga o lembrete pelo plano em 4 perguntas continua recebendo só os treinos do plano.

## Referências e escolhas
| Referência | O que mostra | Como usamos |
|---|---|---|
| Mazeas et al., JMIR 2022 (16 estudos, 2.407 pessoas) | efeito pequeno a médio sobre a atividade física, menor depois que a intervenção termina | medalhas, níveis e missões ligados a mexer o corpo |
| INSEAD Knowledge, sequências de consumo | destacar uma sequência quebrada reduz a vontade de continuar | a tela nunca diz que a sequência foi perdida |
| Duolingo (UX Magazine) | sequência mais fácil de manter aumentou a permanência | a sequência é por semana, não por dia |
| Strava, Nike Run Club | desafios, recordes e conquistas | já existentes, agora reunidos no medalheiro |

## Limites que adotamos
- O objetivo é a pessoa voltar com frequência e se mexer, não ficar horas olhando a tela.
- Depois de três dias seguidos de treino, a missão sugere descanso.
- Distância e velocidade não dão pontos, para não incentivar exagero.
- Sem mensagem de culpa, sem contagem regressiva falsa e sem notificação que a pessoa não aceitou.

## Pontos (mesma regra prevista para o ranking PRO)
10 por dia ativo, 5 por atividade (até 2 por dia), 20 por semana com 3 dias ativos, 15 por prova salva concluída. Atividade digitada à mão vale cerca de metade.
