# Avaliação: deixar o Saúde.ia só com corrida?

> **Decisão (21/12/2026):** manter todas as atividades físicas no mesmo app, como no Strava. Não haverá app separado de corrida. O calendário e os resultados ficam no Saúde.ia.

## O que o Saúde.ia tem hoje
- **Corrida:** GPS com rota offline, treinos estruturados, planos de 5 km, 10 km e meia, ritmo, recordes, fotos, imagem para compartilhar, cinta cardíaca, calendário de provas e resultados.
- **Outras áreas:** fichas de musculação (séries, cargas e descanso), balança Bluetooth e peso, metas, desafios mensais e ferramentas de saúde.

## Opções
| | A. Novo app “corrida.ia” (recomendado) | B. Tirar o resto do Saúde.ia | C. Deixar como está |
|---|---|---|---|
| O que é | 11º APK feito do mesmo código, mostrando só corrida | Remove musculação, balança etc. | — |
| Quem já usa | não perde nada | perde funções e dados de musculação e peso | — |
| Loja e divulgação | nome e ícone claros para corredores; o calendário e os resultados atraem | igual a A, mas com o nome “saúde” | mensagem mais difusa |
| Trabalho | médio: novo sabor no build, ocultar seções e textos próprios | médio, com risco de regressão | nenhum |
| Manutenção | um código só; correções valem para os dois | — | — |

## Recomendação
Opção **A**: criar o **corrida.ia** a partir do Saúde.ia, com corrida em primeiro plano (gravar, treinos, planos, calendário, resultados, desafios de corrida) e sem musculação nem balança. O Saúde.ia continua completo. Quem quiser migrar usa “Trocar de celular” ou o backup: o formato é o mesmo.

## Próximos passos, se aprovado
1. Sabor `corrida` no Gradle e no `atlas.config.json`: pacote `br.com.atlasia.corrida`, ícone e cor próprios.
2. Bandeira de produto no HTML para esconder as seções que não são de corrida e ajustar textos e primeiros passos.
3. Calendário e resultados também liberados para o sabor corrida (mesma exceção de rede).
4. Testes do sabor, emulador, página na loja (docs/PLAY_STORE.md).
