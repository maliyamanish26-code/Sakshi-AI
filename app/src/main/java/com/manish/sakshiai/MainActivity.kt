package com.manish.sakshiai

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.appcompat.app.AppCompatActivity

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val webView = WebView(this)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.webViewClient = WebViewClient()
        webView.addJavascriptInterface(AndroidBridge(), "Android")
        setContentView(webView)
        webView.loadDataWithBaseURL(null, getAppHtml(), "text/html", "UTF-8", null)
    }

    inner class AndroidBridge {
        @JavascriptInterface
        fun openAccessibility() { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }

        @JavascriptInterface
        fun openApp(pkg: String, fallbackUrl: String) {
            val intent = packageManager.getLaunchIntentForPackage(pkg)
            if (intent != null) startActivity(intent)
            else startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(fallbackUrl)))
        }

        @JavascriptInterface
        fun clickText(text: String) { SakshiAccessibilityService.instance?.clickByText(text) }

        @JavascriptInterface
        fun goHome() { SakshiAccessibilityService.instance?.goHome() }
    }

    private fun getAppHtml(): String = """
        <!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
        <style>
        body{margin:0;background:linear-gradient(180deg,#dce7f7,#eef3fb);font-family:sans-serif;color:#1e293b;display:flex;flex-direction:column;height:100vh}
        .top{display:flex;justify-content:space-between;padding:15px 20px;font-weight:700;font-size:20px}
        .orb{width:150px;height:150px;border-radius:50%;background:radial-gradient(circle,#3a2e18 35%,#18181b 70%);border:5px solid #fbbf24;box-shadow:0 0 40px #fbbf24;margin:auto;display:flex;align-items:center;justify-content:center;color:#fde68a;text-align:center;padding:10px}
        .pills{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;padding:10px}
        .pill{background:#fff;padding:10px 15px;border-radius:20px;font-weight:600;font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
        .box{display:flex;background:#fff;margin:10px;padding:6px 12px;border-radius:25px}
        input{flex:1;border:none;outline:none;font-size:15px}
        </style></head><body>
        <div class="top"><span>✨ Sakshi AI</span><span onclick="Android.openAccessibility()">⚙️ Permission</span></div>
        <div style="padding:0 20px"><small>Good evening,</small><h1 style="margin:0">मनीष</h1></div>
        <div class="orb" id="orb">✨ साक्षी तैयार है</div>
        <div class="pills">
          <div class="pill" onclick="Android.openApp('com.grofers.customerapp','https://blinkit.com')">🍕 Blinkit Pizza</div>
          <div class="pill" onclick="Android.openApp('in.amazon.mShop.android.shopping','https://amazon.in')">🛒 Amazon</div>
          <div class="pill" onclick="Android.openApp('com.flipkart.android','https://flipkart.com')">🛍️ Flipkart</div>
          <div class="pill" onclick="Android.openApp('com.whatsapp','https://whatsapp.com')">💬 WhatsApp</div>
        </div>
        <div class="box"><input id="cmd" placeholder="Bolo ya likho: Click Order / Open WhatsApp..."><button onclick="run()">➤</button></div>
        <script>
        function speak(t){let u=new SpeechSynthesisUtterance(t);u.lang='hi-IN';speechSynthesis.speak(u)}
        function run(){
          let c=document.getElementById('cmd').value.trim();
          if(!c)return;
          document.getElementById('cmd').value='';
          if(c.toLowerCase().includes('whatsapp')){speak('मनीष, WhatsApp खोल रही हूँ');Android.openApp('com.whatsapp','https://whatsapp.com')}
          else if(c.toLowerCase().includes('pizza')||c.toLowerCase().includes('blinkit')){speak('मनीष, Blinkit पर पिज़्ज़ा खोल रही हूँ');Android.openApp('com.grofers.customerapp','https://blinkit.com')}
          else if(c.toLowerCase().includes('amazon')){speak('मनीष, Amazon खोल रही हूँ');Android.openApp('in.amazon.mShop.android.shopping','https://amazon.in')}
          else if(c.toLowerCase().includes('home')){speak('होम स्क्रीन पर जा रही हूँ');Android.goHome()}
          else{speak('मनीष, स्क्रीन पर ' + c + ' दबा रही हूँ');Android.clickText(c)}
        }
        </script></body></html>
    """.trimIndent()
}
