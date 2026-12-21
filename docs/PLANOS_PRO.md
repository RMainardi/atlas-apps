# Proposta: área de membros e planos (saúde.ia)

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

## Ordem sugerida
1. Medir o interesse com o envio sem login (já disponível).
2. PRO sem grupo: evento próprio por mês, publicado no calendário depois de aprovado.
3. Grupo do evento (tempo limitado).
4. Plano Assessoria.
