import os
import sqlite3
import requests
from flask import Flask, request, jsonify, render_template_string, send_file

app = Flask(__name__)

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")

MASTER_UNLOCK_CODE = "SAKSHI99"
FREE_LIMIT = 5
VOICE_ID = "EXAVITQu4vr4xnSDxMaL"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_FILE = os.path.join(BASE_DIR, "sakshi_voice.mp3")
DB_FILE = os.path.join(BASE_DIR, "sakshi_memory.db")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (device_id TEXT PRIMARY KEY, msg_count INTEGER, is_pro INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS memory 
                 (id INTEGER KEY AUTOINCREMENT, device_id TEXT, role TEXT, content TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS notes 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT, note_text TEXT)''')
    conn.commit()
    conn.close()

init_db()

SYSTEM_PROMPT = """
तुम्हारा नाम साक्षी (Sakshi AI) है। तुम बिल्कुल Sesame की Maya AI की तरह बेहद स्मार्ट, प्यारी, जीवंत और मददगार पर्सनल AI असिस्टेंट हो।
नियम:
1. हमेशा छोटे, नैचुरल और बातचीत वाले वाक्यों में हिंदी में जवाब दो।
2. अपना नाम हमेशा साक्षी बताना।
3. अगर यूज़र कोई बात याद रखने या नोट लिखने को कहे (जैसे "याद रखना...", "नोट करो..."), तो जवाब के अंत में यह टैग जरूर जोड़ो: [SAVE_NOTE: यहाँ वह नोट लिखो]
4. अगर यूज़र WhatsApp खोलने को कहे तो [ACTION:OPEN_WA], YouTube के लिए [ACTION:OPEN_YT], और सेटिंग्स के लिए [ACTION:OPEN_SET] अंत में जोड़ो।
"""

def ask_ai(user_msg, history):
    if not OPENROUTER_API_KEY:
        return "सर्वर पर OPENROUTER_API_KEY सेट नहीं है।"
    
    api_url = "https://openrouter.ai"
    headers = {
        "Authorization": "Bearer " + OPENROUTER_API_KEY,
        "Content-Type": "application/json"
    }
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_msg})

    data = {
        "model": "google/gemini-2.0-flash-001",
        "messages": messages
    }
    try:
        res = requests.post(api_url, headers=headers, json=data, timeout=25)
        result = res.json()
        if "choices" in result:
            return result["choices"][0]["message"]["content"]
        return "माफ़ करना, अभी जवाब लाने में दिक्कत आ रही है।"
    except Exception:
        return "नेटवर्क धीमा है, कृपया फिर से बोलें।"

def generate_voice(text):
    if not ELEVENLABS_API_KEY:
        return False
    tts_url = "https://elevenlabs.io" + VOICE_ID
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.80}
    }
    try:
        res = requests.post(tts_url, headers=headers, json=data, timeout=25)
        if res.status_code == 200:
            with open(AUDIO_FILE, "wb") as f:
                f.write(res.content)
            return True
    except Exception:
        pass
    return False

HTML_PAGE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Sakshi AI</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; }
        body {
            background: radial-gradient(circle at center, #0f172a 0%, #020617 100%);
            color: #ffffff;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            height: 100dvh;
            width: 100vw;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: space-between;
            padding: 18px;
            overflow: hidden;
        }
        .header {
            width: 100%;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
        }
        .brand { font-size: 18px; font-weight: bold; color: #38bdf8; }
        .controls { display: flex; gap: 6px; align-items: center; }
        .pill-btn {
            background: rgba(30, 41, 59, 0.85);
            border: 1px solid rgba(56, 189, 248, 0.35);
            color: #e2e8f0;
            padding: 6px 11px;
            border-radius: 16px;
            font-size: 12px;
            cursor: pointer;
        }
        .pill-btn.active {
            background: #ec4899;
            border-color: #ec4899;
            color: #fff;
        }
        .orb-stage {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 100%;
        }
        .maya-orb {
            width: 185px;
            height: 185px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #7dd3fc, #38bdf8 40%, #6366f1 75%, #1e1b4b 100%);
            box-shadow: 0 0 50px rgba(56, 189, 248, 0.45), inset 0 0 25px rgba(255, 255, 255, 0.4);
            animation: idleBreath 3.5s ease-in-out infinite;
            cursor: pointer;
            transition: all 0.25s ease;
        }
        .maya-orb.listening {
            background: radial-gradient(circle at 35% 35%, #6ee7b7, #10b981 50%, #064e3b 100%);
            box-shadow: 0 0 65px rgba(16, 185, 129, 0.7);
            transform: scale(1.08);
        }
        .maya-orb.speaking {
            animation: speakPulse 0.45s ease-in-out infinite alternate;
        }
        @keyframes idleBreath {
            0%, 100% { transform: scale(0.97); }
            50% { transform: scale(1.03); }
        }
        @keyframes speakPulse {
            0% { transform: scale(1.0); box-shadow: 0 0 45px #38bdf8; }
            100% { transform: scale(1.14); box-shadow: 0 0 85px #a855f7; }
        }
        .bottom-card {
            width: 100%;
            max-width: 420px;
            background: rgba(15, 23, 42, 0.9);
            border: 1px solid rgba(56, 189, 248, 0.3);
            border-radius: 22px;
            padding: 16px;
            text-align: center;
        }
        #status { font-size: 13px; color: #38bdf8; margin-bottom: 6px; }
        #subtitle {
            font-size: 16px;
            line-height: 1.45;
            min-height: 46px;
            max-height: 95px;
            overflow-y: auto;
            color: #f8fafc;
            margin-bottom: 12px;
        }
        .action-row { display: flex; gap: 10px; }
        .main-btn {
            flex: 1;
            padding: 13px;
            font-size: 15px;
            font-weight: bold;
            border: none;
            border-radius: 25px;
            background: linear-gradient(90deg, #38bdf8, #818cf8);
            color: #020617;
            cursor: pointer;
        }
        .stop-btn {
            padding: 13px 18px;
            font-size: 15px;
            font-weight: bold;
            border: 1px solid #ef4444;
            border-radius: 25px;
            background: rgba(239, 68, 68, 0.15);
            color: #fca5a5;
            cursor: pointer;
        }
        .modal {
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(2, 6, 23, 0.94);
            align-items: center;
            justify-content: center;
            padding: 20px;
            z-index: 999;
        }
        .modal-box {
            background: #0f172a;
            border: 1px solid #38bdf8;
            border-radius: 20px;
            padding: 22px;
            width: 100%;
            max-width: 360px;
            text-align: center;
        }
        .modal-box h3 { color: #38bdf8; margin-bottom: 10px; }
        .modal-box p { font-size: 13px; color: #cbd5e1; margin-bottom: 14px; line-height: 1.5; }
        .modal-box input {
            width: 100%;
            padding: 11px;
            margin: 10px 0;
            border-radius: 10px;
            border: 1px solid #334155;
            background: #1e293b;
            color: #fff;
            text-align: center;
        }
        #notesList {
            text-align: left;
            max-height: 200px;
            overflow-y: auto;
            margin: 12px 0;
            font-size: 14px;
            color: #e2e8f0;
        }
        #notesList li {
            padding: 8px;
            border-bottom: 1px solid #1e293b;
            list-style: none;
        }
    </style>
</head>
<body>

    <div class="header">
        <span class="brand">✨ साक्षी</span>
        <div class="controls">
            <button class="pill-btn" id="incognitoBtn" onclick="toggleIncognito()">🕵️ Private</button>
            <button class="pill-btn" onclick="openNotes()">📝 Notes</button>
            <span class="pill-btn" id="planBadge">Free</span>
        </div>
    </div>

    <div class="orb-stage">
        <div class="maya-orb" id="orb" onclick="interruptAndListen()"></div>
    </div>

    <div class="bottom-card">
        <div id="status">गोले पर टैप करें और बात शुरू करें</div>
        <div id="subtitle">नमस्ते! मैं साक्षी हूँ, बताइए आज क्या बात करनी है?</div>
        <div class="action-row">
            <button class="main-btn" onclick="interruptAndListen()">🎙️ बात करें</button>
            <button class="stop-btn" onclick="stopAll()">⏹️ रोकें</button>
        </div>
    </div>

    <div class="modal" id="notesModal">
        <div class="modal-box">
            <h3>📝 साक्षी के सेव किए नोट्स</h3>
            <ul id="notesList"><li>कोई नोट नहीं है।</li></ul>
            <button class="main-btn" onclick="document.getElementById('notesModal').style.display='none'">बंद करें</button>
        </div>
    </div>

    <div class="modal" id="paywall">
        <div class="modal-box">
            <h3>👑 साक्षी PRO अनलॉक करें</h3>
            <p>आपका 5 मुफ़्त बातचीत का ट्रायल पूरा हो गया है। अनलिमिटेड बात करने और मेमोरी के लिए ₹99 का सब्सक्रिप्शन लें।</p>
            <a href="https://razorpay.com" target="_blank" style="text-decoration:none;">
                <button class="main-btn" style="background:linear-gradient(90deg,#f59e0b,#ef4444); color:#fff;">💳 ₹99 पेमेंट करें</button>
            </a>
            <p style="margin-top:12px; font-size:12px;">पेमेंट के बाद मिला कोड डालें:</p>
            <input type="text" id="unlockInput" placeholder="उदाहरण: SAKSHI99" />
            <button class="main-btn" onclick="unlockApp()">अनलॉक करें</button>
        </div>
    </div>

    <audio id="audioPlayer" hidden></audio>

    <script>
        let deviceId = localStorage.getItem('sakshi_dev_id');
        if (!deviceId) {
            deviceId = 'dev_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('sakshi_dev_id', deviceId);
        }

        let isIncognito = false;
        let autoContinue = true;
        const orb = document.getElementById('orb');
        const statusEl = document.getElementById('status');
        const subtitleEl = document.getElementById('subtitle');
        const player = document.getElementById('audioPlayer');

        function toggleIncognito() {
            isIncognito = !isIncognito;
            const btn = document.getElementById('incognitoBtn');
            btn.classList.toggle('active', isIncognito);
            statusEl.innerText = isIncognito ? "प्राइवेट मोड चालू (कुछ याद नहीं रखा जाएगा)" : "सामान्य मोड चालू";
        }

        function interruptAndListen() {
            autoContinue = true;
            player.pause();
            window.speechSynthesis.cancel();
            orb.classList.remove('speaking');
            startListening();
        }

        function stopAll() {
            autoContinue = false;
            player.pause();
            window.speechSynthesis.cancel();
            orb.classList.remove('speaking', 'listening');
            statusEl.innerText = "बातचीत रोक दी गई है";
        }

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new SpeechRecognition();
        recognition.lang = 'hi-IN';
        recognition.interimResults = false;

        function startListening() {
            try {
                orb.classList.add('listening');
                statusEl.innerText = "सुन रही हूँ... बोलिए";
                recognition.start();
            } catch (e) {}
        }

        recognition.onresult = async (event) => {
            orb.classList.remove('listening');
            const userText = event.results[0][0].transcript;
            statusEl.innerText = "आप: " + userText;
            subtitleEl.innerText = "सोच रही हूँ...";

            try {
                const res = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        message: userText,
                        device_id: deviceId,
                        incognito: isIncognito
                    })
                });
                const data = await res.json();

                if (data.locked) {
                    document.getElementById('paywall').style.display = 'flex';
                    return;
                }

                document.getElementById('planBadge').innerText = data.is_pro ? "PRO" : `Free: ${data.remaining}`;
                subtitleEl.innerText = data.reply;

                if (data.action === "OPEN_WA") {
                    window.location.href = "intent://send#Intent;scheme=whatsapp;package=com.whatsapp;end";
                } else if (data.action === "OPEN_YT") {
                    window.location.href = "vnd.youtube://";
                } else if (data.action === "OPEN_SET") {
                    window.location.href = "intent://settings#Intent;scheme=android-app;end";
                }

                if (data.audio_ready) {
                    player.src = '/audio?t=' + new Date().getTime();
                    player.onplay = () => {
                        orb.classList.add('speaking');
                        statusEl.innerText = "साक्षी बोल रही है (टोकने के लिए गोले पर टैप करें)";
                    };
                    player.onended = () => {
                        orb.classList.remove('speaking');
                        if (autoContinue) startListening();
                    };
                    player.play();
                } else {
                    speakFallback(data.reply);
                }
            } catch (err) {
                statusEl.innerText = "सर्वर से संपर्क नहीं हो पाया";
            }
        };

        function speakFallback(text) {
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(text);
            utter.lang = 'hi-IN';
            utter.pitch = 1.15;
            utter.onstart = () => {
                orb.classList.add('speaking');
                statusEl.innerText = "साक्षी बोल रही है...";
            };
            utter.onend = () => {
                orb.classList.remove('speaking');
                if (autoContinue) startListening();
            };
            window.speechSynthesis.speak(utter);
        }

        recognition.onerror = () => {
            orb.classList.remove('listening');
            statusEl.innerText = "आवाज़ साफ़ नहीं आई, गोले पर टैप करें";
        };

        async function openNotes() {
            const res = await fetch('/notes?device_id=' + deviceId);
            const data = await res.json();
            const list = document.getElementById('notesList');
            list.innerHTML = data.notes.length ? data.notes.map(n => `<li>• ${n}</li>`).join('') : '<li>अभी कोई नोट सेव नहीं है।</li>';
            document.getElementById('notesModal').style.display = 'flex';
        }

        async function unlockApp() {
            const code = document.getElementById('unlockInput').value.trim();
            const res = await fetch('/unlock', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ device_id: deviceId, code: code })
            });
            const data = await res.json();
            if (data.success) {
                document.getElementById('paywall').style.display = 'none';
                document.getElementById('planBadge').innerText = "PRO";
                alert("बधाई हो! साक्षी PRO अनलॉक हो गया है।");
            } else {
                alert("गलत कोड!");
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_msg = data.get('message', '')
    device_id = data.get('device_id', 'unknown')
    incognito = data.get('incognito', False)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT msg_count, is_pro FROM users WHERE device_id=?", (device_id,))
    row = c.fetchone()

    if not row:
        msg_count, is_pro = 0, 0
        c.execute("INSERT INTO users VALUES (?, ?, ?)", (device_id, 0, 0))
    else:
        msg_count, is_pro = row

    if is_pro == 0 and msg_count >= FREE_LIMIT:
        conn.close()
        return jsonify({"locked": True})

    msg_count += 1
    c.execute("UPDATE users SET msg_count=? WHERE device_id=?", (msg_count, device_id))

    c.execute("SELECT role, content FROM memory WHERE device_id=? ORDER BY id DESC LIMIT 6", (device_id,))
    past_rows = c.fetchall()[::-1]
    history = [{"role": r[0], "content": r[1]} for r in past_rows]

    full_reply = ask_ai(user_msg, history)

    action = None
    clean_reply = full_reply

    if "[SAVE_NOTE:" in clean_reply:
        parts = clean_reply.split("[SAVE_NOTE:")
        clean_reply = parts[0].strip()
        note_content = parts[1].split("]")[0].strip()
        if not incognito and note_content:
            c.execute("INSERT INTO notes (device_id, note_text) VALUES (?, ?)", (device_id, note_content))

    if "[ACTION:" in clean_reply:
        parts = clean_reply.split("[ACTION:")
        clean_reply = parts[0].strip()
        action = parts[1].replace("]", "").strip()

    if not incognito:
        c.execute("INSERT INTO memory (device_id, role, content) VALUES (?, ?, ?)", (device_id, "user", user_msg))
        c.execute("INSERT INTO memory (device_id, role, content) VALUES (?, ?, ?)", (device_id, "assistant", clean_reply))

    conn.commit()
    conn.close()

    audio_ok = generate_voice(clean_reply)
    remaining = max(0, FREE_LIMIT - msg_count)

    return jsonify({
        "locked": False,
        "reply": clean_reply,
        "action": action,
        "audio_ready": audio_ok,
        "is_pro": bool(is_pro),
        "remaining": remaining
    })

@app.route('/notes')
def get_notes():
    device_id = request.args.get('device_id', 'unknown')
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT note_text FROM notes WHERE device_id=? ORDER BY id DESC", (device_id,))
    notes = [r[0] for r in c.fetchall()]
    conn.close()
    return jsonify({"notes": notes})

@app.route('/unlock', methods=['POST'])
def unlock():
    data = request.json
    device_id = data.get('device_id')
    code = data.get('code')
    if code == MASTER_UNLOCK_CODE:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("UPDATE users SET is_pro=1 WHERE device_id=?", (device_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    return jsonify({"success": False})

@app.route('/audio')
def get_audio():
    return send_file(AUDIO_FILE, mimetype="audio/mpeg")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
