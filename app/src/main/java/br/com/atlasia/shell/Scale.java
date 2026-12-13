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
import android.bluetooth.le.ScanRecord;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Context;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import android.util.SparseArray;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Balança Bluetooth: lê os anúncios Bluetooth (dados do fabricante e de serviço) e, se pedido, explora a conexão GATT
 * (serviços, leituras e notificações). Não grava nada na balança e não envia nada para fora do aparelho.
 */
final class Scale {
    static final UUID CCCD = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");
    private static final long SCAN_MAX_MS = 90000;
    private static final Handler main = new Handler(Looper.getMainLooper());
    private static HeartRate.Listener listener;
    private static ScanCallback scanCb;
    private static String only = null;
    private static final Map<String, String> lastPayload = new HashMap<>();
    private static final Map<String, Long> lastEmit = new HashMap<>();
    private static BluetoothGatt gatt;
    private static final ArrayDeque<Runnable> queue = new ArrayDeque<>();
    private static boolean busy = false;
    private static int scanToken = 0;

    private Scale() { }

    static void setListener(HeartRate.Listener l) { listener = l; }

    private static void emit(String js) {
        HeartRate.Listener l = listener;
        if (l != null) main.post(() -> l.onEvent(js));
    }

    static String hex(byte[] b) {
        if (b == null) return "";
        StringBuilder s = new StringBuilder(b.length * 2);
        for (byte x : b) s.append(String.format("%02x", x & 0xff));
        return s.toString();
    }

    private static BluetoothAdapter adapter(Context c) {
        BluetoothManager m = (BluetoothManager) c.getSystemService(Context.BLUETOOTH_SERVICE);
        return m == null ? null : m.getAdapter();
    }

    /** Procura anúncios. Com filtro de endereço, entrega só os daquela balança. */
    @SuppressLint("MissingPermission")
    static boolean scan(Context c, String address) {
        BluetoothAdapter a = adapter(c);
        if (a == null || !a.isEnabled()) return false;
        BluetoothLeScanner sc = a.getBluetoothLeScanner();
        if (sc == null) return false;
        stop(c);
        only = address == null || address.isEmpty() ? null : address;
        lastPayload.clear();
        lastEmit.clear();
        scanCb = new ScanCallback() {
            @Override
            public void onScanResult(int type, ScanResult r) { handle(r); }

            @Override
            public void onBatchScanResults(List<ScanResult> rs) { for (ScanResult r : rs) handle(r); }

            @Override
            public void onScanFailed(int code) {
                emit("window.atlasShell&&atlasShell.onScaleState&&atlasShell.onScaleState('scan-failed')");
            }
        };
        ScanSettings st = new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build();
        try {
            sc.startScan(null, st, scanCb);
        } catch (SecurityException e) {
            return false;
        }
        final int token = ++scanToken;
        main.postDelayed(() -> {
            if (token == scanToken && scanCb != null) {
                stop(c);
                emit("window.atlasShell&&atlasShell.onScaleState&&atlasShell.onScaleState('scan-end')");
            }
        }, SCAN_MAX_MS);
        return true;
    }

    private static void handle(ScanResult r) {
        BluetoothDevice d = r.getDevice();
        ScanRecord rec = r.getScanRecord();
        if (d == null || rec == null) return;
        String addr = d.getAddress();
        if (only != null && !only.equalsIgnoreCase(addr)) return;
        StringBuilder m = new StringBuilder("[");
        SparseArray<byte[]> md = rec.getManufacturerSpecificData();
        if (md != null) for (int i = 0; i < md.size(); i++) {
            if (i > 0) m.append(',');
            m.append('[').append(md.keyAt(i)).append(",\"").append(hex(md.valueAt(i))).append("\"]");
        }
        m.append(']');
        StringBuilder sd = new StringBuilder("[");
        Map<ParcelUuid, byte[]> sm = rec.getServiceData();
        if (sm != null) {
            boolean first = true;
            for (Map.Entry<ParcelUuid, byte[]> e : sm.entrySet()) {
                if (!first) sd.append(',');
                first = false;
                sd.append("[\"").append(e.getKey().toString()).append("\",\"").append(hex(e.getValue())).append("\"]");
            }
        }
        sd.append(']');
        String payload = m + "|" + sd;
        long now = System.currentTimeMillis();
        Long le = lastEmit.get(addr);
        // Só repassa quando o conteúdo muda, ou a cada 2 s, para não inundar a página.
        if (payload.equals(lastPayload.get(addr)) && le != null && now - le < 2000) return;
        lastPayload.put(addr, payload);
        lastEmit.put(addr, now);
        String name = rec.getDeviceName();
        if (name == null) {
            try { name = d.getName(); } catch (SecurityException ignored) { }
        }
        emit("window.atlasShell&&atlasShell.onScaleAdv&&atlasShell.onScaleAdv({\"id\":\"" + HeartRate.esc(addr) + "\",\"name\":\"" + HeartRate.esc(name == null ? "" : name)
                + "\",\"rssi\":" + r.getRssi() + ",\"t\":" + now + ",\"m\":" + m + ",\"s\":" + sd + ",\"raw\":\"" + hex(rec.getBytes()) + "\"})");
    }

    @SuppressLint("MissingPermission")
    static void stop(Context c) {
        scanToken++;
        BluetoothAdapter a = adapter(c);
        if (scanCb != null && a != null && a.getBluetoothLeScanner() != null) {
            try { a.getBluetoothLeScanner().stopScan(scanCb); } catch (SecurityException | IllegalStateException ignored) { }
        }
        scanCb = null;
    }

    // ---------- exploração da conexão (somente leitura e notificações) ----------
    private static void next() {
        busy = false;
        Runnable r = queue.poll();
        if (r != null) { busy = true; r.run(); }
    }

    private static void enqueue(Runnable r) {
        queue.add(r);
        if (!busy) next();
    }

    @SuppressLint("MissingPermission")
    static boolean explore(Context c, String address) {
        BluetoothAdapter a = adapter(c);
        if (a == null || !a.isEnabled() || address == null || !BluetoothAdapter.checkBluetoothAddress(address)) return false;
        disconnect();
        BluetoothDevice d = a.getRemoteDevice(address);
        try {
            gatt = Build.VERSION.SDK_INT >= 23
                    ? d.connectGatt(c.getApplicationContext(), false, cb, BluetoothDevice.TRANSPORT_LE)
                    : d.connectGatt(c.getApplicationContext(), false, cb);
        } catch (SecurityException e) {
            return false;
        }
        emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"state\",\"v\":\"connecting\"})");
        return gatt != null;
    }

    @SuppressLint("MissingPermission")
    static void disconnect() {
        queue.clear();
        busy = false;
        BluetoothGatt g = gatt;
        gatt = null;
        if (g != null) {
            try { g.disconnect(); g.close(); } catch (SecurityException ignored) { }
        }
    }

    private static String props(int p) {
        StringBuilder s = new StringBuilder();
        if ((p & BluetoothGattCharacteristic.PROPERTY_READ) != 0) s.append("leitura ");
        if ((p & BluetoothGattCharacteristic.PROPERTY_NOTIFY) != 0) s.append("notificação ");
        if ((p & BluetoothGattCharacteristic.PROPERTY_INDICATE) != 0) s.append("indicação ");
        if ((p & (BluetoothGattCharacteristic.PROPERTY_WRITE | BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE)) != 0) s.append("escrita ");
        return s.toString().trim();
    }

    private static void value(String via, BluetoothGattCharacteristic ch, byte[] v) {
        emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"val\",\"via\":\"" + via + "\",\"ch\":\"" + ch.getUuid() + "\",\"hex\":\"" + hex(v) + "\",\"t\":" + System.currentTimeMillis() + "})");
    }

    private static final BluetoothGattCallback cb = new BluetoothGattCallback() {
        @SuppressLint("MissingPermission")
        @Override
        public void onConnectionStateChange(BluetoothGatt g, int status, int newState) {
            if (newState == BluetoothProfile.STATE_CONNECTED) {
                emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"state\",\"v\":\"connected\"})");
                try { g.discoverServices(); } catch (SecurityException ignored) { }
            } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"state\",\"v\":\"disconnected\"})");
            }
        }

        @SuppressLint("MissingPermission")
        @Override
        @SuppressWarnings("deprecation")
        public void onServicesDiscovered(BluetoothGatt g, int status) {
            for (BluetoothGattService s : g.getServices()) {
                for (BluetoothGattCharacteristic ch : s.getCharacteristics()) {
                    int p = ch.getProperties();
                    emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"svc\",\"svc\":\"" + s.getUuid() + "\",\"ch\":\"" + ch.getUuid() + "\",\"p\":\"" + props(p) + "\"})");
                    if ((p & BluetoothGattCharacteristic.PROPERTY_READ) != 0) enqueue(() -> {
                        try { if (gatt == null || !gatt.readCharacteristic(ch)) next(); } catch (SecurityException e) { next(); }
                    });
                    if ((p & (BluetoothGattCharacteristic.PROPERTY_NOTIFY | BluetoothGattCharacteristic.PROPERTY_INDICATE)) != 0) enqueue(() -> {
                        try {
                            if (gatt == null) { next(); return; }
                            gatt.setCharacteristicNotification(ch, true);
                            BluetoothGattDescriptor d = ch.getDescriptor(CCCD);
                            if (d == null) { next(); return; }
                            byte[] v = (p & BluetoothGattCharacteristic.PROPERTY_NOTIFY) != 0 ? BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE : BluetoothGattDescriptor.ENABLE_INDICATION_VALUE;
                            if (Build.VERSION.SDK_INT >= 33) { if (gatt.writeDescriptor(d, v) != 0) next(); }
                            else { d.setValue(v); if (!gatt.writeDescriptor(d)) next(); }
                        } catch (SecurityException e) { next(); }
                    });
                }
            }
            emit("window.atlasShell&&atlasShell.onScaleGatt&&atlasShell.onScaleGatt({\"k\":\"state\",\"v\":\"ready\"})");
        }

        @Override
        public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic ch, byte[] v, int status) {
            value("leitura", ch, v);
            next();
        }

        @Override
        @SuppressWarnings("deprecation")
        public void onCharacteristicRead(BluetoothGatt g, BluetoothGattCharacteristic ch, int status) {
            if (Build.VERSION.SDK_INT < 33) { value("leitura", ch, ch.getValue()); next(); }
        }

        @Override
        public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int status) { next(); }

        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic ch, byte[] v) { value("notificação", ch, v); }

        @Override
        @SuppressWarnings("deprecation")
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic ch) {
            if (Build.VERSION.SDK_INT < 33) value("notificação", ch, ch.getValue());
        }
    };
}
