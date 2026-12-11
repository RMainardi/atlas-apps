package br.com.atlasia.shell;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintManager;
import android.util.Base64;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.webkit.WebViewAssetLoader;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;

/**
 * Casca Android do ATLAS: abre o aplicativo web empacotado em assets/www por uma origem https local
 * (WebViewAssetLoader), bloqueia qualquer acesso à rede, impede capturas de tela e oferece ao app
 * salvar arquivos, abrir arquivos, imprimir e compartilhar convites.
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int REQ_FILE = 41;
    private static final int REQ_SAVE = 42;
    private static final List<String> PRODUCTS = Arrays.asList(
            "hub", "vida", "financas", "saude", "foco", "estudo", "casa", "pessoal", "gestao", "autonomo");
    private static final List<String> FILES = Arrays.asList(
            "index.html", "vida.html", "financas.html", "saude.html", "foco.html", "estudo.html",
            "casa.html", "pessoal.html", "gestao.html", "autonomo.html");

    private WebView web;
    private WebViewAssetLoader loader;
    private ValueCallback<Uri[]> fileCallback;
    private byte[] pendingSave;

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(true);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(true);
        loader = new WebViewAssetLoader.Builder()
                .setDomain(HOST)
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.addJavascriptInterface(new Bridge(), "AtlasNative");
        web.loadUrl(startUrl(getIntent()));
    }

    private String startUrl(Intent intent) {
        int i = PRODUCTS.indexOf(BuildConfig.PRODUCT);
        String url = "https://" + HOST + "/assets/www/" + FILES.get(i < 0 ? 0 : i);
        String hash = intent == null ? null : intent.getStringExtra("atlas.hash");
        if (hash != null && hash.matches("^[a-z]{1,20}$")) url += "#" + hash;
        return url;
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        String hash = intent.getStringExtra("atlas.hash");
        if (hash != null && hash.matches("^[a-z]{1,20}$")) {
            setIntent(intent);
            web.evaluateJavascript("window.atlasShell&&atlasShell.flush()", null);
            web.loadUrl(startUrl(intent));
        }
    }

    private class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            if (HOST.equals(u.getHost()) && "https".equals(u.getScheme())) {
                return loader.shouldInterceptRequest(u);
            }
            // Nenhum acesso à rede a partir do conteúdo do app.
            return new WebResourceResponse("text/plain", "utf-8", 403, "Forbidden",
                    new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return route(request.getUrl());
        }
    }

    private boolean route(Uri u) {
        String scheme = u.getScheme() == null ? "" : u.getScheme();
        if (HOST.equals(u.getHost()) && "https".equals(scheme)) {
            String path = u.getPath() == null ? "" : u.getPath();
            String file = path.substring(path.lastIndexOf('/') + 1);
            int i = FILES.indexOf(file);
            if (i >= 0 && !PRODUCTS.get(i).equals(BuildConfig.PRODUCT)) {
                openProduct(PRODUCTS.get(i), u.getFragment());
                return true;
            }
            return false;
        }
        if (scheme.equals("https") || scheme.equals("http") || scheme.equals("tel")
                || scheme.equals("mailto") || scheme.equals("whatsapp")) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, u));
            } catch (ActivityNotFoundException e) {
                toast("Nenhum aplicativo disponível para abrir este link.");
            }
        }
        return true;
    }

    private void openProduct(String id, String fragment) {
        String app = BuildConfig.APPLICATION_ID;
        String pkg = app.substring(0, app.lastIndexOf('.')) + "." + id;
        Intent launch = getPackageManager().getLaunchIntentForPackage(pkg);
        if (launch != null) {
            if (fragment != null && fragment.matches("^[a-z]{1,20}$")) launch.putExtra("atlas.hash", fragment);
            startActivity(launch);
            return;
        }
        if (BuildConfig.SITE_URL.length() > 0) {
            toast("Este aplicativo ainda não está instalado. Abrindo a página de download.");
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(BuildConfig.SITE_URL + "#" + id)));
            } catch (ActivityNotFoundException ignored) {
                // sem navegador
            }
        } else {
            toast("Este aplicativo ainda não está instalado.");
        }
    }

    private class Chrome extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (fileCallback != null) fileCallback.onReceiveValue(null);
            fileCallback = callback;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("*/*");
            try {
                startActivityForResult(Intent.createChooser(i, "Escolher arquivo"), REQ_FILE);
                return true;
            } catch (ActivityNotFoundException e) {
                fileCallback = null;
                toast("Nenhum gerenciador de arquivos disponível.");
                return false;
            }
        }
    }

    private class Bridge {
        @JavascriptInterface
        public void saveFile(final String name, final String mime, final String base64) {
            final byte[] bytes;
            try {
                bytes = Base64.decode(base64, Base64.DEFAULT);
            } catch (IllegalArgumentException e) {
                return;
            }
            runOnUiThread(() -> {
                pendingSave = bytes;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                String type = mime == null ? "" : mime.split(";")[0].trim();
                i.setType(type.isEmpty() ? "application/octet-stream" : type);
                i.putExtra(Intent.EXTRA_TITLE, safeName(name));
                try {
                    startActivityForResult(i, REQ_SAVE);
                } catch (ActivityNotFoundException e) {
                    pendingSave = null;
                    toast("Não há onde salvar arquivos neste aparelho.");
                }
            });
        }

        @JavascriptInterface
        public void shareText(final String text, final boolean whatsapp) {
            runOnUiThread(() -> share(text == null ? "" : text, whatsapp));
        }

        @JavascriptInterface
        public void print() {
            runOnUiThread(() -> {
                PrintManager pm = (PrintManager) getSystemService(Context.PRINT_SERVICE);
                PrintDocumentAdapter adapter = web.createPrintDocumentAdapter("ATLAS");
                pm.print(getString(R.string.app_name), adapter, new PrintAttributes.Builder().build());
            });
        }
    }

    private static String safeName(String name) {
        String n = name == null ? "" : name.replaceAll("[^A-Za-z0-9 ._-]", "_");
        if (n.isEmpty()) n = "arquivo";
        return n.length() > 80 ? n.substring(0, 80) : n;
    }

    private void share(String text, boolean whatsapp) {
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType("text/plain");
        send.putExtra(Intent.EXTRA_TEXT, text);
        if (whatsapp) {
            for (String pkg : new String[]{"com.whatsapp", "com.whatsapp.w4b"}) {
                Intent w = new Intent(send);
                w.setPackage(pkg);
                try {
                    startActivity(w);
                    return;
                } catch (ActivityNotFoundException ignored) {
                    // tenta o próximo
                }
            }
            toast("WhatsApp não encontrado. Escolha outro aplicativo.");
        }
        try {
            startActivity(Intent.createChooser(send, "Enviar convite"));
        } catch (ActivityNotFoundException e) {
            toast("Nenhum aplicativo para compartilhar.");
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == REQ_FILE) {
            if (fileCallback != null) {
                Uri[] uris = null;
                if (result == RESULT_OK && data != null && data.getData() != null) uris = new Uri[]{data.getData()};
                fileCallback.onReceiveValue(uris);
                fileCallback = null;
            }
        } else if (request == REQ_SAVE) {
            if (result == RESULT_OK && data != null && data.getData() != null && pendingSave != null) {
                try (OutputStream out = getContentResolver().openOutputStream(data.getData())) {
                    if (out == null) throw new IOException("destino indisponível");
                    out.write(pendingSave);
                    toast("Arquivo salvo.");
                } catch (IOException | SecurityException e) {
                    toast("Não foi possível salvar o arquivo.");
                }
            }
            pendingSave = null;
        }
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    @Override
    protected void onPause() {
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onPause()", null);
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onResume()", null);
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
