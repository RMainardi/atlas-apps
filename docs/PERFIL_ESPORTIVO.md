# Perfil esportivo (Saúde.ia)

Ao entrar, a pessoa escolhe a modalidade, o objetivo e o nível. O app mostra só as funções daquela modalidade. Com mais de uma modalidade, mostra as funções de todas e oferece um atalho para focar em uma de cada vez. O perfil fica só no aparelho e entra no backup.

## Modalidades
- **Com GPS:** corrida, pedal, caminhada, trilha, remo e caiaque.
- **Sem GPS (cronômetro ou registro manual):** natação (ritmo por 100 m), bike indoor, musculação, yoga e alongamento, futebol, vôlei, vôlei de praia, futevôlei, beach tennis, tênis, basquete, handebol, lutas e outra atividade.

| Modalidade | Funções específicas |
|---|---|
| Corrida | calendário de provas e resultados, planos de 5 km, 10 km e meia, calculadora de ritmo, recordes, metas de tempo por prova |
| Musculação | fichas de treino, séries e cargas, cronômetro de descanso, evolução de carga, calculadora de anilhas |
| Todas | atividades, metas da semana, peso, mapa de calor, retrospectiva do ano, backup |

## Níveis e critérios
| Nível | Critério usado no app |
|---|---|
| Iniciante | começando ou voltando a treinar, com menos de 1 ano de prática regular |
| Amador | pratica com regularidade, por lazer ou para provas, sem remuneração |
| Semiprofissional | treino planejado e competição em busca de resultado; pode ter apoio, patrocínio ou premiações, sem contrato de trabalho |
| Profissional | remuneração por contrato formal de trabalho com entidade esportiva |

**Efeito no app:**
- **Iniciante:** os painéis de carga e evolução avançada ficam escondidos, e aparecem dicas de início (3 sessões por semana, aumento de no máximo 10% por semana).
- **Amador:** dicas de rotina e de provas.
- **Semiprofissional e profissional:** ciclos de treino, carga, zonas de esforço e exportação para a equipe técnica.

## Fontes
- **Lei 9.615/1998 (Lei Pelé), art. 3º:** o desporto profissional é caracterizado pela remuneração pactuada em contrato formal de trabalho; o não profissional inclui o semiprofissional e o amador. https://planalto.gov.br/ccivil_03/leis/l9615consol.htm
- **Lei Geral do Esporte (Lei 14.597/2023):** atualiza o tema do contrato especial de trabalho esportivo.
- **McKay A. K. A. et al. (2022):** "Defining training and performance caliber: a participant classification framework", IJSPP 17(2):317–331. É uma escala de 6 níveis, do sedentário ao nível mundial, baseada em volume de treino e desempenho. https://doi.org/10.1123/ijspp.2021-0451
- **Volume de corredores por nível:** intermediários treinam de 20 a 40 km por semana, avançados passam de 50 a 60 km, e o aumento deve ser de no máximo 10% por semana. Fonte: Correio Braziliense. Também: TrainingPeaks (intermediário com mais de 2 anos de treino, avançado com mais de 4) e Netshoes (3 treinos por semana para iniciantes; 4 a 5 para intermediários).

O nível é declarado pela própria pessoa. O app não verifica contratos nem resultados.

## Modalidades arquivadas (beta.50)
- Em Você › perfil › Alterar › "Arquivar o que não pratico". A modalidade sai das listas e das telas; os registros continuam guardados e voltam ao desarquivar.
- Campo `arq84` no backup. Uma modalidade arquivada não pode estar no perfil, e sempre fica pelo menos uma em uso.
- Vôlei e vôlei de praia entraram nesta versão, com cronômetro, objetivos e leitura do relógio.

## Lista curta e novos esportes (beta.52)
- A escolha começa com as nove mais comuns (`TOP`); as outras abrem em “Mais modalidades”. O que já foi escolhido fica sempre à vista.
- Futevôlei, beach tennis, tênis, basquete, handebol e lutas: cronômetro, objetivos, dicas e leitura do relógio (códigos de `ExerciseSessionType` do Android). Futevôlei e beach tennis não têm código próprio no Android e chegam do relógio como “Outra atividade”.

## Plano de maratona e corridas guiadas (beta.52)
- **Maratona:** 18 semanas, 3 treinos por semana (leve, qualidade e longo). O longo sobe no máximo 2 km sobre o maior já feito, tem semana mais leve a cada três, chega a 32 km três semanas antes da prova e depois diminui. Duração de 18 semanas e aumento gradual seguem referências para corredores amadores, vistas em resumo de busca, sem leitura completa das páginas (Hal Higdon, https://marathonhandbook.com/hal-higdon/; Mass General Brigham, https://www.massgeneralbrigham.org/en/about/newsroom/articles/marathon-training-plan). A regra de 10% por semana é prática, não um limite comprovado. Falta a revisão de um profissional de educação física.
- **Trava:** quem está como iniciante não cria plano de maratona e é levado à meia. Os demais veem o aviso de base e de avaliação médica.
- **Semana antes da prova (corrigido na beta.52, vale para todas as distâncias):** o plano ligado a uma prova termina na semana anterior a ela, e o último treino agora é um trote curto. Até a beta.51 ele era a distância inteira. Planos já criados são corrigidos sozinhos, com as mesmas datas e o mesmo progresso.
- **Entrada tardia na maratona:** no máximo 3 semanas de atraso; em provas com várias distâncias, a maratona nunca vem marcada.
- **Guiadas novas:** Seus 5 km, Longão de 1 hora, Dia de subida e Soltar depois da prova. São 12 no total; o teste confere se cada fala cabe na etapa.

## Segurança nos treinos (beta.53)
- **Aviso de parada único** (`WO69.AVISO`): dor no peito, tontura, falta de ar fora do normal ou dor que piora → parar e procurar atendimento. Aparece antes de começar um plano, no cartão do plano, nas corridas guiadas e na força, e a voz fala no primeiro minuto de toda corrida guiada. Texto novo de treino não escreve o seu próprio aviso: usa este.
- **Nenhuma fala manda continuar com dor.** O teste confere.
- **Véspera:** se o último treino do plano cair a até 2 dias da prova, são só 12 minutos leves, em qualquer distância.
- As guiadas de 5 km, 1 hora e subida dizem para quem são. A maratona pede também um longo de cerca de 14 km no último mês.
- Falta a revisão de um profissional de educação física: base mínima para a maratona e teto de tempo no longo.

## Telas, cores e abertura (beta.50)
- **Barra de baixo** desde a primeira abertura. Início, Treinos e Você se dividem em partes com ícone (`SG101`); um atalho que leva a um bloco abre a aba e a parte certas.
- **Só o que é da modalidade:** `MOD84.show(sp)` decide provas, força, desafios, medalhas, calculadora, mapa de calor e ferramentas. Com mais de uma modalidade, há um seletor no topo. O que a pessoa já fez (Registros, Atividades, semana, mês a mês) usa `MOD84.feito(sp)`: aparece de qualquer esporte, menos o arquivado, e respeita o seletor. Cada esporte tem um cartão em Treinos › Treinar.
- **Aparência:** 12 fundos, 11 cores, 5 cenários. `R89.pal()` calcula todas as cores e corrige o contraste até 4,5:1. Não usar azul fixo no CSS: usar `--accent`, `--mr-link`, `--mr-tint`, `--mr-ink` e `--mr-sinal`.
- **Abertura:** largada, volta com rastro de raio e vitória, até 5 segundos; um toque pula. Não aparece com movimento reduzido nem durante uma gravação.

## Maratona mais segura (beta.58)
- **Base recente:** para criar o plano, o app procura uma corrida de cerca de 14 km (13,5 ou mais) nos últimos 31 dias. Se não achar, pergunta. Sem essa base, o plano não é criado e a tela sugere aumentar os longos ou fazer a meia. O primeiro longo do plano já é de 16 km.
- **Até a prova:** com prova de quinta a domingo, a última semana do plano é a da prova. O longo de 32 km fica cerca de três semanas antes (21 dias com prova e longos no domingo), e o último item é a própria prova. Com prova de segunda a quarta, o plano termina na semana anterior.
- **Últimos 2 dias:** só 12 minutos leves. Treino que cairia no dia da prova ou depois dela sai do plano.
- **Planos já criados** mantêm as datas e o progresso. Para usar a versão nova, é preciso criar o plano de novo.
- **Referência:** em 158 mil corredores amadores no Strava, a redução de três semanas seguidas antes da maratona foi a de melhor resultado geral, sem diferença significativa para a de quatro. É estudo observacional de desempenho, não de lesão (Smyth e Lawlor, 2021, https://pmc.ncbi.nlm.nih.gov/articles/PMC8506252/).
- **Para um profissional de educação física decidir:** se 14 km é base suficiente (o número veio da revisão interna, sem fonte que o confirme), o teto de tempo do longo para quem corre devagar, o ritmo forte na semana da prova e o volume com três treinos por semana.
- **Aumento do longo, também para um profissional avaliar:** em 5.205 corredores, sessões com mais de 10% a 30% acima da corrida mais longa dos últimos 30 dias tiveram risco 64% maior de lesão por esforço repetido (HRR 1,64; IC 95% 1,31 a 2,05). Entre semanas, não houve relação. É observacional (BJSM, 2025, https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110). No plano de maratona, para quem entra com 14 km, só os três primeiros aumentos passam de 10%: de 14 para 16 km (14%), de 16 para 18 km (12%) e de 18 para 20 km (11%). O plano de 10 km também passa, de 6 para 7 km (17%). Nada foi mudado por causa disso.
