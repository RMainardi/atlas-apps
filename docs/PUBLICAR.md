# Como gerar os APKs e a página de download (GitHub)

Tempo estimado: 20 a 30 minutos na primeira vez. Não precisa instalar nada no computador.

## 1. Criar o repositório
1. Entre em github.com (crie uma conta gratuita, se ainda não tiver).
2. Clique em **New repository**. Nome sugerido: `atlas-apps`.
3. Escolha **Public**. É necessário para que os testadores baixem os APKs sem login e para a página de download gratuita (GitHub Pages). O código não contém senhas nem dados de usuários; a chave de assinatura fica nos segredos, que não são públicos.
4. Clique em **Create repository**.

## 2. Enviar os arquivos
1. Extraia o ZIP `atlas-apps-repositorio.zip` no computador.
2. No repositório, clique em **uploading an existing file** (ou **Add file › Upload files**).
3. Arraste **todo o conteúdo** da pasta extraída (não a pasta em si) e clique em **Commit changes**.
4. Confira se a pasta `.github/workflows` apareceu. Pastas que começam com ponto podem ficar ocultas no computador. Se ela não aparecer, use **Add file › Create new file**, digite o nome `.github/workflows/android.yml`, cole o conteúdo do arquivo `android.yml` e confirme.

## 3. Cadastrar a chave de assinatura (uma única vez)
Em **Settings › Secrets and variables › Actions › New repository secret**, crie os quatro segredos indicados em `LEIA-ME_CHAVES.txt` (pacote de chaves enviado separadamente):
`ATLAS_KEYSTORE_B64`, `ATLAS_KEYSTORE_PASSWORD`, `ATLAS_KEY_ALIAS`, `ATLAS_KEY_PASSWORD`.

## 4. Ativar a página de download
Em **Settings › Pages**, em **Source**, escolha **GitHub Actions**.

## 5. Gerar os APKs
- A cada envio de arquivos, a aba **Actions** roda os testes e compila os 10 APKs (cerca de 10 minutos). Ao final, os APKs ficam em **Artifacts › atlas-apks**, para você testar antes de divulgar.
- Para **publicar para os testadores**: confira `versionName` em `atlas.config.json` e envie uma tag igual a ela, com `v` na frente (`git tag v1.0.0-beta.50` e `git push origin v1.0.0-beta.50`). O workflow testa, confere se o APK atualiza a versão publicada e só então cria a release, com os APKs listados em `publicProductIds`. **Não crie a release pela página do GitHub:** ela nasceria sem o APK e o link de download ficaria quebrado até o fim dos testes. A página `https://SEU-USUARIO.github.io/atlas-apps/` é atualizada a partir da branch `main`.
- Os convites enviados pelos apps apontam para essa página. Os links "Baixar para Android" sempre levam à release mais recente.

## 6. Atualizar
Altere os arquivos, envie de novo e aumente `versionName` e envie a nova tag, como no passo 5. Os testadores instalam por cima e os dados são mantidos, desde que a mesma chave seja usada.

## Se algo falhar
- **"Segredos de assinatura ausentes"**: revise o passo 3. Os nomes precisam ser exatamente iguais.
- **Erro na compilação**: abra o passo vermelho em **Actions**, copie as últimas linhas do erro e envie para correção.
- **Página não publicada**: revise o passo 4 e rode o workflow de novo na branch `main`.

## Identificação dos apps
O código de cada app no Android sai de `atlas.config.json`: `packagePrefix` + `id`, ou o campo `package` do produto, que vale mais. O nome do APK publicado é o campo `apk`. O repositório de onde o app baixa o calendário e as versões novas é o que compila (`GITHUB_REPOSITORY`).

**App novo, sem o nome antigo (decidido em 26/12/2026).** O RUN by MR passa a ser `ia.mrgroup.run`, antes do primeiro envio à Play Store, porque depois o código não muda. Para o Android é outro app: os dois ficam instalados ao mesmo tempo e os dados passam pela cópia com senha. Ordem:

1. Publicar a beta.84 no repositório atual, ainda com o código antigo. É ela que faz a cópia completa (Ciclo 411).
2. No repositório novo: `packagePrefix` = `ia.mrgroup`; no produto `saude`, `package` = `ia.mrgroup.run` e `apk` = `run-by-mr.apk`; chave de assinatura nova nos quatro segredos.
3. No celular: guardar a cópia com senha no app antigo, trazer no novo, conferir e só então desinstalar o antigo.

## Aviso de versão nova (a partir da beta.50)
O Saúde.ia instalado pelo site consulta, toda vez que abre e, ao voltar para ele, no máximo a cada 10 minutos (até a beta.57, a cada 12 horas), para onde `releases/latest/download/atlas-saude.apk` aponta. Por isso o aviso só aparece depois que o APK foi mesmo publicado. Quem tem beta.49 ou anterior precisa atualizar à mão.

**Instalação dentro do app (a partir da beta.51).** Um toque em Atualizar baixa o APK da release, confere nome, versão e assinatura (`Updater.java`) e pede ao Android para instalar. Na primeira vez, o Android pede para liberar “Permitir desta fonte”. A partir da beta.59, no Android 12 ou mais novo, o app pede para instalar sem outra janela (`UPDATE_PACKAGES_WITHOUT_USER_ACTION`); se o pedido for recusado, repete uma vez com a janela do Android, que mostra o motivo. Depois o app tenta reabrir e deixa um aviso para abrir com um toque, porque o Android costuma impedir que um app se abra sozinho. Se um treino começar durante o download, nada é instalado. O teste `one_tap_update` (tests/emulator_smoke.py) faz isso de verdade no emulador, da versão antiga de teste para a publicada. Em Galaxy com o Bloqueador automático ligado, a Samsung não deixa atualizar apps baixados fora das lojas; o app explica isso quando a instalação é barrada. A beta.50 ainda abre o download no navegador, então a primeira atualização feita por dentro é a da beta.51 para a seguinte. A partir da beta.56, o app diz se a janela do Android foi fechada, se o Android bloqueou a instalação (por exemplo, pelo Play Protect) ou se ele a interrompeu sem dizer o motivo.

**Play Store.** A loja proíbe que o app instale a própria atualização. Por isso o AAB é gerado com `-Ploja`, sem a permissão `REQUEST_INSTALL_PACKAGES`, e o workflow falha se ela aparecer no pacote. Nunca envie à loja um AAB gerado sem `-Ploja`.

## Página de quem chega por um convite
A página inicial do site apresenta o Saúde.ia. O texto fica em `shell/pagina-saude.html` e as telas em `web/pagina/`, reduzidas das imagens da loja por `node tools/play_imagens.js`. A imagem que o WhatsApp mostra junto do link é gerada com `node tools/convite_imagem.js`. Refaça as telas e a imagem quando o visual do app mudar.

**Regras do Android para instalar fora da loja (conferidas em 23/12/2026).** No Brasil, a verificação de desenvolvedor vale desde 30/09/2026 só para as lojas participantes. O APK baixado do site ainda não entra, mas deve entrar em 2027 ([perguntas frequentes do Google](https://developer.android.com/developer-verification/guides/faq)). Os Galaxy lançados com a One UI 6.1.1 vêm com o Bloqueador automático ligado ([Samsung](https://www.samsung.com/br/support/mobile-devices/proteja-seu-dispositivo-galaxy-com-a-nova-funcao-auto-blocker/)). Quando o app entrar na Play Store, troque o botão e retire os passos de instalação.
