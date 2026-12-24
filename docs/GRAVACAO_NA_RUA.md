# Gravação na rua (Saúde.ia, ciclo 93)

- **Largada (ciclo 118):** depois de tocar em Gravar, o app espera uma leitura com erro de até 25 m (até 50 m depois de 15 s), avisa "GPS pronto", conta 3, 2, 1 por voz e vibração e começa sozinho. O tempo de espera não entra, nem as leituras feitas nele. Aos 30 s sem sinal, a voz avisa uma vez. "Começar já" pula a espera. Não vale para treinos, esteira, dia da prova nem gravação recuperada. O [Strava](https://support.strava.com/hc/en-us/articles/216917247-Troubleshooting-GPS-issues) recomenda esperar o sinal antes de começar.
- **Primeira posição errada:** se o GPS começava em um ponto distante, o app descartava todas as leituras seguintes e a distância ficava em 0,00. Agora 5 leituras coerentes seguidas substituem o início errado.
- **Distância:** posição suavizada em janelas de ±3 s, e nada é somado com a pessoa parada. Em simulação com ruído de GPS, o maior erro médio caiu de 19% para 2,4%. Trajetos com pontos espaçados (relógio, GPX) não mudam.
- **Atividades já salvas não são recalculadas.**
- **Tela bloqueada:** a notificação mostra distância, tempo, ritmo e etapa do treino, com botão Pausar/Continuar.
- **Relógio do treino:** o serviço do Android marca cada segundo, com a CPU acordada (WAKE_LOCK, só durante a gravação, no máximo 12 h). Os avisos de etapa não dependem de sinal de GPS.
- **Voz e música:** o app pede ao Android que baixe a música só enquanto fala (Android 8 ou mais novo).
- **Pausa automática:** opcional, desligada por padrão. Para depois de 10 s em um raio de 7 m; volta ao sair 12 m do ponto. Não atua em treinos com etapas, na esteira nem em trilha.
- **Resumo ao concluir (ciclo 122):** corrida, caminhada, pedal e trilha abrem com um resumo em palavras, Compartilhar e, nas três primeiras atividades de quem corre ou caminha sem plano, Ver planos. São até duas frases, só com fatos do histórico: mais longa, ritmo contra a média de pelo menos três de distância parecida (±25%, 60 dias), final mais rápido, atividades na semana. Se foi mais lenta que o costume, nada é dito. Na primeira, a faixa de recordes sai, porque todo tempo seria recorde. Não aparece ao rever a atividade depois.
- **Como foi?:** ao terminar, um toque registra o esforço, que alimenta a carga de treino.
- **Cortar início ou fim (ciclo 113):** na atividade, dois controles escolhem o trecho que fica; distância, tempo, parciais, subida e recordes são refeitos. O registro original fica em `cut`, dentro da própria atividade e do backup, e "Desfazer corte" devolve tudo. O app sugere o corte quando há 90 s em velocidade de carro ou 5 min parado no fim. A frequência cardíaca continua sendo a do registro inteiro.
- **Voltar ao início (ciclo 111):** depois de 100 m gravados, segue ao contrário o rastro da própria gravação, com seta, distância e voz. Trechos em laço ou já refeitos (a menos de 15 m) saem do caminho. As curvas vêm do desenho do rastro; sem mapa, não há nome de rua. Avisa quem se afasta mais de 45 m, no máximo uma vez por minuto, e termina a até 25 m da largada. Não aparece na esteira. O estado fica em `rec.vt111`.
- **Tela travada (ciclo 141):** "Travar", no alto da gravação, tira Pausar e Concluir e deixa só os números, contra toque no bolso, suor ou chuva. Para destravar, a pessoa segura o botão por 0,8 s; teclado e leitor de tela usam o acionamento normal. A trava acaba com a gravação. Ela não segura os botões do próprio Android (Início e Voltar): se a pessoa sair do app, a gravação continua no serviço.
- **Música (ciclo 141):** a nota musical abre o app de música do celular (`openMusic`, categoria APP_MUSIC do Android). O app não lê o que está tocando e não pede permissão. No navegador, o botão não aparece.

O teste no emulador (tests/emulator_smoke.py) grava uma corrida, apaga a tela e confere a distância na notificação.
Teste rápido de um app: rodar o workflow com `so_app=saude`.

## Ordem das vozes
- Os avisos comuns (quilômetro, água, corrida mais longa, dica da corrida guiada) entram em fila e nunca se sobrepõem.
- A curva de "voltar ao início", a chegada ao ponto de partida e a troca de etapa do treino falam na hora. O aviso interrompido volta depois, se ainda não passaram 25 segundos desde que foi pedido (`speakFirst` em `MainActivity`).
- Nos treinos de força, cada passo novo descarta a fala do anterior. Concluir, descartar ou pausar a força cala a voz.

## Gravação longa
- No Android, o serviço guarda cada ponto em arquivo próprio. O cofre do app é gravado a cada 60 pontos (10 no navegador), para poupar bateria quando há muito histórico.
- Ao reabrir o app no meio de uma gravação, os pontos acumulados são tratados em lote (uma conta a cada 10 pontos). O trajeto guarda todos.
