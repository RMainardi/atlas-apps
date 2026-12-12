package br.com.atlasia.shell;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.IBinder;
import android.os.Looper;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Locale;

/**
 * Grava a atividade (saúde.ia) em primeiro plano, com a tela desligada.
 * Os pontos ficam só no aparelho: em memória e em um arquivo privado do app,
 * para não perder o trajeto se o sistema fechar o app no meio da atividade.
 */
public class LocationService extends Service implements LocationListener {
    static final String ACTION_STOP = "br.com.atlasia.shell.GPS_STOP";
    static final String EXTRA_TITLE = "title";
    private static final String CHANNEL = "atlas_gps";
    private static final String FILE = "gps-track.csv";
    private static final int NOTIFICATION_ID = 71;
    private static final ArrayList<double[]> POINTS = new ArrayList<>();
    static volatile boolean running;
    private LocationManager lm;

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            stopSelf();
            return START_NOT_STICKY;
        }
        String title = intent != null && intent.getStringExtra(EXTRA_TITLE) != null ? intent.getStringExtra(EXTRA_TITLE) : "Gravando atividade";
        Notification n = buildNotification(title);
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIFICATION_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);
        else startForeground(NOTIFICATION_ID, n);
        synchronized (POINTS) { if (POINTS.isEmpty()) loadFile(this); }
        if (!running) {
            lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
            try {
                if (lm != null) lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, this, Looper.getMainLooper());
                running = true;
            } catch (SecurityException e) {
                stopSelf();
            }
        }
        return START_STICKY;
    }

    private Notification buildNotification(String title) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null && nm.getNotificationChannel(CHANNEL) == null) {
                nm.createNotificationChannel(new NotificationChannel(CHANNEL, "Gravação de atividade", NotificationManager.IMPORTANCE_LOW));
            }
        }
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 7, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CHANNEL) : new Notification.Builder(this);
        return b.setSmallIcon(R.drawable.ic_stat_atlas)
                .setContentTitle(title)
                .setContentText("Toque para ver distância e ritmo.")
                .setContentIntent(pi)
                .setOngoing(true)
                .build();
    }

    @Override
    public void onLocationChanged(Location l) {
        double[] p = {l.getLatitude(), l.getLongitude(), (double) l.getTime(), l.hasAltitude() ? l.getAltitude() : 0, l.hasAccuracy() ? l.getAccuracy() : 0};
        synchronized (POINTS) { POINTS.add(p); }
        try (FileOutputStream out = openFileOutput(FILE, Context.MODE_APPEND)) {
            out.write(line(p).getBytes("UTF-8"));
        } catch (IOException ignored) { }
        MainActivity.onGpsFix();
    }

    @Override public void onStatusChanged(String provider, int status, Bundle extras) { }
    @Override public void onProviderEnabled(String provider) { }
    @Override public void onProviderDisabled(String provider) { }

    @Override
    public void onDestroy() {
        if (lm != null) lm.removeUpdates(this);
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

    static boolean hasTrack(Context c) {
        synchronized (POINTS) { return running || !POINTS.isEmpty() || new File(c.getFilesDir(), FILE).exists(); }
    }

    static void clear(Context c) {
        synchronized (POINTS) { POINTS.clear(); }
        new File(c.getFilesDir(), FILE).delete();
    }
}
