package com.dfground.sakasakotoba;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import java.util.Arrays;
import java.util.Locale;

/**
 * assets/index.html を表示する入れ物。マイクの許可、読み上げ、版番号、戻るボタンを受け持つ。
 * 読み込み元(https://appassets.androidplatform.net)を変えると、追加した言葉が読めなくなるので変えないこと。
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int REQ_MIC = 1;

    private WebView web;
    private TextToSpeech tts;
    private volatile boolean ttsReady = false;
    private PermissionRequest pendingMic;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#F7805A"));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        // 言い終わったあと、自分の声を自動で再生するため
        s.setMediaPlaybackRequiresUserGesture(false);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                // アプリ外へのリンクは開かない
                return !HOST.equals(request.getUrl().getHost());
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                // 自分のページからのマイクだけを許可する
                if (!HOST.equals(request.getOrigin().getHost())
                        || !Arrays.asList(request.getResources()).contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) {
                    request.deny();
                } else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                    grantMic(request);
                } else {
                    pendingMic = request;
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_MIC);
                }
            }

            @Override
            public void onPermissionRequestCanceled(PermissionRequest request) {
                if (pendingMic == request) pendingMic = null;
            }
        });

        tts = new TextToSpeech(this, status -> runOnUiThread(() -> {
            if (status != TextToSpeech.SUCCESS || tts == null) return;
            ttsReady = tts.setLanguage(Locale.JAPAN) >= TextToSpeech.LANG_AVAILABLE;
            tts.setSpeechRate(0.9f);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override
                public void onStart(String id) {
                    speech(id, "start");
                }

                @Override
                public void onDone(String id) {
                    speech(id, "done");
                }

                @Override
                public void onError(String id) {
                    speech(id, "error");
                }
            });
            web.evaluateJavascript("window.onTtsReady && window.onTtsReady()", null);
        }));

        web.addJavascriptInterface(new Bridge(), "Android");
        setContentView(web);
        web.loadUrl("https://" + HOST + "/assets/index.html");
    }

    private void grantMic(PermissionRequest request) {
        request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code != REQ_MIC || pendingMic == null) return;
        PermissionRequest request = pendingMic;
        pendingMic = null;
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) grantMic(request);
        else request.deny();
    }

    /** 読み上げの状態をページへ伝える。id はページが渡した整数だけ */
    private void speech(final String id, final String state) {
        runOnUiThread(() -> web.evaluateJavascript(
                "window.onSpeech && window.onSpeech(" + Integer.parseInt(id) + ",'" + state + "')", null));
    }

    /** 戻るボタン: 遊んでいる途中なら最初の画面に戻り、最初の画面ならアプリを閉じる */
    @Override
    public void onBackPressed() {
        web.evaluateJavascript("!!(window.appBack && window.appBack())", handled -> {
            if (!"true".equals(handled)) finish();
        });
    }

    /** 画面を離れたら、録音と音を止める */
    @Override
    protected void onStop() {
        super.onStop();
        web.evaluateJavascript("window.appPause && window.appPause()", null);
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.shutdown();
            tts = null;
        }
        web.destroy();
        super.onDestroy();
    }

    private class Bridge {
        /** ページから呼ぶ: 画面に版番号を出すため */
        @JavascriptInterface
        public String getVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }

        @JavascriptInterface
        public boolean canSpeak() {
            return ttsReady;
        }

        @JavascriptInterface
        public void speak(final String text, final int id) {
            runOnUiThread(() -> {
                if (tts == null || tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, String.valueOf(id)) != TextToSpeech.SUCCESS) {
                    speech(String.valueOf(id), "error");
                }
            });
        }

        @JavascriptInterface
        public void stopSpeak() {
            runOnUiThread(() -> {
                if (tts != null) tts.stop();
            });
        }
    }
}
