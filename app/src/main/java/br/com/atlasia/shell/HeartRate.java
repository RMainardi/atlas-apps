package br.com.atlasia.shell;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattDescriptor;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Context;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;

import java.util.Collections;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * Cinta cardíaca Bluetooth (perfil padrão Heart Rate, serviço 0x180D, característica 0x2A37).
 * Lê só a frequência cardíaca, guarda só o último valor em memória e não envia nada para fora do aparelho.
 */
final class HeartRate {
    interface Listener { void onEvent(String js); }

    static final UUID SERVICE = UUID.fromString("0000180d-0000-1000-8000-00805f9b34fb");
    static final UUID MEASUREMENT = UUID.fromString("00002a37-0000-1000-8000-00805f9b34fb");
    static final UUID CCCD = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");
    private static final long SCAN_MS = 12000;

    private static volatile int bpm = 0;
    private static volatile long at = 0;
    private static volatile String state = "idle";
    private static volatile String name = "";
    private static BluetoothGatt gatt;
    private static ScanCallback scanCb;
    private static volatile int scanToken = 0;
    private static Listener listener;
    private static final Handler main = new Handler(Looper.getMainLooper());

    private HeartRate() { }

    static void setListener(Listener l) { listener = l; }

    private static void emit(String js) {
        Listener l = listener;
        if (l != null) main.post(() -> l.onEvent(js));
    }

    static String esc(String s) {
        if (s == null) return "";
        StringBuilder b = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 0x20 || c == '<' || c == '>' || c == '&' || c == ' ' || c == ' ') b.append(String.format("\\u%04x", (int) c));
            else b.append(c);
        }
        return b.toString();
    }

    private static BluetoothAdapter adapter(Context c) {
        BluetoothManager m = (BluetoothManager) c.getSystemService(Context.BLUETOOTH_SERVICE);
        return m == null ? null : m.getAdapter();
    }

    static boolean supported(Context c) {
        return c.getPackageManager().hasSystemFeature("android.hardware.bluetooth_le") && adapter(c) != null;
    }

    static boolean enabled(Context c) {
        BluetoothAdapter a = adapter(c);
        return a != null && a.isEnabled();
    }

    static String json(Context c) {
        long age = at == 0 ? -1 : System.currentTimeMillis() - at;
        return "{\"state\":\"" + state + "\",\"name\":\"" + esc(name) + "\",\"bpm\":" + bpm + ",\"age\":" + age + ",\"on\":" + enabled(c) + "}";
    }

    /** Valor da medida conforme a especificação Heart Rate Measurement: bit 0 das flags indica 8 ou 16 bits. */
    static int parse(byte[] v) {
        if (v == null || v.length < 2) return 0;
        int flags = v[0] & 0xff;
        if ((flags & 1) == 0) return v[1] & 0xff;
        if (v.length < 3) return 0;
        return (v[1] & 0xff) | ((v[2] & 0xff) << 8);
    }

    @SuppressLint("MissingPermission")
    static boolean scan(Context c) {
        BluetoothAdapter a = adapter(c);
        if (a == null || !a.isEnabled()) return false;
        BluetoothLeScanner sc = a.getBluetoothLeScanner();
        if (sc == null) return false;
        stopScan(c);
        final Set<String> seen = Collections.synchronizedSet(new HashSet<>());
        scanCb = new ScanCallback() {
            @Override
            public void onScanResult(int type, ScanResult r) {
                BluetoothDevice d = r.getDevice();
                if (d == null || !seen.add(d.getAddress())) return;
                String n = null;
                try { n = d.getName(); } catch (SecurityException ignored) { }
                if (n == null && r.getScanRecord() != null) n = r.getScanRecord().getDeviceName();
                emit("window.atlasShell&&atlasShell.onHrDevice&&atlasShell.onHrDevice({\"id\":\"" + esc(d.getAddress()) + "\",\"name\":\"" + esc(n == null ? "Cinta cardíaca" : n) + "\"})");
            }

            @Override
            public void onScanFailed(int code) {
                state = "idle";
                emit("window.atlasShell&&atlasShell.onHrState&&atlasShell.onHrState('scan-failed')");
            }
        };
        ScanFilter f = new ScanFilter.Builder().setServiceUuid(new ParcelUuid(SERVICE)).build();
        ScanSettings st = new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build();
        try {
            sc.startScan(Collections.singletonList(f), st, scanCb);
        } catch (SecurityException e) {
            return false;
        }
        state = "scanning";
        final int token = ++scanToken;
        main.postDelayed(() -> {
            if (token == scanToken && "scanning".equals(state)) {
                stopScan(c);
                state = "idle";
                emit("window.atlasShell&&atlasShell.onHrState&&atlasShell.onHrState('scan-end')");
            }
        }, SCAN_MS);
        return true;
    }

    @SuppressLint("MissingPermission")
    static void stopScan(Context c) {
        BluetoothAdapter a = adapter(c);
        if (scanCb != null && a != null && a.getBluetoothLeScanner() != null) {
            try { a.getBluetoothLeScanner().stopScan(scanCb); } catch (SecurityException | IllegalStateException ignored) { }
        }
        scanCb = null;
    }

    @SuppressLint("MissingPermission")
    static boolean connect(Context c, String address) {
        BluetoothAdapter a = adapter(c);
        if (a == null || !a.isEnabled() || address == null || !BluetoothAdapter.checkBluetoothAddress(address)) return false;
        stopScan(c);
        disconnect();
        BluetoothDevice d = a.getRemoteDevice(address);
        try { name = d.getName() == null ? "Cinta cardíaca" : d.getName(); } catch (SecurityException e) { name = "Cinta cardíaca"; }
        state = "connecting";
        try {
            gatt = Build.VERSION.SDK_INT >= 23
                    ? d.connectGatt(c.getApplicationContext(), true, callback, BluetoothDevice.TRANSPORT_LE)
                    : d.connectGatt(c.getApplicationContext(), true, callback);
        } catch (SecurityException e) {
            state = "idle";
            return false;
        }
        return gatt != null;
    }

    @SuppressLint("MissingPermission")
    static void disconnect() {
        BluetoothGatt g = gatt;
        gatt = null;
        if (g != null) {
            try { g.disconnect(); g.close(); } catch (SecurityException ignored) { }
        }
        state = "idle";
        bpm = 0;
        at = 0;
    }

    private static void handle(BluetoothGattCharacteristic ch, byte[] value) {
        if (!MEASUREMENT.equals(ch.getUuid())) return;
        int v = parse(value);
        if (v <= 0 || v > 250) return;
        bpm = v;
        at = System.currentTimeMillis();
        state = "connected";
        emit("window.atlasShell&&atlasShell.onHr&&atlasShell.onHr(" + v + ")");
    }

    private static final BluetoothGattCallback callback = new BluetoothGattCallback() {
        @SuppressLint("MissingPermission")
        @Override
        public void onConnectionStateChange(BluetoothGatt g, int status, int newState) {
            if (newState == BluetoothProfile.STATE_CONNECTED) {
                state = "connecting";
                try { g.discoverServices(); } catch (SecurityException ignored) { }
            } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                // autoConnect=true: o Android tenta reconectar sozinho quando a cinta volta ao alcance.
                if (gatt != null) state = "lost";
                emit("window.atlasShell&&atlasShell.onHrState&&atlasShell.onHrState('" + state + "')");
            }
        }

        @SuppressLint("MissingPermission")
        @Override
        @SuppressWarnings("deprecation")
        public void onServicesDiscovered(BluetoothGatt g, int status) {
            BluetoothGattService s = g.getService(SERVICE);
            BluetoothGattCharacteristic ch = s == null ? null : s.getCharacteristic(MEASUREMENT);
            if (ch == null) {
                state = "unsupported";
                emit("window.atlasShell&&atlasShell.onHrState&&atlasShell.onHrState('unsupported')");
                return;
            }
            try {
                g.setCharacteristicNotification(ch, true);
                BluetoothGattDescriptor d = ch.getDescriptor(CCCD);
                if (d != null) {
                    if (Build.VERSION.SDK_INT >= 33) g.writeDescriptor(d, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
                    else { d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE); g.writeDescriptor(d); }
                }
            } catch (SecurityException ignored) { }
            state = "connected";
            emit("window.atlasShell&&atlasShell.onHrState&&atlasShell.onHrState('connected')");
        }

        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic ch, byte[] value) {
            handle(ch, value);
        }

        @Override
        @SuppressWarnings("deprecation")
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic ch) {
            // Android 13+ chama a versão com o valor; aqui só nos anteriores, para não contar duas vezes.
            if (Build.VERSION.SDK_INT < 33) handle(ch, ch.getValue());
        }
    };
}
