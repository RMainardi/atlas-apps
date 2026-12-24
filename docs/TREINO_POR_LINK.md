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

## Convite para treinão (ciclo 156)

Treinos e planos › **Convidar para um treinão**: nome, esporte, dia, hora, ponto de encontro, até 3 grupos (texto livre, como "5 km a 6:30/km") e recado. A mensagem do WhatsApp traz tudo por extenso, com o mapa, para quem não tem o app. Código: `[3, nome, esporte, "AAAA-MM-DDTHH:MM", lugar, link do mapa ou 0, [grupos], recado ou 0]`. A hora é a do lugar, sem fuso. Esportes: corrida, caminhada, pedal e trilha, nesta ordem.

- O app não usa a localização: o mapa procura o nome do lugar no Google Maps. Quem quiser o ponto exato cola um link do Google Maps, e só endereços de mapa conhecidos passam.
- Quem recebe confere e toca em "Eu vou: salvar". Dali avisa quem convidou, põe na agenda do celular (.ics) ou repassa. Não há lista de confirmados, porque não há servidor: a resposta vai pela conversa.
- Os convites ficam em `tre156` (até 30) e entram na cópia de segurança. O convite aparece no Início na semana do encontro e sai da lista depois do dia. O lembrete, se ligado, avisa na véspera e, se o horário dele for antes do treinão, também no dia.
- Mudou algo? É preciso enviar outro convite: o que já foi enviado não se atualiza.

Versões até a beta.68 não conhecem o convite e pedem para atualizar.

## Percurso (ciclo 157)

Treinos › Meus percursos › um percurso › **Enviar para alguém**. Código: `[4, nome, esporte, latitudes, longitudes]`, cada lista em inteiros de 1e-5 grau, em diferenças (o mesmo formato das atividades). Veja `docs/MEUS_PERCURSOS.md`. Versões até a beta.69 pedem para atualizar.

## Ficha de musculação (ciclo 161)

Fichas de treino › **Enviar ficha para alguém**: a pessoa marca de 1 a 6 fichas e escolhe o contato no WhatsApp. Código: `[5, título, [[nome da ficha, [[exercício, séries, repetições], ...]], ...]]`, com até 40 exercícios por ficha, 20 séries e 100 repetições. Em prancha e isometria, o número é de segundos, até 200: o nome do exercício diz a unidade (`porTempo`, em `web/saude.html` e `shell/treino.html`). Cargas, datas e treinos feitos não vão no link.

Quem recebe confere os exercícios e desmarca o que não quer. Ficha igual a uma que já existe não é salva de novo; com o mesmo nome e outro conteúdo, ganha um número ("Treino A (2)"). Também dá para colar a mensagem em Fichas de treino › **Recebi uma ficha**.

Versões até a beta.69 não conhecem a ficha e pedem para atualizar.

O primeiro número é a versão do formato. Links já enviados precisam continuar abrindo: para mudar o formato, crie a versão 6 e mantenha a leitura da 1 à 5. Não mude a ordem dos tipos.

## O que chega é conteúdo de fora

- Tamanho máximo de 4.000 caracteres; o Android só confere o formato e repassa o código à página.
- A leitura remonta o treino só com os campos conhecidos e passa pela mesma regra dos treinos criados no app (`stepsOK`). Qualquer desvio recusa o link inteiro.
- O nome vira uma linha de até 60 letras, sem caracteres invisíveis, e aparece sempre como texto.
- Nada é salvo nem começa sem toque. Durante uma gravação, o treino espera ela terminar.

## Como o Android abre o app

A página usa um endereço `intent://` com `scheme=saudeia` e o pacote do Saúde.ia. Se o app não estiver instalado ou for antigo, o navegador volta à página, que oferece baixar. Abrir direto do WhatsApp, sem passar pela página, exigiria `/.well-known/assetlinks.json` na raiz do domínio, fora do endereço atual do site.

Testes: blocos `treino_link`, `treinao_link` e `ficha_link` em `tests/test_regressoes.py` e `workout_link` em `tests/emulator_smoke.py` (roda ao publicar).
