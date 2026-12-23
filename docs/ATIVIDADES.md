# Saúde.ia — atividades por GPS (beta.12, ampliado no beta.17)

Funções inspiradas no Strava, sem login, sem servidor e sem internet.

| Função | Como funciona no ATLAS |
|---|---|
| Gravar corrida, pedal, caminhada e trilha | Serviço do Android em primeiro plano. Grava com a tela desligada e mostra uma notificação fixa. |
| Distância, tempo, ritmo atual e médio, subida | Ao vivo. Pontos com precisão ruim ou saltos impossíveis são descartados. Pausa manual. |
| Aviso a cada km | Voz e vibração (pode desligar). |
| Trajeto | Desenhado sem mapa online e colorido pelo ritmo. Inclui altimetria e parciais por km. |
| Recordes | Melhores marcas de 400 m, 1 km, 5 km, 10 km, meia e maratona, além da atividade mais longa por esporte. |
| Segmentos | Trecho salvo a partir de uma atividade. Cada nova passagem entra no ranking pessoal. |
| Progresso | Gráfico das últimas 12 semanas, condicionamento (42 dias), cansaço (7 dias), forma e meta semanal. |
| Equipamentos | Quilometragem do tênis ou da bike, com aviso de troca. |
| Compartilhar | Imagem do trajeto e resumo pelo WhatsApp. O percurso sai sem o começo e o fim (veja abaixo). |
| Segurança | "Avisar alguém onde estou" pelo WhatsApp. |
| GPX | Exporta (para Strava, Garmin ou relógios) e importa. A mesma atividade não entra duas vezes. |
| Histórico do Strava | Traz todas as atividades antigas pelo .zip do Strava, só no aparelho. Ver `HISTORICO_STRAVA.md`. |
| Sem GPS | Registro manual de distância e tempo. |

## Novidades do beta.17
| Função | Como funciona |
|---|---|
| Treinos estruturados | Aquecimento, repetições (por distância ou tempo), descanso e desaquecimento. A cada etapa, aviso por voz e vibração; aviso de 10 s antes de trocar; dá para pular etapa. 6 treinos prontos e treinos próprios. |
| Planos de treino | Do zero aos 5 km (8 semanas), 10 km (8 semanas) e meia maratona (12 semanas), 3 treinos por semana nos dias escolhidos. Se perder um dia, o plano espera. “Já fiz” para treino feito fora do app (ex.: esteira). |
| Cinta cardíaca | Bluetooth padrão Heart Rate (Polar, Garmin, Wahoo e outras). Frequência ao vivo, zonas Z1–Z5 pela FC máxima (ou estimada pela idade), média, máxima e tempo em cada zona na atividade. Reconecta sozinha ao gravar e desconecta ao concluir. |
| Voz no APK | Os avisos usam o sintetizador de voz do Android (o WebView não tem voz própria) e continuam a cada leitura do GPS, inclusive com a tela desligada. |

| Ritmo-alvo (beta.18) | Faixa de ±10 s no tiro; a voz pede para acelerar ou diminuir, no máximo a cada 20 s. |
| Esteira (beta.18) | Treino sem GPS com a tela ligada; tiros por distância concluídos com um toque; distância total opcional. |
| Lembrete do plano (beta.18) | O lembrete diário do Saúde.ia diz qual é o treino do plano no dia. |

Pendente de teste em aparelho: voz com tela desligada, cinta Bluetooth real (Android 12+ e anterior) e vibração.

## Respostas às críticas de usuários do Strava (Play Store, set–dez/2026)
- **"Obrigado a pagar"**: tudo grátis, sem assinatura.
- **"Não consigo fazer login" / "erro no servidor"**: não há login nem servidor.
- **"Trava e perde a corrida" / "não marca o percurso"**: a gravação roda em um serviço do Android e os pontos vão para um arquivo a cada leitura. Se o app fechar, o trajeto é recuperado ao reabrir.
- **"GPS não pega" / "pace muito alto"**: o status do sinal fica visível; pontos imprecisos e saltos são descartados; o ritmo atual é suavizado pelos últimos ~200 m; a atividade mostra a qualidade do GPS (precisão média e pontos descartados).
- **"Atividade duplicada"**: importar a mesma atividade duas vezes é bloqueado.
- **"Não deixa compartilhar"**: compartilhar funciona sem internet (imagem e WhatsApp).
- **"Rotas offline não salvam"**: o app inteiro funciona offline.

## Limites conhecidos
- Não há fundo de mapa (decisão do produto: nenhuma conexão com a internet).
- Não há feed social nem ranking entre pessoas, porque isso exigiria servidor.
- No navegador (site), a gravação para quando a tela desliga. No APK, continua.

## Esconder a casa ao compartilhar

- A imagem rápida, a foto com dados e a imagem do mapa de calor saem sem os pontos a menos de 200 a 400 m da largada e da chegada, mesmo que a corrida passe por ali no meio. A distância e o tempo não mudam.
- O centro da área escondida é deslocado 100 m, sempre para o mesmo lado em cada aparelho. Sem isso, vários trajetos juntos desenhariam um círculo com a casa no meio.
- Na foto com dados, dá para mostrar o percurso inteiro só naquela imagem. A próxima volta a esconder.
- Exportar GPX pergunta: completo (relógio, Strava) ou sem o começo e o fim. Percurso curto demais sai sem desenho.
- Limite: reduz o risco, não elimina. O nome da atividade, a foto e as ruas próximas ainda podem dar pistas.

## Aviso de corrida longa

- Uma vez por corrida, por voz e na tela, ao passar em 10% (e pelo menos 500 m) a corrida mais longa dos últimos 30 dias.
- Só com 4 corridas ou mais nesses 30 dias. Não avisa em prova, treino do app, esteira ou outra modalidade, nem antes da distância do próximo treino do plano.
- Base: estudo observacional do BJSM de 2025, com 5.200 corredores (https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110). É um alerta, não orientação médica; o limite ainda deve ser visto por um profissional de educação física.

## Lembrete de cópia de segurança

- Aparece no Início a partir de 10 atividades ou registros, se não houver cópia nos últimos 30 dias e houver pelo menos 5 novidades desde a última. "Depois" silencia por 30 dias.
- "Fazer agora" abre direto a senha. A data só é marcada quando o Android confirma que o arquivo foi salvo.

## Esteira e distância corrigida

- **Esteira:** em Gravar, "Esteira" cronometra sem GPS e com a tela ligada. Ao concluir, a pessoa informa a distância que a esteira marcou. A atividade fica com `a.est`.
- **Corrigir distância:** em qualquer atividade com distância. Com trajeto, a correção vai de 20% a menos até 25% a mais; o ritmo, as parciais e os recordes são recalculados em proporção. O tempo não muda.
- O valor original fica em `a.dfix`, e "Desfazer correção" devolve tudo. Cortar depois de corrigir usa a distância corrigida.
- Origem do pedido: no fórum do Strava, a pergunta sobre [editar a distância de uma corrida](https://communityhub.strava.com/strava-features-chat-5/edit-a-run-distance-932) passou de 40 mil visualizações, e a resposta oficial é que não dá.

## Passos por minuto

- No Android, em corrida, caminhada e trilha, a gravação mostra os passos por minuto e a atividade guarda a média (`a.cad`). Menos de 1 minuto medido não vira média.
- Usa o acelerômetro só durante a gravação, sem permissão nova. As leituras ficam 6 segundos na memória e não são gravadas nem enviadas.
- `CadenceMeter.java` procura o intervalo que mais se repete. Os testes usam sinais simulados; falta comparar com contagem real e com o celular no bolso, no braço e na mão.
- É uma estimativa. O app não sugere um número ideal nem promete prevenir lesão.

## Hora de voltar

- Ao começar ou durante a gravação, a pessoa escolhe daqui a quanto tempo pretende voltar. Vem desligado.
- Se passar da hora, o celular vibra e fala na hora, 5 e 10 minutos depois. A tela mostra a mensagem pronta para o WhatsApp, "Mais 15 minutos" e "Estou bem, desligar".
- **Nada sai sozinho.** A mensagem, com a última localização, só vai se a própria pessoa enviar. A tela diz que não é serviço de socorro e lembra do 190 e do 192.
- No Android, uma notificação com som reforça o aviso mesmo se a página parar. Ela usa alarme inexato (sem permissão nova) e pode atrasar alguns minutos.
- Concluir ou descartar a gravação desliga o alarme. Desligar o celular também: o alarme não volta depois de reiniciar.

## O que a voz fala

- Em Gravar, "O que a voz fala" deixa escolher distância, ritmo do último km, tempo de atividade, ritmo médio e batimentos (com cinta). Vale para o aviso de cada km e para os de 500 m e 5 minutos.
- Sem escolha, as frases são as de sempre. Voltar à seleção inicial (distância e ritmo do último km) apaga a escolha guardada.
- Entre quilômetros não existe "último km": quem marcou só esse item ouve o ritmo médio. Sem leitura recente da cinta, os batimentos não são falados; se não sobrar nada, a voz diz a distância.
- Avisos de treino, prova, água e hora de voltar não mudam.
- Guardado em `state.voz117`, vai no backup. O dado não sai do aparelho.
