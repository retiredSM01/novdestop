# NovaDesk uses a small local WebView bridge. Keep bridge methods visible to WebView.
-keepclassmembers class com.novadesk.lite.MainActivity$NovaDeskBridge {
    @android.webkit.JavascriptInterface <methods>;
}
