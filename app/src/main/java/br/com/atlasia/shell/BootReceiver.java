package br.com.atlasia.shell;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Reagenda os lembretes após reiniciar o aparelho ou atualizar o app (apenas transmissões protegidas do sistema). */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        String a = intent.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) {
            ReminderReceiver.reschedule(context);
            if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(a) && "saude".equals(BuildConfig.PRODUCT)) Updater.onReplaced(context);
        }
    }
}
