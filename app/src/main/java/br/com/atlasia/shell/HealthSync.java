package br.com.atlasia.shell;

import android.annotation.TargetApi;
import android.content.Context;
import android.content.pm.PackageManager;
import android.health.connect.AggregateRecordsRequest;
import android.health.connect.AggregateRecordsResponse;
import android.health.connect.HealthConnectException;
import android.health.connect.HealthConnectManager;
import android.health.connect.ReadRecordsRequestUsingFilters;
import android.health.connect.ReadRecordsResponse;
import android.health.connect.TimeInstantRangeFilter;
import android.health.connect.datatypes.AggregationType;
import android.health.connect.datatypes.DataOrigin;
import android.health.connect.datatypes.DistanceRecord;
import android.health.connect.datatypes.ExerciseSessionRecord;
import android.health.connect.datatypes.HeartRateRecord;
import android.health.connect.datatypes.units.Length;
import android.os.Build;
import android.os.OutcomeReceiver;

import org.json.JSONArray;
import org.json.JSONObject;

import java.time.Instant;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/**
 * Lê do Health Connect, no próprio aparelho, os treinos que o app do relógio (Garmin, Samsung e outros) deixou lá.
 * Só leitura, só com a permissão da pessoa e só com o app aberto. Nada é enviado. Android 14 ou mais novo.
 */
@TargetApi(34)
final class HealthSync {
    static final String[] PERMISSIONS = {
            "android.permission.health.READ_EXERCISE",
            "android.permission.health.READ_DISTANCE",
            "android.permission.health.READ_HEART_RATE"};
    private static final int MAX_SESSIONS = 100;

    interface Done { void onResult(String json); }

    private interface Call<T> { void run(OutcomeReceiver<T, HealthConnectException> out); }

    private HealthSync() { }

    static boolean supported(Context c) {
        return Build.VERSION.SDK_INT >= 34 && c.getSystemService(HealthConnectManager.class) != null;
    }

    /** O treino é o mínimo; distância e batimentos a pessoa pode negar. */
    static boolean granted(Context c) {
        return c.checkSelfPermission(PERMISSIONS[0]) == PackageManager.PERMISSION_GRANTED;
    }

    static void read(Context context, long fromMs, Done done) {
        final Context c = context.getApplicationContext();
        new Thread(() -> {
            String out;
            try {
                out = new JSONObject().put("ok", true).put("list", sessions(c, fromMs)).toString();
            } catch (Exception e) {
                out = "{\"ok\":false}";
            }
            done.onResult(out);
        }, "health-sync").start();
    }

    private static JSONArray sessions(Context c, long fromMs) throws Exception {
        HealthConnectManager hc = c.getSystemService(HealthConnectManager.class);
        TimeInstantRangeFilter when = new TimeInstantRangeFilter.Builder()
                .setStartTime(Instant.ofEpochMilli(fromMs)).setEndTime(Instant.now()).build();
        ReadRecordsResponse<ExerciseSessionRecord> r = await(o -> hc.readRecords(
                new ReadRecordsRequestUsingFilters.Builder<>(ExerciseSessionRecord.class)
                        .setTimeRangeFilter(when).setAscending(false).setPageSize(MAX_SESSIONS).build(), Runnable::run, o));
        boolean dist = c.checkSelfPermission(PERMISSIONS[1]) == PackageManager.PERMISSION_GRANTED;
        boolean heart = c.checkSelfPermission(PERMISSIONS[2]) == PackageManager.PERMISSION_GRANTED;
        JSONArray list = new JSONArray();
        for (ExerciseSessionRecord s : r.getRecords()) {
            DataOrigin from = s.getMetadata().getDataOrigin();
            String pkg = from.getPackageName();
            if (pkg == null || pkg.equals(c.getPackageName()) || !s.getEndTime().isAfter(s.getStartTime())) continue;
            TimeInstantRangeFilter span = new TimeInstantRangeFilter.Builder()
                    .setStartTime(s.getStartTime()).setEndTime(s.getEndTime()).build();
            JSONObject o = new JSONObject()
                    .put("id", s.getMetadata().getId()).put("pkg", pkg).put("app", label(c, pkg))
                    .put("type", s.getExerciseType()).put("title", s.getTitle() == null ? "" : s.getTitle().toString())
                    .put("start", s.getStartTime().toEpochMilli()).put("end", s.getEndTime().toEpochMilli())
                    .put("off", s.getStartZoneOffset() == null ? JSONObject.NULL : s.getStartZoneOffset().getTotalSeconds());
            Long moving = total(hc, span, from, ExerciseSessionRecord.EXERCISE_DURATION_TOTAL);
            if (moving != null) o.put("moving", moving);
            if (dist) {
                Length d = total(hc, span, from, DistanceRecord.DISTANCE_TOTAL);
                if (d != null) o.put("dist", d.getInMeters());
            }
            if (heart) {
                Long avg = total(hc, span, from, HeartRateRecord.BPM_AVG), max = total(hc, span, from, HeartRateRecord.BPM_MAX);
                if (avg != null && max != null) o.put("avg", avg).put("max", max);
            }
            list.put(o);
        }
        return list;
    }

    /** Um dado que falta (ou que o app do relógio não envia) não derruba o treino. */
    private static <T> T total(HealthConnectManager hc, TimeInstantRangeFilter span, DataOrigin from, AggregationType<T> type) {
        try {
            AggregateRecordsResponse<T> a = await(o -> hc.aggregate(new AggregateRecordsRequest.Builder<T>(span)
                    .addAggregationType(type).addDataOriginsFilter(from).build(), Runnable::run, o));
            return a.get(type);
        } catch (Exception e) {
            return null;
        }
    }

    private static <T> T await(Call<T> call) throws Exception {
        CompletableFuture<T> f = new CompletableFuture<>();
        call.run(new OutcomeReceiver<T, HealthConnectException>() {
            @Override public void onResult(T value) { f.complete(value); }
            @Override public void onError(HealthConnectException e) { f.completeExceptionally(e); }
        });
        return f.get(20, TimeUnit.SECONDS);
    }

    private static String label(Context c, String pkg) {
        try {
            PackageManager pm = c.getPackageManager();
            return pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString();
        } catch (PackageManager.NameNotFoundException e) {
            return "";
        }
    }
}
