package br.com.atlasia.shell;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.KeyguardManager;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.graphics.drawable.Icon;
import android.app.NotificationManager;
import android.os.Build;
import android.net.Uri;
import android.os.Bundle;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintManager;
import android.os.SystemClock;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.speech.tts.TextToSpeech;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.view.View;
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
import java.security.KeyStore;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.lang.ref.WeakReference;
import java.util.ArrayList;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * Casca Android do ATLAS: abre o aplicativo web empacotado em assets/www por uma origem https local
 * (WebViewAssetLoader), bloqueia qualquer acesso à rede, impede capturas de tela (no Saúde.ia, só nas
 * telas com dados de saúde, senha ou localização; ver secureScreen) e oferece ao app
 * salvar arquivos, abrir arquivos, imprimir e compartilhar convites.
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int REQ_FILE = 41;
    private static final int REQ_SAVE = 42;
    private static final int REQ_AUTH = 43;
    private static final int REQ_NOTIFY = 44;
    private static final int REQ_GPS = 45;
    private static final int REQ_BLE = 46;
    private static final int REQ_HEALTH = 47;
    private static WeakReference<MainActivity> current = new WeakReference<>(null);
    private TextToSpeech tts;
    private android.media.AudioFocusRequest voiceFocus;
    /** Falas entregues à voz do Android e ainda não terminadas, na ordem. Só a linha principal mexe aqui. */
    private final java.util.LinkedHashMap<String, Voice> voices = new java.util.LinkedHashMap<>();
    private int voiceSeq;

    private static final class Voice {
        final String text; final boolean first; final long at;
        Voice(String text, boolean first, long at) { this.text = text; this.first = first; this.at = at; }
    }
    private volatile boolean ttsReady;
    private volatile boolean ttsSpeaks; // pronta e com voz em português
    private boolean ttsFailed;
    private final List<String> ttsQueue = new ArrayList<>();
    private static final long RELOCK_MS = 3 * 60 * 1000L;
    private static final String KS_ALIAS = "atlas_vault_wrap";
    private static final List<String> PRODUCTS = Arrays.asList(
            "hub", "vida", "financas", "saude", "foco", "estudo", "casa", "pessoal", "gestao", "autonomo");
    private static final List<String> FILES = Arrays.asList(
            "index.html", "vida.html", "financas.html", "saude.html", "foco.html", "estudo.html",
            "casa.html", "pessoal.html", "gestao.html", "autonomo.html");

    private WebView web;
    private Edge.Back back;
    private WebViewAssetLoader loader;
    private ValueCallback<Uri[]> fileCallback;
    private byte[] pendingSave;
    private long saveAt;
    private boolean authPending;
    private boolean enablingLock;
    private boolean loaded;
    /** Arquivos de treino recebidos pelo Compartilhar de outro app, à espera do toque em Importar (protegido por si mesmo). */
    private final ArrayList<Uri> shared = new ArrayList<>();
    private static final int MAX_SHARED = 50;
    private static final int MAX_SHARED_BYTES = 20 * 1024 * 1024;
    private long pausedAt;
    private static final long RENDERER_RETRY_MS = 60 * 1000L;
    private static long rendererGoneAt;

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        protect(true); // toda tela começa protegida; só o Saúde.ia libera, pela página já aberta
        recentsPreview();
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        web = new WebView(this);
        if ("saude".equals(BuildConfig.PRODUCT)) web.setBackgroundColor(getColor(R.color.atlas_splash)); // sem clarão antes da animação de abertura
        setContentView(Edge.wrap(this, web));
        back = Edge.back(this, () -> {
            if (web != null && web.canGoBack()) web.goBack();
            else moveTaskToBack(true);
        });
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(true);
        if ("saude".equals(BuildConfig.PRODUCT)) s.setGeolocationEnabled(true); // calendário: “Usar minha localização” (só com a permissão já dada)
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(!"saude".equals(BuildConfig.PRODUCT)); // Saúde.ia: som da corrida na abertura (ver soundOk)
        loader = new WebViewAssetLoader.Builder()
                .setDomain(HOST)
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.addJavascriptInterface(new Bridge(), "AtlasNative");
        web.addJavascriptInterface(new WidgetBridge(this), "AtlasWidget");
        current = new WeakReference<>(this);
        if (gpsAllowedApp()) {
            HeartRate.setListener(js -> { if (web != null) web.evaluateJavascript(js, null); });
            Scale.setListener(js -> { if (web != null) web.evaluateJavascript(js, null); });
        }
        if ("saude".equals(BuildConfig.PRODUCT)) ReminderReceiver.clearUpdated(this);
        if ("saude".equals(BuildConfig.PRODUCT)) Updater.attach(this, (st, pct) -> {
            if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onUpdateState&&atlasShell.onUpdateState(" + org.json.JSONObject.quote(st) + "," + pct + ")", null);
        });
        if (state != null) saveAt = state.getLong("save_at");
        else takeShared(getIntent());
        if (lockActive()) {
            web.setVisibility(View.INVISIBLE);
            // Tela recriada com o pedido de PIN ainda aberto: espera o resultado dele em vez de pedir outra vez.
            if (state != null && state.getBoolean("auth_pending")) authPending = true;
            else requestAuth(false);
        } else {
            loadApp();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("auth_pending", authPending && !enablingLock);
        out.putLong("save_at", saveAt);
    }

    /** FLAG_SECURE: sem print, sem gravação de tela e sem prévia nos apps recentes. */
    private void protect(boolean on) {
        if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
    }

    /** Quem exige digital ou PIN para abrir não tem prévia nos apps recentes em tela nenhuma (Android 13 ou mais novo). */
    private void recentsPreview() {
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(!lockActive());
    }

    private void loadApp() {
        if (web == null) return;
        loaded = true;
        web.setVisibility(View.VISIBLE);
        web.loadUrl(startUrl(getIntent()));
        if (getIntent() != null) { // atalho ou link usado uma vez só
            getIntent().removeExtra("atlas.hash");
            getIntent().setData(null);
        }
        shortcuts();
    }

    /** Atalhos ao segurar o ícone do app (Android 7.1 ou mais novo), só no Saúde.ia. Abrem a tela; nada começa a gravar sozinho. */
    private void shortcuts() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.N_MR1 || !"saude".equals(BuildConfig.PRODUCT)) return;
        try {
            ShortcutManager sm = getSystemService(ShortcutManager.class);
            if (sm != null) sm.setDynamicShortcuts(Arrays.asList(
                    shortcut("gravar", "Gravar", "Gravar atividade", 0), shortcut("provas", "Provas", "Calendário de provas", 1)));
        } catch (RuntimeException ignored) {
            // alguns celulares limitam atalhos; o app funciona igual sem eles
        }
    }

    @android.annotation.TargetApi(Build.VERSION_CODES.N_MR1)
    private ShortcutInfo shortcut(String hash, String name, String longName, int rank) {
        return new ShortcutInfo.Builder(this, hash).setShortLabel(name).setLongLabel(longName).setRank(rank)
                .setIcon(Icon.createWithResource(this, R.mipmap.ic_launcher))
                .setIntent(new Intent(this, MainActivity.class).setAction(Intent.ACTION_VIEW).putExtra("atlas.hash", hash)).build();
    }

    private SharedPreferences prefs() {
        return getSharedPreferences("atlas_vault", MODE_PRIVATE);
    }

    private boolean deviceSecure() {
        KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        return km != null && km.isDeviceSecure();
    }

    private boolean lockActive() {
        return prefs().getBoolean("device_lock", false) && deviceSecure();
    }

    @SuppressWarnings("deprecation")
    private void requestAuth(boolean enabling) {
        KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
        Intent i = km == null ? null : km.createConfirmDeviceCredentialIntent(
                getString(R.string.app_name), enabling ? "Confirme para ligar o desbloqueio pelo celular" : "Confirme para abrir");
        if (i == null) {
            if (enabling) {
                toast("Ative o bloqueio de tela do celular para usar esta opção.");
                notifyLock();
            } else if (!loaded) {
                loadApp();
            }
            return;
        }
        enablingLock = enabling;
        authPending = true;
        startActivityForResult(i, REQ_AUTH);
    }

    /** Só na linha principal. */
    void js(String code) {
        if (web != null) web.evaluateJavascript(code, null);
    }

    private boolean notificationsEnabled() {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        return nm == null || nm.areNotificationsEnabled();
    }

    private void notifyPermission(boolean ok) {
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onNotifyPermission&&atlasShell.onNotifyPermission(" + ok + ")", null);
    }

    @Override
    public void onRequestPermissionsResult(int request, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(request, permissions, results);
        if (request == REQ_NOTIFY) {
            boolean ok = results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED;
            notifyPermission(ok && notificationsEnabled());
        }
        if (request == REQ_BLE) {
            boolean ok = bleGranted();
            if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onHrPermission&&atlasShell.onHrPermission(" + ok + ")", null);
        }
        if (request == REQ_HEALTH) {
            boolean ok = HealthSync.supported(this) && HealthSync.granted(this);
            if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onHealthPermission&&atlasShell.onHealthPermission(" + ok + ")", null);
        }
        if (request == REQ_GPS) {
            boolean ok = gpsGranted();
            // recusada de vez: o Android não mostra mais a pergunta, e só as configurações do app resolvem
            boolean blocked = !ok && !shouldShowRequestPermissionRationale("android.permission.ACCESS_FINE_LOCATION");
            if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onGpsPermission&&atlasShell.onGpsPermission(" + ok + "," + blocked + ")", null);
        }
    }

    private boolean gpsAllowedApp() {
        return getPackageName().endsWith(".saude");
    }

    private static void gpsCall(String fn) {
        MainActivity a = current.get();
        if (a == null) return;
        a.runOnUiThread(() -> {
            if (a.web != null) a.web.evaluateJavascript("window.atlasShell&&atlasShell." + fn + "&&atlasShell." + fn + "()", null);
        });
    }

    static void onGpsTick() { gpsCall("onGpsTick"); }

    static void onGpsPause() { gpsCall("onGpsPause"); }

    /** Há uma tela do app aberta para responder à notificação da gravação. */
    static boolean hasScreen() {
        MainActivity a = current.get();
        return a != null && a.web != null;
    }

    /** Chamado pelo serviço de localização a cada leitura: mantém a gravação e os avisos de voz em dia com a tela desligada. */
    static void onGpsFix() {
        MainActivity a = current.get();
        if (a == null) return;
        a.runOnUiThread(() -> {
            if (a.web != null) a.web.evaluateJavascript("window.atlasShell&&atlasShell.onGpsFix&&atlasShell.onGpsFix()", null);
        });
    }

    private String[] blePermissions() {
        return Build.VERSION.SDK_INT >= 31
                ? new String[]{"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT"}
                : new String[]{"android.permission.ACCESS_FINE_LOCATION"};
    }

    private boolean bleGranted() {
        if (!gpsAllowedApp()) return false;
        for (String p : blePermissions()) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false;
        return true;
    }

    private android.media.AudioAttributes voiceAttributes() {
        return new android.media.AudioAttributes.Builder()
                .setUsage(android.media.AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
                .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build();
    }

    /** Fala por cima da música: pede ao Android para baixar o volume dela só enquanto a voz toca. */
    private void utter(Voice v) {
        android.media.AudioManager am = (android.media.AudioManager) getSystemService(Context.AUDIO_SERVICE);
        if (Build.VERSION.SDK_INT >= 26 && am != null) {
            if (voiceFocus == null) {
                voiceFocus = new android.media.AudioFocusRequest.Builder(android.media.AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                        .setAudioAttributes(voiceAttributes()).build();
            }
            am.requestAudioFocus(voiceFocus);
        }
        String id = "atlas" + (++voiceSeq);
        voices.put(id, v);
        if (tts.speak(v.text, TextToSpeech.QUEUE_ADD, null, id) != TextToSpeech.SUCCESS) voiceDone(id);
    }

    private void voiceDone(String id) {
        if (voices.remove(id) == null || !voices.isEmpty()) return;
        voiceRelease();
    }

    private void voiceRelease() {
        android.media.AudioManager am = (android.media.AudioManager) getSystemService(Context.AUDIO_SERVICE);
        if (Build.VERSION.SDK_INT >= 26 && am != null && voiceFocus != null) am.abandonAudioFocusRequest(voiceFocus);
    }

    /**
     * Fala na frente das outras: a curva ou a troca de etapa não pode esperar um aviso longo terminar.
     * Com keep, o aviso interrompido e os que esperavam voltam depois, menos os que já passaram da hora.
     */
    private void speakFirstNow(String text, boolean keep) {
        if (!ttsReady) {
            if (!keep) ttsQueue.clear(); // tocar várias vezes enquanto a voz abre não pode enfileirar a mesma fala
            speakNow(text);
            return;
        }
        List<Voice> old = new ArrayList<>(voices.values());
        voices.clear(); // antes do stop: o aviso de fala interrompida não pode encontrar nada aqui
        tts.stop();
        long now = android.os.SystemClock.elapsedRealtime();
        utter(new Voice(text, true, now));
        if (keep) for (Voice v : old) if (!v.first && now - v.at < 25000) utter(v);
    }

    /** Silêncio imediato: gravação concluída, descartada ou treino pausado. */
    private void hushNow() {
        ttsQueue.clear();
        voices.clear();
        if (ttsReady) tts.stop();
        voiceRelease();
    }

    private void speakNow(String text) {
        if (ttsFailed) { // a voz não abriu da outra vez (motor atualizando, por exemplo): tenta de novo
            if (tts != null) tts.shutdown();
            tts = null;
            ttsFailed = false;
        }
        if (tts == null) {
            ttsQueue.add(text);
            tts = new TextToSpeech(this, status -> {
                ttsReady = status == TextToSpeech.SUCCESS;
                ttsFailed = !ttsReady;
                if (ttsReady) {
                    ttsSpeaks = tts.setLanguage(new Locale("pt", "BR")) >= TextToSpeech.LANG_AVAILABLE;
                    tts.setAudioAttributes(voiceAttributes());
                    tts.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener() {
                        @Override public void onStart(String id) { }
                        @Override public void onDone(String id) { runOnUiThread(() -> voiceDone(id)); }
                        @Override public void onError(String id) { runOnUiThread(() -> voiceDone(id)); }
                    });
                    for (String q : ttsQueue) utter(new Voice(q, false, android.os.SystemClock.elapsedRealtime()));
                }
                ttsQueue.clear();
            });
            return;
        }
        if (ttsReady) utter(new Voice(text, false, android.os.SystemClock.elapsedRealtime()));
        else if (ttsQueue.size() < 10) ttsQueue.add(text);
    }

    private boolean gpsGranted() {
        return gpsAllowedApp() && checkSelfPermission("android.permission.ACCESS_FINE_LOCATION") == PackageManager.PERMISSION_GRANTED;
    }

    private void notifyLock() {
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onDeviceLock(" + lockActive() + ")", null);
    }

    /** Chave de dados de 256 bits, guardada cifrada por uma chave não exportável do Android Keystore. */
    private synchronized String dataKey() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        SecretKey wrap;
        if (ks.containsAlias(KS_ALIAS)) {
            wrap = ((KeyStore.SecretKeyEntry) ks.getEntry(KS_ALIAS, null)).getSecretKey();
        } else {
            KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder(KS_ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    .build());
            wrap = g.generateKey();
        }
        String stored = prefs().getString("wrapped_key", null);
        if (stored != null) {
            byte[] all = Base64.decode(stored, Base64.NO_WRAP);
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE, wrap, new GCMParameterSpec(128, all, 0, 12));
            return Base64.encodeToString(c.doFinal(all, 12, all.length - 12), Base64.NO_WRAP);
        }
        byte[] key = new byte[32];
        new SecureRandom().nextBytes(key);
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, wrap);
        byte[] iv = c.getIV();
        byte[] ct = c.doFinal(key);
        byte[] all = new byte[iv.length + ct.length];
        System.arraycopy(iv, 0, all, 0, iv.length);
        System.arraycopy(ct, 0, all, iv.length, ct.length);
        if (!prefs().edit().putString("wrapped_key", Base64.encodeToString(all, Base64.NO_WRAP)).commit()) {
            throw new IllegalStateException("falha ao gravar a chave");
        }
        return Base64.encodeToString(key, Base64.NO_WRAP);
    }

    private String startUrl(Intent intent) {
        int i = PRODUCTS.indexOf(BuildConfig.PRODUCT);
        String url = "https://" + HOST + "/assets/www/" + FILES.get(i < 0 ? 0 : i);
        String hash = hash(intent);
        if (hash != null) url += "#" + hash;
        return url;
    }

    /** Tela pedida por um atalho ou treino recebido por link (saudeia://treino/código). O código só passa pelo formato aqui; a página confere o conteúdo e pergunta antes de salvar. */
    private static String hash(Intent intent) {
        if (intent == null) return null;
        String hash = intent.getStringExtra("atlas.hash");
        if (hash != null && hash.matches("^[a-z]{1,20}$")) return hash;
        Uri u = intent.getData();
        if (!"saude".equals(BuildConfig.PRODUCT) || u == null || !u.isHierarchical() || !"saudeia".equals(u.getScheme()) || !"treino".equals(u.getHost())
                || (intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return null;
        String code = u.getLastPathSegment();
        return code != null && code.matches("^[A-Za-z0-9_-]{10,4000}$") ? "treino=" + code : null;
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (takeShared(intent)) {
            if (web != null && loaded) web.evaluateJavascript("window.atlasShell&&atlasShell.onShared&&atlasShell.onShared()", null);
            return; // ainda bloqueado: a página pergunta quando abrir
        }
        if (hash(intent) != null) {
            setIntent(intent);
            if (web == null || !loaded) return; // ainda na tela de bloqueio: loadApp usa este pedido depois do desbloqueio
            web.evaluateJavascript("window.atlasShell&&atlasShell.flush()", null);
            web.loadUrl(startUrl(intent));
            intent.setData(null); // link usado uma vez só
        }
    }

    /** Guarda os endereços do que outro app compartilhou. Só content:// de fora: nunca um arquivo do próprio app. O conteúdo é lido depois, se a pessoa quiser. */
    private boolean takeShared(Intent intent) {
        if (intent == null || !"saude".equals(BuildConfig.PRODUCT) || (intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return false;
        ArrayList<Object> found = new ArrayList<>();
        try {
            if (Intent.ACTION_SEND.equals(intent.getAction())) {
                Object one = intent.getParcelableExtra(Intent.EXTRA_STREAM);
                if (one != null) found.add(one);
            } else if (Intent.ACTION_SEND_MULTIPLE.equals(intent.getAction())) {
                ArrayList<?> many = intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
                if (many != null) found.addAll(many);
            } else return false;
            intent.removeExtra(Intent.EXTRA_STREAM); // usado uma vez só
        } catch (RuntimeException e) { // extras malformados vindos de fora
            return false;
        }
        synchronized (shared) {
            shared.clear();
            for (Object o : found) {
                if (!(o instanceof Uri) || shared.size() >= MAX_SHARED) continue;
                Uri u = (Uri) o;
                String host = u.getAuthority();
                if ("content".equals(u.getScheme()) && host != null && !host.contains(getPackageName())) shared.add(u);
            }
            return !shared.isEmpty();
        }
    }

    static final String RACES_HOST = "raw.githubusercontent.com";
    static final String RACES_PATH = "/RMainardi/atlas-apps/main/data/corridas.json";

    private class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            if (HOST.equals(u.getHost()) && "https".equals(u.getScheme())) {
                return loader.shouldInterceptRequest(u);
            }
            // Exceção: o Saúde.ia baixa o calendário público de corridas (arquivo do próprio projeto, só leitura,
            // sem enviar dados do usuário). Qualquer outro endereço continua bloqueado.
            if ("saude".equals(BuildConfig.PRODUCT) && "GET".equalsIgnoreCase(request.getMethod())
                    && "https".equals(u.getScheme()) && RACES_HOST.equals(u.getHost()) && RACES_PATH.equals(u.getPath())) {
                return null;
            }
            // Turma: só o servidor configurado, e nele só a conta anônima e as funções tm_ (servidor/turma.sql).
            if ("saude".equals(BuildConfig.PRODUCT) && !BuildConfig.TURMA_HOST.isEmpty() && "https".equals(u.getScheme())
                    && BuildConfig.TURMA_HOST.equals(u.getAuthority()) && u.getPath() != null
                    && (u.getPath().equals("/auth/v1/signup") || u.getPath().equals("/auth/v1/token") || u.getPath().matches("/rest/v1/rpc/tm_[a-z_]+"))) {
                return null;
            }
            // Nenhum acesso à rede a partir do conteúdo do app.
            return new WebResourceResponse("text/plain", "utf-8", 403, "Forbidden",
                    new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return route(request.getUrl());
        }

        @Override
        public void doUpdateVisitedHistory(WebView view, String url, boolean isReload) {
            backState();
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            backState();
        }

        /** Sem isto, a queda do renderizador encerra o processo inteiro, inclusive a gravação por GPS. */
        @Override
        public boolean onRenderProcessGone(WebView view, android.webkit.RenderProcessGoneDetail detail) {
            long now = SystemClock.elapsedRealtime();
            boolean again = rendererGoneAt > 0 && now - rendererGoneAt < RENDERER_RETRY_MS;
            rendererGoneAt = now;
            web = null;
            setContentView(new View(MainActivity.this));
            view.destroy();
            if (again) { // caiu de novo logo depois de recriar: fecha a tela em vez de insistir; o serviço de GPS continua
                toast("A tela do app falhou. Abra de novo.");
                finish();
            } else {
                recreate();
            }
            return true;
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
        /** Saúde.ia: localização para “provas perto de mim”, só do próprio app e só se a permissão de localização já foi concedida. */
        @Override
        public void onGeolocationPermissionsShowPrompt(String origin, android.webkit.GeolocationPermissions.Callback callback) {
            boolean ok = "saude".equals(BuildConfig.PRODUCT) && origin != null && origin.contains(HOST)
                    && (gpsGranted() // para achar a cidade, a localização aproximada basta
                    || checkSelfPermission("android.permission.ACCESS_COARSE_LOCATION") == PackageManager.PERMISSION_GRANTED);
            callback.invoke(origin, ok, false);
        }

        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (fileCallback != null) fileCallback.onReceiveValue(null);
            fileCallback = callback;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            String type = "*/*";
            try {
                String[] acc = params == null ? null : params.getAcceptTypes();
                if (acc != null) for (String t : acc) if (t != null && t.startsWith("image/")) { type = "image/*"; break; }
            } catch (Exception ignored) { }
            if (params != null && params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true); // colagem: várias fotos de uma vez
            i.setType(type); // fotos de evidência (gestão.ia) abrem direto na galeria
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

    private class Bridge extends UpdateBridge {
        Bridge() { super(MainActivity.this); }

        /** RUN by MR: quantos arquivos de treino chegaram pelo Compartilhar de outro app. */
        @JavascriptInterface
        public int sharedCount() {
            synchronized (shared) { return shared.size(); }
        }

        /** Conteúdo do arquivo recebido, em Base64; vazio se não der para ler ou se passar do limite. */
        @JavascriptInterface
        public String sharedFile(int i) {
            Uri u;
            synchronized (shared) {
                if (i < 0 || i >= shared.size()) return "";
                u = shared.get(i);
            }
            try (java.io.InputStream in = getContentResolver().openInputStream(u)) {
                if (in == null) return "";
                java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
                byte[] b = new byte[16384];
                for (int n; (n = in.read(b)) > 0; ) {
                    if (out.size() + n > MAX_SHARED_BYTES) return "";
                    out.write(b, 0, n);
                }
                return Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP);
            } catch (IOException | RuntimeException e) { // arquivo apagado ou sem permissão
                return "";
            }
        }

        @JavascriptInterface
        public void sharedClear() {
            synchronized (shared) { shared.clear(); }
        }

        /** Saúde.ia: clima no fim de uma atividade (recurso opcional, ligado pela pessoa). Busca no MET Norway
         *  com identificação, coordenadas arredondadas de 0,02 em 0,02 grau (≈2 km, localização aproximada para a Play Store) e uma única chamada; o resultado volta por atlasShell.onWeather. */
        @JavascriptInterface
        public void weather(final String reqId, final double lat, final double lon) {
            if (!"saude".equals(BuildConfig.PRODUCT) || reqId == null || reqId.length() > 40 || Math.abs(lat) > 90 || Math.abs(lon) > 180) return;
            final String q = String.format(java.util.Locale.ROOT, "lat=%.2f&lon=%.2f", Math.round(lat * 50) / 50.0, Math.round(lon * 50) / 50.0);
            new Thread(() -> {
                String out = null;
                java.net.HttpURLConnection c = null;
                try {
                    c = (java.net.HttpURLConnection) new java.net.URL("https://api.met.no/weatherapi/locationforecast/2.0/compact?" + q).openConnection();
                    c.setRequestProperty("User-Agent", "saude.ia/" + BuildConfig.VERSION_NAME + " github.com/RMainardi/atlas-apps " + BuildConfig.EMAIL);
                    c.setRequestProperty("Accept-Encoding", "gzip");
                    c.setConnectTimeout(10000);
                    c.setReadTimeout(15000);
                    if (c.getResponseCode() == 200) {
                        java.io.InputStream in = c.getInputStream();
                        if ("gzip".equalsIgnoreCase(c.getContentEncoding())) in = new java.util.zip.GZIPInputStream(in);
                        java.io.ByteArrayOutputStream buf = new java.io.ByteArrayOutputStream();
                        byte[] b = new byte[8192];
                        int n;
                        while ((n = in.read(b)) > 0 && buf.size() < 400000) buf.write(b, 0, n);
                        in.close();
                        out = buf.toString("UTF-8");
                    }
                } catch (Exception ignored) {
                } finally {
                    if (c != null) c.disconnect();
                }
                final String res = out;
                runOnUiThread(() -> {
                    if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onWeather&&atlasShell.onWeather(" + org.json.JSONObject.quote(reqId) + "," + (res == null ? "null" : org.json.JSONObject.quote(res)) + ")", null);
                });
            }).start();
        }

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
                    saveAt = System.currentTimeMillis();
                    startActivityForResult(i, REQ_SAVE);
                } catch (ActivityNotFoundException e) {
                    pendingSave = null;
                    toast("Não há onde salvar arquivos neste aparelho.");
                    notifySaved(false);
                }
            });
        }

        @JavascriptInterface
        public String vaultKey() {
            try {
                return dataKey();
            } catch (Exception e) {
                return "";
            }
        }

        /** Saúde.ia: true quando o Android está economizando bateria do app (pode parar a gravação com a tela apagada). */
        @JavascriptInterface
        public boolean batteryOptimized() {
            if (Build.VERSION.SDK_INT < 23) return false;
            try {
                android.os.PowerManager pm = (android.os.PowerManager) getSystemService(Context.POWER_SERVICE);
                return pm != null && !pm.isIgnoringBatteryOptimizations(getPackageName());
            } catch (Exception e) {
                return false;
            }
        }

        /** Abre a tela de bateria do Android (sem pedir permissão especial): lista de otimização ou detalhes do app. */
        @JavascriptInterface
        public void openBatterySettings() {
            runOnUiThread(() -> {
                Intent[] tries = {
                        new Intent(android.provider.Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS),
                        new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))
                };
                for (Intent i : tries) {
                    try {
                        startActivity(i);
                        return;
                    } catch (Exception ignored) { }
                }
                toast("Abra Configurações › Apps › RUN by MR › Bateria.");
            });
        }

        @JavascriptInterface
        public String deviceMaker() {
            return Build.MANUFACTURER == null ? "" : Build.MANUFACTURER;
        }

        /** Fabricante, modelo e versão do Android, para a pessoa conferir e enviar ao relatar um problema. Sem número de série nem identificador. */
        @JavascriptInterface
        public String deviceInfo() {
            try {
                return new org.json.JSONObject().put("maker", Build.MANUFACTURER).put("model", Build.MODEL)
                        .put("android", Build.VERSION.RELEASE).toString();
            } catch (org.json.JSONException e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public boolean deviceLockAvailable() {
            return deviceSecure();
        }

        @JavascriptInterface
        public boolean deviceLockEnabled() {
            return lockActive();
        }

        @JavascriptInterface
        public void setDeviceLock(final boolean on) {
            runOnUiThread(() -> {
                if (on) {
                    requestAuth(true);
                } else {
                    prefs().edit().putBoolean("device_lock", false).apply();
                    notifyLock();
                }
            });
        }

        @JavascriptInterface
        public void setReminders(String json) {
            ReminderReceiver.schedule(MainActivity.this, json);
        }

        /** Hora de voltar (Saúde.ia): aviso com som mesmo se a página tiver parado. at = 0 cancela. */
        @JavascriptInterface
        public void returnAlarm(double at, String title, String body) {
            if (!gpsAllowedApp()) return;
            ReminderReceiver.returnAlarm(MainActivity.this, (long) at, title, body);
        }

        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(() -> {
                ReminderReceiver.ensureChannel(MainActivity.this);
                if (Build.VERSION.SDK_INT >= 33
                        && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIFY);
                } else {
                    notifyPermission(notificationsEnabled());
                }
            });
        }

        @JavascriptInterface
        public int cadence() {
            return gpsAllowedApp() ? LocationService.cadence() : -1;
        }

        @JavascriptInterface
        public String gpsPermission() {
            if (!gpsAllowedApp()) return "unavailable";
            return gpsGranted() ? "granted" : "ask";
        }

        @JavascriptInterface
        public void gpsRequest() {
            runOnUiThread(() -> {
                if (!gpsAllowedApp()) return;
                requestPermissions(new String[]{"android.permission.ACCESS_FINE_LOCATION", "android.permission.ACCESS_COARSE_LOCATION"}, REQ_GPS);
            });
        }

        /** false quando a localização do celular está desligada: com a permissão dada, o GPS também não responde. */
        @JavascriptInterface
        public boolean gpsOn() {
            android.location.LocationManager lm = (android.location.LocationManager) getSystemService(Context.LOCATION_SERVICE);
            return lm != null && lm.isProviderEnabled(android.location.LocationManager.GPS_PROVIDER);
        }

        /** Abre a tela do Android que resolve: "app" (permissões deste app) ou a localização do celular. */
        @JavascriptInterface
        public void openSettings(final String which) {
            runOnUiThread(() -> {
                try {
                    startActivity("app".equals(which)
                            ? new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))
                            : new Intent(android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS));
                } catch (ActivityNotFoundException e) {
                    toast("Abra as Configurações do celular.");
                }
            });
        }

        /** A abertura pode tocar som? Não com o celular no silencioso ou só vibrando, com música tocando nem durante uma ligação. */
        @JavascriptInterface
        public boolean soundOk() {
            android.media.AudioManager am = (android.media.AudioManager) getSystemService(Context.AUDIO_SERVICE);
            return am != null && am.getRingerMode() == android.media.AudioManager.RINGER_MODE_NORMAL
                    && am.getMode() == android.media.AudioManager.MODE_NORMAL && !am.isMusicActive();
        }

        /** Abre o app de música do celular (ou a escolha entre eles). Não lê o que está tocando e não pede permissão. */
        @JavascriptInterface
        public void openMusic() {
            if (!gpsAllowedApp()) return;
            runOnUiThread(() -> {
                try {
                    startActivity(Intent.makeMainSelectorActivity(Intent.ACTION_MAIN, Intent.CATEGORY_APP_MUSIC)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (ActivityNotFoundException e) {
                    toast("Nenhum app de música encontrado. Abra pelo celular.");
                }
            });
        }

        /** A voz do celular abriu e fala português? */
        @JavascriptInterface
        public boolean speechOk() {
            return ttsReady && ttsSpeaks;
        }

        @JavascriptInterface
        public boolean gpsStart(String title) {
            if (!gpsGranted()) return false;
            android.location.LocationManager lm = (android.location.LocationManager) getSystemService(Context.LOCATION_SERVICE);
            if (lm == null || !lm.getAllProviders().contains(android.location.LocationManager.GPS_PROVIDER)) return false;
            Intent it = new Intent(MainActivity.this, LocationService.class).putExtra(LocationService.EXTRA_TITLE, title == null ? "Gravando atividade" : title);
            try {
                if (Build.VERSION.SDK_INT >= 26) startForegroundService(it);
                else startService(it);
            } catch (IllegalStateException e) { // Android 12+: início negado com o app em segundo plano
                return LocationService.running;
            }
            return true;
        }

        @JavascriptInterface
        public void gpsNote(final String title, final String text, final boolean paused) {
            if (!gpsAllowedApp() || title == null || text == null || title.length() > 60 || text.length() > 120) return;
            runOnUiThread(() -> LocationService.note(MainActivity.this, title, text, paused));
        }

        @JavascriptInterface
        public void gpsStop() {
            stopService(new Intent(MainActivity.this, LocationService.class));
        }

        @JavascriptInterface
        public boolean gpsRunning() {
            return gpsAllowedApp() && LocationService.hasTrack(MainActivity.this);
        }

        /** O serviço está mesmo ligado; gpsRunning() também é verdadeiro quando só restou o arquivo de uma gravação interrompida. */
        @JavascriptInterface
        public boolean gpsAlive() {
            return gpsAllowedApp() && LocationService.running;
        }

        @JavascriptInterface
        public String gpsPoints(int from) {
            return gpsAllowedApp() ? LocationService.pointsFrom(MainActivity.this, from) : "[]";
        }

        @JavascriptInterface
        public void keepScreenOn(final boolean on) {
            if (!gpsAllowedApp()) return;
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        /** Print de tela: a página avisa quando a tela à mostra tem (true) ou não tem (false) dado sensível. Só no Saúde.ia. */
        @JavascriptInterface
        public void secureScreen(final boolean on) {
            if (!"saude".equals(BuildConfig.PRODUCT)) return;
            runOnUiThread(() -> {
                if (on) protect(true);
                else if (loaded && !authPending && web != null && web.getVisibility() == View.VISIBLE) protect(false);
            });
        }

        @JavascriptInterface
        public void speak(final String text) {
            if (!gpsAllowedApp() || text == null || text.length() > 300) return;
            runOnUiThread(() -> speakNow(text));
        }

        @JavascriptInterface
        public void speakFirst(final String text, final boolean keep) {
            if (!gpsAllowedApp() || text == null || text.length() > 300) return;
            runOnUiThread(() -> speakFirstNow(text, keep));
        }

        @JavascriptInterface
        public void hush() {
            runOnUiThread(() -> hushNow());
        }

        @JavascriptInterface
        public void vibrate(String pattern) {
            if (!gpsAllowedApp() || pattern == null) return;
            try {
                String[] parts = pattern.split(",");
                if (parts.length > 12) return;
                long[] p = new long[parts.length + 1];
                for (int i = 0; i < parts.length; i++) p[i + 1] = Math.max(0, Math.min(2000, Long.parseLong(parts[i].trim())));
                Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v == null || !v.hasVibrator()) return;
                if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createWaveform(p, -1));
                else v.vibrate(p, -1);
            } catch (RuntimeException ignored) { }
        }

        /** Treinos do relógio pelo Health Connect (Android 14+). */
        @JavascriptInterface
        public String healthPermission() {
            if (!gpsAllowedApp() || !HealthSync.supported(MainActivity.this)) return "unavailable";
            return HealthSync.granted(MainActivity.this) ? "granted" : "ask";
        }

        @JavascriptInterface
        public void healthRequest() {
            runOnUiThread(() -> {
                if (!gpsAllowedApp() || !HealthSync.supported(MainActivity.this)) return;
                requestPermissions(HealthSync.PERMISSIONS, REQ_HEALTH);
            });
        }

        @JavascriptInterface
        public boolean healthRead(double fromMs) {
            if (!"granted".equals(healthPermission())) return false;
            HealthSync.read(MainActivity.this, (long) fromMs, json -> runOnUiThread(() -> {
                if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onHealth&&atlasShell.onHealth(" + org.json.JSONObject.quote(json) + ")", null);
            }));
            return true;
        }

        @JavascriptInterface
        public String hrPermission() {
            if (!gpsAllowedApp() || !HeartRate.supported(MainActivity.this)) return "unavailable";
            return bleGranted() ? "granted" : "ask";
        }

        @JavascriptInterface
        public void hrRequest() {
            runOnUiThread(() -> {
                if (!gpsAllowedApp()) return;
                requestPermissions(blePermissions(), REQ_BLE);
            });
        }

        @JavascriptInterface
        public String hrState() {
            return gpsAllowedApp() ? HeartRate.json(MainActivity.this) : "{\"state\":\"unavailable\"}";
        }

        @JavascriptInterface
        public boolean hrScan() {
            if (!bleGranted()) return false;
            return HeartRate.scan(MainActivity.this);
        }

        @JavascriptInterface
        public void hrStopScan() {
            if (bleGranted()) HeartRate.stopScan(MainActivity.this);
        }

        @JavascriptInterface
        public boolean hrConnect(String address) {
            return bleGranted() && HeartRate.connect(MainActivity.this, address);
        }

        @JavascriptInterface
        public boolean scaleScan(String address) {
            return bleGranted() && Scale.scan(MainActivity.this, address);
        }

        @JavascriptInterface
        public void scaleStop() {
            if (bleGranted()) Scale.stop(MainActivity.this);
        }

        @JavascriptInterface
        public boolean scaleExplore(String address) {
            return bleGranted() && Scale.explore(MainActivity.this, address);
        }

        @JavascriptInterface
        public void scaleDisconnect() {
            if (gpsAllowedApp()) Scale.disconnect();
        }

        @JavascriptInterface
        public void hrDisconnect() {
            if (gpsAllowedApp()) HeartRate.disconnect();
        }

        @JavascriptInterface
        public void gpsClear() {
            stopService(new Intent(MainActivity.this, LocationService.class));
            LocationService.clear(MainActivity.this);
        }

        /** Guarda a imagem na galeria (pasta Imagens/MR) e, se pedido, abre a lista de apps para enviar. Não precisa de permissão no Android 10+. */
        @JavascriptInterface
        public void saveImage(final String name, final String mime, final String base64, final boolean send) {
            final String type = "image/png".equals(mime) ? "image/png" : "image/jpeg";
            if (Build.VERSION.SDK_INT < 29) { // versões antigas: a pessoa escolhe onde salvar
                saveFile(name, type, base64);
                return;
            }
            final Uri uri = toGallery(name, type, base64);
            if (uri == null) {
                saveFile(name, type, base64);
                return;
            }
            runOnUiThread(() -> {
                toast("Imagem salva na galeria.");
                if (!send) return;
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType(type);
                i.putExtra(Intent.EXTRA_STREAM, uri);
                i.setClipData(android.content.ClipData.newRawUri("imagem", uri));
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try {
                    startActivity(Intent.createChooser(i, "Compartilhar imagem"));
                } catch (ActivityNotFoundException e) {
                    toast("Nenhum app para compartilhar neste aparelho.");
                }
            });
        }

        /** Copiar pede a galeria sem permissão, que só existe do Android 10 em diante. */
        @JavascriptInterface
        public boolean canCopyImage() {
            return Build.VERSION.SDK_INT >= 29;
        }

        /** Copia a imagem para colar em outro app. A área de transferência leva só o endereço, então a imagem fica na galeria (Imagens/MR). */
        @JavascriptInterface
        public boolean copyImage(final String name, final String mime, final String base64) {
            if (!canCopyImage()) return false;
            Uri uri = toGallery(name, "image/png".equals(mime) ? "image/png" : "image/jpeg", base64);
            if (uri == null) return false;
            try {
                android.content.ClipboardManager cm = (android.content.ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                cm.setPrimaryClip(android.content.ClipData.newUri(getContentResolver(), "imagem", uri));
                return true;
            } catch (RuntimeException e) {
                return false;
            }
        }

        /** Grava na pasta Imagens/MR (Android 10+). Devolve null se não deu, sem deixar arquivo pela metade. */
        private Uri toGallery(String name, String type, String base64) {
            Uri made = null;
            try {
                byte[] bytes = Base64.decode(base64, Base64.DEFAULT);
                android.content.ContentValues v = new android.content.ContentValues();
                v.put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME, safeName(name));
                v.put(android.provider.MediaStore.MediaColumns.MIME_TYPE, type);
                v.put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH, "Pictures/MR");
                made = getContentResolver().insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
                if (made == null) throw new IOException("sem galeria");
                try (OutputStream out = getContentResolver().openOutputStream(made)) {
                    if (out == null) throw new IOException("sem galeria");
                    out.write(bytes);
                }
                return made;
            } catch (Exception e) {
                if (made != null) try { getContentResolver().delete(made, null, null); } catch (Exception ignored) { }
                return null;
            }
        }

        @JavascriptInterface
        public void shareText(final String text, final boolean whatsapp) {
            runOnUiThread(() -> share(text == null ? "" : text, whatsapp));
        }

        @JavascriptInterface
        public void print() {
            runOnUiThread(() -> {
                if (web == null) return;
                PrintManager pm = (PrintManager) getSystemService(Context.PRINT_SERVICE);
                PrintDocumentAdapter adapter = web.createPrintDocumentAdapter("MR");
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
            startActivity(Intent.createChooser(send, "Enviar por"));
        } catch (ActivityNotFoundException e) {
            toast("Nenhum aplicativo para compartilhar.");
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == REQ_AUTH) {
            authPending = false;
            boolean ok = result == RESULT_OK;
            if (enablingLock) {
                enablingLock = false;
                if (ok) {
                    pausedAt = 0; // acabou de confirmar: não pede de novo no onResume
                    prefs().edit().putBoolean("device_lock", true).apply();
                    recentsPreview();
                }
                notifyLock();
            } else if (ok) {
                pausedAt = 0;
                if (!loaded) loadApp();
                else if (web != null) web.setVisibility(View.VISIBLE);
            } else {
                finish();
            }
        } else if (request == REQ_FILE) {
            if (fileCallback != null) {
                Uri[] uris = null;
                android.content.ClipData varias = result == RESULT_OK && data != null ? data.getClipData() : null;
                if (varias != null && varias.getItemCount() > 0) { // mais de um arquivo escolhido
                    java.util.List<Uri> lista = new java.util.ArrayList<>();
                    for (int n = 0; n < varias.getItemCount(); n++) if (varias.getItemAt(n).getUri() != null) lista.add(varias.getItemAt(n).getUri());
                    if (!lista.isEmpty()) uris = lista.toArray(new Uri[0]);
                } else if (result == RESULT_OK && data != null && data.getData() != null) uris = new Uri[]{data.getData()};
                fileCallback.onReceiveValue(uris);
                fileCallback = null;
            }
        } else if (request == REQ_SAVE) {
            boolean saved = false;
            if (result == RESULT_OK && data != null && data.getData() != null) {
                if (pendingSave == null) { // o Android fechou esta tela com o seletor aberto: o conteúdo se perdeu
                    discardJustCreated(data.getData());
                    toast("O arquivo não foi salvo. Exporte de novo.");
                } else {
                    try (OutputStream out = openTruncated(data.getData())) {
                        if (out == null) throw new IOException("destino indisponível");
                        out.write(pendingSave);
                        out.flush();
                        saved = true;
                    } catch (IOException | SecurityException e) {
                        toast("Não foi possível salvar o arquivo.");
                    }
                }
            }
            if (saved) toast("Arquivo salvo.");
            pendingSave = null;
            notifySaved(saved);
        }
    }

    /** Avisa a página se o arquivo foi mesmo salvo (a data da cópia de segurança depende disso). */
    private void notifySaved(boolean ok) {
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onSaved&&atlasShell.onSaved(" + ok + ")", null);
    }

    /** "wt" apaga a sobra ao gravar por cima de um arquivo maior; se o destino não aceitar esse modo, usa o padrão. */
    private OutputStream openTruncated(Uri uri) throws IOException {
        try {
            return getContentResolver().openOutputStream(uri, "wt");
        } catch (IOException | RuntimeException e) {
            return getContentResolver().openOutputStream(uri);
        }
    }

    /** Remove só o documento vazio criado por este pedido; na dúvida (já existia, tem conteúdo ou faltam dados), não apaga. */
    private void discardJustCreated(Uri uri) {
        if (saveAt <= 0) return;
        String[] cols = {android.provider.DocumentsContract.Document.COLUMN_SIZE, android.provider.DocumentsContract.Document.COLUMN_LAST_MODIFIED};
        try (android.database.Cursor c = getContentResolver().query(uri, cols, null, null, null)) {
            if (c == null || !c.moveToFirst() || c.isNull(0) || c.isNull(1)) return;
            if (c.getLong(0) != 0 || c.getLong(1) < saveAt) return;
            android.provider.DocumentsContract.deleteDocument(getContentResolver(), uri);
        } catch (Exception ignored) { }
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    @Override
    protected void onPause() {
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onPause()", null);
        pausedAt = SystemClock.elapsedRealtime();
        if (lockActive()) protect(true); // a página libera de novo no onResume, depois da digital ou do PIN
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        backState();
        if (web != null && !isFinishing() && loaded && !authPending && lockActive() && pausedAt > 0
                && SystemClock.elapsedRealtime() - pausedAt > RELOCK_MS) {
            protect(true);
            web.setVisibility(View.INVISIBLE);
            requestAuth(false);
            return;
        }
        if (web != null) web.evaluateJavascript("window.atlasShell&&atlasShell.onResume()", null);
    }

    /** Do Android 13 em diante, o app só fica com o gesto de voltar quando há tela anterior; senão, o Android mostra a animação de sair. */
    private void backState() {
        if (back != null) back.set(web != null && web.canGoBack());
    }

    /** Android 12 ou mais antigo. Do 13 em diante quem responde é o Edge.back. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        if (current.get() == this) { // se outra tela já assumiu, o Bluetooth é dela
            current = new WeakReference<>(null);
            HeartRate.setListener(null);
            Scale.setListener(null);
            Scale.stop(this);
            Scale.disconnect();
            if (!LocationService.hasTrack(this)) HeartRate.disconnect();
            LocationService.refresh(getApplicationContext());
        }
        Updater.detach(this);
        if (tts != null) { tts.shutdown(); tts = null; }
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
