package br.com.atlasia.shell;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.webkit.JavascriptInterface;

import org.json.JSONException;
import org.json.JSONObject;

/** Parte da ponte com a página que cuida do widget da tela inicial (só no Saúde.ia). */
class WidgetBridge {
    private final Context c;
    /** Referência forte: o Android guarda os ouvintes de preferências só com referência fraca. */
    private final SharedPreferences.OnSharedPreferenceChangeListener lock;

    WidgetBridge(Context context) {
        c = context.getApplicationContext();
        lock = (p, key) -> { // ligou ou desligou a digital: o resumo sai ou volta
            if (!"device_lock".equals(key) || !has()) return;
            if (WeekWidget.locked(c)) WeekWidget.save(c, null);
            WeekWidget.refresh(c);
        };
        if (has()) c.getSharedPreferences("atlas_vault", Context.MODE_PRIVATE).registerOnSharedPreferenceChangeListener(lock);
    }

    private static boolean has() { return "saude".equals(BuildConfig.PRODUCT); }

    @JavascriptInterface
    public boolean supported() { return has(); }

    /** A página só calcula o resumo quando existe um widget. */
    @JavascriptInterface
    public boolean active() { return has() && WeekWidget.ids(c).length > 0; }

    @JavascriptInterface
    public void update(String json) {
        if (!active() || json == null || json.length() > 2000) return;
        try {
            new JSONObject(json);
        } catch (JSONException e) {
            return;
        }
        WeekWidget.save(c, json);
    }

    /** Dados do app apagados: o widget também esquece. */
    @JavascriptInterface
    public void clear() { if (has()) WeekWidget.save(c, null); }

    @JavascriptInterface
    public boolean canPin() {
        AppWidgetManager m = has() && Build.VERSION.SDK_INT >= 26 ? c.getSystemService(AppWidgetManager.class) : null;
        return m != null && m.isRequestPinAppWidgetSupported();
    }

    /** O Android mostra o widget e pergunta antes de colocar na tela inicial. */
    @JavascriptInterface
    public boolean pin() {
        return canPin() && c.getSystemService(AppWidgetManager.class).requestPinAppWidget(new ComponentName(c, WeekWidget.class), null, null);
    }
}
