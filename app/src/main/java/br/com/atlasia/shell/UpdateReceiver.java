package br.com.atlasia.shell;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.os.Build;

/** Recebe do Android o andamento da atualização pedida em Updater. Não é acessível a outros apps. */
public class UpdateReceiver extends BroadcastReceiver {
    @Override
    @SuppressWarnings("deprecation")
    public void onReceive(Context context, Intent intent) {
        if (!Updater.ACTION.equals(intent.getAction())) return;
        Intent ask = Build.VERSION.SDK_INT >= 33
                ? intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent.class)
                : (Intent) intent.getParcelableExtra(Intent.EXTRA_INTENT);
        Updater.onStatus(context, intent.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -2),
                intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE),
                intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE), ask);
    }
}
