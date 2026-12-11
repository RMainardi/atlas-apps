package br.com.atlasia.shell;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Lembretes locais: agenda alarmes inexatos (sem permissão de alarme exato), mostra a notificação
 * e reagenda após reiniciar o aparelho. O conteúdo vem do app e não inclui nomes nem valores.
 */
public class ReminderReceiver extends BroadcastReceiver {
    static final String ACTION = "br.com.atlasia.shell.REMIND";
    static final String CHANNEL = "atlas_lembretes";
    private static final String PREFS = "atlas_reminders";
    private static final int MAX = 60;

    @Override
    public void onReceive(Context context, Intent intent) {
        if (!ACTION.equals(intent.getAction())) return;
        String title = intent.getStringExtra("title");
        String body = intent.getStringExtra("body");
        int id = intent.getIntExtra("id", 0);
        show(context, id, title == null ? "ATLAS" : title, body == null ? "" : body);
    }

    static void reschedule(Context context) {
        schedule(context, context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("list", "[]"));
    }

    static void ensureChannel(Context context) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null && nm.getNotificationChannel(CHANNEL) == null) {
                NotificationChannel ch = new NotificationChannel(CHANNEL, "Lembretes", NotificationManager.IMPORTANCE_DEFAULT);
                ch.setDescription("Lembretes diários e de atendimentos");
                nm.createNotificationChannel(ch);
            }
        }
    }

    @SuppressWarnings("deprecation")
    static void show(Context context, int id, String title, String body) {
        ensureChannel(context);
        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (Build.VERSION.SDK_INT >= 24 && !nm.areNotificationsEnabled()) return;
        Intent open = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
        PendingIntent content = open == null ? null
                : PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(context, CHANNEL)
                : new Notification.Builder(context);
        b.setSmallIcon(R.drawable.ic_stat_atlas)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setVisibility(Notification.VISIBILITY_PRIVATE)
                .setAutoCancel(true);
        if (content != null) b.setContentIntent(content);
        try {
            nm.notify(1000 + id, b.build());
        } catch (SecurityException ignored) {
            // permissão de notificação negada
        }
    }

    private static PendingIntent pending(Context context, int i, String title, String body, int flags) {
        Intent it = new Intent(context, ReminderReceiver.class);
        it.setAction(ACTION);
        it.putExtra("id", i);
        if (title != null) it.putExtra("title", title);
        if (body != null) it.putExtra("body", body);
        return PendingIntent.getBroadcast(context, i, it, flags | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Substitui todos os lembretes do app pela lista recebida (JSON: [{at, title, body}]). */
    static synchronized void schedule(Context context, String json) {
        AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        SharedPreferences p = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        int old = p.getInt("count", 0);
        if (am != null) {
            for (int i = 0; i < Math.max(old, MAX); i++) {
                PendingIntent pi = pending(context, i, null, null, PendingIntent.FLAG_NO_CREATE);
                if (pi != null) {
                    am.cancel(pi);
                    pi.cancel();
                }
            }
        }
        JSONArray keep = new JSONArray();
        int n = 0;
        try {
            JSONArray arr = new JSONArray(json == null ? "[]" : json);
            long now = System.currentTimeMillis();
            for (int i = 0; i < arr.length() && n < MAX; i++) {
                JSONObject o = arr.getJSONObject(i);
                long at = o.getLong("at");
                if (at <= now) continue;
                String title = o.optString("title", "ATLAS");
                String body = o.optString("body", "");
                if (title.length() > 60) title = title.substring(0, 60);
                if (body.length() > 200) body = body.substring(0, 200);
                if (am != null) {
                    am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at,
                            pending(context, n, title, body, PendingIntent.FLAG_UPDATE_CURRENT));
                }
                JSONObject k = new JSONObject();
                k.put("at", at);
                k.put("title", title);
                k.put("body", body);
                keep.put(k);
                n++;
            }
        } catch (Exception ignored) {
            // lista inválida: nenhum lembrete agendado
        }
        p.edit().putInt("count", n).putString("list", keep.toString()).apply();
    }
}
