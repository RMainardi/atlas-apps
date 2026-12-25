# Banco de verdade para testar a Turma: um PostgreSQL temporário com o servidor/turma.sql e um servidor HTTP que imita
# as duas partes do Supabase usadas pelo app (conta anônima em /auth/v1 e funções em /rest/v1/rpc). Só para testes.
import glob, http.server, json, os, shutil, subprocess, tempfile, threading, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = """
create role anon nologin; create role authenticated nologin;
create schema auth; create table auth.users(id uuid primary key default gen_random_uuid(), is_anonymous boolean default true);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
grant usage on schema auth, public to anon, authenticated; grant execute on function auth.uid() to anon, authenticated;
alter default privileges in schema public grant execute on functions to anon, authenticated;
"""


def literal(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        v = '{' + ','.join(v) + '}'
    return "'" + (json.dumps(v) if isinstance(v, dict) else v).replace("'", "''") + "'"


class Banco:
    def __init__(self):
        bins = sorted(glob.glob('/usr/lib/postgresql/*/bin'))
        assert bins, 'PostgreSQL não encontrado em /usr/lib/postgresql'
        self.bin, self.dir = bins[-1], tempfile.mkdtemp(prefix='turma')
        self.eu = []
        if os.geteuid() == 0:  # o PostgreSQL não roda como root
            shutil.chown(self.dir, 'postgres')
            self.eu = ['runuser', '-u', 'postgres', '--']
        self.roda('initdb', '-D', self.dir + '/d', '-U', 'postgres', '-A', 'trust', '-E', 'UTF8', '--no-sync')
        self.roda('pg_ctl', '-D', self.dir + '/d', '-w', '-l', self.dir + '/log', '-o', f"-k {self.dir} -c listen_addresses='' -c fsync=off", 'start')
        self.sql(BASE)
        for _ in range(2):  # rodar de novo não pode falhar nem apagar nada
            self.sql((ROOT / 'servidor/turma.sql').read_text(encoding='utf-8'))

    def roda(self, prog, *a):
        subprocess.run([*self.eu, f'{self.bin}/{prog}', *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd='/tmp')

    def sql(self, texto):
        r = subprocess.run([*self.eu, f'{self.bin}/psql', '-h', self.dir, '-U', 'postgres', '-qAtX', '-v', 'ON_ERROR_STOP=1'],
                           input=texto, capture_output=True, text=True, cwd='/tmp')
        if r.returncode:
            raise RuntimeError(r.stderr.split('ERROR:', 1)[-1].strip().splitlines()[0].strip())
        return r.stdout.strip()

    def conta(self):
        return self.sql('insert into auth.users default values returning id;')

    def rpc(self, conta, funcao, /, papel='authenticated', **a):
        assert funcao.replace('_', '').isalnum()
        args = ', '.join(f'{k} => {literal(v)}' for k, v in a.items())
        t = self.sql(f"begin; set local role {papel}; set local request.jwt.claim.sub = '{conta or ''}'; select to_jsonb(public.{funcao}({args})); commit;")
        return json.loads(t) if t else None

    def fecha(self):
        self.roda('pg_ctl', '-D', self.dir + '/d', '-m', 'immediate', 'stop')
        shutil.rmtree(self.dir, ignore_errors=True)


class Servidor:
    """fora=True simula falta de internet; derruba() invalida as sessões, como quando a renovação falha."""

    def __init__(self, banco):
        self.banco, self.fora, self.chamadas, self.sessoes, self.renova = banco, False, [], {}, {}
        este = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def manda(self, cod, corpo=None):
                b = b'' if corpo is None and cod == 204 else json.dumps(corpo).encode()
                self.send_response(cod)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Headers', 'apikey, authorization, content-type')
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_OPTIONS(self):
                self.manda(204)

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
                if este.fora:
                    self.connection.close()
                    return
                este.chamadas.append((self.path, corpo))
                if self.headers.get('apikey') != 'publica-teste':
                    return self.manda(401, {'message': 'chave'})
                if self.path == '/auth/v1/signup':
                    return self.manda(200, este.sessao(este.banco.conta()))
                if self.path == '/auth/v1/token?grant_type=refresh_token':
                    c = este.renova.pop(corpo.get('refresh_token'), None)
                    return self.manda(200, este.sessao(c)) if c else self.manda(400, {'error_code': 'refresh_token_not_found'})
                c = este.sessoes.get((self.headers.get('Authorization') or '')[7:])
                if not c:
                    return self.manda(401, {'message': 'JWT expired'})
                try:
                    return self.manda(200, este.banco.rpc(c, self.path.rsplit('/', 1)[1], **corpo))
                except RuntimeError as e:
                    return self.manda(400, {'code': 'P0001', 'message': str(e)})

        self.http = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.url = f'http://127.0.0.1:{self.http.server_address[1]}'
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def sessao(self, conta):
        a, r = uuid.uuid4().hex, uuid.uuid4().hex
        self.sessoes[a], self.renova[r] = conta, conta
        return {'access_token': a, 'refresh_token': r, 'expires_in': 3600, 'user': {'id': conta}}

    def derruba(self):
        self.sessoes.clear()
        self.renova.clear()
