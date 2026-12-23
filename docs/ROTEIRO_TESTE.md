# Roteiro do teste com usuários (beta)

## Antes de convidar
- Instale os 10 APKs em pelo menos dois celulares Android diferentes, de preferência um antigo (Android 7 a 9) e um recente.
- Em cada app: aceite a política, registre algo, feche o app, reabra e confira os dados (o app abre sem senha).
- Teste exportar e restaurar o backup protegido, convidar pelo WhatsApp e, no Hub, abrir outro app instalado.
- Confira que o print de tela é recusado ou sai preto (proteção de tela ativa) em todos os apps, menos no Saúde.ia. No Saúde.ia, o print funciona no Início, em Provas e em Treinos, e é recusado nas telas com peso, batimentos, trajeto completo, distância a partir de você ou senha da cópia. Abra os apps recentes em uma dessas telas: a prévia não pode mostrar os dados. No menu ☰, ligue o desbloqueio pela digital/PIN e confira que, após 3 minutos em segundo plano, o app pede a verificação do celular.

## Quem convidar
Comece com 5 a 15 pessoas de confiança, por perfil:
- autônomo.ia: manicure, cabeleireiro, barbeiro e outros profissionais;
- finanças.ia, Saúde.ia e vida.ia: uso pessoal;
- estudo.ia: estudantes.

Explique que é uma versão de teste e que convém exportar backups.

## O que observar (1 a 2 semanas)
1. Conseguiram instalar sozinhos? Em que passo travaram (fontes desconhecidas, Play Protect)?
2. Entenderam o aviso de privacidade? Alguém ligou o desbloqueio pela digital?
3. Qual tarefa principal fizeram em cada app e quanto tempo levou?
4. Algo confuso, lento ou com erro? Peça print, quando possível. No Saúde.ia, o print só é recusado nas telas com dados de saúde, senha ou localização; nos outros apps, em todas. Nesses casos, peça para descreverem ou fotografarem com outro aparelho.
5. Usariam de novo? Indicariam a alguém?

No Saúde.ia, a pessoa também pode tocar em “Relatar problema ou sugestão”, no fim de cada aba ou no menu ☰. O app monta a mensagem com a versão, o Android e o modelo do celular, mostra tudo antes e abre um e-mail para o contato do projeto. Ela também pode enviar por outro aplicativo. O endereço fica em `privacyEmail`, no `atlas.config.json`.

Receba os retornos pelo e-mail atlas.ecossistema@gmail.com ou pelo WhatsApp. Não peça aos testadores que enviem backups ou dados registrados.

## Leitor de tela (TalkBack) no Saúde.ia
Ligue em Configurações › Acessibilidade › TalkBack e, sem olhar para a tela:
1. Em Provas, pule de título em título e salve uma prova. O foco deve continuar no botão da mesma prova.
2. Grave uma caminhada curta. Distância e ritmo devem ser lidos com o nome e a medida, e não como hora do dia.
3. Pause e continue. O TalkBack deve dizer "Gravação pausada" e "Gravação retomada".
4. Conclua com dois toques, sem segurar.

## Limites conhecidos desta beta
- Sem sincronização entre aparelhos: para trocar de celular, use exportar e restaurar o backup.
- Agendamento por voz do autônomo.ia pode não funcionar dentro do app Android.
- Lembretes e notificações ainda não existem.
- No iPhone, apenas a versão no navegador; o Safari pode limpar dados de sites pouco usados, então exporte backups.
