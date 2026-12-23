package br.com.atlasia.shell;

import android.app.Activity;
import android.content.Context;

/** Pacote da Play Store: a loja não permite que o app baixe ou instale a própria atualização. O código de verdade fica em src/direto. */
final class Updater {
    interface Listener { void onState(String state, int percent); }

    private Updater() { }

    static void attach(Activity a, Listener l) { }

    static void detach(Activity a) { }

    /** Depois de atualizar pela loja não há o que abrir nem avisar. */
    static void onReplaced(Context c) { }
}
