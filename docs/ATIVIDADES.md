# saúde.ia — atividades por GPS (beta.12)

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
