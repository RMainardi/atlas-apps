package br.com.atlasia.shell;

import android.annotation.TargetApi;
import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Insets;
import android.graphics.Paint;
import android.os.Build;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.widget.FrameLayout;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

/**
 * Tela de ponta a ponta e gesto de voltar. Do Android 15 em diante o app desenha também atrás das barras do sistema e do teclado:
 * esta moldura mantém a página entre eles e pinta as faixas com as cores de sempre. Antes disso o próprio Android reserva o espaço.
 */
final class Edge {
    private Edge() { }

    /** Liga e desliga o gesto de voltar do app. */
    interface Back { void set(boolean on); }

    static View wrap(Activity a, View content) {
        if (Build.VERSION.SDK_INT < 35) return content;
        Frame f = new Frame(a);
        f.addView(content, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        WindowInsetsController c = a.getWindow().getDecorView().getWindowInsetsController();
        // relógio e bateria claros sobre a cor da marca; botões de navegação escuros sobre o fundo claro
        if (c != null) c.setSystemBarsAppearance(WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS | WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
        return f;
    }

    static Back back(Activity a, Runnable action) {
        return Build.VERSION.SDK_INT >= 33 ? new Gesture(a, action) : on -> { };
    }

    @TargetApi(33)
    private static final class Gesture implements Back {
        private final Activity a;
        private final OnBackInvokedCallback call;
        private boolean on;

        Gesture(Activity a, Runnable action) { this.a = a; call = action::run; }

        @Override
        public void set(boolean want) {
            if (want == on) return;
            on = want;
            if (want) a.getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, call);
            else a.getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback(call);
        }
    }

    @TargetApi(35)
    private static final class Frame extends FrameLayout {
        private final Paint bar = new Paint(), nav = new Paint();

        Frame(Context c) {
            super(c);
            bar.setColor(c.getColor(R.color.atlas_brand));
            nav.setColor(c.getColor(R.color.atlas_bg));
            setWillNotDraw(false);
        }

        @Override
        public WindowInsets onApplyWindowInsets(WindowInsets w) {
            int types = WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime();
            Insets i = w.getInsets(types);
            setPadding(i.left, i.top, i.right, i.bottom);
            // A página já está fora dessas áreas: sem zerar, o WebView descontaria o mesmo espaço outra vez.
            return new WindowInsets.Builder(w).setInsets(types, Insets.NONE).build();
        }

        @Override
        protected void onDraw(Canvas c) {
            int w = getWidth(), h = getHeight(), top = getPaddingTop(), end = h - getPaddingBottom();
            c.drawRect(0, 0, w, top, bar);
            c.drawRect(0, top, getPaddingLeft(), end, bar);
            c.drawRect(w - getPaddingRight(), top, w, end, bar);
            c.drawRect(0, end, w, h, nav);
        }
    }
}
