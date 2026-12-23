# Proposta: área de membros e planos (Saúde.ia)

**Situação:** proposta, não implementada. Hoje o app funciona sem conta e sem servidor. O primeiro passo já está pronto: o envio de provas sem login (“Divulgar uma prova”, aprovado pelo ATLAS).

## Planos sugeridos
| | Gratuito | PRO (pessoa) | Assessoria (equipe) |
|---|---|---|---|
| Calendário, filtros, distância de você, resultados | ✔ | ✔ | ✔ |
| Divulgar prova (com aprovação) | ✔ (fila normal) | ✔ prioridade e selo “Organizador” | ✔ ilimitado |
| Criar evento próprio (treinão, desafio, corrida de grupo) | — | 1 por mês | ilimitado |
| Grupo do evento dentro do app (tempo limitado) | — | sim: o criador é admin, o grupo existe da inscrição até 7 dias depois do evento | grupos fixos da equipe |
| Ranking e resultados do evento | — | do evento | por atleta e por turma |
| Atletas vinculados (planilhas, treinos enviados) | — | — | ex.: até 50 atletas |
| Página pública da assessoria no calendário | — | — | ✔ |

Os preços ficam para depois de testar com usuários.

## O que é preciso para sair do papel
1. **Servidor e contas:** login (e-mail ou Google), banco de dados e moderação. Isso muda a regra atual de “nenhum dado sai do aparelho” só para quem usar a área de membros, e exige atualizar a política de privacidade (LGPD: base legal, retenção e exclusão).
2. **Pagamento:** na Play Store, assinaturas digitais devem usar o Google Play Billing.
3. **Grupo do evento:** mensagens com moderação (denúncia, bloqueio, regras), um responsável pelos conteúdos e exclusão automática ao fim do prazo.
4. **Custos:** hospedagem (Firebase ou Supabase têm planos gratuitos para começar), domínio e tempo de moderação.

## Ranking de uso (decidido em 21/12/2026: junto com o PRO, com conta e servidor)
**Prêmio previsto:** os 5 primeiros do mês ganham 1 mês de PRO.

**Pontuação sugerida (mensal, zera todo dia 1º):**
- 10 pontos por dia ativo, com no máximo 1 dia contado por data.
- 5 pontos por atividade de pelo menos 10 minutos, com no máximo 2 por dia.
- 20 pontos por semana com pelo menos 3 dias ativos.
- 15 pontos por prova concluída que estava salva.
- Nada de pontos por distância ou velocidade: quem está começando concorre em pé de igualdade, e a regra não incentiva exagero.

**Contra fraude:**
- Os pontos são calculados no servidor a partir das atividades sincronizadas. O app não envia a pontuação pronta.
- Atividades manuais valem metade.
- São descartadas sobreposições de horário, velocidades impossíveis por modalidade (já usamos esses limites na gravação) e importações de GPX duplicadas.
- Os top 5 passam por revisão manual antes do prêmio.

**Privacidade (LGPD):**
- Participação opcional, ativada pela pessoa.
- No ranking aparecem só o apelido e a cidade (opcional), nunca trajetos.
- Base legal: consentimento.
- Quem sai do ranking tem os dados apagados.
- O regulamento da premiação fica publicado no app.

**Telas:** "Ranking do mês" (top 50 e a sua posição), "Como pontuar" e o histórico dos vencedores.

## Plano Assessoria (aprovado em 21/12/2026 como direção)
**Cadastro da assessoria:**
- Nome, cidade, modalidades, logo e responsável técnico.
- Se houver prescrição de treino, registro no CREF do treinador, que dá o selo "Assessoria verificada".
- Atletas entram por link ou código de convite enviado pelo WhatsApp.

**Comunidade geral (aberta):**
- Página pública da assessoria, que aparece também no calendário de provas ("quem vai correr esta prova").
- Feed com os treinos que os atletas escolherem compartilhar, com curtidas e comentários.
- Treinões e eventos abertos por tempo limitado, com inscrição pelo app.
- Ranking interno do mês, como vitrine para novos alunos.

**Área de membros (só atletas vinculados):**
- Planilhas e treinos do treinador enviados ao app do atleta, que toca com aviso por voz como os treinos estruturados.
- Avisos e chat do grupo, com moderação.
- Presença nos treinos presenciais.
- Provas da equipe: quem vai, metas de tempo e resultados.

**Painel do treinador:**
- Atletas que treinaram ou não na semana, carga de cada um e quem está parado.
- Alertas, como "3 atletas sem treinar há 10 dias" e "carga subiu muito".
- Treinos feitos comparados com os prescritos.

**Modelo:**
- Mensalidade da assessoria por faixa de atletas, com o PRO incluído para eles.
- Cada assessoria traz a equipe inteira para o app.

**Privacidade:**
- O atleta escolhe o que a assessoria vê: treinos, carga e saúde podem ser marcados separadamente.
- Ao sair da assessoria, o acesso dela termina na hora.

**Depende de:** contas, servidor e moderação, a mesma base do PRO e do ranking.

## Ordem sugerida
1. Medir o interesse com o envio sem login (já disponível).
2. PRO sem grupo: evento próprio por mês, publicado no calendário depois de aprovado.
3. Contas e servidor, com o ranking mensal (top 5 ganham 1 mês de PRO).
4. Grupo do evento (tempo limitado).
5. Plano Assessoria.
