"""Atualização de verdade pelo botão do Saúde.ia, em Android emulado: instala uma versão publicada, toca em Atualizar
e espera a versão mais recente do GitHub ser instalada. Registra o que apareceu na tela e o que o Android respondeu.
Uso: DE=v1.0.0-beta.55 python3 tests/emulator_update.py"""
import os, re, sys, time, urllib.request
from emulator_smoke import CONSENT, OUT, REPO, accept_consent, adb, alive, label, launch, nodes, shot, tap, wait_for

PKG = 'br.com.atlasia.saude'
DE = os.environ['DE']
ANTES = DE[1:]


def versao():
    m = re.search(r'versionName=(\S+)', adb('shell', 'dumpsys', 'package', PKG, check=False))
    return m.group(1) if m else ''


def textos():
    return [label(n).strip()[:60] for n in nodes() if label(n).strip()][:20]


def acha(*nomes):
    return next((n for n in nodes() if label(n).strip() in nomes and n.get('enabled') != 'false'), None)


def main():
    # como o app faz: segue o endereço da versão mais recente, sem a API, que limita pedidos sem conta
    with urllib.request.urlopen(f'https://github.com/{REPO}/releases/latest', timeout=30) as r:
        nova = r.url.rsplit('/tag/v', 1)[1]
    assert nova != ANTES, 'a versão de partida já é a mais recente'
    adb('wait-for-device', timeout=600)
    print('Android', adb('shell', 'getprop', 'ro.build.version.release').strip(), '|', ANTES, '->', nova, flush=True)
    apk = f'{OUT}/partida.apk'
    urllib.request.urlretrieve(f'https://github.com/{REPO}/releases/download/{DE}/atlas-saude.apk', apk)
    adb('install', '-g', apk, timeout=240)
    adb('shell', 'appops', 'set', PKG, 'REQUEST_INSTALL_PACKAGES', 'allow')
    for _ in range(3):  # a primeira abertura depois de o emulador ligar pode demorar ou ser descartada
        launch(PKG)
        if wait_for(CONSENT, 60) is not None:
            break
        print('esperando o app; na tela:', textos(), flush=True)
    assert accept_consent(), f'não foi possível aceitar o consentimento; na tela: {textos()}'
    fim, botao = time.time() + 60, None
    while time.time() < fim and botao is None:
        botao = acha('Atualizar', 'Atualização disponível')
    assert botao is not None, f'o aviso de versão nova não apareceu: {textos()}'
    adb('logcat', '-c', check=False)
    tap(botao)
    agora = acha('Atualizar agora')
    if agora is not None:
        tap(agora)
    visto, janela, fim = [], False, time.time() + 150
    while time.time() < fim and versao() != nova:
        tela = nodes()
        sistema = [n for n in tela if 'packageinstaller' in (n.get('package') or '')]
        for t in (label(n).strip() for n in (sistema or tela) if label(n).strip()):
            if (sistema or re.search(r'atualiza|instal|cancel|Android|baix', t, re.I)) and t not in visto:
                visto.append(t); print('na tela:', ('[Android] ' if sistema else '') + t[:200], flush=True)
        if sistema:
            janela = True
            ok = next((n for n in sistema if label(n).strip() in ('Update', 'Atualizar', 'Install', 'Instalar')), None)
            if ok is not None:
                tap(ok)
        time.sleep(1)
    final = versao()
    shot('atualizacao')
    log = [l for l in adb('logcat', '-d', check=False).splitlines() if re.search(r'PackageInstaller|PackageManager|INSTALL_|Verif', l)]
    print('--- Android ---\n' + '\n'.join(log[-40:]) + '\n--- fim ---', flush=True)
    print(f'RESULTADO: {ANTES} -> {final}; janela do Android: {"sim" if janela else "não"}', flush=True)
    if final != nova:
        sys.exit(1)
    launch(PKG)
    time.sleep(10)
    assert alive(PKG), 'o app não abriu depois de atualizar'
    print('OK atualizou pelo botão e abriu', flush=True)


if __name__ == '__main__':
    main()
