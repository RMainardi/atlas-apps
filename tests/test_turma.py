# Turma (Ciclo 470): regras do banco e telas do app, com pessoas fictícias e um PostgreSQL temporário.
# Executar após: python3 tools/build_web.py --repo dono/repositorio. Só uma parte: acrescente banco ou telas.
import sys
from turma_servidor import Banco, Servidor

ok = 0


def check(cond, label):
    global ok
    assert cond, label
    ok += 1
    print('OK', label)


def nega(erro, f, label):
    try:
        f()
    except RuntimeError as e:
        return check(erro in str(e), f'{label} ({e})')
    raise AssertionError(label + ': passou')


def regras(B):
    P, cod = {}, {}
    for n in ('ana', 'bia', 'caio', 'davi', 'eva'):
        P[n] = B.conta()
        cod[n] = B.rpc(P[n], 'tm_criar', apelido=n.title(), avatar={'pele': 'p5', 'foto': {'img': 'x'}}, regras='1', maior=True)['codigo']
    R = lambda n, f, **a: B.rpc(P[n], f, **a)
    eid = lambda n: R(n, 'tm_estado')['id']
    check(all(len(c) == 20 for c in cod.values()) and len(set(cod.values())) == 5, 'conta: cada pessoa recebe um código só seu')
    check('foto' not in R('ana', 'tm_estado')['avatar'], 'conta: a foto da camiseta não é guardada')
    check(B.sql(f"select count(*) from turma.pessoas where chave like '%{cod['ana']}%'") == '0', 'conta: o código não fica legível no banco')
    x = B.conta()
    nega('idade', lambda: B.rpc(x, 'tm_criar', apelido='Novo', avatar=None, regras='1', maior=False), 'conta: só para maiores de 18')
    nega('sem_perfil', lambda: B.rpc(x, 'tm_estado'), 'conta: sem perfil não vê nada')
    # portas fechadas
    for papel, conta in (('anon', None), ('authenticated', None)):
        nega('permission denied' if papel == 'anon' else 'sem_conta', lambda: B.rpc(conta, 'tm_estado', papel=papel), f'acesso: {papel} sem conta é recusado')
    for t in ('pessoas', 'publicacoes', 'denuncias'):
        nega('permission denied', lambda: B.sql(f'set role authenticated; select * from turma.{t};'), f'acesso: a tabela {t} não abre direto')
    nega('permission denied', lambda: B.sql("set role authenticated; select turma.resumo('a');"), 'acesso: função interna não abre')
    check(B.sql("select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='public' and proname like 'tm\\_%' and (has_function_privilege('anon',p.oid,'execute') or not prosecdef or not 'search_path=\"\"'=any(proconfig))") == '0', 'acesso: toda função tem dono, caminho fixo e nega visitante')
    # grupo e convite
    g = R('ana', 'tm_grupo', nome='  Amigos \n do Parque ')
    G = R('ana', 'tm_estado')['grupos'][0]
    check(G['nome'] == 'Amigos do Parque' and G['dono'] and len(G['codigo']) == 8, 'grupo: quem cria cuida e tem o código')
    check(R('bia', 'tm_convite', codigo=G['codigo'].lower()[:4] + '-' + G['codigo'][4:])['nome'] == 'Amigos do Parque', 'convite: mostra o nome antes de entrar')
    nega('fora_do_grupo', lambda: R('bia', 'tm_feed', grupo=g), 'grupo: quem não entrou não vê o feed')
    nega('fora_do_grupo', lambda: R('bia', 'tm_publicar', grupo=g, texto='oi', dados={}), 'grupo: quem não entrou não publica')
    for n in ('bia', 'caio', 'davi'):
        R(n, 'tm_entrar', codigo=G['codigo'])
    check(R('bia', 'tm_estado')['grupos'][0]['codigo'] is None, 'convite: só quem cuida vê o código')
    check(R('bia', 'tm_entrar', codigo=G['codigo']) == g and len(R('bia', 'tm_pessoas', grupo=g)) == 4, 'convite: entrar de novo não duplica')
    for _ in range(10):
        assert R('eva', 'tm_convite', codigo='ZZZZZZZZ') is None
    nega('muitas_tentativas', lambda: R('eva', 'tm_convite', codigo=G['codigo']), 'convite: 10 códigos errados travam por uma hora')
    # publicação: só entra o que está na lista
    d = {'esporte': 'run', 'metros': 5012.4, 'segundos': 1800, 'ritmo': 359, 'hr': 170, 'll': 'abc', 'lat': -29.6, 'traco': '[1]'}
    p = R('bia', 'tm_publicar', grupo=g, texto='Treino\u0000 leve'.replace('\u0000', '\n'), dados=d)
    f = R('ana', 'tm_feed', grupo=g)[0]
    check(f['dados'] == {'esporte': 'run', 'metros': 5012, 'segundos': 1800, 'ritmo': 359} and f['texto'] == 'Treino leve', 'publicar: batimentos, coordenadas e o que não está na lista são descartados')
    for ruim in ([1, 2, 3, 1001], [1, 2, 3, -29.68], [1, 2, 3, 'a'], [1, 2]):
        q = R('davi', 'tm_publicar', grupo=g, texto='x', dados={'traco': ruim})
        assert 'traco' not in R('davi', 'tm_feed', grupo=g)[0]['dados']
        R('davi', 'tm_apagar_publicacao', publicacao=q)
    check(True, 'publicar: traço fora do quadro de 0 a 1000 é descartado')
    nega('vazia', lambda: R('bia', 'tm_publicar', grupo=g, texto=' ', dados={}), 'publicar: vazia não passa')
    # incentivo
    R('ana', 'tm_incentivar', publicacao=p, tipo=1)
    R('ana', 'tm_incentivar', publicacao=p, tipo=2)
    f = R('ana', 'tm_feed', grupo=g)[0]
    check(f['incentivos'] == 1 and f['dei'] == 2, 'incentivo: um por pessoa, e dá para trocar')
    nega('sem_permissao', lambda: R('bia', 'tm_incentivar', publicacao=p, tipo=1), 'incentivo: não vale para si')
    nega('nao_achei', lambda: R('eva', 'tm_incentivar', publicacao=p, tipo=1), 'incentivo: de fora do grupo não vale')
    # denúncia
    R('caio', 'tm_denunciar', publicacao=p, motivo='ofensa')
    R('caio', 'tm_denunciar', publicacao=p, motivo='spam')
    check(not R('caio', 'tm_feed', grupo=g) and len(R('davi', 'tm_feed', grupo=g)) == 1, 'denúncia: some na hora para quem denunciou')
    R('davi', 'tm_denunciar', publicacao=p, motivo='ofensa')
    check(not R('ana', 'tm_feed', grupo=g) and R('bia', 'tm_feed', grupo=g)[0]['analise'], 'denúncia: com duas pessoas some para todos até alguém conferir')
    D = R('ana', 'tm_denuncias', grupo=g)
    check(D[0]['vezes'] == 2 and 'quem' not in D[0] and R('ana', 'tm_estado')['grupos'][0]['denuncias'] == 1, 'denúncia: quem cuida vê, sem saber quem denunciou')
    nega('sem_permissao', lambda: R('bia', 'tm_denuncias', grupo=g), 'denúncia: os outros não veem a lista')
    nega('sem_permissao', lambda: R('bia', 'tm_manter', publicacao=p), 'denúncia: o autor não se absolve')
    R('ana', 'tm_manter', publicacao=p)
    check(len(R('ana', 'tm_feed', grupo=g)) == 1 and not R('ana', 'tm_denuncias', grupo=g), 'denúncia: mantida, volta para o grupo')
    pa = R('ana', 'tm_publicar', grupo=g, texto='da dona', dados={})
    R('bia', 'tm_denunciar', publicacao=pa, motivo='outro')
    nega('sem_permissao', lambda: R('ana', 'tm_manter', publicacao=pa), 'denúncia: quem cuida não absolve a própria publicação')
    R('ana', 'tm_apagar_publicacao', publicacao=pa)
    check(B.sql("select texto||situacao from turma.denuncias where publicacao is null") == 'da dononova'.replace('dono', 'dona'), 'denúncia: a cópia continua se o autor apagar')
    nega('sem_permissao', lambda: R('caio', 'tm_apagar_publicacao', publicacao=p), 'apagar: só o autor ou quem cuida')
    # bloqueio nos dois sentidos
    R('bia', 'tm_bloquear', pessoa=eid('caio'), sim=True)
    pc = R('caio', 'tm_publicar', grupo=g, texto='do caio', dados={})
    ve = lambda n: {i['id'] for i in R(n, 'tm_feed', grupo=g)}
    check(pc not in ve('bia') and pc in ve('ana') and p not in ve('caio') and len(R('caio', 'tm_pessoas', grupo=g)) == 3, 'bloqueio: um não vê mais o outro')
    nega('nao_achei', lambda: R('caio', 'tm_incentivar', publicacao=p, tipo=0), 'bloqueio: também impede o incentivo')
    nega('nao_achei', lambda: R('eva', 'tm_bloquear', pessoa=eid('ana'), sim=True), 'bloqueio: não serve para descobrir pessoas de fora')
    check(R('bia', 'tm_estado')['bloqueados'][0]['apelido'] == 'Caio', 'bloqueio: aparece na lista de quem bloqueou')
    R('bia', 'tm_bloquear', pessoa=eid('caio'), sim=False)
    check(pc in ve('bia'), 'bloqueio: dá para desfazer')
    # semana
    hoje = B.sql("select (now() at time zone 'America/Sao_Paulo')::date")
    R('ana', 'tm_dias', dias=[hoje])
    check(R('ana', 'tm_semana', grupo=g) == [] and B.sql('select count(*) from turma.dias') == '0', 'ranking: sem ligar, nenhum dia é guardado')
    R('ana', 'tm_ranking', grupo=g, sim=True)
    R('ana', 'tm_dias', dias=[hoje, hoje, '2020-01-01', '2099-01-01'])
    s = R('bia', 'tm_semana', grupo=g)
    check([(x['apelido'], x['pontos']) for x in s] == [('Ana', 10)], 'ranking: 10 pontos por dia desta semana, sem repetir')
    R('ana', 'tm_ranking', grupo=g, sim=False)
    check(B.sql('select count(*) from turma.dias') == '0', 'ranking: ao desligar, os dias somem')
    # celular novo
    novo = B.conta()
    check(B.rpc(novo, 'tm_recuperar', codigo='A' * 20) is False and B.rpc(novo, 'tm_recuperar', codigo=cod['caio'].lower()) is True, 'celular novo: o código devolve a conta')
    nega('sem_perfil', lambda: R('caio', 'tm_estado'), 'celular novo: o antigo perde o acesso')
    P['caio'] = novo
    # tirar, sair e apagar
    R('ana', 'tm_tirar', grupo=g, pessoa=eid('caio'))
    check(R('ana', 'tm_estado')['grupos'][0]['codigo'] != G['codigo'] and pc not in ve('ana'), 'tirar: as publicações saem e o convite muda')
    nega('sem_permissao', lambda: R('bia', 'tm_tirar', grupo=g, pessoa=eid('davi')), 'tirar: só quem cuida')
    R('ana', 'tm_apagar')
    check(R('bia', 'tm_estado')['grupos'][0]['dono'] and B.sql(f"select count(*) from auth.users where id='{P['ana']}'") == '0', 'apagar conta: some do banco, e o grupo passa para quem entrou primeiro')
    R('bia', 'tm_apagar')
    R('davi', 'tm_apagar')
    check(B.sql('select (select count(*) from turma.grupos)+(select count(*) from turma.publicacoes)+(select count(*) from turma.membros)') == '0', 'apagar conta: sem ninguém, o grupo some inteiro')
    # limites
    g = R('eva', 'tm_grupo', nome='Limites')
    for i in range(20):
        R('eva', 'tm_publicar', grupo=g, texto=str(i), dados={})
    nega('limite_dia', lambda: R('eva', 'tm_publicar', grupo=g, texto='21', dados={}), 'limite: 20 publicações por dia')
    f = R('eva', 'tm_feed', grupo=g)
    check(len(f) == 20 and len(R('eva', 'tm_feed', grupo=g, antes=f[9]['criado'])) == 10, 'feed: vem em páginas')
    for i in range(4):
        R('eva', 'tm_grupo', nome=f'G{i}')
    nega('limite_grupos', lambda: R('eva', 'tm_grupo', nome='G5'), 'limite: 5 grupos por pessoa')


B = Banco()
try:
    if 'telas' not in sys.argv:
        regras(B)
    if 'banco' not in sys.argv:
        from turma_telas import telas
        telas(Servidor(B), check)
finally:
    B.fecha()
print(f'RESUMO: {ok} verificações aprovadas')
