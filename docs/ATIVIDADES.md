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
| Compartilhar | Imagem do trajeto e resumo pelo WhatsApp. |
| Segurança | "Avisar alguém onde estou" pelo WhatsApp. |
| GPX | Exporta (para Strava, Garmin ou relógios) e importa. A mesma atividade não entra duas vezes. |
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
