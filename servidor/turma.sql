-- Turma (RUN by MR, Ciclo 470): grupos fechados por convite. Rodar inteiro no SQL Editor do Supabase; pode rodar de novo sem perder dados.
-- As tabelas ficam no esquema "turma", que a API não publica. O app só alcança as funções tm_*, que conferem quem chama.
-- A pessoa entra com uma conta anônima (sem e-mail nem senha). O código da conta, guardado no app, devolve a conta em outro celular.
-- Nada de batimentos, peso, calorias, fotos, coordenadas ou horário do treino: tm_publicar só aceita os campos listados nela.

create schema if not exists turma;
revoke all on schema turma from public;

create table if not exists turma.pessoas(
  id uuid primary key default gen_random_uuid(),
  conta uuid unique references auth.users(id) on delete set null,
  chave text not null unique, -- sha256 do código da conta
  apelido text not null check (char_length(apelido) between 2 and 24),
  avatar jsonb,
  regras text not null, -- versão das regras aceitas
  criado timestamptz not null default now());
create table if not exists turma.grupos(
  id uuid primary key default gen_random_uuid(),
  nome text not null check (char_length(nome) between 2 and 40),
  codigo text not null unique,
  dono uuid not null references turma.pessoas(id),
  criado timestamptz not null default now());
create table if not exists turma.membros(
  grupo uuid not null references turma.grupos(id) on delete cascade,
  pessoa uuid not null references turma.pessoas(id) on delete cascade,
  ranking boolean not null default false,
  entrou timestamptz not null default now(),
  primary key (grupo, pessoa));
create index if not exists membros_pessoa on turma.membros(pessoa);
create table if not exists turma.publicacoes(
  id uuid primary key default gen_random_uuid(),
  grupo uuid not null references turma.grupos(id) on delete cascade,
  autor uuid not null references turma.pessoas(id) on delete cascade,
  texto text not null default '' check (char_length(texto) <= 280),
  dados jsonb not null default '{}',
  revista boolean not null default false, -- quem cuida do grupo conferiu e manteve
  criado timestamptz not null default now());
create index if not exists publicacoes_grupo on turma.publicacoes(grupo, criado desc);
create index if not exists publicacoes_autor on turma.publicacoes(autor, criado desc);
create table if not exists turma.incentivos(
  publicacao uuid not null references turma.publicacoes(id) on delete cascade,
  pessoa uuid not null references turma.pessoas(id) on delete cascade,
  tipo smallint not null check (tipo between 0 and 3),
  primary key (publicacao, pessoa));
create index if not exists incentivos_pessoa on turma.incentivos(pessoa);
create table if not exists turma.dias(
  pessoa uuid not null references turma.pessoas(id) on delete cascade,
  dia date not null,
  primary key (pessoa, dia));
create table if not exists turma.bloqueios(
  quem uuid not null references turma.pessoas(id) on delete cascade,
  alvo uuid not null references turma.pessoas(id) on delete cascade,
  primary key (quem, alvo));
create index if not exists bloqueios_alvo on turma.bloqueios(alvo);
-- A denúncia guarda uma cópia do texto: continua valendo se o autor apagar a publicação.
create table if not exists turma.denuncias(
  id uuid primary key default gen_random_uuid(),
  publicacao uuid references turma.publicacoes(id) on delete set null,
  grupo uuid references turma.grupos(id) on delete set null,
  autor uuid references turma.pessoas(id) on delete set null,
  quem uuid references turma.pessoas(id) on delete set null,
  motivo text not null check (motivo in ('ofensa','ameaca','sexual','spam','privacidade','outro')),
  texto text not null default '',
  situacao text not null default 'nova' check (situacao in ('nova','mantida','removida')),
  criado timestamptz not null default now(),
  unique (publicacao, quem));
create table if not exists turma.tentativas(conta uuid not null, em timestamptz not null default now());
create index if not exists tentativas_conta on turma.tentativas(conta, em);

-- As políticas de linha ficam ligadas e vazias: mesmo que alguém publique o esquema por engano, nada aparece.
do $$ declare t record; begin
  for t in select tablename from pg_tables where schemaname = 'turma' loop
    execute format('alter table turma.%I enable row level security', t.tablename);
  end loop;
end $$;

-- ---------- internas ----------
create or replace function turma.limpo(t text, n int) returns text language sql immutable set search_path = '' as $$
  select left(btrim(regexp_replace(coalesce(t, ''), '[[:cntrl:][:space:]]+', ' ', 'g')), n) $$;
create or replace function turma.sorteia(n int) returns text language sql volatile set search_path = '' as $$
  -- 32 letras e números sem os que se confundem (0, O, 1, I)
  select string_agg(substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', (get_byte(b, i) & 31) + 1, 1), '')
  from (select decode(replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''), 'hex') b) x,
       -- pula os bytes 6 e 8 de cada uuid, que não são sorteados por inteiro
       lateral (select i from generate_series(0, 31) i where i % 16 not in (6, 8) order by i limit n) y $$;
create or replace function turma.resumo(c text) returns text language sql immutable set search_path = '' as $$
  select encode(sha256(convert_to(upper(regexp_replace(coalesce(c, ''), '[^A-Za-z0-9]', '', 'g')), 'UTF8')), 'hex') $$;
create or replace function turma.eu() returns uuid language plpgsql stable set search_path = '' as $$
declare v uuid; begin
  if auth.uid() is null then raise exception 'sem_conta'; end if;
  select id into v from turma.pessoas where conta = auth.uid();
  if v is null then raise exception 'sem_perfil'; end if;
  return v;
end $$;
create or replace function turma.no_grupo(g uuid, p uuid) returns void language plpgsql stable set search_path = '' as $$
begin
  if not exists (select 1 from turma.membros where grupo = g and pessoa = p) then raise exception 'fora_do_grupo'; end if;
end $$;
create or replace function turma.bloqueado(a uuid, b uuid) returns boolean language sql stable set search_path = '' as $$
  select exists (select 1 from turma.bloqueios where (quem = a and alvo = b) or (quem = b and alvo = a)) $$;
-- no máximo 10 códigos errados por hora em cada conta
create or replace function turma.pode_tentar() returns void language plpgsql set search_path = '' as $$
begin
  delete from turma.tentativas where em < now() - interval '1 hour';
  if (select count(*) from turma.tentativas where conta = auth.uid()) >= 10 then raise exception 'muitas_tentativas'; end if;
end $$;
-- escondida de todos: 2 pessoas denunciaram e quem cuida do grupo ainda não conferiu
create or replace function turma.escondida(p uuid) returns boolean language sql stable set search_path = '' as $$
  select (select count(*) from turma.denuncias where publicacao = p and situacao = 'nova') >= 2 $$;
create or replace function turma.sai(g uuid, p uuid) returns void language plpgsql set search_path = '' as $$
declare novo uuid; begin
  perform 1 from turma.grupos where id = g for update;
  delete from turma.publicacoes where grupo = g and autor = p;
  delete from turma.membros where grupo = g and pessoa = p;
  if exists (select 1 from turma.grupos where id = g and dono = p) then
    select pessoa into novo from turma.membros where grupo = g order by entrou, pessoa limit 1;
    if novo is null then delete from turma.grupos where id = g; else update turma.grupos set dono = novo where id = g; end if;
  end if;
end $$;

-- ---------- conta ----------
create or replace function public.tm_criar(apelido text, avatar jsonb, regras text, maior boolean) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare c text; n text := turma.limpo(apelido, 24); begin
  if auth.uid() is null then raise exception 'sem_conta'; end if;
  if maior is not true then raise exception 'idade'; end if;
  if char_length(n) < 2 then raise exception 'apelido'; end if;
  if char_length(coalesce(regras, '')) not between 1 and 20 then raise exception 'regras'; end if;
  if exists (select 1 from turma.pessoas p where p.conta = auth.uid()) then raise exception 'ja_tem'; end if;
  c := turma.sorteia(20);
  insert into turma.pessoas(conta, chave, apelido, avatar, regras) values (auth.uid(), turma.resumo(c), n, null, tm_criar.regras);
  perform public.tm_perfil(n, avatar);
  return jsonb_build_object('codigo', c);
end $$;

create or replace function public.tm_perfil(apelido text, avatar jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); n text := turma.limpo(apelido, 24); a jsonb := avatar; begin
  if char_length(n) < 2 then raise exception 'apelido'; end if;
  if a is not null then
    if jsonb_typeof(a) = 'null' then a := null;
    elsif jsonb_typeof(a) <> 'object' then raise exception 'avatar'; end if;
    a := a - 'foto'; -- a foto da camiseta nunca sobe
    if char_length(a::text) > 3000 then raise exception 'avatar'; end if;
  end if;
  update turma.pessoas p set apelido = n, avatar = a where p.id = v;
end $$;

-- Celular novo: a conta anônima de agora assume o perfil do código. O celular antigo perde o acesso.
create or replace function public.tm_recuperar(codigo text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare v uuid; begin
  if auth.uid() is null then raise exception 'sem_conta'; end if;
  perform turma.pode_tentar();
  if exists (select 1 from turma.pessoas where conta = auth.uid()) then raise exception 'ja_tem'; end if;
  select id into v from turma.pessoas where chave = turma.resumo(codigo) for update;
  -- devolve falso em vez de erro, para a tentativa ficar contada
  if v is null then insert into turma.tentativas(conta) values (auth.uid()); return false; end if;
  update turma.pessoas set conta = auth.uid() where id = v;
  return true;
end $$;

-- Apaga perfil, publicações, incentivos e a conta. Grupos com outras pessoas passam para quem entrou primeiro.
create or replace function public.tm_apagar() returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); g uuid; begin
  for g in select grupo from turma.membros where pessoa = v loop perform turma.sai(g, v); end loop;
  update turma.denuncias set texto = '' where autor = v and situacao <> 'nova';
  delete from turma.pessoas where id = v;
  delete from auth.users where id = auth.uid();
end $$;

create or replace function public.tm_estado() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  return (select jsonb_build_object('id', p.id, 'apelido', p.apelido, 'avatar', p.avatar, 'regras', p.regras,
    'grupos', coalesce((select jsonb_agg(jsonb_build_object('id', g.id, 'nome', g.nome, 'dono', g.dono = v, 'ranking', m.ranking,
        'codigo', case when g.dono = v then g.codigo end,
        'pessoas', (select count(*) from turma.membros x where x.grupo = g.id),
        'denuncias', case when g.dono = v then (select count(distinct d.publicacao) from turma.denuncias d where d.grupo = g.id and d.situacao = 'nova' and d.publicacao is not null) else 0 end
      ) order by m.entrou, g.id) from turma.membros m join turma.grupos g on g.id = m.grupo where m.pessoa = v), '[]'::jsonb),
    'bloqueados', coalesce((select jsonb_agg(jsonb_build_object('id', b.alvo, 'apelido', q.apelido) order by q.apelido)
      from turma.bloqueios b join turma.pessoas q on q.id = b.alvo where b.quem = v), '[]'::jsonb))
    from turma.pessoas p where p.id = v);
end $$;

-- ---------- grupos ----------
create or replace function public.tm_grupo(nome text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); g uuid; n text := turma.limpo(nome, 40); begin
  perform 1 from turma.pessoas where id = v for update;
  if char_length(n) < 2 then raise exception 'nome'; end if;
  if (select count(*) from turma.membros where pessoa = v) >= 5 then raise exception 'limite_grupos'; end if;
  insert into turma.grupos(nome, codigo, dono) values (n, turma.sorteia(8), v) returning id into g;
  insert into turma.membros(grupo, pessoa) values (g, v);
  return g;
end $$;

-- Mostra o nome antes de entrar. Nulo: código errado (contado) ou grupo de quem bloqueou a pessoa.
create or replace function public.tm_convite(codigo text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); g turma.grupos; c text := upper(regexp_replace(coalesce(codigo, ''), '[^A-Za-z0-9]', '', 'g')); begin
  perform turma.pode_tentar();
  select * into g from turma.grupos x where x.codigo = c;
  if g.id is null or turma.bloqueado(g.dono, v) then insert into turma.tentativas(conta) values (auth.uid()); return null; end if;
  return jsonb_build_object('id', g.id, 'nome', g.nome, 'pessoas', (select count(*) from turma.membros where grupo = g.id),
    'dentro', exists (select 1 from turma.membros where grupo = g.id and pessoa = v));
end $$;
create or replace function public.tm_entrar(codigo text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); c jsonb := public.tm_convite(codigo); g uuid := (c->>'id')::uuid; begin
  if g is null then return null; end if;
  if (c->>'dentro')::boolean then return g; end if;
  perform 1 from turma.pessoas where id = v for update;
  perform 1 from turma.grupos where id = g for update;
  if (select count(*) from turma.membros where pessoa = v) >= 5 then raise exception 'limite_grupos'; end if;
  if (select count(*) from turma.membros where grupo = g) >= 50 then raise exception 'grupo_cheio'; end if;
  insert into turma.membros(grupo, pessoa) values (g, v);
  return g;
end $$;
create or replace function public.tm_sair(grupo uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  perform turma.no_grupo(grupo, v); perform turma.sai(grupo, v);
end $$;
-- Quem cuida do grupo tira alguém; o código do convite muda, para a pessoa não voltar com o antigo.
create or replace function public.tm_tirar(grupo uuid, pessoa uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  if pessoa = v or not exists (select 1 from turma.grupos g where g.id = grupo and g.dono = v) then raise exception 'sem_permissao'; end if;
  perform turma.no_grupo(grupo, pessoa); perform turma.sai(grupo, pessoa);
  update turma.grupos g set codigo = turma.sorteia(8) where g.id = grupo;
end $$;
create or replace function public.tm_novo_codigo(grupo uuid) returns text
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); c text := turma.sorteia(8); begin
  update turma.grupos g set codigo = c where g.id = grupo and g.dono = v;
  if not found then raise exception 'sem_permissao'; end if;
  return c;
end $$;
create or replace function public.tm_pessoas(grupo uuid) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  perform turma.no_grupo(grupo, v);
  return coalesce((select jsonb_agg(jsonb_build_object('id', p.id, 'apelido', p.apelido, 'avatar', p.avatar, 'eu', p.id = v, 'dono', p.id = g.dono) order by m.entrou, p.id)
    from turma.membros m join turma.pessoas p on p.id = m.pessoa join turma.grupos g on g.id = m.grupo
    where m.grupo = tm_pessoas.grupo and not turma.bloqueado(v, p.id)), '[]'::jsonb);
end $$;

-- ---------- publicações ----------
create or replace function public.tm_publicar(grupo uuid, texto text, dados jsonb) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); t text := turma.limpo(texto, 280); d jsonb := '{}'; k text; n numeric; r uuid; begin
  perform turma.no_grupo(grupo, v);
  perform 1 from turma.pessoas where id = v for update;
  if (select count(*) from turma.publicacoes p where p.autor = v and p.criado > now() - interval '1 day') >= 20 then raise exception 'limite_dia'; end if;
  if jsonb_typeof(dados) = 'object' then
    if dados->>'esporte' ~ '^[a-z]{2,12}$' then d := d || jsonb_build_object('esporte', dados->>'esporte'); end if;
    foreach k in array array['metros', 'segundos', 'ritmo'] loop
      if jsonb_typeof(dados->k) = 'number' then
        n := round((dados->>k)::numeric);
        if n between 1 and 1000000 then d := d || jsonb_build_object(k, n); end if;
      end if;
    end loop;
    -- só o desenho: pares de 0 a 1000 em um quadro, sem latitude, longitude nem escala
    if jsonb_typeof(dados->'traco') = 'array' and jsonb_array_length(dados->'traco') between 4 and 400
       and not exists (select 1 from jsonb_array_elements(dados->'traco') e where e::text !~ '^(-1|[0-9]{1,3}|1000)$') then
      d := d || jsonb_build_object('traco', dados->'traco');
    end if;
  end if;
  if t = '' and not d ? 'segundos' and not d ? 'metros' then raise exception 'vazia'; end if;
  insert into turma.publicacoes(grupo, autor, texto, dados) values (tm_publicar.grupo, v, t, d) returning id into r;
  -- guarda 6 meses; denúncias resolvidas, 1 ano
  delete from turma.publicacoes p where p.criado < now() - interval '180 days';
  delete from turma.denuncias x where x.criado < now() - interval '1 year' and x.situacao <> 'nova';
  return r;
end $$;
create or replace function public.tm_feed(grupo uuid, antes timestamptz default null) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  perform turma.no_grupo(grupo, v);
  return coalesce((select jsonb_agg(to_jsonb(x) order by x.criado desc) from (
    select p.id, p.texto, p.dados, p.criado, p.autor = v as meu, q.id as autor, q.apelido, q.avatar,
      (select count(*) from turma.incentivos i where i.publicacao = p.id) as incentivos,
      (select i.tipo from turma.incentivos i where i.publicacao = p.id and i.pessoa = v) as dei,
      p.autor = v and turma.escondida(p.id) as analise
    from turma.publicacoes p join turma.pessoas q on q.id = p.autor
    where p.grupo = tm_feed.grupo and (antes is null or p.criado < antes) and not turma.bloqueado(v, p.autor)
      and not exists (select 1 from turma.denuncias d where d.publicacao = p.id and d.quem = v)
      and (p.autor = v or not turma.escondida(p.id))
    order by p.criado desc limit 20) x), '[]'::jsonb);
end $$;
create or replace function turma.vejo(p uuid, v uuid) returns turma.publicacoes language plpgsql stable set search_path = '' as $$
declare r turma.publicacoes; begin
  select x.* into r from turma.publicacoes x join turma.membros m on m.grupo = x.grupo and m.pessoa = v where x.id = p and not turma.bloqueado(v, x.autor);
  if r.id is null then raise exception 'nao_achei'; end if;
  return r;
end $$;
create or replace function public.tm_incentivar(publicacao uuid, tipo int) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); r turma.publicacoes := turma.vejo(publicacao, v); begin
  if r.autor = v then raise exception 'sem_permissao'; end if;
  if tipo is null then delete from turma.incentivos i where i.publicacao = r.id and i.pessoa = v;
  else insert into turma.incentivos values (r.id, v, tipo) on conflict on constraint incentivos_pkey do update set tipo = excluded.tipo; end if;
end $$;
-- apaga quem publicou ou quem cuida do grupo
create or replace function public.tm_apagar_publicacao(publicacao uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); r turma.publicacoes; begin
  select * into r from turma.publicacoes where id = publicacao;
  if r.id is null then return; end if;
  if r.autor <> v and not exists (select 1 from turma.grupos g where g.id = r.grupo and g.dono = v) then raise exception 'sem_permissao'; end if;
  if r.autor <> v then update turma.denuncias d set situacao = 'removida' where d.publicacao = r.id; end if;
  delete from turma.publicacoes where id = r.id;
end $$;

-- ---------- cuidado com as pessoas ----------
create or replace function public.tm_denunciar(publicacao uuid, motivo text) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); r turma.publicacoes := turma.vejo(publicacao, v); begin
  if r.autor = v then raise exception 'sem_permissao'; end if;
  insert into turma.denuncias(publicacao, grupo, autor, quem, motivo, texto, situacao)
    values (r.id, r.grupo, r.autor, v, tm_denunciar.motivo, r.texto, case when r.revista then 'mantida' else 'nova' end)
    on conflict on constraint denuncias_publicacao_quem_key do nothing;
end $$;
create or replace function public.tm_bloquear(pessoa uuid, sim boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  if sim is not true then delete from turma.bloqueios where quem = v and alvo = tm_bloquear.pessoa; return; end if;
  if pessoa = v or not exists (select 1 from turma.membros a join turma.membros b on b.grupo = a.grupo where a.pessoa = v and b.pessoa = tm_bloquear.pessoa)
    then raise exception 'nao_achei'; end if;
  insert into turma.bloqueios values (v, tm_bloquear.pessoa) on conflict do nothing;
  delete from turma.incentivos i using turma.publicacoes p where p.id = i.publicacao
    and ((i.pessoa = v and p.autor = tm_bloquear.pessoa) or (i.pessoa = tm_bloquear.pessoa and p.autor = v));
end $$;
-- Para quem cuida do grupo. Quem denunciou não aparece. A pessoa vê também quando a publicação é dela.
create or replace function public.tm_denuncias(grupo uuid) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  if not exists (select 1 from turma.grupos g where g.id = grupo and g.dono = v) then raise exception 'sem_permissao'; end if;
  return coalesce((select jsonb_agg(to_jsonb(x) order by x.criado) from (
    select p.id, p.texto, p.criado, q.apelido, p.autor = v as meu, count(*) as vezes, jsonb_agg(distinct d.motivo) as motivos
    from turma.denuncias d join turma.publicacoes p on p.id = d.publicacao join turma.pessoas q on q.id = p.autor
    where d.grupo = tm_denuncias.grupo and d.situacao = 'nova' group by p.id, q.apelido) x), '[]'::jsonb);
end $$;
create or replace function public.tm_manter(publicacao uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); r turma.publicacoes; begin
  select p.* into r from turma.publicacoes p join turma.grupos g on g.id = p.grupo where p.id = publicacao and g.dono = v;
  -- ninguém absolve a própria publicação: esse caso fica para o responsável pelo app
  if r.id is null or r.autor = v then raise exception 'sem_permissao'; end if;
  update turma.publicacoes set revista = true where id = r.id;
  update turma.denuncias d set situacao = 'mantida' where d.publicacao = r.id;
end $$;

-- ---------- semana do grupo: 10 pontos por dia ativo, só de quem ligou ----------
create or replace function turma.segunda() returns date language sql stable set search_path = '' as $$
  select date_trunc('week', now() at time zone 'America/Sao_Paulo')::date $$;
create or replace function public.tm_ranking(grupo uuid, sim boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  perform turma.no_grupo(grupo, v);
  update turma.membros m set ranking = coalesce(sim, false) where m.grupo = tm_ranking.grupo and m.pessoa = v;
  if not exists (select 1 from turma.membros m where m.pessoa = v and m.ranking) then delete from turma.dias where pessoa = v; end if;
end $$;
-- O app manda só as datas desta semana em que houve atividade.
create or replace function public.tm_dias(dias date[]) returns void
language plpgsql security definer set search_path = '' as $$
declare v uuid := turma.eu(); hoje date := (now() at time zone 'America/Sao_Paulo')::date; begin
  delete from turma.dias where pessoa = v;
  if not exists (select 1 from turma.membros m where m.pessoa = v and m.ranking) then return; end if;
  insert into turma.dias select v, d from (select distinct unnest(tm_dias.dias) d) x where d between turma.segunda() and hoje;
end $$;
create or replace function public.tm_semana(grupo uuid) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare v uuid := turma.eu(); begin
  perform turma.no_grupo(grupo, v);
  return coalesce((select jsonb_agg(to_jsonb(x) order by x.pontos desc, x.apelido) from (
    select p.id, p.apelido, p.avatar, p.id = v as eu, 10 * (select count(*) from turma.dias d where d.pessoa = p.id and d.dia >= turma.segunda()) as pontos
    from turma.membros m join turma.pessoas p on p.id = m.pessoa
    where m.grupo = tm_semana.grupo and m.ranking and not turma.bloqueado(v, p.id)) x), '[]'::jsonb);
end $$;

-- ---------- quem pode chamar ----------
revoke all on all tables in schema turma from public, anon, authenticated;
revoke all on all functions in schema turma from public, anon, authenticated;
do $$ declare f record; begin
  for f in select p.oid::regprocedure as nome from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'public' and p.proname like 'tm\_%' loop
    execute format('revoke all on function %s from public, anon', f.nome);
    execute format('grant execute on function %s to authenticated', f.nome);
  end loop;
end $$;
notify pgrst, 'reload schema';
