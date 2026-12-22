# MR — aplicativos Android (beta)

O [catálogo MR](https://rmainardi.github.io/atlas-apps/) oferece saúde.ia para Android e navegador. Os demais apps estão em desenvolvimento. A lista de APKs para distribuição pública fica em `publicProductIds` no `atlas.config.json`.

Dez APKs independentes gerados a partir dos pilotos ATLAS (Ciclo 53): Hub, vida.ia, finanças.ia, saúde.ia, foco.ia, estudo.ia, casa.ia, pessoal.ia, gestão.ia e autônomo.ia (todas as profissões, incluindo manicure).

## O que a versão Android acrescenta
- **Criptografia sem senha**: dados cifrados no aparelho (AES-GCM 256) com chave protegida pelo Android Keystore (no navegador, chave não exportável no IndexedDB). Desbloqueio opcional pela digital/PIN do celular, com novo pedido após 3 minutos em segundo plano. Migração automática da beta.1 (pede a senha antiga uma única vez).
- **LGPD**: consentimento na primeira abertura (específico para dados de saúde no saúde.ia e aviso sobre dados de clientes no autônomo.ia), política de privacidade dentro do app e opção para apagar todos os dados.
- **Rede restrita**: os apps não enviam registros pela internet (bloqueio no Android e por Content Security Policy). O saúde.ia tem duas exceções: baixa o calendário público de corridas e, só se a pessoa ativar o clima, envia a localização aproximada (cerca de 1 km) ao MET Norway. Sem anúncios e sem rastreadores. Backup do Android para a nuvem desativado e captura de tela bloqueada.
- **Convite pelo WhatsApp**: menu ☰ › Convidar. A mensagem traz o link da página de download e só é enviada pelo próprio usuário.
- **Arquivos**: exportar e importar backups, CSV, TXT e ICS pelo seletor de arquivos do Android; impressão nativa.
- **Hub**: abre os outros apps instalados ou leva à página de download.

## Novidades da 1.0.0-beta.3
- Visual unificado: lista principal primeiro, ferramentas agrupadas em “Recursos”, sem rótulos de laboratório, Hub sem painéis técnicos.
- Primeiros passos em cada app (menu ☰ › Como usar).
- Lembretes no Android (menu ☰ › Lembretes): resumo diário por app e aviso antes de atendimentos no autônomo.ia, sem nomes nem valores na notificação.
- saúde.ia: treino do dia com séries e cargas, cronômetro de descanso e metas semanais sem punição.
- vida.ia: atividades no lugar de missões; XP e níveis retirados da tela (dados preservados).

## Estrutura
- `web/`: HTML originais dos pilotos (iguais ao pacote do Ciclo 53).
- `shell/`: camada de segurança, LGPD e convite, mais a política de privacidade.
- `tools/build_web.py`: gera os arquivos de cada APK e o site de download.
- `app/`: projeto Android (Java, WebView seguro, um sabor por produto).
- `tests/`: verificações automatizadas no Chromium. `test_regressoes.py` reproduz defeitos já corrigidos. No Windows, defina `PYTHONUTF8=1`.
- `.github/workflows/testes.yml`: testes em pull requests, sem segredos e sem publicação.
- `.github/workflows/android.yml`: testes, compilação, assinatura, release e página de download.
- `docs/PUBLICAR.md`: passo a passo. `docs/ROTEIRO_TESTE.md`: como conduzir o teste.

Configuração central: `atlas.config.json` (prefixo dos pacotes, versão, controlador e e-mail LGPD).
