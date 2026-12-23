package br.com.atlasia.shell;

import android.webkit.JavascriptInterface;

/** Pacote da Play Store: quem atualiza é a loja. Sem os métodos de atualização, a página nem mostra essa parte. */
class UpdateBridge {
    UpdateBridge(MainActivity activity) { }

    /** A página usa isto para convidar pelo endereço da loja, e não pela página de download. */
    @JavascriptInterface
    public boolean loja() { return true; }
}
