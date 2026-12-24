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

## Tour da primeira vez (ciclo 170)

- Sete telas, depois dos termos: o ano do calendário, a ficha de uma prova, o percurso, da inscrição à chegada, gravação com voz, planos de treino e o que o app não cobra nem pede. As quatro primeiras são do calendário de provas.
- Abre uma vez para cada pessoa, inclusive para quem já usava o app, e fica no menu ☰ em "Conhecer o app". "Pular" está em todas as telas, menos na última: custa um toque a mais até gravar na primeira vez.
- O exemplo é uma prova real a até 150 km da cidade que a pessoa já escolheu no app. Sem cidade escolhida, vale Santa Maria (RS), a pedido do Régis; sem prova por perto, a mais completa do Brasil. A localização não é pedida.
- A prova e o percurso mostrados vêm da cópia do calendário que já está no app. Nada é baixado. Prova sem dado não vira promessa: a tela diz que percurso, valor e tempo aparecem só onde já existe a informação.
- Os textos não dizem "único" nem "pioneiro", porque a pesquisa de concorrentes de 23/12/2026 não sustenta isso.
- Não abre durante uma gravação nem quando o app foi aberto por link ou atalho.
- Função nova que mereça destaque: acrescentar em `T`, dentro do bloco do ciclo 170, só depois de ela estar no app.

## Som da abertura (ciclo 170)

- Um toque a cada luz, tiro de largada, passos e vento na volta, acorde e torcida na chegada. É gerado na hora pelo aparelho, sem arquivo de áudio.
- Não toca com o celular no silencioso ou só vibrando, com música tocando nem em ligação (`soundOk` no Android). Pular a corrida corta o som.
- Desliga em Aparência › Som na abertura. No navegador, a maioria bloqueia som antes do primeiro toque, e a abertura fica muda.

Testes: bloco `primeiros_minutos` em `tests/test_regressoes.py`; blocos `tour` e `som_abertura` para as duas partes do ciclo 170.
