# Avaliação: Health Connect no Saúde.ia (frente 039)

Data: 12/12/2026 · **Atualização de 22/12/2026 (beta.48): leitura de treinos implementada**, a pedido do responsável, pela API do próprio Android 14+ (`android.health.connect`, em Java, sem Kotlin).
- Lê treino, distância e batimentos (média e máxima), só com o app aberto e depois de “Conectar relógio”. Não grava nada. Trajeto (mapa) não é lido: o Android pede uma autorização por treino.
- Pendente: teste em aparelho real com o APK baixado fora da Play Store, e a declaração de app de saúde quando for para a loja.
- O texto abaixo é a avaliação original.

## O que é
Health Connect é o repositório de saúde e atividade física do próprio Android. Os apps gravam e leem dados nele, e tudo fica no aparelho.
- No Android 14 ou mais novo ele já vem no sistema (em Configurações).
- Em versões anteriores, o usuário instala o app Health Connect pela Play Store.

Para o ATLAS, é a forma oficial de trocar dados com relógios e outros apps (Samsung Health, Google Fit, Garmin Connect, Strava e outros) sem servidor nosso.

## O que faria sentido para o Saúde.ia
| Direção | Dado | Uso no app | Permissão |
|---|---|---|---|
| Ler | Passos (StepsRecord) | Mostrar passos do dia sem digitar | READ_STEPS |
| Ler | Sono (SleepSessionRecord) | Preencher o registro de sono | READ_SLEEP |
| Ler | Treinos (ExerciseSessionRecord) | Trazer corridas do relógio para Atividades | READ_EXERCISE (+ READ_EXERCISE_ROUTES para o trajeto) |
| Ler | Frequência cardíaca (HeartRateRecord) | Zonas de esforço nos treinos importados | READ_HEART_RATE |
| Gravar | Treinos gravados no ATLAS | Aparecem em outros apps e no relógio | WRITE_EXERCISE (+ rota) |
| Gravar | Peso | Compartilhar com outros apps | WRITE_WEIGHT |

Leitura em segundo plano e leitura de dados com mais de 30 dias exigem permissões extras: `READ_HEALTH_DATA_IN_BACKGROUND` e `READ_HEALTH_DATA_HISTORY`. **Não recomendamos pedir nenhuma das duas no início.**

## Exigências para publicar
1. **Play Console:**
   - Preencher a declaração de apps de saúde (Health apps declaration), justificando cada tipo de dado.
   - Preencher a seção Segurança dos dados.
   - A Google analisa a declaração antes de liberar o acesso.
2. **Política de privacidade:** a mesma política deve estar na Play Store, dentro do app e no link que o Health Connect mostra ao usuário. A nossa já existe (shell/privacidade.html), mas precisaria de uma seção sobre Health Connect e de um novo aceite (policyVersion).
3. **Manifesto:**
   - Declarar cada permissão `android.permission.health.*`.
   - Criar uma tela de justificativa (ação `ACTION_SHOW_PERMISSIONS_RATIONALE` e, no Android 14+, `VIEW_PERMISSION_USAGE`) que abre a política de privacidade.
4. **Distribuição:** a declaração é feita na Play Console. Se o APK for distribuído só por link ou WhatsApp, fora da Play, o acesso ao Health Connect fica limitado a testes. É preciso confirmar o comportamento exato antes de prometer a função.

## Impacto técnico
- A biblioteca oficial é o Jetpack `androidx.health.connect:connect-client`, escrita em Kotlin com corrotinas. O projeto é Java. Seria preciso adicionar Kotlin ao build e uma pequena classe de ponte.
- Estimativa: 2 a 3 ciclos.
  - Ponte nativa (verificar disponibilidade, pedir permissões, ler passos, sono e treinos, gravar treino).
  - Telas de consentimento.
  - Testes com ponte simulada.
  - Teste obrigatório em aparelhos reais, um Android 14+ e um Android 13 com o app instalado.
- O banco do ATLAS continua local e criptografado. O Health Connect seria só uma fonte e um destino opcionais, ligados pelo usuário.

## LGPD
- Dados de saúde são **dados pessoais sensíveis**.
- A base legal seria o consentimento específico e destacado, dado na tela do próprio Health Connect e repetido no ATLAS com linguagem simples.
- O usuário pode revogar a qualquer momento, nas configurações do Health Connect.
- Nada sai do aparelho: Health Connect e ATLAS são ambos locais. O relatório de impacto precisa registrar a nova origem dos dados.

## Riscos
- **Aprovação da Google:** demora e pode exigir ajustes de texto e de política.
- **Distribuição fora da Play:** limita a função (ver item 4).
- **Kotlin no build:** aumenta o tamanho do APK e a manutenção.
- **Fabricantes:** relógios gravam dados com qualidade diferente (sono, por exemplo).

## Recomendação
1. **Agora:** não integrar. A cinta Bluetooth (beta.17) e a importação de GPX já cobrem os casos de corrida sem depender de aprovação.
2. **Quando os APKs forem para a Play Store:** integrar em duas etapas.
   - Etapa A: **gravar** os treinos do ATLAS no Health Connect. É o menor pedido de permissão e dá valor imediato no relógio e em outros apps.
   - Etapa B: **ler** passos e sono, só depois da aprovação e do teste em aparelho.
3. **Pré-requisitos:**
   - Conta de desenvolvedor na Play Console.
   - Política de privacidade atualizada.
   - Um Android 14 e um Android 13 para teste.

## Fontes oficiais
- Tipos de dados e permissões: https://developer.android.com/health-and-fitness/health-connect/data-types
- Publicação e declaração na Play Console: https://developer.android.com/health-and-fitness/health-connect/declare-access
- Política de apps de saúde: https://support.google.com/googleplay/android-developer/answer/12991134
- Novidades do SDK (leitura em segundo plano e histórico): https://android-developers.googleblog.com/2025/03/health-connect-jetpack-sdk-now-in-beta.html
