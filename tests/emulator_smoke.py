"""Teste em Android emulado (GitHub Actions): instala cada APK, abre, confere que a tela de consentimento aparece,
que não há travamento, que os dados ficam guardados depois de uma atualização e que a versão publicada atualiza para a nova.
Roda dentro do android-emulator-runner. Gera capturas e relatório em emulator-out/."""
import base64, json, os, re, subprocess, sys, time, urllib.request, zlib
import xml.etree.ElementTree as ET

OUT = 'emulator-out'
os.makedirs(OUT, exist_ok=True)
CFG = json.load(open('atlas.config.json', encoding='utf-8'))
PKG = {p['id']: p.get('package') or f"{CFG['packagePrefix']}.{p['id']}" for p in CFG['products']}
APPS = ['hub', 'vida', 'financas', 'saude', 'foco', 'estudo', 'casa', 'pessoal', 'gestao', 'autonomo']
CONSENT = 'Concordo e quero continuar'
REPO = os.environ.get('GITHUB_REPOSITORY', 'mrgroup-ia/apps')
report, fails = [], []


def adb(*args, check=True, timeout=120):
    r = subprocess.run(['adb', *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)}: {r.stdout}{r.stderr}")
    return r.stdout


def ok(msg):
    report.append('OK   ' + msg); print('OK', msg, flush=True)


def bad(msg):
    report.append('FALHA ' + msg); fails.append(msg); print('FALHA', msg, flush=True)


def nodes():
    for _ in range(3):
        adb('shell', 'rm', '-f', '/sdcard/ui.xml', check=False)  # sem isto, uma leitura que falha devolveria a tela anterior
        adb('shell', 'uiautomator', 'dump', '/sdcard/ui.xml', check=False, timeout=60)
        raw = adb('exec-out', 'cat', '/sdcard/ui.xml', check=False)
        if '<hierarchy' in raw:
            try:
                root = ET.fromstring(raw[raw.index('<hierarchy'):])
                found = list(root.iter('node'))
                wait = next((n for n in found if n.get('resource-id') == 'android:id/aerr_wait'), None)
                if wait is None:
                    return found
                # aviso do próprio Android ("não está respondendo") por cima de tudo, comum quando o emulador liga devagar
                print('aviso do Android fechado:', [label(n).strip()[:60] for n in found if label(n).strip()][:4], flush=True)
                tap(wait)
                if any('Launcher' in label(n) for n in found):  # a tela inicial do emulador travou: sem reiniciá-la, o aviso volta e cobre o app no teste inteiro
                    adb('shell', 'am', 'force-stop', 'com.google.android.apps.nexuslauncher', check=False); time.sleep(3)
            except ET.ParseError:
                pass
        time.sleep(1)
    return []


def label(n):
    return (n.get('text') or '') + ' ' + (n.get('content-desc') or '')


def wait_for(text, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        for n in nodes():
            if text in label(n):
                return n
        time.sleep(2)
    return None


def tap(n):
    a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds')))
    adb('shell', 'input', 'tap', str((a + c) // 2), str((b + d) // 2))
    time.sleep(0.8)


def shot(name):
    with open(f'{OUT}/{name}.png', 'wb') as f:
        f.write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=60).stdout)


def launch(pkg):
    adb('logcat', '-c', check=False)
    adb('shell', 'monkey', '-p', pkg, '-c', 'android.intent.category.LAUNCHER', '1', check=False)


def crashed(pkg):
    log = adb('logcat', '-d', '-b', 'crash', check=False) + adb('logcat', '-d', '-s', 'AndroidRuntime:E', check=False)
    hit = pkg in log and ('FATAL EXCEPTION' in log or 'Process: ' + pkg in log)
    if hit:
        print(f'--- travamento {pkg} ---'); print('\n'.join(log.splitlines()[:60])); print('--- fim ---', flush=True)
    return hit


def diag(pkg):
    """Mostra no log do CI o que o Android registrou sobre o app (para diagnosticar falhas)."""
    log = adb('logcat', '-d', '-t', '3000', check=False)
    keep = [l for l in log.splitlines() if pkg in l or 'chromium' in l.lower() or 'WebView' in l][-40:]
    print('na tela:', [label(n).strip()[:60] for n in nodes() if label(n).strip()][:12], flush=True)
    print(f'--- diagnóstico {pkg} ---'); print('\n'.join(keep)); print('--- fim ---', flush=True)


def alive(pkg):
    return adb('shell', 'pidof', pkg, check=False).strip() != ''


def morto_pelo_play(pkg):
    """O Android encerra quem usa as fontes do Google Play Services quando o próprio Play Services reinicia. Não é travamento do app."""
    log = adb('logcat', '-d', check=False)
    return re.search(r'Killing \d+:' + re.escape(pkg) + r'/\S+ .*depends on provider com\.google\.android\.gms/.* in dying proc com\.google\.android\.gms', log)


def skip_tour():
    """O tour da primeira vez (RUN by MR, beta.70) abre depois dos termos. Em versões antigas ele não existe e nada acontece."""
    if wait_for('Pular', 6) is not None:
        shot('saude-1-tour')
        for _ in range(3):  # o emulador às vezes perde toques
            n = next((n for n in nodes() if label(n).strip() == 'Pular'), None)
            if n is None:
                break
            tap(n); time.sleep(2)


def accept_consent(pkg=PKG['saude']):
    """Marca as caixas obrigatórias e toca em “Concordo e quero continuar” (com novas tentativas: o emulador às vezes perde toques)."""
    for attempt in range(6):  # o aviso da tela inicial do emulador ("não está respondendo") cobre a janela e consome tentativas
        for _ in range(3):
            boxes = [n for n in nodes() if (n.get('checkable') == 'true' or n.get('class') == 'android.widget.CheckBox') and n.get('checked') == 'false']
            if not boxes:
                break
            for n in boxes:
                tap(n)
            if any(n.get('checkable') != 'true' for n in boxes):  # no Android 16 a leitura da tela não diz se a caixa foi marcada: um toque só
                break
        btn = wait_for(CONSENT, 10)
        if btn is None:
            if wait_for('Começar', 2) is None and attempt >= 3:
                return False
        else:
            tap(btn)
            time.sleep(3 + attempt * 2)
        start = next((n for n in nodes() if label(n).strip() == 'Começar'), None)
        if start is not None:
            tap(start)
            time.sleep(1)
        if wait_for(CONSENT, 4) is None:
            if pkg.endswith('.saude'):
                skip_tour()
            return True
        adb('shell', 'input', 'swipe', '540', '1600', '540', '900', '300', check=False)  # rola para mostrar caixas abaixo da dobra
        time.sleep(1)
        if any(n.get('class') == 'android.widget.CheckBox' and n.get('checkable') != 'true' for n in nodes()):
            adb('shell', 'am', 'force-stop', pkg); launch(pkg); wait_for(CONSENT, 40)  # recomeça com as caixas vazias, para não desmarcar
    return False


def smoke(app):
    pkg = PKG[app]
    adb('install', '-r', '-g', f'dist/atlas-{app}.apk', timeout=240)
    launch(pkg)
    expect = 'MR' if app == 'hub' else CONSENT
    found = wait_for(expect, 60)
    if found is None or not alive(pkg):  # o primeiro lançamento logo após instalar às vezes é descartado pelo emulador
        diag(pkg); launch(pkg); found = wait_for(expect, 60)
    shot(f'{app}-1-abertura')
    if crashed(pkg):
        bad(f'{app}: o app travou ao abrir'); return
    if not alive(pkg):
        diag(pkg); bad(f'{app}: o processo não está rodando'); return
    if found is None:
        bad(f'{app}: tela inicial esperada ({expect}) não apareceu em 60 s'); return
    if app == 'hub':
        start = next((n for n in nodes() if label(n).strip() == 'Começar'), None)
        if start is not None:
            tap(start)
        if wait_for('Seus aplicativos', 20) is None:
            bad(f'{app}: o catálogo não abriu'); return
    if any('Armazenamento indisponível' in label(n) for n in nodes()):
        bad(f'{app}: cofre de dados indisponível'); return
    ok(f'{app}: instalado e abriu' + (' com a lista de apps' if app == 'hub' else ' com o consentimento LGPD'))


def retention(app):
    """Aceita o consentimento, atualiza o app por cima (mesma assinatura) e confere que não pede de novo."""
    pkg = PKG[app]
    if not accept_consent(pkg):
        shot(f'{app}-2-consentimento'); bad(f'{app}: não foi possível aceitar o consentimento'); return
    shot(f'{app}-2-depois-do-aceite')
    adb('shell', 'am', 'force-stop', pkg)
    adb('install', '-r', '-g', f'dist/atlas-{app}.apk', timeout=240)
    launch(pkg)
    time.sleep(12)
    shot(f'{app}-3-depois-da-atualizacao')
    if crashed(pkg):
        bad(f'{app}: travou depois da atualização'); return
    if wait_for(CONSENT, 4) is not None:
        bad(f'{app}: perdeu os dados (pediu consentimento de novo) depois da atualização'); return
    ok(f'{app}: dados mantidos depois de atualizar o app')


def find_scrolling(text, swipes=10):
    """Procura um texto rolando a página para baixo."""
    for i in range(swipes + 1):
        if any(text in label(n) for n in nodes()):
            return True
        adb('shell', 'input', 'swipe', '540', '1700', '540', '700', '400', check=False)
        time.sleep(1)
    return False


def open_records():
    """A partir da beta.50 os registros ficam em Você › Registros. Em versões antigas os botões não existem e nada acontece."""
    for name in ('Você', 'Registros'):
        n = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip() == name), None)
        if n is not None:  # a aba escolhida tem aria-pressed e vira ToggleButton
            tap(n); time.sleep(2)


def hide_keyboard():
    """Voltar fecha só o teclado. A tecla Esc não serve: no Android 16 ela chega à página e fecha a tela que está aberta."""
    if bars()[2] is not None:
        adb('shell', 'input', 'keyevent', '4'); time.sleep(1)


def seed_record(title):
    """Cria um registro fictício pela tela, como um usuário faria. Devolve True se ele aparece na lista."""
    if not accept_consent():
        return False
    open_records()
    if not tap_visible(lambda t: 'Registrar atividade' in t):
        shot('saude-0-sem-botao'); print('sem botão de registrar; na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:40], flush=True); return False
    fields = [n for n in nodes() if n.get('class') == 'android.widget.EditText']
    if len(fields) < 2:
        shot('saude-0-formulario'); print('formulário não abriu:', [(n.get('class', '').split('.')[-1], label(n).strip()[:30]) for n in nodes() if label(n).strip()][:40], flush=True); return False
    if any('Nome (opcional)' in label(n) for n in nodes()):  # distância, tempo e nome, nesta ordem; a partir da beta.78 há os segundos entre o tempo e o nome
        for i, texto in enumerate(('5', '35', title)):
            fields = [n for n in nodes() if n.get('class') == 'android.widget.EditText']
            if len(fields) not in (3, 4):
                shot('saude-0-formulario'); print('formulário novo com campos inesperados:', len(fields), flush=True); return False
            tap(fields[-1] if i == 2 else fields[i]); adb('shell', 'input', 'text', texto); time.sleep(1)
            if i < 2:
                hide_keyboard()
        adb('shell', 'input', 'keyevent', '66'); time.sleep(3)
        shot('saude-0-registro-na-publicada')
        return find_scrolling(title)
    tap(fields[0]); adb('shell', 'input', 'text', title); time.sleep(1)
    hide_keyboard()
    fields = [n for n in nodes() if n.get('class') == 'android.widget.EditText']
    if len(fields) < 2:
        shot('saude-0-formulario'); print('formulário fechou depois do título; teclado:', bars()[2], '; na tela:', [(n.get('class', '').split('.')[-1], label(n).strip()[:30]) for n in nodes() if label(n).strip()][:40], flush=True); return False
    tap(fields[-1]); adb('shell', 'input', 'text', '35'); time.sleep(.5)
    adb('shell', 'input', 'keyevent', '66'); time.sleep(3)  # Enter envia o formulário
    shot('saude-0-registro-na-publicada')
    return find_scrolling(title)


def gps_note():
    """Texto da notificação de gravação, como aparece na tela bloqueada."""
    log = adb('shell', 'dumpsys', 'notification', '--noredact', check=False)
    m = re.search(r'android\.text=String \(([\d.]+,\d\d km[^)]*)\)', log)
    return m.group(1) if m else ''


MOCK = [False]


def walk(first, count):
    """Simula uma corrida de 3 m/s com leituras de GPS a cada segundo."""
    for i in range(first, first + count):
        lat = f'{-29.6900 + i * 0.000027:.6f}'
        if MOCK[0]:
            adb('shell', 'cmd', 'location', 'providers', 'set-test-provider-location', 'gps', '--location', f'{lat},-53.8100', '--accuracy', '4', check=False)
        else:
            adb('emu', 'geo', 'fix', '-53.8100', lat, check=False)
        time.sleep(1)


def tap_visible(match, tries=9):
    """Rola a tela até o botão ficar na área visível e toca nele."""
    for _ in range(tries):
        for n in nodes():
            # um botão de ligar e desligar (aria-pressed) chega ao Android como ToggleButton
            if n.get('class') in ('android.widget.Button', 'android.widget.ToggleButton') and match(label(n).strip()):
                _, top, _, end = map(int, re.findall(r'\d+', n.get('bounds')))
                # o botão da barra de baixo é fixo: está sempre visível, mesmo perto da borda
                if end - top > 40 and top > 250 and (end < 2150 or label(n).strip() == 'Gravar atividade'):
                    tap(n); time.sleep(2); return True
        adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '400', check=False)
        time.sleep(1)
    return False


def shortcut():
    """Atalho do ícone: abre a escolha da atividade sem começar a gravar. Se o emulador não colaborar, avisa e não reprova a versão."""
    pkg = PKG['saude']
    listed = 'id=gravar' in adb('shell', 'dumpsys', 'shortcut', check=False)
    adb('shell', 'am', 'force-stop', pkg)  # o teste anterior deixa um texto não enviado na tela, que o atalho respeita
    opened = False
    for _ in range(3):
        adb('shell', 'am', 'start', '-n', f'{pkg}/br.com.atlasia.shell.MainActivity', '-a', 'android.intent.action.VIEW', '--es', 'atlas.hash', 'gravar', check=False)
        opened = wait_for('Nova atividade', 15) is not None
        if opened:
            break
    shot('saude-4-atalho')
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao abrir pelo atalho'); return
    if listed and opened:
        ok('saude: atalho do ícone abre a escolha da atividade')
    else:
        report.append(f'AVISO saude: atalho não confirmado (registrado: {listed}; abriu: {opened})'); print(report[-1], flush=True)


def workout_link():
    """Treino recebido por link (saudeia://treino/código): mostra para conferir, sem salvar. Se o emulador não colaborar, avisa e não reprova a versão."""
    pkg = PKG['saude']
    code = 'WzEsIlRyZWlubyBkZSB0ZXN0ZSIsMCxbWzQsMCw2MDBdXV0'  # [1,"Treino de teste",0,[[4,0,600]]]
    adb('shell', 'am', 'force-stop', pkg)
    opened = False
    for _ in range(2):
        adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-c', 'android.intent.category.BROWSABLE', '-d', f'saudeia://treino/{code}', '-p', pkg, check=False)
        opened = wait_for('Salvar em Meus treinos', 30) is not None
        if opened:
            break
    shot('saude-4-treino-por-link')
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao abrir um treino por link'); return
    if opened:
        ok('saude: link de treino abre o app e mostra o treino para conferir')
    else:
        report.append('AVISO saude: link de treino não confirmado'); print(report[-1], flush=True)


def shared_file():
    """Arquivo de treino pelo Compartilhar de outro app: o app pergunta antes de importar. Se o emulador não colaborar, avisa e não reprova a versão."""
    pkg = PKG['saude']
    adb('shell', 'am', 'force-stop', pkg)
    opened = False
    for _ in range(2):
        adb('shell', 'am', 'start', '-a', 'android.intent.action.SEND', '-t', 'application/fit', '--eu', 'android.intent.extra.STREAM', 'content://media/external/file/1', '-p', pkg, check=False)
        opened = wait_for('Agora não', 30) is not None
        if opened:
            break
    shot('saude-4-arquivo-compartilhado')
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao receber um arquivo de treino'); return
    if opened:
        ok('saude: arquivo de treino compartilhado abre o app e pede a confirmação')
    else:
        report.append('AVISO saude: arquivo de treino compartilhado não confirmado'); print(report[-1], flush=True)


def bars():
    """Fim da barra de status, começo da barra de navegação e começo do teclado (None se escondido), em pixels."""
    log = adb('shell', 'dumpsys', 'window', check=False)
    out = {}
    for kind, edge in (('statusBars', 3), ('navigationBars', 1), ('ime', 1)):
        for l in log.splitlines():
            m = re.search(r'InsetsSource.*?type=' + kind + r'\b.*?frame=\[(\d+),(\d+)\]\[(\d+),(\d+)\].*?visible=(\w+)', l)
            if m and m.group(5) == 'true' and m.group(4) != '0':
                out[kind] = int(m.group(edge + 1)); break
    return out.get('statusBars'), out.get('navigationBars'), out.get('ime')


def box(n):
    return list(map(int, re.findall(r'\d+', n.get('bounds'))))


def on_top(pkg):
    return pkg in adb('shell', 'dumpsys', 'activity', 'activities', check=False).split('topResumedActivity', 1)[-1][:200]


def edges(nav):
    """Tela de ponta a ponta: a página fica entre as barras do Android, o teclado não cobre o campo e o Voltar funciona."""
    pkg = PKG['saude']
    adb('shell', 'cmd', 'overlay', 'enable-exclusive', '--category', f'com.android.internal.systemui.navbar.{nav}', check=False)
    adb('shell', 'settings', 'put', 'secure', 'show_ime_with_hard_keyboard', '1', check=False)
    time.sleep(3)
    page = None
    for _ in range(3):  # trocar o modo de navegação reinicia parte da tela do Android e pode derrubar a primeira abertura
        adb('shell', 'am', 'force-stop', pkg); launch(pkg); wait_for('Você', 25); time.sleep(2)
        page = next((n for n in nodes() if n.get('class') == 'android.webkit.WebView'), None)
        if page is not None and on_top(pkg):
            break
    top, bottom, _ = bars()
    shot(f'saude-7-bordas-{nav}')
    if top is None or page is None:
        print('\n'.join(l.strip()[:200] for l in adb('shell', 'dumpsys', 'window', check=False).splitlines() if 'InsetsSource' in l)[:2500], flush=True)
        report.append(f'AVISO saude: bordas da tela não medidas ({nav}: {top}, {bottom}, {page is not None})'); print(report[-1], flush=True)
    elif box(page)[1] < top or (bottom and box(page)[3] > bottom):
        bad(f'saude: a página passa por baixo das barras do Android ({nav}: página {box(page)}, barras {top} e {bottom})')
    else:
        ok(f'saude: página entre as barras do Android ({nav}: página {box(page)}, barras {top} e {bottom})')
    # Voltar: de outra aba volta ao Início; no Início, sai do app sem fechar
    tab = next((n for n in nodes() if n.get('class') == 'android.widget.Button' and label(n).strip() == 'Você'), None)
    if tab is None:
        report.append(f'AVISO saude: botão Voltar não testado ({nav})'); print(report[-1], flush=True)
    else:
        tap(tab); time.sleep(2)
        adb('shell', 'input', 'keyevent', '4'); time.sleep(2)
        first = on_top(pkg)
        adb('shell', 'input', 'keyevent', '4'); time.sleep(3)
        second = on_top(pkg)
        if first and not second and alive(pkg):
            ok(f'saude: Voltar retorna ao início e só depois sai do app ({nav})')
        else:
            shot(f'saude-7-voltar-{nav}'); bad(f'saude: Voltar não se comportou como esperado ({nav}: continuou no app: {first}; ficou aberto no segundo: {second})')
    adb('shell', 'am', 'force-stop', pkg); launch(pkg); wait_for('Você', 25); time.sleep(2)
    open_records()
    fields = []
    if tap_visible(lambda t: 'Registrar atividade' in t):
        fields = [n for n in nodes() if n.get('class') == 'android.widget.EditText']
    if fields:
        tap(fields[-1]); time.sleep(3)
    else:
        print('sem campo; na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:40], flush=True)
    ime = bars()[2]
    focus = next((n for n in nodes() if n.get('class') == 'android.widget.EditText' and n.get('focused') == 'true'), None)
    shot(f'saude-7-teclado-{nav}')
    if ime is None or focus is None:
        report.append(f'AVISO saude: teclado não testado ({nav}: teclado {ime}, campo {focus is not None})'); print(report[-1], flush=True)
    elif box(focus)[3] > ime:
        bad(f'saude: o teclado cobre o campo ({nav}: campo {box(focus)}, teclado em {ime})')
    else:
        ok(f'saude: o campo fica visível acima do teclado ({nav}: campo {box(focus)}, teclado em {ime})')
    if crashed(pkg):
        diag(pkg); bad(f'saude: travou no teste das bordas ({nav})')


def picture(name=''):
    """Cores diferentes no miolo da tela, lidas do print do Android. Tela protegida sai preta (ou o print nem é gerado): 0 ou 1 cor.
    Com nome, põe no log uma miniatura em cinza (largura, altura, zlib em base64), para conferir sem baixar o relatório."""
    raw = subprocess.run(['adb', 'exec-out', 'screencap'], capture_output=True, timeout=60).stdout
    if len(raw) < 16:
        return 0
    w, h = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:8], 'little')
    px = raw[len(raw) - w * h * 4:]
    if name:
        small = bytes(px[(y * w + x) * 4 + 1] & 0xF0 for y in range(0, h, 10) for x in range(0, w, 10))
        print('MINIATURA', name, len(range(0, w, 10)), len(range(0, h, 10)), base64.b64encode(zlib.compress(small, 9)).decode(), flush=True)
    return len({px[(y * w + x) * 4:(y * w + x) * 4 + 3] for y in range(h // 4, h * 3 // 4, 9) for x in range(w // 4, w * 3 // 4, 9)})


def screenshots():
    """Print liberado no Início e em Evolução; recusado na tela de peso, que também não aparece na prévia dos apps recentes."""
    pkg = PKG['saude']

    def button(name, tries=3):
        for _ in range(tries):
            n = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip() == name), None)  # aria-pressed vira ToggleButton
            if n is not None:
                tap(n); time.sleep(2); return True
            time.sleep(1)
        print(f'botão {name!r} não encontrado:', [(n.get('class'), label(n).strip()[:30]) for n in nodes() if label(n).strip()][:40], flush=True)
        return False

    def recents(name):
        adb('shell', 'input', 'keyevent', '187'); time.sleep(4)
        shot(name); c = picture(name)
        listed = pkg in adb('shell', 'dumpsys', 'activity', 'recents', check=False)
        launch(pkg); time.sleep(4)
        return c, listed

    adb('shell', 'am', 'force-stop', pkg); time.sleep(2); launch(pkg)  # sem a pausa, o emulador às vezes perde a abertura e fica na tela inicial
    if wait_for('Início', 40) is None:
        # mostra o motivo antes de abrir de novo: app travado, aviso por cima ou emulador lento
        print('Início não apareceu em 40 s; app vivo:', alive(pkg), flush=True); shot('saude-7-primeira-abertura')
        if crashed(pkg):
            diag(pkg); bad('saude: travou ao abrir o Início'); return
        diag(pkg); adb('shell', 'am', 'force-stop', pkg); launch(pkg)
    if wait_for('Início', 40) is None:
        shot('saude-7-sem-inicio'); report.append('AVISO saude: print de tela não testado (o Início não abriu)'); print(report[-1], flush=True); return
    time.sleep(3)
    shot('saude-7-print-inicio'); home = picture('inicio'); home_recents, listed = recents('saude-7-recentes-inicio')
    if not (button('Você') and button('Evolução') and tap_visible(lambda t: t == 'Registrar à mão')) or wait_for('Peso (kg)', 10) is None:
        shot('saude-7-sem-peso'); print('tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:40], flush=True); report.append('AVISO saude: print de tela não testado (a tela de peso não abriu)'); print(report[-1], flush=True); return
    shot('saude-7-print-peso'); weight = picture('peso'); weight_recents, _ = recents('saude-7-recentes-peso')
    again = picture()  # de volta à tela de peso, continua protegida
    button('Fechar'); time.sleep(2)
    shot('saude-7-print-depois'); after = picture('depois')
    info = f'cores: Início {home}, peso {weight}, de volta ao peso {again}, depois de fechar {after}; recentes: Início {home_recents}, peso {weight_recents}'
    print(info, 'na lista de recentes:', listed, flush=True); report.append('INFO saude: print de tela, ' + info)
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao trocar a proteção de tela'); return
    if home > 5 and after > 5 and weight <= 1 and again <= 1:
        ok('saude: print de tela liberado no Início e recusado na tela de peso')
    else:
        bad('saude: print de tela fora do esperado (' + info + ')')


def report_problem():
    """Relatar problema: a prévia traz a versão, o Android e o modelo reais, e o envio só abre a lista de aplicativos do Android."""
    pkg = PKG['saude']
    adb('shell', 'am', 'force-stop', pkg); launch(pkg)
    n = wait_for('Menu: convidar', 40)
    if n is None:
        shot('saude-8-sem-menu'); bad('saude: o menu não apareceu para relatar problema'); return
    tap(n); time.sleep(2)
    if not tap_visible(lambda t: t == 'Relatar problema ou sugestão'):
        shot('saude-8-sem-relatar'); bad('saude: "Relatar problema ou sugestão" não apareceu no menu'); return
    field = next((n for n in nodes() if n.get('class') == 'android.widget.EditText'), None)
    if field is None:
        shot('saude-8-sem-campo'); bad('saude: a tela de relatar problema não abriu'); return
    tap(field); adb('shell', 'input', 'text', 'teste-do-emulador'); time.sleep(1)
    hide_keyboard()
    text = ' '.join(label(n) for n in nodes())
    want = {k: adb('shell', 'getprop', v).strip() for k, v in (('Android', 'ro.build.version.release'), ('modelo', 'ro.product.model'))}
    missing = [k for k, v in want.items() if not v or v not in text] + [t for t in ('Aparelho:', 'App: RUN by MR 1.', 'teste-do-emulador') if t not in text]
    shot('saude-8-relatar'); print('prévia do relato:', re.findall(r'(?:App|Android|Aparelho|Aba aberta): [^\n]{1,60}', text)[:5], want, flush=True)
    if missing:
        bad(f'saude: prévia do relato incompleta, falta {missing}'); return
    if not tap_visible(lambda t: t == 'Enviar por outro aplicativo'):
        shot('saude-8-sem-enviar'); bad('saude: não deu para tocar em "Enviar por outro aplicativo"'); return
    top = ''
    for _ in range(5):
        time.sleep(2)
        top = next((l.strip() for l in adb('shell', 'dumpsys', 'activity', 'activities', check=False).splitlines() if 'ResumedActivity' in l), '')
        if re.search('chooser|resolver', top, re.I):
            break
    sheet = ' '.join(label(n) for n in nodes()); shot('saude-8-lista-de-apps')
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao relatar problema'); return
    if re.search('chooser|resolver', top, re.I):
        ok('saude: relatar problema mostra versão, Android e modelo e abre a lista de aplicativos' + (' com a mensagem' if 'teste-do-emulador' in sheet else ''))
    else:
        bad(f'saude: a lista de aplicativos não abriu ({top[:160]})')
    adb('shell', 'input', 'keyevent', '4'); time.sleep(2)
    # com uma janela aberta, o app ignora de propósito o atalho do ícone (não descarta o que a pessoa está escrevendo)
    n = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip() == 'Fechar'), None)
    if n is not None:
        tap(n); time.sleep(1)


def version(pkg):
    m = re.search(r'versionName=(\S+)', adb('shell', 'dumpsys', 'package', pkg, check=False))
    return m.group(1) if m else ''


def widget_text():
    """O que o widget mostra na tela inicial: textos por nome da parte, e o retângulo dele na tela."""
    out, box = {}, None
    for n in nodes():
        rid = n.get('resource-id') or ''
        if rid.startswith(PKG['saude'] + ':id/w_'):
            out[rid.split('/w_')[1]] = (n.get('text') or '', n)
            b = list(map(int, re.findall(r'\d+', n.get('bounds'))))
            box = b if box is None else [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
    return out, box


def widget_shot(name):
    """Vai à tela inicial, guarda a captura e põe no log um recorte do widget em cinza, para conferir sem baixar o relatório."""
    adb('shell', 'input', 'keyevent', '3'); time.sleep(4)
    w, box = widget_text()
    for _ in range(3):  # o Android pode ter posto o widget em outra página, e Início com ela já aberta volta à primeira
        if box:
            break
        adb('shell', 'input', 'swipe', '900', '1200', '150', '1200', '250', check=False); time.sleep(2)
        w, box = widget_text()
    shot(f'saude-9-widget-{name}')
    if not box:
        print('na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:30], flush=True)
    print(f'widget {name}:', {k: v[0] for k, v in w.items()}, box, flush=True)
    if box:
        raw = subprocess.run(['adb', 'exec-out', 'screencap'], capture_output=True, timeout=60).stdout
        W, H = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:8], 'little'); px = raw[len(raw) - W * H * 4:]
        xs, ys = range(max(0, box[0] - 60), min(W, box[2] + 60), 3), range(max(0, box[1] - 60), min(H, box[3] + 60), 3)
        print('RECORTE', name, len(xs), len(ys), base64.b64encode(zlib.compress(bytes(px[(y * W + x) * 4 + 1] & 0xF0 for y in ys for x in xs), 9)).decode(), flush=True)
    return {k: v[0] for k, v in w.items()}, w


def open_home_widget_card():
    """Você › Perfil › Widget na tela inicial."""
    pkg = PKG['saude']
    adb('shell', 'am', 'force-stop', pkg); launch(pkg)
    if wait_for('Início', 40) is None:
        return False
    time.sleep(3)
    for name in ('Você', 'Perfil'):
        n = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip() == name), None)
        if n is not None:
            tap(n); time.sleep(2)
    for _ in range(12):
        n = next((n for n in nodes() if label(n).strip().startswith('Widget na tela inicial')), None)
        if n is not None:
            print('cartão do widget:', n.get('class'), n.get('bounds'), flush=True)
            _, top, _, end = map(int, re.findall(r'\d+', n.get('bounds')))
            if end - top > 40 and top > 250 and end < 2050:  # fora da área visível, o WebView devolve medidas sem altura
                tap(n); time.sleep(1.5)
                if any('Mostra o tempo de atividade' in label(m) for m in nodes()):
                    return True
        adb('shell', 'input', 'swipe', '540', '1500', '540', '900', '400', check=False); time.sleep(1)
    return False


def widget_place():
    """Coloca o widget na tela inicial pelo botão do app e confere o texto, o tema escuro, a letra grande e o botão Gravar."""
    pkg = PKG['saude']
    if 'WeekWidget' not in adb('shell', 'dumpsys', 'appwidget', check=False):
        bad('saude: o Android não registrou o widget'); return False
    if not open_home_widget_card() or not tap_visible(lambda t: t == 'Colocar na tela inicial'):
        shot('saude-9-sem-cartao'); print('na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:40], flush=True)
        bad('saude: não achei "Colocar na tela inicial" no Perfil'); return False
    time.sleep(3); shot('saude-9-pedido')
    add = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and re.search('add to home|automatic|adicionar', label(n), re.I)), None)
    if add is None:
        print('na tela:', [(n.get('class'), label(n).strip()[:40]) for n in nodes() if label(n).strip()][:30], flush=True)
        report.append('AVISO saude: a tela inicial do emulador não ofereceu o widget'); print(report[-1], flush=True); return False
    tap(add); time.sleep(3)
    launch(pkg); time.sleep(6)  # com o widget na tela inicial, o app aberto manda o resumo
    text, parts = widget_shot('claro')
    if crashed(pkg):
        diag(pkg); bad('saude: travou com o widget'); return False
    if text.get('tempo') is None or not re.search(r'\d+ min', text['tempo']) or text.get('gravar') != 'Gravar':
        bad(f'saude: o widget não mostrou a semana ({text})'); return False
    ok(f'saude: o widget entra na tela inicial pelo app e mostra a semana ({text["tempo"]})')
    adb('shell', 'cmd', 'uimode', 'night', 'yes'); time.sleep(3); widget_shot('escuro')
    adb('shell', 'settings', 'put', 'system', 'font_scale', '1.5'); time.sleep(4); big, _ = widget_shot('escuro-letra-grande')
    adb('shell', 'cmd', 'uimode', 'night', 'no'); adb('shell', 'settings', 'put', 'system', 'font_scale', '1.0'); time.sleep(4)
    if big.get('gravar') != 'Gravar' or not big.get('tempo'):
        bad(f'saude: o widget perdeu partes com a letra grande ({big})')
    _, parts = widget_shot('de-volta')
    if 'gravar' in parts:
        tap(parts['gravar'][1])
    if 'gravar' in parts and wait_for('Nova atividade', 30) is not None:
        ok('saude: o botão do widget abre a escolha da atividade')
    else:
        shot('saude-9-botao'); bad('saude: o botão do widget não abriu a escolha da atividade')
    return True


def widget_after_run():
    """Conclui a gravação em andamento e confere que o widget passa a contar a atividade. Depois exige PIN no app: o widget esconde a semana."""
    pkg = PKG['saude']
    launch(pkg); time.sleep(4)
    n = wait_for('Concluir gravação', 20)  # o nome para leitor de tela; na tela está escrito “Segure para concluir”
    if n is not None:
        a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds'))); x, y = str((a + c) // 2), str((b + d) // 2)
        adb('shell', 'input', 'swipe', x, y, x, y, '2500'); time.sleep(6); shot('saude-9-concluida')
    elif not any('"Enviar imagem"' in r and not r.startswith('AVISO') for r in report):  # o teste de compartilhar já conclui a gravação
        report.append('AVISO saude: widget depois de gravar não testado (o botão de concluir não apareceu)'); print(report[-1], [label(n).strip()[:40] for n in nodes() if label(n).strip()][:30], flush=True); return
    text, _ = widget_shot('depois-de-gravar')
    if '1 atividade' in text.get('linha', '') or re.search('[1-9]', text.get('tempo', '')):
        ok(f'saude: o widget conta a atividade que acabou de ser gravada ({text.get("tempo")})')
    else:
        bad(f'saude: o widget não mudou depois de gravar ({text})')
    print('PIN do emulador:', adb('shell', 'locksettings', 'set-pin', '1234', check=False).strip()[:120], flush=True)
    try:
        adb('shell', 'am', 'force-stop', pkg); launch(pkg)
        menu = wait_for('Menu: convidar', 40)
        if menu is not None:
            tap(menu); time.sleep(2)
        if menu is None or not tap_visible(lambda t: t == 'Exigir digital/PIN do celular ao abrir'):
            shot('saude-9-sem-bloqueio'); report.append('AVISO saude: widget com PIN não testado (a opção não apareceu)'); print(report[-1], [(n.get('class'), label(n).strip()[:50]) for n in nodes() if label(n).strip()][:30], flush=True); return
        time.sleep(3); adb('shell', 'input', 'text', '1234'); adb('shell', 'input', 'keyevent', '66'); time.sleep(4)
        shot('saude-9-bloqueio-ligado')
        seen = [label(n).strip()[:60] for n in nodes() if label(n).strip()]
        if not any('digital/PIN do celular: ligado' in t for t in seen):  # o menu pode ter fechado ao voltar da confirmação
            menu = wait_for('Menu: convidar', 10)
            if menu is not None:
                tap(menu); time.sleep(2); seen = [label(n).strip()[:60] for n in nodes() if label(n).strip()]
        locked = any('digital/PIN do celular: ligado' in t for t in seen)
        text, _ = widget_shot('com-pin')
        if not locked:
            report.append('AVISO saude: widget com PIN não testado (o PIN não foi aceito)'); print(report[-1], seen[:40], flush=True)
        elif not text.get('tempo') and 'dentro do app' in text.get('linha', ''):
            ok('saude: com PIN no app, o widget esconde a semana')
        else:
            bad(f'saude: com PIN no app, o widget continua mostrando a semana ({text})')
    finally:
        adb('shell', 'locksettings', 'clear', '--old', '1234', check=False)


def one_tap_update():
    """Um toque no ícone: o app com número antigo baixa a versão publicada, confere e instala sem abrir a janela do Android."""
    pkg, old = PKG['saude'], 'dist-teste/atlas-saude-antigo.apk'
    if not os.path.exists(old):
        report.append('AVISO saude: sem o APK antigo para testar a atualização com um toque'); return
    adb('uninstall', pkg, check=False)
    adb('install', '-g', old, timeout=240)
    adb('shell', 'appops', 'set', pkg, 'REQUEST_INSTALL_PACKAGES', 'allow')  # a liberação que a pessoa faz uma vez
    before = version(pkg)
    launch(pkg)
    if not accept_consent():
        shot('saude-5-consentimento'); report.append('AVISO saude: atualização com um toque não testada (consentimento)'); print(report[-1], flush=True); return
    icon = wait_for('Atualização disponível', 40)
    if icon is None:  # a consulta ao GitHub pode falhar no emulador: mostra o que há na tela e abre o app de novo, como a pessoa faria
        print('sem ícone; na tela:', [label(n).strip()[:60] for n in nodes() if label(n).strip()][:15], flush=True)
        net = adb('shell', 'ping', '-c', '1', '-W', '3', 'github.com', check=False).strip().splitlines()[:2]
        print('rede do emulador:', net, flush=True)
        adb('shell', 'am', 'force-stop', pkg); launch(pkg)
        icon = wait_for('Atualização disponível', 40)
    if icon is None:
        shot('saude-5-sem-icone'); report.append('AVISO saude: atualização com um toque não testada (o ícone não apareceu)'); print(report[-1], flush=True); return
    adb('logcat', '-c', check=False)
    tap(icon)
    shot('saude-5-um-toque')
    end, dialog = time.time() + 150, False
    while time.time() < end and version(pkg) == before:
        dialog = dialog or 'packageinstaller' in adb('shell', 'dumpsys', 'activity', 'activities', check=False).split('topResumedActivity', 1)[-1][:200]
        time.sleep(2)
    now = version(pkg)
    shot('saude-6-depois-do-toque')
    if now == before:
        print(adb('logcat', '-d', '-t', '400', check=False)[-6000:], flush=True)
        bad(f'saude: um toque no ícone não atualizou (continua {before}; janela do Android: {dialog})'); return
    if dialog:
        bad(f'saude: a atualização com um toque abriu a janela do Android ({before} → {now})')
    else:
        ok(f'saude: um toque no ícone atualizou de {before} para {now} sem a janela do Android')
    time.sleep(8)
    top = adb('shell', 'dumpsys', 'activity', 'activities', check=False).split('topResumedActivity', 1)[-1][:200]
    note = 'RUN by MR atualizado' in adb('shell', 'dumpsys', 'notification', '--noredact', check=False)
    print(f'depois de atualizar: reabriu sozinho: {pkg in top}; aviso para abrir: {note}', flush=True)
    report.append(f'INFO saude: depois de atualizar, reabriu sozinho: {pkg in top}; aviso para abrir: {note}')
    adb('uninstall', pkg, check=False)


def landscape():
    """Com a gravação aberta, deita o celular: Pausar e Concluir têm de ficar inteiros na tela, e a gravação tem de seguir ao voltar."""
    pkg = PKG['saude']
    adb('shell', 'settings', 'put', 'system', 'accelerometer_rotation', '0', check=False)
    adb('shell', 'settings', 'put', 'system', 'user_rotation', '1', check=False); time.sleep(5)
    seen, wide = nodes(), None
    page = [box(n) for n in seen if (n.get('class') or '').endswith('WebView')]
    if page:
        wide = page[0][2] - page[0][0] > page[0][3] - page[0][1]
    found = {w: next((box(n) for n in seen if (n.get('class') or '').endswith('Button') and label(n).strip().startswith(w)), None) for w in ('Pausar', 'Concluir')}
    shot('saude-4-gravando-deitado')
    adb('shell', 'settings', 'put', 'system', 'user_rotation', '0', check=False); time.sleep(5)
    back = wait_for('Gravando', 15) is not None
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao deitar o celular na gravação'); return
    if not wide or not seen:
        report.append(f'AVISO saude: gravação deitada não testada (página: {page[:1]})'); print(report[-1], flush=True); return
    whole = all(b and b[3] - b[1] >= 80 and b[3] <= page[0][3] and b[2] <= page[0][2] for b in found.values())
    if whole and back:
        ok(f'saude: com o celular deitado, os botões da gravação ficam na tela ({found})')
    else:
        bad(f'saude: gravação com o celular deitado (botões: {found}; página: {page[0]}; seguiu ao voltar: {back})')


def music_and_lock():
    """Com a gravação aberta: o botão de música não pode parar a gravação, e a tela travada só destrava ao segurar."""
    pkg = PKG['saude']
    button = lambda text: next((n for n in nodes() if (n.get('class') or '').endswith('Button') and text in label(n)), None)
    music = button('Abrir o app de música')
    if music is None:
        report.append('AVISO saude: botão de música não encontrado, não testado'); print(report[-1], flush=True)
    else:
        tap(music); time.sleep(4)
        left, died = not on_top(pkg), crashed(pkg)  # antes de launch(), que limpa o registro
        shot('saude-4-musica')
        if left:
            launch(pkg); time.sleep(3)
        if died:
            diag(pkg); bad('saude: travou ao abrir o app de música'); return
        if wait_for('Gravando', 15) is not None:
            ok(f'saude: o botão de música não para a gravação (abriu outro app: {left})')
        else:
            diag(pkg); bad('saude: a gravação não estava na tela depois do botão de música')
    lock = button('Travar a tela')
    if lock is None:
        report.append('AVISO saude: botão de travar a tela não encontrado, não testado'); print(report[-1], flush=True); return
    tap(lock); time.sleep(2)
    hold = button('Segure para destravar')
    if hold is None:
        shot('saude-4-travada'); bad('saude: a tela da gravação não travou'); return
    tap(hold); time.sleep(4)
    shot('saude-4-travada')
    held, hidden = button('Segure para destravar') is not None, button('Pausar') is None
    a, b, c, d = box(hold); x, y = str((a + c) // 2), str((b + d) // 2)
    adb('shell', 'input', 'swipe', x, y, x, y, '2000'); time.sleep(2)
    free = button('Pausar') is not None
    if held and hidden and free:
        ok('saude: a tela travada ignora o toque curto e destrava ao segurar')
    else:
        bad(f'saude: tela travada (continuou travada no toque curto: {held}; botões escondidos: {hidden}; destravou ao segurar: {free})')


def start_recording(pkg):
    """Abre o app e começa uma corrida pela tela. Diz se começou."""
    adb('shell', 'am', 'force-stop', pkg); launch(pkg); time.sleep(8)
    started = False
    for _ in range(3):
        if wait_for('Gravar', 60) is None or not tap_visible(lambda t: t.lstrip('● ').startswith('Gravar')):
            adb('shell', 'am', 'force-stop', pkg); launch(pkg); time.sleep(8)
            continue
        if tap_visible(lambda t: t.endswith('Corrida'), 4):
            started = wait_for('Gravando', 10) is not None
            tap_visible(lambda t: t == 'Começar já', 2)  # sem esperar o GPS; se a contagem já terminou, o botão não existe mais
        if started:
            break
        adb('shell', 'am', 'force-stop', pkg); launch(pkg); time.sleep(8)
    return started


def record_screen_off():
    """Grava uma corrida pela tela, apaga a tela e confere que distância e tempo continuam andando."""
    pkg = PKG['saude']
    started = start_recording(pkg)
    if not started:
        shot('saude-4-sem-gravar'); print('botões na tela:', [label(n).strip()[:40] for n in nodes() if n.get('class') == 'android.widget.Button'][:40], flush=True)
        report.append('AVISO saude: não foi possível iniciar a gravação pela tela, gravação não testada'); print(report[-1], flush=True); return
    walk(0, 15)
    first = gps_note()
    if not first or first.startswith('0,00'):
        # o emulador nem sempre entrega “geo fix”: mostra o que o Android recebeu e usa o provedor de teste do próprio sistema
        print('GPS do emulador sem movimento:', first, '|', adb('emu', 'geo', 'fix', '-53.8100', '-29.6890', check=False).strip(), flush=True)
        print('\n'.join(l.strip()[:200] for l in adb('shell', 'dumpsys', 'location', check=False).splitlines() if 'last location' in l.lower() or 'Location[' in l)[:1500], flush=True)
        for cmd in (['appops', 'set', 'com.android.shell', 'android:mock_location', 'allow'],
                    ['cmd', 'location', 'providers', 'add-test-provider', 'gps'],
                    ['cmd', 'location', 'providers', 'set-test-provider-enabled', 'gps', 'true']):
            r = subprocess.run(['adb', 'shell', *cmd], capture_output=True, text=True, timeout=60)
            print(' '.join(cmd), '->', r.returncode, (r.stdout + r.stderr).strip()[:200], flush=True)
        print('tela:', [label(n).strip()[:90] for n in nodes() if 'GPS' in label(n) or 'km' in label(n) or 'local' in label(n).lower()], flush=True)
        print('entregas:', '\n'.join(l.strip()[:160] for l in adb('shell', 'dumpsys', 'location', check=False).splitlines() if 'atlasia' in l)[-2500:], flush=True)
        print('hora:', adb('shell', 'date', '+%s').strip(), flush=True)
        print('console:', '\n'.join(l[:220] for l in adb('logcat', '-d', check=False).splitlines() if 'chromium' in l or 'CONSOLE' in l)[-2500:], flush=True)
        MOCK[0] = True
        walk(0, 15)
        print('com o provedor de teste:', gps_note(), flush=True)
    shot('saude-4-gravando')
    landscape()
    music_and_lock()
    adb('shell', 'input', 'keyevent', '223', check=False)  # apaga a tela
    time.sleep(2)
    asleep = 'Awake' not in adb('shell', 'dumpsys', 'power', check=False).split('mWakefulness=')[1][:12]
    walk(15, 8); a = gps_note()
    walk(23, 25); b = gps_note()
    adb('shell', 'input', 'keyevent', '224', check=False); adb('shell', 'wm', 'dismiss-keyguard', check=False); time.sleep(2)
    shot('saude-4-depois-da-tela-apagada')
    km = [float(x.split(' km')[0].replace('.', '').replace(',', '.')) if x else 0 for x in (a, b)]
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao gravar com a tela apagada'); return
    if asleep and km[1] > km[0] > 0:
        ok(f'saude: grava com a tela apagada e mostra na notificação ({a} → {b})')
    else:
        diag(pkg); bad(f'saude: gravação com a tela apagada não avançou (tela apagada: {asleep}; antes: {a!r}; depois: {b!r})')


def notes_of(pkg):
    """Cada notificação do app como (texto, tem botão)."""
    log = adb('shell', 'dumpsys', 'notification', '--noredact', check=False)
    out = []
    for part in re.split(r'(?=NotificationRecord\()', log)[1:]:
        if f'pkg={pkg} ' in part[:300]:
            m = re.search(r'android\.text=String \((.*)\)', part)
            out.append((m.group(1) if m else '', re.search(r'"(Pausar|Continuar)"', part) is not None))
    return out


def closed_while_recording():
    """App fechado nos recentes durante a gravação: a notificação diz que o trajeto continua, sem distância parada nem um Pausar sem efeito."""
    pkg = PKG['saude']
    if not start_recording(pkg):
        report.append('AVISO saude: gravação não começou, app fechado nos recentes não testado'); print(report[-1], flush=True); return
    walk(0, 8)
    before = notes_of(pkg)
    # fechar pelos recentes é remover a tarefa: a tela acaba e o serviço de localização continua
    m = re.search(r'Task\{\w+ #(\d+)[^\n]*' + re.escape(pkg), adb('shell', 'dumpsys', 'activity', 'recents', check=False))
    print('tarefa:', m and m.group(1), '| antes:', before, '|', adb('shell', f'am stack remove {m.group(1)} 2>&1; echo saída $?', check=False).strip()[:300] if m else '', flush=True)
    time.sleep(4)
    open_task = lambda: re.search(r'Hist\s+#\d+: ActivityRecord\{[^\n]*' + re.escape(pkg) + '/', adb('shell', 'dumpsys', 'activity', 'activities', check=False))
    # no Android 16 o comando não remove a tarefa: arrasta o cartão para cima, como a pessoa faz.
    # O arrasto pronto ("input swipe") às vezes não move o cartão no emulador lento; depois dele, o dedo desce, sobe em passos e solta.
    passos = 'input motionevent DOWN 540 1500; ' + ''.join(f'input motionevent MOVE 540 {y}; ' for y in range(1400, 100, -200)) + 'input motionevent UP 540 200'
    for i in range(3):
        if not open_task():
            break
        adb('shell', 'input', 'keyevent', 'KEYCODE_APP_SWITCH', check=False); time.sleep(4)
        shot(f'saude-4-recentes-{i}'); picture(f'saude-4-recentes-{i}')
        for gesto in ('input swipe 540 1300 540 200 250', passos):
            if open_task():
                adb('shell', gesto, check=False); time.sleep(3)
                print('gesto', gesto[:17], '| ainda aberto:', bool(open_task()), flush=True)
        picture(f'saude-4-recentes-{i}-depois')
        adb('shell', 'input', 'keyevent', 'KEYCODE_HOME', check=False); time.sleep(2)
        print('arrasto', i, '| ainda aberto:', bool(open_task()), flush=True)
    after = notes_of(pkg)
    print('depois:', after, flush=True)
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao ser fechado durante a gravação'); return
    if open_task():
        report.append('AVISO saude: o emulador não fechou o app, notificação não testada'); print(report[-1], flush=True); return
    if not after:
        bad(f'saude: a gravação parou quando o app foi fechado (antes: {before})')
    elif any('continua sendo gravado' in t and not b for t, b in after):
        ok('saude: com o app fechado, a notificação diz que a gravação continua, sem o botão Pausar')
    else:
        bad(f'saude: notificação errada com o app fechado: {after}')
    launch(pkg); time.sleep(8); walk(8, 6)
    back = notes_of(pkg)
    if any(b and re.match(r'[\d.]+,\d\d km', t) for t, b in back):
        ok('saude: ao reabrir, a distância e o botão voltam à notificação')
    else:
        report.append(f'AVISO saude: notificação ao reabrir não confirmada: {back}'); print(report[-1], flush=True)


def share_image():
    """Compartilhar a corrida gravada: "Enviar imagem" abre mesmo a lista de aplicativos do Android."""
    pkg = PKG['saude']
    # concluir pede para segurar o botão, que fica fixo embaixo e é lido como "Concluir gravação"
    end = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip().startswith('Concluir')), None)
    if end is not None:
        l, t, r, b = map(int, re.findall(r'\d+', end.get('bounds')))
        x, y = str((l + r) // 2), str((t + b) // 2)
        adb('shell', 'input', 'swipe', x, y, x, y, '1500'); time.sleep(4)
    for name in ('Compartilhar', 'Enviar imagem'):
        if not tap_visible(lambda t: t == name):
            shot('saude-9-sem-compartilhar'); print('na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:40], flush=True)
            report.append(f'AVISO saude: envio da imagem não testado (sem o botão "{name}")'); print(report[-1], flush=True); return
        time.sleep(2)
    top = ''
    for _ in range(8):
        top = next((l.strip() for l in adb('shell', 'dumpsys', 'activity', 'activities', check=False).splitlines() if 'ResumedActivity' in l), '')
        if re.search('chooser|resolver', top, re.I):
            break
        time.sleep(2)
    shot('saude-9-enviar-imagem')
    if crashed(pkg):
        diag(pkg); bad('saude: travou ao enviar a imagem da atividade'); return
    if re.search('chooser|resolver', top, re.I):
        ok('saude: "Enviar imagem" abre a lista de aplicativos')
    else:
        bad(f'saude: "Enviar imagem" não abriu a lista de aplicativos ({top[:160]})')
    adb('shell', 'input', 'keyevent', '4'); time.sleep(2)
    # copiar grava na galeria e põe o endereço na área de transferência: o aviso só aparece se o Android aceitou
    if not tap_visible(lambda t: t == 'Copiar imagem'):
        report.append('AVISO saude: cópia da imagem não testada (sem o botão "Copiar imagem")'); print(report[-1], flush=True); return
    if wait_for('Imagem copiada', 15) is not None:
        ok('saude: "Copiar imagem" põe a imagem na área de transferência')
    elif crashed(pkg):
        diag(pkg); bad('saude: travou ao copiar a imagem da atividade')
    else:
        shot('saude-9-copiar-imagem'); bad('saude: "Copiar imagem" não copiou')


def turma():
    """Turma: o app instalado alcança o servidor. Entra com um apelido fictício e apaga a conta no fim. Só na rodada pedida à mão, para não criar contas a cada envio."""
    if os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
        return
    pkg = PKG['saude']

    def aviso(motivo):
        shot('saude-10-turma'); print('na tela:', [label(n).strip()[:50] for n in nodes() if label(n).strip()][:40], flush=True)
        report.append(f'AVISO saude: Turma não testada ({motivo})'); print(report[-1], flush=True)

    adb('shell', 'am', 'force-stop', pkg); launch(pkg); wait_for('Você', 25); time.sleep(3)
    for nome in ('Início', 'Turma'):
        if not tap_visible(lambda t: t == nome, 3):
            n = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip() == nome), None)
            if n is None:
                aviso(f'sem o botão "{nome}"'); return
            tap(n); time.sleep(2)
    if not tap_visible(lambda t: t == 'Quero participar'):
        aviso('sem o convite para participar'); return
    campo = next((n for n in nodes() if n.get('class') == 'android.widget.EditText'), None)
    if campo is None:
        aviso('o formulário não abriu'); return
    tap(campo); adb('shell', 'input', 'text', 'TesteMR'); time.sleep(1); hide_keyboard()
    marcadas = set()
    for _ in range(6):
        for n in nodes():
            nome = next((x for x in ('Tenho 18 anos', 'Aceito as regras') if x in label(n)), None)
            if nome and nome not in marcadas and n.get('class') == 'android.widget.CheckBox':
                _, top, _, end = box(n)
                if end - top > 20 and top > 250 and end < 2150:
                    tap(n); marcadas.add(nome)
        if len(marcadas) == 2:
            break
        adb('shell', 'input', 'swipe', '540', '1500', '540', '1000', '400', check=False); time.sleep(1)
    if len(marcadas) < 2 or not tap_visible(lambda t: t == 'Entrar na Turma'):
        aviso(f'formulário não preenchido: {sorted(marcadas)}'); return
    if wait_for('Olá, TesteMR', 30) is None:
        if any('Sem conexão com a Turma' in label(n) for n in nodes()):
            shot('saude-10-turma'); bad('saude: a Turma não alcançou o servidor pelo app instalado'); return
        aviso('a entrada não terminou'); return
    shot('saude-10-turma')
    ok('saude: a Turma alcança o servidor pelo app instalado')
    tap_visible(lambda t: t == 'Minha conta na Turma'); tap_visible(lambda t: t == 'Apagar minha conta da Turma')
    sim = next((n for n in nodes() if (n.get('class') or '').endswith('Button') and label(n).strip().upper() == 'OK'), None)
    if sim is not None:
        tap(sim)
    if sim is not None and wait_for('Quero participar', 20) is not None:
        ok('saude: apagar a conta da Turma funciona pelo app instalado')
    else:
        aviso('a conta fictícia TesteMR pode ter ficado no servidor')


def upgrade_from_release(app):
    """Instala a versão publicada (releases/latest) e atualiza para a recém-compilada."""
    pkg = PKG[app]
    url = f'https://github.com/{REPO}/releases/latest/download/atlas-{app}.apk'
    if app == 'hub':  # o MR tem releases próprias; a principal pode conter só o RUN by MR
        try:
            with urllib.request.urlopen(f'https://api.github.com/repos/{REPO}/releases?per_page=100', timeout=30) as r:
                hubs = [x for x in json.load(r) if x['tag_name'].startswith('hub-v') and not x['draft']]
            if hubs:
                tag = max(hubs, key=lambda x: x['published_at'])['tag_name']
                url = f'https://github.com/{REPO}/releases/download/{tag}/atlas-hub.apk'
        except Exception as e:
            print('releases do MR:', e, flush=True)
            # a API tem limite de consultas por hora; a lista de etiquetas do git, não
            tags = re.findall(r'refs/tags/(hub-v[\w.-]+)$', subprocess.run(['git', 'ls-remote', '--tags', '--refs', f'https://github.com/{REPO}', 'hub-v*'], capture_output=True, text=True, timeout=60).stdout, re.M)
            if tags:
                tag = max(tags, key=lambda t: [int(n) for n in re.findall(r'\d+', t)])
                url = f'https://github.com/{REPO}/releases/download/{tag}/atlas-hub.apk'
    try:
        urllib.request.urlretrieve(url, f'{OUT}/old-{app}.apk')
    except Exception as e:
        report.append(f'AVISO {app}: sem versão publicada para testar atualização ({e})'); print(report[-1], flush=True); return
    adb('uninstall', pkg, check=False)
    adb('install', '-g', f'{OUT}/old-{app}.apk', timeout=240)
    launch(pkg)
    time.sleep(10)
    title, seeded = 'TesteMR', False
    if app == 'saude':
        try:
            seeded = seed_record(title)
            if not seeded:  # toques perdidos no emulador: recomeça uma vez do zero
                adb('shell', 'pm', 'clear', pkg, check=False); launch(pkg); time.sleep(10)
                seeded = seed_record(title)
        except Exception as e:
            print('registro na versão publicada:', e)
        if not seeded:
            report.append(f'AVISO {app}: não foi possível criar o registro de teste na versão publicada')
            print(report[-1], flush=True)
            shot('saude-0-sem-registro'); print('na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:30], flush=True)
        time.sleep(2)
        adb('shell', 'am', 'force-stop', pkg)
    out = subprocess.run(['adb', 'install', '-r', '-g', f'dist/atlas-{app}.apk'], capture_output=True, text=True, timeout=240)
    if out.returncode != 0 or 'Success' not in out.stdout:
        bad(f'{app}: atualização da versão publicada falhou: {out.stdout.strip()} {out.stderr.strip()}'); return
    launch(pkg)
    time.sleep(10)
    shot(f'{app}-0-atualizado-da-publicada')
    travou = crashed(pkg)
    if not travou and not alive(pkg) and (m := morto_pelo_play(pkg)):  # abre de novo uma vez só; travamento de verdade continua reprovando
        print('reabrindo:', m.group(0), flush=True)
        launch(pkg); time.sleep(10); travou = crashed(pkg)
    if travou or not alive(pkg):
        diag(pkg); bad(f'{app}: travou ou não estava aberto depois de atualizar da versão publicada'); return
    ok(f'{app}: atualizou da versão publicada sem perder a assinatura e abriu')
    if seeded:
        accept_consent()  # a política mudou desde a versão publicada, então o app pede um novo aceite
        time.sleep(2)
        shot(f'{app}-0-atualizado-com-dados')
        fechar = wait_for('Entendi', 15)  # a partir da beta.80 o quadro de novidades abre depois de atualizar e cobre a página
        if fechar is not None:
            print('quadro de novidades aberto depois de atualizar', flush=True)
            tap(fechar); time.sleep(2)
        open_records()
        if find_scrolling(title, 14):
            shot(f'{app}-0-registro-mantido')
            ok(f'{app}: registro criado na versão publicada continua depois da atualização')
        else:
            shot(f'{app}-0-registro-sumiu')
            print('na tela:', [label(n).strip()[:40] for n in nodes() if label(n).strip()][:30], flush=True)
            bad(f'{app}: registro criado na versão publicada não foi encontrado depois da atualização')
    adb('uninstall', pkg, check=False)


def home_ready():
    """Espera a tela inicial do emulador ficar 20 s sem o aviso de travamento. Se ela não se acalma, reinicia o emulador, no máximo duas vezes."""
    for boot in range(3):
        if boot:
            print('a tela inicial do emulador continua travada; reiniciando o emulador', flush=True)
            adb('reboot', check=False)
            time.sleep(10)
            adb('wait-for-device', timeout=600)
            end = time.time() + 300
            while time.time() < end and adb('shell', 'getprop', 'sys.boot_completed', check=False).strip() != '1':
                time.sleep(3)
            time.sleep(10)
            adb('shell', 'input', 'keyevent', '82', check=False)
        calm, end = 0, time.time() + 120
        while time.time() < end:
            adb('shell', 'input', 'keyevent', 'KEYCODE_HOME', check=False)
            time.sleep(5)
            focus = re.search(r'mCurrentFocus=(Window\{.*)', adb('shell', 'dumpsys', 'window', check=False))
            if focus and 'Not Responding' not in focus[1]:
                calm += 1
                if calm == 4:
                    return True
            else:
                calm = 0
                nodes()  # fecha o aviso
    return False


def main():
    adb('wait-for-device', timeout=600)
    ver = adb('shell', 'getprop', 'ro.build.version.release').strip()
    report.append(f'Android emulado {ver}')
    if not home_ready():  # nada do que viesse depois diria algo sobre o app
        shot('emulador-travado'); print('FALHA o emulador não ficou pronto: a tela inicial do Android continuou travada', flush=True)
        sys.exit(1)
    only = os.environ.get('SMOKE_ONLY', '').strip()  # teste rápido de um app só
    if only == 'atualizar-hub':  # repete só a atualização do MR, que às vezes não fica aberto no Android 14, até achar a causa
        for i in range(12):
            print(f'--- atualização {i + 1} de 12 ---', flush=True); upgrade_from_release('hub')
        feitas = sum(x.startswith('OK') for x in report)
        print(f'RESUMO: {feitas} atualizações certas, {len(fails)} com falha e {12 - feitas - len(fails)} não executadas', flush=True); sys.exit(1 if fails else 0)
    if not only:
        upgrade_from_release('hub')
    if only in ('', 'saude'):  # também no teste rápido: os dados de quem já usa têm de continuar depois da atualização
        upgrade_from_release('saude')
    for app in ([only] if only else APPS):
        try:
            smoke(app)
            if app in ('saude', 'financas'):
                retention(app)
            if app == 'saude':
                edges('gestural')
                edges('threebutton')
                screenshots()
                report_problem()
                shortcut()
                workout_link()
                shared_file()
                turma()
                placed = widget_place()
                record_screen_off()
                share_image()
                if placed:
                    widget_after_run()
                closed_while_recording()
                one_tap_update()
        except Exception as e:
            shot(f'{app}-erro'); bad(f'{app}: erro no teste: {e}')
        finally:
            adb('shell', 'am', 'force-stop', PKG[app], check=False)
    with open(f'{OUT}/relatorio.txt', 'w', encoding='utf-8') as f:
        f.write('\n'.join(report) + '\n')
    if fails:
        adb('logcat', '-d', '-t', '2000', check=False)
        with open(f'{OUT}/logcat.txt', 'w', encoding='utf-8') as f:
            f.write(adb('logcat', '-d', '-t', '4000', check=False))
        print(f'RESUMO: {len(fails)} falha(s)')
        sys.exit(1)
    print(f'RESUMO: {sum(x.startswith("OK") for x in report)} verificações aprovadas e {sum(x.startswith("AVISO") for x in report)} não executadas (AVISO) no Android emulado')


if __name__ == '__main__':
    main()
