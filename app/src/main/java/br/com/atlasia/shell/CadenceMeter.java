package br.com.atlasia.shell;

/**
 * Passos por minuto a partir do acelerômetro, sem depender do Android (dá para testar com o Java puro).
 * Guarda os últimos 6 segundos do módulo da aceleração e procura o intervalo que mais se repete.
 * No bolso ou no braço, a passada completa (dois passos) pode aparecer mais forte que o passo:
 * por isso vale o menor intervalo que se repete quase tão bem quanto o melhor.
 */
final class CadenceMeter {
    private static final int HZ = 50;
    private static final int N = 6 * HZ;
    /** De 80 a 220 passos por minuto; a busca vai até o dobro do intervalo, para enxergar a passada completa. */
    private static final int MIN_LAG = HZ * 60 / 220;
    private static final int MAX_LAG = HZ * 60 / 80;
    private static final int MAX_STRIDE = 2 * MAX_LAG;
    private static final double MIN_STD = 1.0;
    private static final double MIN_CORR = 0.35;
    private static final double NEAR_BEST = 0.4;
    private static final long GAP_NS = 500_000_000L;

    private final double[] ring = new double[N];
    private long count;
    private long last;
    private double lastValue;
    private long next;

    void reset() {
        count = 0;
        last = 0;
    }

    /** t em nanossegundos. A leitura do sensor vem irregular: vira uma amostra a cada 20 ms. */
    void add(long t, double x, double y, double z) {
        double v = Math.sqrt(x * x + y * y + z * z);
        if (last == 0 || t <= last || t - last > GAP_NS) {
            count = 0;
            next = t;
        }
        while (next <= t) {
            double k = last == 0 || next <= last || t == last ? 1 : (double) (next - last) / (t - last);
            ring[(int) (count++ % N)] = count == 1 ? v : lastValue + (v - lastValue) * k;
            next += 1_000_000_000L / HZ;
        }
        last = t;
        lastValue = v;
    }

    /** Passos por minuto agora, ou 0 se a pessoa está parada, se o movimento não é regular ou se ainda faltam leituras. */
    int spm() {
        if (count < N) return 0;
        double[] a = new double[N];
        double mean = 0;
        for (int i = 0; i < N; i++) {
            a[i] = ring[(int) ((count + i) % N)];
            mean += a[i] / N;
        }
        double power = 0;
        for (int i = 0; i < N; i++) {
            a[i] -= mean;
            power += a[i] * a[i] / N;
        }
        if (power < MIN_STD * MIN_STD) return 0;
        double[] r = new double[MAX_STRIDE + 2];
        for (int lag = MIN_LAG - 1; lag < r.length; lag++) {
            double s = 0;
            for (int i = 0; i + lag < N; i++) s += a[i] * a[i + lag];
            r[lag] = s / (N - lag) / power;
        }
        double best = 0;
        for (int lag = MIN_LAG; lag <= MAX_STRIDE; lag++) if (peak(r, lag)) best = Math.max(best, r[lag]);
        if (best < MIN_CORR) return 0;
        for (int lag = MIN_LAG; lag <= MAX_LAG; lag++) {
            if (!peak(r, lag) || r[lag] < best * NEAR_BEST) continue;
            double d = r[lag - 1] - 2 * r[lag] + r[lag + 1];
            double exact = lag + (d == 0 ? 0 : 0.5 * (r[lag - 1] - r[lag + 1]) / d);
            return (int) Math.round(60.0 * HZ / exact);
        }
        return 0;
    }

    private static boolean peak(double[] r, int i) {
        return r[i] >= r[i - 1] && r[i] >= r[i + 1];
    }
}
