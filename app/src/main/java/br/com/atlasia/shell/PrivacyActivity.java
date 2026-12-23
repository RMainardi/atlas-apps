package br.com.atlasia.shell;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;

/** Política de privacidade aberta pelo Android na tela de permissões de saúde. Sem JavaScript e sem acesso aos dados do app. */
public class PrivacyActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        WebView web = new WebView(this);
        web.getSettings().setAllowFileAccess(false);
        setContentView(Edge.wrap(this, web));
        try (InputStream in = getAssets().open("www/privacidade.html")) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[8192];
            for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
            web.loadDataWithBaseURL(null, out.toString("UTF-8"), "text/html", "UTF-8", null);
        } catch (IOException e) {
            finish();
        }
    }
}
