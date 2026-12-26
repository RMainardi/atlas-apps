# Saúde.ia na Google Play: textos, respostas e chave

Atualizado em 23/12/2026. Os textos estão prontos para colar na Play Console. Criar a conta, pagar, aceitar os termos e enviar o app são passos do titular da conta.

## 1. Página da loja

- **Nome (até 30):** Saúde.ia: corrida e treinos
- **Descrição breve (até 80):** Grave corridas por GPS, siga planos com avisos por voz e veja sua evolução.
- **Categoria:** Saúde e fitness. **Tipo:** app, gratuito.
- **E-mail de contato:** mrgroup.hub@gmail.com (**vai mudar**, ver abaixo)
- **Site:** https://rmainardi.github.io/atlas-apps/
- **Política de privacidade:** https://rmainardi.github.io/atlas-apps/privacidade.html

**Descrição completa (até 4.000):**

> O Saúde.ia acompanha suas corridas, caminhadas e pedaladas, com os registros guardados no seu celular. Não precisa criar conta e não há anúncios.
>
> GRAVE SUA ATIVIDADE
> Distância, tempo e ritmo em letras grandes, com avisos por voz. A gravação continua com a tela apagada, e uma notificação mostra que ela está ativa.
>
> TREINE COM UM PLANO
> Treinos intervalados, corridas guiadas e planos de 3 km à maratona. Há também exercícios de força para quem corre.
>
> ENCONTRE PROVAS
> Calendário de corridas de rua com datas, distâncias e link para a página do organizador. A maioria das provas é do Rio Grande do Sul, com grandes maratonas do Brasil e de fora.
>
> VEJA SUA EVOLUÇÃO
> Trajeto, subidas, parciais por quilômetro, recordes e total por semana. Registre o peso à mão ou com uma balança Bluetooth compatível.
>
> CONECTE SEU RELÓGIO
> Se você permitir, o app lê do Health Connect os treinos, a distância e a frequência cardíaca que o relógio registrou. Ele não grava nada no Health Connect.
>
> SEUS DADOS
> Os registros ficam cifrados no aparelho. Você pode fazer backup e apagar tudo quando quiser. O clima nas atividades é opcional: ao ativar, o app envia só a localização aproximada do início da atividade a um serviço de meteorologia.
>
> REQUISITOS
> A gravação por trajeto precisa de GPS. A leitura do relógio precisa do Android 14 ou mais novo. Cinta cardíaca e balança são opcionais e precisam ser Bluetooth.
>
> O Saúde.ia não é um dispositivo médico. Ele não diagnostica, trata, cura nem previne doenças. As estimativas são informativas e não substituem a orientação de um profissional de saúde ou de educação física. Procure um médico antes de começar a treinar se tiver alguma condição de saúde.

**Imagens** (pasta `saude-ia/play-store/final` dos arquivos do projeto): ícone 512×512, destaque 1024×500 e 8 telas 1080×1920. As telas são do próprio app, com dados fictícios. Para gerar de novo: `python3 tools/build_web.py --repo RMainardi/atlas-apps && node tools/play_imagens.js`. Refazer antes da produção, porque o topo ainda diz "versão beta".

| Arquivo | Texto alternativo |
|---|---|
| destaque-1024x500 | Saúde.ia: corrida, treinos e provas, no seu ritmo |
| 1-gravando | Gravação de corrida com distância, tempo, ritmo e botão Pausar |
| 2-inicio | Início com o treino do dia, o botão Começar e os dias ativos da semana |
| 3-atividade | Corrida concluída com trajeto, subidas e parciais por km |
| 4-planos | Lista de planos de treino, de 3 km à maratona |
| 5-intervalado | Treino de tiros com a etapa atual, o tempo restante e o ritmo alvo |
| 6-provas | Calendário de corridas de rua por mês |
| 7-evolucao | Gráfico de quilômetros por semana |
| 8-forca | Treinos de força para quem corre, sem equipamento |

**Troca do e-mail do projeto.** O endereço vai mudar. Fazer antes do envio, só quando o novo já existir e receber mensagens:
1. `privacyEmail` em `atlas.config.json`. Vale para a política de privacidade, o menu do app, o site, "Divulgar uma prova" e a identificação enviada ao serviço de clima.
2. `policyVersion` no mesmo arquivo, porque a política muda e o app precisa pedir novo aceite.
3. E-mail de contato na página da loja e, na conta de desenvolvedor, o e-mail público do desenvolvedor.
4. Fora do app: `tools/corridas/coletar.py`, `docs/ROTEIRO_TESTE.md`, `docs/CALENDARIO_CORRIDAS.md`, `web/estudo.html`, `tests/test_shell.py` e a autoria em `.github/workflows/corridas.yml` e `tempo.yml`.

Manter o endereço antigo ativo por um tempo, porque versões já instaladas continuam mostrando ele.

## 2. Conteúdo do app

| Pergunta | Resposta |
|---|---|
| Acesso ao app | Todas as funções estão disponíveis sem conta |
| Anúncios | Não |
| Público-alvo | 18 anos ou mais, como na política de privacidade |
| Classificação indicativa | Sem violência, sexo, drogas, apostas ou conversa entre usuários |
| Compras no app | Não, hoje. Mudar quando houver plano PRO (seção 7) |
| Notícias, governo, recursos financeiros | Não |

## 3. Segurança dos dados

Para o Google, coletar é enviar dados para fora do aparelho. O que fica só no celular não entra: atividades, trajeto, peso, frequência cardíaca, fotos e dados do Health Connect.

| Pergunta | Resposta |
|---|---|
| O app coleta ou compartilha dados? | Sim |
| Tipo | Localização aproximada |
| Coletada ou compartilhada | Coletada. A ida ao MET Norway acontece após aviso e ativação pela pessoa, caso que a página do Google exclui de "compartilhada" |
| Processada só de forma temporária | Não. Não controlamos o que o serviço de meteorologia guarda |
| Obrigatória | Opcional |
| Finalidade | Funcionalidade do app |
| Criptografia em trânsito | Sim (HTTPS) |
| Forma de pedir a exclusão | Não. Nós não recebemos nem guardamos a localização. Os registros do aparelho são apagados pelo próprio app |

O Google chama de aproximada a localização em uma área de 3 km² ou mais. Por isso o app passou a arredondar o ponto para cerca de 2 km antes de enviar; com 1 km, o dado contaria como localização precisa.

## 4. Declaração de apps de saúde

- **Categoria:** Saúde e condicionamento físico › Atividade e condicionamento físico (*Activity and Fitness*). Não marcar nada em "Medical" nem pesquisa com pessoas.
- **Health Connect**, somente leitura:

| Permissão | Justificativa |
|---|---|
| READ_EXERCISE | Trazer para o histórico os treinos feitos no relógio, com tipo, data e duração, quando a pessoa toca em Conectar relógio. |
| READ_DISTANCE | Mostrar a distância desses treinos e somá-la à meta e à evolução semanal. |
| READ_HEART_RATE | Mostrar a frequência cardíaca média e máxima de cada treino importado. |

Os dados são lidos com o app aberto, ficam no aparelho, não são enviados, vendidos nem usados em anúncios.

## 5. Localização

- **Serviço em primeiro plano, tipo localização:** "A pessoa toca em Gravar e inicia uma corrida, caminhada ou pedalada. O app registra o trajeto, a distância e o ritmo, inclusive com a tela apagada. Uma notificação fica visível o tempo todo, com o botão Pausar. O serviço termina quando a pessoa conclui ou descarta a atividade. Se ele fosse interrompido ou adiado, o trajeto ficaria incompleto."
- **Localização precisa:** "Medir trajeto, distância e ritmo de um treino em tempo real exige pontos com precisão de poucos metros. A localização aproximada não permite calcular esses valores. A permissão é pedida quando a pessoa inicia o recurso."
- **Localização em segundo plano:** o app não pede `ACCESS_BACKGROUND_LOCATION`. Se o Google pedir a declaração mesmo assim, usar o texto do serviço em primeiro plano.
- **Bluetooth:** só para cinta cardíaca e balança, com `neverForLocation`.

**Roteiro do vídeo (até 1 minuto):**
1. Abrir o Saúde.ia e tocar em Gravar.
2. Escolher Corrida, começar e permitir a localização.
3. Mostrar a distância andando na tela e a notificação da gravação.
4. Apagar a tela, andar um pouco e acender de novo.
5. Mostrar que a distância aumentou, segurar o botão de concluir e mostrar que a notificação sumiu.

## 6. Chave de assinatura e dados de quem já usa

O Android só atualiza por cima, mantendo os dados, se o pacote (`br.com.atlasia.saude`) e o certificado forem os mesmos e a versão não for menor.

- Certificado atual, SHA-256 (informação pública, lida do APK publicado): `5D:B5:58:90:A9:AD:69:CD:99:A0:70:DD:17:43:1E:B6:D5:3B:C5:D6:67:D5:69:AD:DE:9C:43:F9:64:70:47:3E`
- A chave é RSA de 4096 bits. O Google pede 2048 ou mais.

**Passo a passo (titular da conta, no próprio computador):**
1. Conferir se há duas cópias da chave e da senha em lugares diferentes.
2. Na Play Console, abrir Assinatura de apps do Google Play e tocar em **Alterar chave**, **antes** de qualquer teste aberto ou produção. O melhor é antes do primeiro teste interno.
3. Escolher enviar uma cópia da própria chave e seguir as instruções da tela. A cópia vai só para a Play Console: nunca por mensagem, e-mail ou GitHub.
4. Conferir se o SHA-256 do certificado de assinatura mostrado na Play Console é igual ao de cima. Se for diferente, **parar** e não liberar para ninguém. Os apps novos entram por padrão em uma assinatura criada pelo Google, e a página não explica como ela convive com chave própria.
5. Enviar o arquivo da loja ao teste interno.
6. Em um celular com a versão do site e backup feito, instalar pela Play por cima e conferir os registros. Só depois convidar outras pessoas.

**Regra das versões:** o arquivo da loja e o APK do site devem sair da mesma execução do GitHub, com o mesmo número. Se a loja ficar atrás do site, quem usa o site não consegue passar para ela.

O Google recomenda que a chave de envio seja diferente da chave do app. Hoje o GitHub usa a mesma. Dá para começar assim e criar a chave de envio separada depois.

## 7. Plano PRO no futuro

- Assinatura de recursos digitais dentro do app, em regra, precisa usar o sistema de cobrança do Google Play. Um link do app para pagar em outro lugar só é aceito nas exceções da política.
- Com cobrança, a conta pessoal passa a mostrar o endereço completo na loja. É um motivo para pensar em conta de organização.
- Na publicação do PRO, rever: Compras no app, Segurança dos dados, política de privacidade e descrição.

## 8. O que o arquivo da loja tem de diferente

O `atlas-saude.aab` sai do CI no artefato `atlas-aab-play-store`, com `-Ploja`:
- não tem a permissão nem o código de baixar e instalar atualização (`app/src/direto` fica de fora e entra `app/src/loja`); o CI reprova se aparecer;
- não mostra a parte de atualização no menu;
- o convite leva à página da Play Store, só com o Saúde.ia.

Antes da produção, trocar o nome da versão de `1.0.0-beta.N` para `1.0.0` e rever o aviso de versão beta na política de privacidade.

## 9. Teste fechado (conta pessoal)

Pelo menos 12 pessoas por 14 dias seguidos; convidar 15. Elas entram pelo link do teste e instalam pela Play. Guardar os comentários, porque o Google pergunta sobre o teste no pedido de produção.

## Fontes
- Imagens e textos: https://support.google.com/googleplay/android-developer/answer/9866151 e https://support.google.com/googleplay/android-developer/answer/9859152
- Segurança dos dados: https://support.google.com/googleplay/android-developer/answer/10787469
- Categorias de saúde: https://support.google.com/googleplay/android-developer/answer/14738291
- Permissões de saúde: https://support.google.com/googleplay/android-developer/answer/12991134
- Serviço em primeiro plano: https://support.google.com/googleplay/android-developer/answer/13392821
- Localização em segundo plano: https://support.google.com/googleplay/android-developer/answer/9799150
- Localização precisa: https://support.google.com/googleplay/android-developer/answer/17033915
- Assinatura: https://support.google.com/googleplay/android-developer/answer/9842756 e https://developer.android.com/google/play/app-updates
- Atualização própria proibida: https://support.google.com/googleplay/android-developer/answer/16559646
- Cobrança: https://support.google.com/googleplay/android-developer/answer/10281818
- Teste de contas pessoais: https://support.google.com/googleplay/android-developer/answer/14151465
- Android 16: https://developer.android.com/about/versions/16/behavior-changes-16
