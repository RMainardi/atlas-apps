# Primeiros minutos no Saúde.ia (ciclo 115)

Caminho de quem instala o app e quer gravar uma corrida, contado no navegador com 384 × 800:

| | Antes | Agora |
|---|---|---|
| Toques até gravar, escolhendo a modalidade | 9 | 8 |
| Telas entre os termos e a gravação | 4 | 3 |
| Toques de um aluno que chega por um link até começar o treino | 7 | 6 |

Quatro desses toques são o aceite (três confirmações e o botão) e não mudam. O pedido de localização do Android vem depois do último toque. Quem toca direto em Gravar, sem escolher a modalidade, chega em 6 (antes, 7).

- A tela "Como começar" não abre mais sozinha no Saúde.ia (`"welcome": false` em `atlas.config.json`). As dicas continuam no menu ☰.
- Na primeira vez, nível, objetivo, meta e arquivar ficam recolhidos. O nível começa em iniciante, a escolha mais cautelosa: esconde gráficos de carga e não libera o plano de maratona. Antes começava em amador.
- Se a pessoa já salvou um treino recebido ou já gravou algo, a modalidade vem marcada.
- "Por onde começar" aparece no Início até a primeira atividade, ou até a pessoa ocultar, no lugar da pista zerada.
- Permissões: nenhuma é pedida ao abrir. A localização é pedida ao gravar (ou em "Usar minha localização"), o Bluetooth ao conectar a cinta ou a balança, e as notificações ao salvar um lembrete ou marcar a hora de voltar. Se a localização for negada, a tela de gravação mostra "Permitir localização". O tempo gasto na pergunta não entra na atividade.

Testes: bloco `primeiros_minutos` em `tests/test_regressoes.py`.
