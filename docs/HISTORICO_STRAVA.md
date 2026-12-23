# Histórico do Strava (beta.59)

Traz de uma vez as atividades antigas, pelo arquivo .zip que a pessoa pede ao Strava. Tudo é lido no aparelho. Nada é enviado e não há ligação com a conta do Strava.

Onde fica: Início › Conectar relógio, importar ou registrar › Histórico do Strava.

## Como pedir o arquivo
strava.com › Configurações › Minha conta › Baixe sua conta › Começar › Solicitar download. O link chega por e-mail e pode levar algumas horas ([ajuda do Strava](https://support.strava.com/pt-BR/articles/15401919-como-exportar-seus-dados-e-exportacao-em-massa)).

## O que entra
- Nome, descrição (nas notas), modalidade, data, distância, tempo e, quando o arquivo traz, trajeto, altitude, batimentos médio e máximo, parciais e recordes.
- Trajetos em GPX, TCX e FIT, compactados ou não. Atividade sem arquivo, de piscina ou de esteira entra com o resumo.
- Não entram: fotos, equipamentos, comentários, curtidas e rotas.

## Regras
- **Sem duplicar:** atividade que ocupa mais da metade do mesmo horário de outra é a mesma. Importar o mesmo arquivo de novo não muda nada. Treino que já veio do relógio fica como está e ganha o mapa.
- **Idioma:** o Strava traduz os nomes das colunas de `activities.csv`, mas a ordem não muda ([relato com cabeçalho em alemão](https://github.com/endurain-project/endurain/issues/691)). O app lê pela posição, acha a coluna do arquivo pelo conteúdo e só usa as seguintes se elas conferirem.
- **Horário:** vem do arquivo do trajeto. Sem ele, da lista, lida como horário universal. É mostrado no fuso do aparelho, então treinos feitos em outro fuso aparecem na hora do Brasil.
- **Espaço:** o cofre do app cabe em cerca de 5 MB cifrados. A importação usa no máximo 2,6 MB de dados e deixa lugar para uma gravação longa. Os mapas ficam com 300, 150, 80 ou 40 pontos, conforme o tamanho do histórico. Se ainda faltar espaço, só as mais recentes ficam com mapa. A tela sempre diz o que aconteceu.
- **Tudo ou nada:** só grava no fim. Cancelar, fechar o app ou faltar espaço não deixa importação pela metade.
- **Desfazer:** "Remover o que veio do Strava" tira só o que foi trazido (`imp: 'strava'`).

## Conferência
`tests/test_strava.py` usa dados fictícios, com 1.500 atividades no teste grande. O leitor de FIT foi comparado com o decodificador oficial da Garmin e com o fitdecode nos arquivos do teste. Falta conferir com um arquivo real do Strava, principalmente os cabeçalhos em português e o formato da data, e medir o tempo em um celular.
