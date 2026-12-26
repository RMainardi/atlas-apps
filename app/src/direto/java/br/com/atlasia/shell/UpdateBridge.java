package br.com.atlasia.shell;

import android.webkit.JavascriptInterface;

/** Parte da ponte com a página que cuida da atualização do Saúde.ia instalado pelo site. O pacote da Play Store usa a de src/loja. */
class UpdateBridge {
    private final MainActivity a;

    UpdateBridge(MainActivity activity) { a = activity; }

    /** Saúde.ia instalado pelo site: pergunta ao GitHub qual é o APK publicado, lendo só o endereço de redirecionamento.
     *  Nenhum dado do app é enviado. Devolve por atlasShell.onUpdate a versão, "loja" ou null (sem resposta). */
    @JavascriptInterface
    public void updateCheck() {
        if (!"saude".equals(BuildConfig.PRODUCT)) return;
        new Thread(() -> {
            String out = null;
            java.net.HttpURLConnection c = null;
            try {
                if (Updater.fromStore(a)) {
                    out = "loja";
                } else {
                    c = (java.net.HttpURLConnection) new java.net.URL("https://github.com/" + BuildConfig.REPO + "/releases/latest/download/" + BuildConfig.APK).openConnection();
                    c.setInstanceFollowRedirects(false);
                    c.setRequestMethod("HEAD");
                    c.setConnectTimeout(10000);
                    c.setReadTimeout(15000);
                    c.getResponseCode();
                    String to = c.getHeaderField("Location");
                    java.util.regex.Matcher m = java.util.regex.Pattern.compile("^https://github\\.com/" + java.util.regex.Pattern.quote(BuildConfig.REPO) + "/releases/download/v([0-9][0-9A-Za-z.\\-]{1,30})/" + java.util.regex.Pattern.quote(BuildConfig.APK) + "$").matcher(to == null ? "" : to);
                    if (m.find()) out = m.group(1);
                }
            } catch (Exception ignored) {
            } finally {
                if (c != null) c.disconnect();
            }
            final String res = out;
            a.runOnUiThread(() -> {
                a.js("window.atlasShell&&atlasShell.onUpdate&&atlasShell.onUpdate(" + (res == null ? "null" : org.json.JSONObject.quote(res)) + ")");
            });
        }).start();
    }

    /** Baixa e confere a versão publicada; ao receber "pronto", a página chama updateApply. O andamento volta por atlasShell.onUpdateState(estado, porcentagem). */
    @JavascriptInterface
    public void updateInstall(final String version) {
        if ("saude".equals(BuildConfig.PRODUCT)) Updater.start(a, version);
    }

    /** Instala o que updateInstall baixou, depois que a página conferiu que não há treino em andamento. */
    @JavascriptInterface
    public void updateApply() {
        if ("saude".equals(BuildConfig.PRODUCT)) Updater.apply(a);
    }

    /** Abre a tela do Android que libera este app a instalar a própria atualização. */
    @JavascriptInterface
    public void updateAllow() {
        if ("saude".equals(BuildConfig.PRODUCT)) a.runOnUiThread(() -> Updater.askPermission(a));
    }
}
