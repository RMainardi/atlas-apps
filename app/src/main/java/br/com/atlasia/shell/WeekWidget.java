package br.com.atlasia.shell;

import android.app.AlarmManager;
import android.app.KeyguardManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.util.SizeF;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Widget do Saúde.ia na tela inicial: tempo de atividade da semana, de segunda a domingo como no Início, próximo treino do plano e botão Gravar.
 * Fica à vista de quem pega o celular: a página só manda tempo, quantidade e o nome do treino, e quem pede digital ou PIN
 * para abrir o app não vê nem isso. Não consulta nada sozinho: muda quando o app salva algo e na virada do dia, sem acordar o celular.
 */
public class WeekWidget extends AppWidgetProvider {
    private static final String PREFS = "widget_semana", DATA = "dados", FONT = "letra", DAY = "br.com.atlasia.shell.WIDGET_DIA";

    static int[] ids(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        return m == null ? new int[0] : m.getAppWidgetIds(new ComponentName(c, WeekWidget.class));
    }

    static boolean locked(Context c) {
        KeyguardManager km = (KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE);
        return c.getSharedPreferences("atlas_vault", Context.MODE_PRIVATE).getBoolean("device_lock", false) && km != null && km.isDeviceSecure();
    }

    /** Resumo novo vindo da página, ou null para apagar. Sem mudança, não faz nada. */
    static synchronized void save(Context c, String json) {
        String next = json == null || locked(c) ? null : json;
        android.content.SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String old = p.getString(DATA, null);
        if (next == null ? old == null : next.equals(old)) {
            // mesma semana, mas a pessoa mudou o tamanho da letra: o que cabe também muda
            if (p.getFloat(FONT, 1f) != font(c)) refresh(c);
            return;
        }
        if (next == null) p.edit().remove(DATA).apply();
        else p.edit().putString(DATA, next).apply();
        refresh(c);
    }

    private static float font(Context c) { return Math.max(1f, c.getResources().getConfiguration().fontScale); }

    static void refresh(Context c) {
        c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putFloat(FONT, font(c)).apply();
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        for (int id : ids(c)) m.updateAppWidget(id, views(c, m.getAppWidgetOptions(id)));
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        for (int id : ids) m.updateAppWidget(id, views(c, m.getAppWidgetOptions(id)));
        midnight(c, true);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager m, int id, Bundle options) {
        m.updateAppWidget(id, views(c, options));
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (DAY.equals(i.getAction())) {
            refresh(c);
            midnight(c, ids(c).length > 0);
            return;
        }
        super.onReceive(c, i);
    }

    /** Último widget retirado: o resumo não fica guardado à toa. */
    @Override
    public void onDisabled(Context c) {
        c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().clear().apply();
        midnight(c, false);
    }

    /** Na virada do dia a semana e o "hoje" mudam. RTC, sem WAKEUP: espera o celular ser usado. */
    private static void midnight(Context c, boolean on) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        PendingIntent pi = PendingIntent.getBroadcast(c, 0, new Intent(c, WeekWidget.class).setAction(DAY),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        am.cancel(pi);
        if (!on) return;
        Calendar t = Calendar.getInstance();
        t.add(Calendar.DAY_OF_MONTH, 1);
        t.set(Calendar.HOUR_OF_DAY, 0);
        t.set(Calendar.MINUTE, 1);
        am.set(AlarmManager.RTC, t.getTimeInMillis(), pi);
    }

    // ---------- desenho ----------
    private static RemoteViews views(Context c, Bundle o) {
        Text t = text(c);
        if (Build.VERSION.SDK_INT >= 31) { // o Android escolhe o maior que couber, inclusive ao girar o celular
            Map<SizeF, RemoteViews> m = new HashMap<>();
            for (int width : new int[]{110, 230})
                for (int height : new int[]{40, 66, 84, 110, 140, 170, 210}) m.put(new SizeF(width, height), draw(c, t, width, height));
            return new RemoteViews(m);
        }
        int w = o == null ? 0 : o.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH), h = o == null ? 0 : o.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT);
        return draw(c, t, w == 0 ? 230 : w, h == 0 ? 100 : h);
    }

    /** Largo: texto ao lado do botão. Estreito e alto: texto em cima. Estreito e baixo: só o botão. As linhas entram conforme cabem, na ordem de importância. */
    private static RemoteViews draw(Context c, Text t, int w, int h) {
        boolean wide = w >= 230, data = t.big != null;
        float room = (wide ? h - 12 : h - 72) / font(c); // altura para o texto: 31 do tempo, 17 de cada linha e 16 do rótulo
        boolean block = !wide && room >= 31;
        RemoteViews v = new RemoteViews(c.getPackageName(), block ? R.layout.widget_bloco : R.layout.widget_linha);
        boolean time = data && (wide || block), line = data ? time && room >= 48 : wide || block, title = time && room >= 65;
        v.setViewVisibility(R.id.w_rotulo, title ? View.VISIBLE : View.GONE);
        v.setViewVisibility(R.id.w_tempo, time ? View.VISIBLE : View.GONE);
        v.setTextViewText(R.id.w_tempo, data ? t.big : "");
        v.setContentDescription(R.id.w_tempo, data ? "Nesta semana: " + t.spoken : "");
        v.setViewVisibility(R.id.w_linha, line ? View.VISIBLE : View.GONE);
        v.setTextViewText(R.id.w_linha, !data ? t.note : title && t.next != null ? t.next : t.count);
        v.setInt(R.id.w_linha, "setMaxLines", (data ? room >= 82 : room >= 34) ? 2 : 1);
        v.setOnClickPendingIntent(android.R.id.background, open(c, null));
        v.setOnClickPendingIntent(R.id.w_gravar, open(c, "gravar"));
        return v;
    }

    private static PendingIntent open(Context c, String hash) {
        Intent i = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (hash == null) i.setAction(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        else i.setAction(Intent.ACTION_VIEW).putExtra("atlas.hash", hash);
        return PendingIntent.getActivity(c, 0, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    // ---------- textos ----------
    private static final class Text { String big, spoken, count, next, note; }

    private static String day(int plus) {
        Calendar t = Calendar.getInstance();
        t.add(Calendar.DAY_OF_MONTH, plus);
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(t.getTime());
    }

    private static Text text(Context c) {
        Text t = new Text();
        String raw = locked(c) ? null : c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(DATA, null);
        t.note = locked(c) ? "Sua semana aparece dentro do app" : "Abra o app para ver sua semana aqui";
        if (raw == null) return t;
        try {
            JSONObject o = new JSONObject(raw);
            JSONArray days = o.getJSONArray("dias");
            int monday = (Calendar.getInstance().get(Calendar.DAY_OF_WEEK) + 5) % 7; // dias desde a segunda
            String from = day(-monday), to = day(0);
            long sec = 0;
            int min = 0, n = 0;
            for (int i = 0; i < days.length(); i++) {
                JSONObject d = days.getJSONObject(i);
                String at = d.getString("d");
                if (at.compareTo(from) < 0 || at.compareTo(to) > 0) continue;
                sec += d.getLong("s");
                min += d.getInt("m");
                n += d.getInt("n");
            }
            min += Math.round(sec / 60f); // a mesma conta do Início
            int hours = min / 60, rest = min % 60;
            t.count = n == 0 ? "Nenhuma atividade ainda" : n == 1 ? "1 atividade" : n + " atividades";
            t.spoken = (hours > 0 ? hours + (hours == 1 ? " hora e " : " horas e ") : "") + rest + (rest == 1 ? " minuto" : " minutos");
            t.big = hours > 0 ? hours + " h " + rest + " min" : min + " min";
            JSONObject p = o.optJSONObject("prox");
            if (p != null) t.next = when(p.getString("d"), to) + ": " + p.getString("n");
        } catch (JSONException e) {
            t.big = null;
        }
        return t;
    }

    private static String when(String date, String today) {
        if (date.equals(today)) return "Hoje";
        if (date.equals(day(1))) return "Amanhã";
        if (date.compareTo(today) < 0 || date.length() != 10) return "Próximo";
        return date.substring(8) + "/" + date.substring(5, 7);
    }
}
