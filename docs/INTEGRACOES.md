# Avaliação das integrações externas (frentes 029, 059, 078, 079, 089 e 099)

Data: 17/12/2026. Situação: **avaliadas, nenhuma implementada.** Todas quebrariam a regra atual do ATLAS, em que nada sai do aparelho e não há servidor. Por isso cada uma exige uma decisão de produto antes de virar código.

## Resumo
| Frente | Integração | Viável agora? | Principal obstáculo | Recomendação |
|---|---|---|---|---|
| 029 | Open Finance (finanças.ia) | Não diretamente | Só instituições participantes recebem dados; um app como o ATLAS precisa de parceiro e contrato | Manter a importação OFX/CSV; reavaliar com parceiro agregador |
| 059 | Tutor com IA (estudo.ia) | Sim, com custo | Exige internet, chave de API e envio de texto a um provedor | Piloto opcional e desligado por padrão, só com a pergunta da questão |
| 078 | Gmail/Outlook (pessoal.ia) | Difícil | Leitura de e-mail é escopo restrito, com verificação e avaliação de segurança | Começar só por "enviar" e agenda, sem ler a caixa |
| 079 | Execução agendada com limite de custo | Parcial | Sem servidor, só roda com o app aberto ou por lembrete | Lembretes locais (já existem) + limite diário de execuções simuladas |
| 089 | Senior/GPWay (gestão.ia) | Não sem contrato | APIs do cliente exigem credenciais corporativas e acordo de TI | Importar exportações (CSV) do sistema, como no ponto |
| 099 | WhatsApp Business API | Possível, com custo e servidor | Cobrança por mensagem, servidor para webhooks e número verificado | Manter os links wa.me com envio manual; API só para empresa com volume |

## 029: Open Finance
- O Open Finance funciona com transmissor, receptor e consentimento do cliente. Quem recebe os dados precisa ser instituição participante ou parceira de uma.
- A Resolução Conjunta nº 21 (22/10/2026) criou a figura da "instituição integradora": uma receptora que, por contrato, repassa dados a uma entidade parceira. Agregadores como Pluggy e Belvo atuam nesse espaço.
- Para o ATLAS, isso significa contrato com um agregador, servidor ou SDK do parceiro e dados de terceiros passando por fora do aparelho. Muda a política de privacidade e a responsabilidade na LGPD.
- **Decisão sugerida:** continuar com a importação de extrato OFX, que já existe e é 100% local. Reavaliar se houver modelo de negócio que pague o agregador.

## 059: Tutor com IA
- Explicar uma questão errada ou gerar outra parecida exige um modelo de linguagem. Hoje isso significa chamar uma API paga pela internet.
- **Riscos:** custo por uso, dados de estudo enviados a terceiros e respostas erradas, que exigem revisão.
- **Desenho mínimo:**
  - Botão "Explicar com IA", desligado por padrão.
  - Envia só o enunciado e as alternativas, sem dados pessoais.
  - A chave fica com o usuário ou com um servidor nosso, com limite diário.
  - Aviso de que a explicação pode conter erros.
- Exige atualizar a política de privacidade (novo destinatário de dados).

## 078: Gmail e Outlook
- No Google, ler e-mails exige escopos restritos. O app passa por verificação e, se os dados passarem por servidor, por avaliação de segurança anual (CASA).
- Escopos menores, como só enviar (gmail.send) ou só agenda, têm caminho mais simples.
- No Outlook (Microsoft Graph) o caminho é parecido: registro do app, consentimento do usuário e, para organizações, aprovação do administrador.
- **Decisão sugerida:** fase 1 só com "enviar rascunho aprovado" e "criar evento", com o token no aparelho e sem servidor. Ler a caixa de entrada fica para depois da verificação.

## 079: Execução agendada com limite de custo
- Sem servidor, nada roda com o celular desligado ou o app fechado. O Android permite alarmes e lembretes, que o ATLAS já usa.
- **Proposta:** manter tudo simulado e acrescentar:
  - limite diário de ações (já existe: limit8);
  - pausa global (bloqueio global, C75);
  - registro selado de cada execução (C75).
- Execução real em nuvem só junto com as integrações 078 e 099.

## 089: Senior / GPWay
- Integrar com o sistema de ponto e folha do cliente exige credenciais corporativas, contrato e liberação da TI do cliente.
- **Alternativa já pronta:** a conferência de ponto do gestão.ia importa CSV. O caminho mais rápido é documentar como exportar o espelho de ponto do sistema e mapear as colunas.
- Rotinas de RPA no próprio Senior (como a apuração diária) ficam fora do app e são feitas pelo usuário.

## 099: WhatsApp Business API
- A Meta cobra por mensagem entregue desde 1º/7/2025. A tabela mudou de novo em 2026: há relatos de que mensagens dentro da janela de 24 h passaram a ser cobradas a partir de 1º/10/2026. **Confirme a tabela vigente antes de orçar.**
- **Exige:** número verificado, modelos de mensagem aprovados e servidor para receber respostas (webhooks), o que tira os dados do aparelho.
- **Hoje o ATLAS usa links wa.me:**
  - grátis;
  - sem servidor;
  - a pessoa confere e envia cada mensagem, o que é coerente com "nunca enviar sozinho".
- **Decisão sugerida:** manter wa.me. A API só faz sentido para uma empresa com volume, como lembretes automáticos de agenda, com contrato e servidor próprios.

## Fontes
- Banco Central, Resolução Conjunta nº 1/2020 (redação dada pela Resolução Conjunta nº 21/2026): https://normativos.bcb.gov.br/Lists/Normativos/Attachments/51028/Res_Conj_0001_v10_P.pdf
- Google, verificação de escopos restritos: https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification
- Google, avaliação de segurança (CASA): https://support.google.com/cloud/answer/13465431
- Meta, preços da WhatsApp Business Platform: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing
