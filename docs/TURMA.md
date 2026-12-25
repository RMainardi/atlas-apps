# Turma (RUN by MR, ciclo 470)

Grupos fechados, por convite, só para quem quiser e tiver 18 anos ou mais. Fica em Início › **Turma**. Régis pediu em 25/12/2026, na versão gratuita.

**Ligada em 25/12/2026**, no projeto gratuito `run-by-mr` do Supabase (São Paulo), da organização MR Group. Para desligar, deixe `turma.url` e `turma.key` vazios em `atlas.config.json`: a aba some, a política volta ao texto anterior e o Android bloqueia a rede.

## O que tem na etapa 1
- Conta sem e-mail nem senha: apelido, avatar e um código guardado no app (e na cópia de segurança), que abre a conta em outro celular.
- Grupo de até 50 pessoas, por código. Cada pessoa fica em até 5 grupos.
- Publicar um treino ou um recado. A pessoa marca o que mostrar e vê a prévia.
- Quatro incentivos prontos. Sem comentários, fotos ou stories, que ficam para a etapa 2.
- Semana do grupo: 10 pontos por dia ativo, só para quem ligar.
- Denunciar, bloquear, tirar do grupo, trocar o código e apagar a conta.

## O que sai do aparelho
Só o que `avatarTM`, `dadosTM` e `diasTM` montam em `web/saude.html`, e o banco descarta o que não estiver na lista. O desenho do trajeto vai em um quadro de 0 a 1000, sem coordenadas e sem os 300 m do começo e do fim. Batimentos, peso, calorias, fotos, notas, nome e horário do treino não vão.

## Servidor
`servidor/turma.sql`, no plano gratuito do Supabase. As tabelas ficam em um esquema que a API não publica; o app só chama as funções `tm_`.

Limites do gratuito, conferidos em 25/12/2026: 500 MB de banco, 5 GB de tráfego por mês, 50.000 pessoas por mês e pausa após 1 semana sem uso ([preços](https://supabase.com/docs/pricing)). Contas anônimas novas: 30 por hora em cada endereço de internet ([limites](https://supabase.com/docs/guides/auth/rate-limits)). O gratuito não lista cópias diárias.

### Ligar em outro projeto
1. Criar a conta e um projeto gratuito em supabase.com, de preferência na região de São Paulo.
2. Em Authentication › Sign In / Providers, ligar **Allow anonymous sign-ins**.
3. Em SQL Editor, colar `servidor/turma.sql` inteiro e executar. Pode rodar de novo sem perder dados.
4. Em Project Settings › API Keys, copiar a chave **publishable** (`sb_publishable_...`). Ela é pública. A chave secreta e a senha do banco nunca entram no repositório nem em mensagem.
5. Pôr o endereço e a chave em `atlas.config.json` e mudar `policyVersion`, para o app pedir novo aceite.
6. Testar em um celular antes de publicar, e só então chamar o grupo de teste.

### Conferir denúncias
Quem cuida do grupo confere no app. O responsável pelo app olha pelo menos uma vez por dia, no SQL Editor:

```sql
select criado, motivo, texto, situacao, publicacao, autor from turma.denuncias where situacao = 'nova' order by criado;
```

Ficam só com o responsável os casos em que quem cuida do grupo é o denunciado. Para remover: `delete from turma.publicacoes where id = '...'` e marcar a denúncia como `removida`.

## Antes de abrir para o público
- Advogado: idade (ECA Digital), LGPD e responsabilidade por conteúdo.
- Google Play: rever classificação ("conversa entre usuários"), Segurança dos dados e o link de exclusão de conta. `docs/PLAY_STORE.md` descreve o app sem a Turma.
- Proteção contra robôs (CAPTCHA) na criação de contas.

## Testes
`python3 tests/test_turma.py` (ou só `banco` / `telas`). Sobe um PostgreSQL temporário com o mesmo SQL e um servidor que imita as duas partes do Supabase usadas. Não usa o Supabase de verdade, nem com a Turma ligada. Em 25/12/2026, o mesmo roteiro de telas passou à parte no servidor real.
