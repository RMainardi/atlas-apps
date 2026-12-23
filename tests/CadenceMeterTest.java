package br.com.atlasia.shell;

import java.util.Random;

/** Sinais simulados de corrida e caminhada (tests/test_regressoes.py compila e roda). Imprime "nome esperado medido". */
public class CadenceMeterTest {
    interface Signal { double at(double t); }

    static int run(Signal s, double hz, double noise, int seed) {
        CadenceMeter m = new CadenceMeter();
        Random rnd = new Random(seed);
        double t = 1;
        for (int i = 0; i < hz * 12; i++) {
            t += (0.7 + 0.6 * rnd.nextDouble()) / hz;
            m.add((long) (t * 1e9), 0, 0, 9.8 + s.at(t) + noise * rnd.nextGaussian());
        }
        return m.spm();
    }

    static double hit(double t, double period, double width) {
        double p = t % period;
        return Math.exp(-p * p / (2 * width * width)) + Math.exp(-(p - period) * (p - period) / (2 * width * width));
    }

    public static void main(String[] a) {
        for (int spm : new int[]{90, 110, 125, 150, 165, 180, 200}) {
            final double f = spm / 60.0, T = 1 / f;
            System.out.println("suave " + spm + " " + run(t -> 5 * Math.sin(2 * Math.PI * f * t), 50, 1, spm));
            System.out.println("impacto " + spm + " " + run(t -> 14 * hit(t, T, .03) + 3 * Math.sin(2 * Math.PI * f * t), 50, 1.5, spm));
            System.out.println("bolso " + spm + " " + run(t -> 5 * Math.sin(2 * Math.PI * f * t) + 3 * Math.sin(Math.PI * f * t + 1), 50, 1.5, spm));
            System.out.println("rapido " + spm + " " + run(t -> 6 * Math.sin(2 * Math.PI * f * t), 100, 1.5, spm));
        }
        System.out.println("parado 0 " + run(t -> 0, 50, .3, 1));
        System.out.println("tremor 0 " + run(t -> 0, 50, 3, 2));
        System.out.println("carro 0 " + run(t -> 1.5 * Math.sin(2 * Math.PI * .4 * t), 50, .5, 3));
    }
}
