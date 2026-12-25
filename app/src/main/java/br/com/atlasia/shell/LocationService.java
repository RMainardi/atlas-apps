package br.com.atlasia.shell;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Locale;

/**
 * Grava a atividade (Saúde.ia) em primeiro plano, com a tela desligada.
 * Os pontos ficam só no aparelho: em memória e em um arquivo privado do app,
 * para não perder o trajeto se o sistema fechar o app no meio da atividade.
 */
public class LocationService extends Service implements LocationListener {
    static final String ACTION_STOP = "br.com.atlasia.shell.GPS_STOP";
    static final String ACTION_PAUSE = "br.com.atlasia.shell.GPS_PAUSE";
    static final String EXTRA_TITLE = "title";
    private static final String CHANNEL = "atlas_gps";
    private static final String FILE = "gps-track.csv";
    private static final int NOTIFICATION_ID = 71;
    private static final ArrayList<double[]> POINTS = new ArrayList<>();
    static volatile boolean running;
    /** Trajeto apagado: ignora leituras que cheguem até o serviço parar (protegido por POINTS). */
    private static boolean discarded;
    private static final long MAX_WAKE_MS = 12 * 60 * 60 * 1000L;
    private static String title = "Gravando atividade";
    private static String text = "Toque para ver distância e ritmo.";
    private static boolean paused;
    /** Passos por minuto: lê o sensor de movimento só durante a gravação e só se a página pedir. Nada é guardado aqui. */
    private static final CadenceMeter CADENCE = new CadenceMeter();
    private static LocationService current;
    private static boolean sensing;
    private static final SensorEventListener STEPS = new SensorEventListener() {
        @Override
        public void onSensorChanged(SensorEvent e) {
            synchronized (CADENCE) { CADENCE.add(e.timestamp, e.values[0], e.values[1], e.values[2]); }
        }
        @Override public void onAccuracyChanged(Sensor s, int accuracy) { }
    };
    private LocationManager lm;
    private PowerManager.WakeLock wake;
    private final Handler clock = new Handler(Looper.getMainLooper());
    /** Relógio do treino: sem ele, com a tela apagada e o GPS sem sinal, os avisos de etapa atrasariam. */
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            MainActivity.onGpsTick();
            clock.postDelayed(this, 1000L);
        }
    };

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (intent != null && ACTION_PAUSE.equals(intent.getAction())) {
            if (MainActivity.hasScreen()) MainActivity.onGpsPause();
            else refresh(this);
            return START_STICKY;
        }
        if (!running) {
            text = "Toque para ver distância e ritmo.";
            paused = false;
        }
        title = intent != null && intent.getStringExtra(EXTRA_TITLE) != null ? intent.getStringExtra(EXTRA_TITLE) : "Gravando atividade";
        Notification n = buildNotification(this);
        try {
            if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIFICATION_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);
            else startForeground(NOTIFICATION_ID, n);
        } catch (RuntimeException e) { // Android 12+: recriado em segundo plano ou sem a permissão de localização
            if (running) return START_STICKY;
            stopSelf();
            return START_NOT_STICKY;
        }
        synchronized (POINTS) {
            discarded = false;
            if (POINTS.isEmpty()) loadFile(this);
        }
        if (!running) {
            lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
            try {
                if (lm != null) lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, this, Looper.getMainLooper());
                running = true;
                current = this;
                PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
                if (pm != null) {
                    wake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "saude:gravacao");
                    wake.setReferenceCounted(false);
                    wake.acquire(MAX_WAKE_MS);
                }
                clock.postDelayed(tick, 1000L);
            } catch (SecurityException | IllegalArgumentException e) { // sem permissão ou aparelho sem GPS
                stopSelf();
                return START_NOT_STICKY;
            }
        }
        return START_STICKY;
    }

    /** Distância, tempo e ritmo na notificação, visíveis com a tela bloqueada. */
    static void note(Context c, String newTitle, String newText, boolean isPaused) {
        if (!running) return;
        title = newTitle;
        text = newText;
        paused = isPaused;
        refresh(c);
    }

    /** Refaz a notificação. Com o app fechado, quem calcula a distância e pausa não está rodando: o texto diz isso e o botão sai. */
    static void refresh(Context c) {
        if (!running) return;
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) nm.notify(NOTIFICATION_ID, buildNotification(c));
    }

    private static Notification buildNotification(Context c) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null && nm.getNotificationChannel(CHANNEL) == null) {
                nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Gravação de atividade", NotificationManager.IMPORTANCE_LOW));
            }
        }
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(c, 7, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, CHANNEL) : new Notification.Builder(c);
        PendingIntent pause = PendingIntent.getService(c, 8, new Intent(c, LocationService.class).setAction(ACTION_PAUSE), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        boolean screen = MainActivity.hasScreen();
        if (screen) b.addAction(new Notification.Action.Builder(null, paused ? "Continuar" : "Pausar", pause).build());
        return b.setSmallIcon(R.drawable.ic_stat_atlas)
                .setContentTitle(title)
                .setContentText(screen ? text : paused ? "Em pausa, com o app fechado. Toque para voltar." : "O trajeto continua sendo gravado. Toque para voltar ao app.")
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setOnlyAlertOnce(true)
                .setShowWhen(false)
                .setContentIntent(pi)
                .setOngoing(true)
                .build();
    }

    @Override
    public void onLocationChanged(Location l) {
        double[] p = {l.getLatitude(), l.getLongitude(), (double) l.getTime(), l.hasAltitude() ? l.getAltitude() : 0, l.hasAccuracy() ? l.getAccuracy() : 0};
        synchronized (POINTS) {
            if (discarded) return;
            POINTS.add(p);
            try (FileOutputStream out = openFileOutput(FILE, Context.MODE_APPEND)) {
                out.write(line(p).getBytes("UTF-8"));
            } catch (IOException ignored) { }
        }
        MainActivity.onGpsFix();
    }

    @Override public void onStatusChanged(String provider, int status, Bundle extras) { }
    @Override public void onProviderEnabled(String provider) { }
    @Override public void onProviderDisabled(String provider) { }

    @Override
    public void onDestroy() {
        if (lm != null) lm.removeUpdates(this);
        cadenceOff();
        current = null;
        clock.removeCallbacks(tick);
        if (wake != null && wake.isHeld()) wake.release();
        running = false;
        super.onDestroy();
    }

    private static String line(double[] p) {
        return String.format(Locale.US, "%.7f,%.7f,%d,%.1f,%.1f\n", p[0], p[1], (long) p[2], p[3], p[4]);
    }

    private static void loadFile(Context c) {
        File f = new File(c.getFilesDir(), FILE);
        if (!f.exists()) return;
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            String s;
            while ((s = r.readLine()) != null) {
                String[] v = s.split(",");
                if (v.length < 5) continue;
                try {
                    POINTS.add(new double[]{Double.parseDouble(v[0]), Double.parseDouble(v[1]), Double.parseDouble(v[2]), Double.parseDouble(v[3]), Double.parseDouble(v[4])});
                } catch (NumberFormatException ignored) { }
            }
        } catch (IOException ignored) { }
    }

    /** Pontos a partir do índice informado, em JSON: [[lat,lon,tempo,alt,precisão],...] */
    static String pointsFrom(Context c, int from) {
        StringBuilder sb = new StringBuilder("[");
        synchronized (POINTS) {
            if (POINTS.isEmpty()) loadFile(c);
            for (int i = Math.max(0, from); i < POINTS.size(); i++) {
                double[] p = POINTS.get(i);
                if (sb.length() > 1) sb.append(',');
                sb.append(String.format(Locale.US, "[%.7f,%.7f,%d,%.1f,%.1f]", p[0], p[1], (long) p[2], p[3], p[4]));
            }
        }
        return sb.append(']').toString();
    }

    /** Passos por minuto agora: 0 sem movimento regular, -1 sem sensor ou fora da gravação. Liga o sensor na primeira chamada. */
    static int cadence() {
        LocationService s = current;
        if (s == null || !running) return -1;
        synchronized (CADENCE) {
            if (!sensing) {
                SensorManager sm = (SensorManager) s.getSystemService(Context.SENSOR_SERVICE);
                Sensor acc = sm == null ? null : sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
                CADENCE.reset();
                sensing = acc != null && sm.registerListener(STEPS, acc, 20000, 1000000, new Handler(Looper.getMainLooper()));
                return sensing ? 0 : -1;
            }
            return CADENCE.spm();
        }
    }

    private void cadenceOff() {
        synchronized (CADENCE) {
            if (!sensing) return;
            SensorManager sm = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
            if (sm != null) sm.unregisterListener(STEPS);
            sensing = false;
            CADENCE.reset();
        }
    }

    static boolean hasTrack(Context c) {
        synchronized (POINTS) { return running || !POINTS.isEmpty() || new File(c.getFilesDir(), FILE).exists(); }
    }

    static void clear(Context c) {
        synchronized (POINTS) {
            discarded = true;
            POINTS.clear();
            new File(c.getFilesDir(), FILE).delete();
        }
    }
}
