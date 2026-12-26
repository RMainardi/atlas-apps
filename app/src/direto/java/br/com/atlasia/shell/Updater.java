package br.com.atlasia.shell;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.ref.WeakReference;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Arrays;
import java.util.HashSet;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.regex.Pattern;

/**
 * Atualização do Saúde.ia instalado pelo site: baixa o APK publicado, confere e pede ao Android para instalar.
 * Só começa com o toque da pessoa. Do Android 12 em diante pede para instalar sem outra janela; se o Android ou o celular não aceitarem,
 * abre a janela do sistema, que mostra o motivo. O endereço é fixo, e o Android só aceita a mesma assinatura do app instalado.
 * Só entra no APK do site (src/direto). O pacote da Play Store usa a classe vazia de src/loja e sai sem a permissão de instalar.
 */
final class Updater {
    static final String ACTION = "br.com.atlasia.shell.UPDATE_STATUS";
    private static final String BASE = "https://github.com/" + BuildConfig.REPO + "/releases/download/v";
    private static final Pattern VERSION = Pattern.compile("[0-9][0-9A-Za-z.\\-]{1,30}");
    private static final long MAX_BYTES = 80L * 1024 * 1024;
    private static final String PREFS = "atlas_update";
    private static final AtomicBoolean BUSY = new AtomicBoolean();
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static WeakReference<Activity> host = new WeakReference<>(null);
    private static Listener listener;

    interface Listener { void onState(String state, int percent); }

    /** Falha com o código que a tela sabe explicar. */
    private static final class Fail extends Exception {
        private static final long serialVersionUID = 1L;

        Fail(String code) { super(code); }
    }

    private Updater() { }

    static void attach(Activity a, Listener l) { host = new WeakReference<>(a); listener = l; }

    static void detach(Activity a) {
        if (host.get() == a) { host = new WeakReference<>(null); listener = null; }
    }

    private static void tell(String state, int percent) {
        MAIN.post(() -> { if (listener != null) listener.onState(state, percent); });
    }

    static boolean fromStore(Context c) {
        return "com.android.vending".equals(c.getPackageManager().getInstallerPackageName(c.getPackageName()));
    }

    private static boolean allowed(Context c) {
        return Build.VERSION.SDK_INT < 26 || c.getPackageManager().canRequestPackageInstalls();
    }

    /** Abre a tela do Android em que a pessoa libera a instalação por este app (só na primeira vez). */
    static void askPermission(Activity a) {
        if (fromStore(a) || Build.VERSION.SDK_INT < 26) return;
        try {
            a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
        } catch (Exception e) {
            tell("erro", 0);
        }
    }

    static void start(Context context, String version) {
        final Context c = context.getApplicationContext();
        if (fromStore(c) || version == null || !VERSION.matcher(version).matches()) { tell("erro", 0); return; }
        if (!allowed(c)) { tell("permissao", 0); return; }
        if (!BUSY.compareAndSet(false, true)) return;
        new Thread(() -> {
            File f = file(c), dir = f.getParentFile();
            boolean ready = false;
            try {
                if (LocationService.hasTrack(c)) throw new Fail("ocupado");
                tell("baixando", 0);
                if (!dir.isDirectory() && !dir.mkdirs()) throw new Fail("espaco");
                download(BASE + version + "/" + BuildConfig.APK, f);
                tell("conferindo", 100);
                verify(c, f, version);
                prefs(c).edit().clear().putString("ready", version).commit();
                ready = true;
            } catch (Fail e) {
                tell(e.getMessage(), 0);
            } catch (IOException e) {
                tell(dir.getUsableSpace() < 20L * 1024 * 1024 ? "espaco" : "rede", 0);
            } catch (Exception e) {
                tell("erro", 0);
            } finally {
                if (!ready) f.delete();
                BUSY.set(false);
            }
            // A página confere se não há treino em andamento, salva o que falta e só então chama apply.
            if (ready) tell("pronto", 100);
        }).start();
    }

    private static File file(Context c) { return new File(new File(c.getCacheDir(), "atualizacao"), BuildConfig.APK); }

    /** Instala o arquivo já baixado e conferido por start. */
    static void apply(Context context) {
        Context c = context.getApplicationContext();
        String version = prefs(c).getString("ready", null);
        if (fromStore(c) || version == null) { tell("erro", 0); return; }
        commit(c, version, Build.VERSION.SDK_INT >= 31);
    }

    private static void commit(Context c, String version, boolean quiet) {
        if (!BUSY.compareAndSet(false, true)) return;
        new Thread(() -> {
            boolean sent = false;
            try {
                if (LocationService.hasTrack(c)) throw new Fail("ocupado");
                verify(c, file(c), version);
                tell("instalando", 100);
                install(c, file(c), version, quiet); // o resultado chega em UpdateReceiver
                sent = true;
            } catch (Fail e) {
                tell(e.getMessage(), 0);
            } catch (Exception e) {
                tell(c.getCacheDir().getUsableSpace() < 20L * 1024 * 1024 ? "espaco" : "erro", 0);
            } finally {
                if (!sent) clear(c);
                BUSY.set(false);
            }
        }).start();
    }

    private static void clear(Context c) {
        file(c).delete();
        prefs(c).edit().clear().apply();
    }

    private static boolean trusted(URL u) {
        String h = u.getHost();
        return "https".equals(u.getProtocol()) && ("github.com".equals(h) || h.endsWith(".githubusercontent.com"));
    }

    private static void download(String address, File to) throws IOException, Fail {
        URL u = new URL(address);
        for (int hop = 0; hop < 6; hop++) {
            if (!trusted(u)) throw new Fail("arquivo");
            HttpURLConnection h = (HttpURLConnection) u.openConnection();
            try {
                h.setInstanceFollowRedirects(false);
                h.setConnectTimeout(15000);
                h.setReadTimeout(30000);
                int code = h.getResponseCode();
                if (code >= 300 && code < 400) {
                    String next = h.getHeaderField("Location");
                    if (next == null) throw new IOException("sem destino");
                    u = new URL(u, next);
                    continue;
                }
                if (code != 200) throw new IOException("resposta " + code);
                long total = h.getContentLength(), done = 0;
                if (total > MAX_BYTES) throw new Fail("arquivo");
                int last = -1;
                try (InputStream in = h.getInputStream(); OutputStream out = new FileOutputStream(to)) {
                    byte[] buf = new byte[32768];
                    int n;
                    while ((n = in.read(buf)) > 0) {
                        out.write(buf, 0, n);
                        done += n;
                        if (done > MAX_BYTES) throw new Fail("arquivo");
                        int pct = total > 0 ? (int) (done * 100 / total) : 0;
                        if (pct >= last + 4) { last = pct; tell("baixando", pct); }
                    }
                }
                if (total > 0 && done != total) throw new IOException("incompleto");
                return;
            } finally {
                h.disconnect();
            }
        }
        throw new IOException("muitos desvios");
    }

    /** Confere nome, versão e assinatura antes de pedir a instalação. A conferência que vale é a do próprio Android. */
    @SuppressWarnings("deprecation")
    private static void verify(Context c, File f, String version) throws Fail, PackageManager.NameNotFoundException {
        PackageManager pm = c.getPackageManager();
        PackageInfo now = pm.getPackageInfo(c.getPackageName(), PackageManager.GET_SIGNATURES);
        PackageInfo next = pm.getPackageArchiveInfo(f.getPath(), PackageManager.GET_SIGNATURES);
        if (next == null || !c.getPackageName().equals(next.packageName) || !version.equals(next.versionName)
                || next.versionCode <= now.versionCode) throw new Fail("arquivo");
        Signature[] a = now.signatures, b = next.signatures;
        if (a != null && b != null && a.length > 0 && b.length > 0
                && !new HashSet<>(Arrays.asList(a)).equals(new HashSet<>(Arrays.asList(b)))) throw new Fail("arquivo");
    }

    private static void install(Context c, File f, String version, boolean quiet) throws IOException {
        PackageInstaller pi = c.getPackageManager().getPackageInstaller();
        prefs(c).edit().remove("session").apply();
        for (PackageInstaller.SessionInfo s : pi.getMySessions()) {
            try { pi.abandonSession(s.getSessionId()); } catch (Exception ignored) { }
        }
        PackageInstaller.SessionParams p = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        p.setAppPackageName(c.getPackageName());
        p.setSize(f.length());
        if (Build.VERSION.SDK_INT >= 26) p.setInstallReason(PackageManager.INSTALL_REASON_USER);
        if (Build.VERSION.SDK_INT >= 31) p.setRequireUserAction(quiet
                ? PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED : PackageInstaller.SessionParams.USER_ACTION_REQUIRED);
        int id = pi.createSession(p);
        boolean sent = false;
        try (PackageInstaller.Session s = pi.openSession(id)) {
            try (InputStream in = new FileInputStream(f); OutputStream out = s.openWrite("saude.apk", 0, f.length())) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                s.fsync(out);
            }
            prefs(c).edit().putInt("session", id).putString("version", version).putBoolean("quiet", quiet).commit();
            Intent i = new Intent(c, UpdateReceiver.class).setAction(ACTION);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
            s.commit(PendingIntent.getBroadcast(c, id, i, flags).getIntentSender());
            sent = true;
        } finally {
            if (!sent) try { pi.abandonSession(id); } catch (Exception ignored) { }
        }
    }

    private static SharedPreferences prefs(Context c) { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

    /** O Android usa o mesmo código para a janela fechada pela pessoa e para o bloqueio na verificação (Play Protect). O texto separa os dois. */
    private static String aborted(String detail) {
        if (detail == null) return "interrompido";
        if (detail.contains("VERIFICATION")) return "bloqueado";
        return detail.contains("User rejected") ? "cancelado" : "interrompido";
    }

    /** Resposta do Android ao pedido de instalação. */
    static void onStatus(Context c, int session, int status, String detail, Intent ask) {
        if (session != prefs(c).getInt("session", -1)) return; // pedido antigo, já trocado por outro
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Activity a = host.get();
            prefs(c).edit().putBoolean("quiet", false).apply(); // a pessoa vai ver a janela: o que ela decidir vale
            if (ask == null || a == null || a.isFinishing()) { tell("interrompido", 0); return; }
            tell("confirmar", 100);
            try { a.startActivity(ask); } catch (Exception e) { tell("erro", 0); }
            return;
        }
        if (status == PackageInstaller.STATUS_SUCCESS) { tell("feito", 100); return; }
        // Recusada sem mostrar nada: tenta uma vez com a janela do Android, que explica o motivo (ex.: Bloqueador automático).
        SharedPreferences p = prefs(c);
        String version = p.getString("version", null);
        if (p.getBoolean("quiet", false) && version != null && status != PackageInstaller.STATUS_FAILURE_STORAGE) {
            MAIN.postDelayed(() -> commit(c, version, false), 800); // dá tempo de o pedido anterior terminar
            return;
        }
        clear(c);
        tell(status == PackageInstaller.STATUS_FAILURE_ABORTED ? aborted(detail)
                : status == PackageInstaller.STATUS_FAILURE_STORAGE ? "espaco"
                : status == PackageInstaller.STATUS_FAILURE_BLOCKED ? "bloqueado" : "erro", 0);
    }

    /**
     * Depois de atualizar, o Android fecha o app. Se foi a pessoa que pediu por aqui, tenta abrir de novo. Do Android 10 em diante o
     * sistema costuma não deixar um app abrir sozinho; por isso fica também um aviso, que some quando o app abre.
     */
    static void onReplaced(Context c) {
        String v = prefs(c).getString("version", null);
        if (v == null) return;
        clear(c);
        if (!v.equals(BuildConfig.VERSION_NAME)) return;
        ReminderReceiver.updated(c);
        Intent open = c.getPackageManager().getLaunchIntentForPackage(c.getPackageName());
        if (open != null) try { c.startActivity(open); } catch (Exception ignored) { }
    }
}
