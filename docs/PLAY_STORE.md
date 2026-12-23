# Publicar o ATLAS na Google Play: roteiro e rascunhos

Atualizado em 17/12/2026. Os textos abaixo são rascunhos para colar na Play Console. Revise antes de enviar.

## 0. Decisões antes de começar
1. **Tipo de conta na Play Console.**
   - *Pessoal*, criada depois de 13/11/2023: exige teste fechado com **12 testadores por 14 dias seguidos** antes de liberar a produção.
   - *Organização*, com CNPJ e D-U-N-S: não tem essa exigência, mas a verificação da empresa demora mais.
2. **Pacote para a loja.** A Play exige **AAB** para apps novos. O CI gera os 10 AABs no artefato `atlas-aab-play-store`, além dos APKs para distribuição direta.
3. **Assinatura.** Use a *Assinatura de apps do Google Play*. A chave atual (segredo do GitHub) vira a **chave de upload**. Guarde o backup da chave fora do GitHub.
4. **Começar por 1 ou 2 apps.** Sugestão: Saúde.ia e finanças.ia, os de maior apelo. Os demais entram depois, reaproveitando as declarações.

## 1. Itens comuns a todos os apps
| Item na Play Console | Resposta sugerida |
|---|---|
| Política de privacidade | URL pública: `https://rmainardi.github.io/atlas-apps/privacidade.html` |
| Acesso ao app | Nenhuma restrição: não há login. Informe que o app abre direto, sem conta. |
| Anúncios | Não contém anúncios |
| Público-alvo | 18 anos ou mais (evita as regras do programa Famílias na primeira publicação) |
| Classificação de conteúdo | Questionário IARC: sem violência, sexo, drogas ou apostas; sem interação entre usuários; sem compras |
| Apps governamentais / notícias | Não |
| Recursos financeiros (declaração) | finanças.ia: "app de gestão financeira pessoal, sem empréstimo, investimento ou pagamento". Demais: nenhum recurso financeiro |
| Segurança dos dados | Ver seção 3 |

## 2. Textos da loja (título até 30 caracteres, breve até 80)
| App | Título | Descrição breve |
|---|---|---|
| Hub | MR | Seus apps ATLAS num só lugar, com dados guardados só no seu aparelho. |
| vida | vida.ia: hábitos e diário | Hábitos, diário de humor e foco da semana, sem conta e sem anúncios. |
| finanças | finanças.ia: controle de gastos | Gastos, cartões e extratos OFX/CSV, com perguntas e dados no aparelho. |
| saúde | Saúde.ia: corrida e peso | Corrida com GPS e voz, planos de treino, cinta cardíaca e balança Bluetooth. |
| foco | foco.ia: tarefas e foco | Tarefas, Pomodoro, séries recorrentes e importação de agenda. |
| estudo | estudo.ia: questões e revisão | 1000 questões originais (ENEM, concursos e escola) e revisão espaçada. |
| casa | casa.ia: compras e casa | Lista de compras, cardápio e tarefas da casa, compartilháveis pelo WhatsApp. |
| pessoal | pessoal.ia: assistente | Organize pedidos e decisões com revisão e histórico à prova de alteração. |
| gestão | gestão.ia: rotinas de DP | Conferência de ponto e folha, checklist documental e trilha de auditoria. |
| autônomo | autônomo.ia: agenda e clientes | Agenda, orçamentos, retorno de clientes e agendamento por link. |

**Descrição completa: modelo (adapte por app)**
> [Descrição breve.] Sem cadastro, sem anúncios e sem servidores: os dados ficam guardados e protegidos no seu celular. Você faz backup e compartilha só quando quiser.
> O que você pode fazer: [3 a 6 funções do app, uma por linha].
> Privacidade: seguimos a LGPD. Veja a política em [URL].
> Contato: atlas.ecossistema@gmail.com

**Imagens:** ícone 512×512, imagem de destaque 1024×500 e pelo menos 2 capturas de celular. O teste no Android emulado (CI, artefato `emulador-relatorio`) já gera capturas que servem de ponto de partida.

## 3. Segurança dos dados (rascunho)
Para a Google, "coleta" é dado enviado para fora do aparelho. O Saúde.ia envia um dado, e só se a pessoa ativar o clima: a localização aproximada do início da atividade (cerca de 1 km), ao MET Norway. Por isso:
- **Coleta ou compartilha dados de usuários?** Declare a localização aproximada, opcional, para funcionalidade do app. Confira nas regras atuais da Google se o caso é coleta, compartilhamento ou processamento efêmero.
- **Criptografia em trânsito:** sim, HTTPS. Os dados ficam criptografados no aparelho com chave do Android Keystore.
- **O usuário pode pedir a exclusão?** Sim: "Apagar dados" no app ou desinstalar. Informe também o e-mail de contato.
- **Atenção:** o compartilhamento iniciado pelo usuário (WhatsApp, arquivo de backup, link de agendamento) não conta como coleta, desde que seja sempre a pessoa que toca para enviar. Mantenha assim.
- Se no futuro houver Health Connect, tutor com IA ou envio pela API do WhatsApp, a resposta muda (ver docs/INTEGRACOES.md).

## 4. Declarações específicas do Saúde.ia
### 4.1 Serviço em primeiro plano: localização
O Saúde.ia usa `FOREGROUND_SERVICE_LOCATION` para gravar a atividade com a tela desligada. Na Play Console (Conteúdo do app › Serviços em primeiro plano):
- **Tipo:** localização. **Uso:** "Gravação de treino iniciada pelo usuário (corrida, pedal, caminhada); o rastreamento para quando o usuário toca em Concluir ou Descartar."
- **Vídeo**, até 1 min, gravado no celular:
  1. abrir o Saúde.ia;
  2. tocar em "+ Registrar atividade" e depois em Corrida;
  3. permitir a localização;
  4. mostrar a notificação "Gravando atividade";
  5. bloquear a tela;
  6. desbloquear e mostrar a distância atualizada;
  7. tocar em Concluir.
- **Não pedimos `ACCESS_BACKGROUND_LOCATION`.** A localização só é usada com a gravação ativa e a notificação visível. Se a Google considerar o caso equivalente a localização em segundo plano, valem as exigências extras: formulário, vídeo e aviso em destaque. O aviso já aparece no app antes de pedir a permissão.

### 4.2 Bluetooth
`BLUETOOTH_SCAN` (com `neverForLocation`) e `BLUETOOTH_CONNECT`. Uso: cinta cardíaca e balança. Não exige formulário específico, mas descreva o uso na ficha.

### 4.3 Declaração de apps de saúde
Marque: **condicionamento físico e bem-estar** (atividades, treinos, peso).
- Não é dispositivo médico.
- Não faz diagnóstico.
- As estimativas (previsão de provas, zonas de frequência cardíaca, IMC) são informativas.

Inclua na ficha: "Não substitui orientação médica ou de profissional de educação física."

## 5. Teste fechado (conta pessoal)
1. Crie a faixa **Teste fechado** com a lista de e-mails, de **14 a 15 pessoas**, para ter folga.
2. Os testadores entram pelo link de participação e **instalam pela Play**, não pelo APK.
3. Peça uso real durante os 14 dias e guarde os comentários. A Google pergunta sobre o teste ao liberar a produção.

## 6. Ordem sugerida
1. Criar a conta e decidir o tipo (seção 0).
2. Publicar o Saúde.ia no teste interno com o AAB do CI.
3. Preencher as seções 1, 3 e 4 e gravar o vídeo da 4.1.
4. Teste fechado por 14 dias, se a conta for pessoal.
5. Produção. Depois, repetir para os demais apps.

## Fontes
- Requisitos de teste para contas pessoais novas: https://support.google.com/googleplay/android-developer/answer/14151465
- Serviços em primeiro plano (declaração e vídeo): https://support.google.com/googleplay/android-developer/answer/13392821
- Localização em segundo plano: https://support.google.com/googleplay/android-developer/answer/9799150
- Tipos de serviço em primeiro plano no Android 14: https://developer.android.com/develop/background-work/services/fgs/service-types
