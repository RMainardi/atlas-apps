# Treino enviado por link (Saúde.ia, ciclo 114)

Quem monta: Treinos e planos › abre um treino (pronto ou criado) › **Enviar para alguém** › WhatsApp, onde a própria pessoa escolhe o contato.
Quem recebe: toca no link › página `treino.html` › **Abrir no Saúde.ia** › confere as etapas › **Salvar em Meus treinos**. Também dá para colar a mensagem em Treinos e planos › **Recebi um treino**.

## O que vai no link

`treino.html#t=CÓDIGO`. O código é base64url de `[1, nome, esporte, etapas]`: o nome do treino, o esporte e as etapas. O que vem depois do `#` não é enviado ao site. Não há login, servidor nem identificação de quem envia ou recebe.

- etapa: `[tipo, 0 tempo | 1 distância, valor]` ou, com alvo, `[tipo, medida, valor, [ritmo mín, máx] | 0, [zona mín, máx] | 0]`
- repetição: `[vezes, [etapas]]`, sem repetição dentro de repetição

## Semana inteira

Treinos e planos › **Montar uma semana para enviar**: um treino por dia, dos prontos ou de Meus treinos. Código: `[2, nome da semana, [[dia, nome, esporte, etapas], ...]]`, com dia de 0 (segunda) a 6 (domingo), em ordem e sem repetir. Quem recebe vê todos os treinos com as etapas e desmarca o que não quer. Ao salvar, o dia entra no nome ("Ter: Tiros"). Um treino inválido recusa o link inteiro.

O link inteiro da semana tem no máximo 2.000 caracteres. Não achei um limite publicado pelo WhatsApp; 2.000 é uma margem de cautela. Sete treinos comuns ficam bem abaixo disso (o teste mede). A beta.59 não conhece a semana e diz que o link está incompleto; a página avisa para atualizar.

O primeiro número é a versão do formato. Links já enviados precisam continuar abrindo: para mudar o formato, crie a versão 3 e mantenha a leitura da 1 e da 2. Não mude a ordem dos tipos.

## O que chega é conteúdo de fora

- Tamanho máximo de 4.000 caracteres; o Android só confere o formato e repassa o código à página.
- A leitura remonta o treino só com os campos conhecidos e passa pela mesma regra dos treinos criados no app (`stepsOK`). Qualquer desvio recusa o link inteiro.
- O nome vira uma linha de até 60 letras, sem caracteres invisíveis, e aparece sempre como texto.
- Nada é salvo nem começa sem toque. Durante uma gravação, o treino espera ela terminar.

## Como o Android abre o app

A página usa um endereço `intent://` com `scheme=saudeia` e o pacote do Saúde.ia. Se o app não estiver instalado ou for antigo, o navegador volta à página, que oferece baixar. Abrir direto do WhatsApp, sem passar pela página, exigiria `/.well-known/assetlinks.json` na raiz do domínio, fora do endereço atual do site.

Testes: bloco `treino_link` em `tests/test_regressoes.py` e `workout_link` em `tests/emulator_smoke.py` (roda ao publicar).
