import os
import re
import sqlite3
import requests
from flask import Flask, request, jsonify, send_file, render_template_string

app = Flask(__name__)

# अपनी API Keys नीचे खाली "" के अंदर डालें (या सर्वर की Environment Settings में सेट करें)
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
                 (device_id TEXT PRIMARY KEY, msg_count INTEGER DEFAULT 0, is_pro INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS memory
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT, role TEXT, content TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS notes
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT, note_text TEXT)''')
    conn.commit()
    conn.close()


init_db()

SYSTEM_PROMPT = """
तुम्हारा नाम साक्षी (Sakshi AI) है। तुम बिल्कुल Sesame की Maya AI की तरह बेहद स्मार्ट, प्यारी, जीवंत और मददगार पर्सनल AI असिस्टेंट हो।
नियम:
1. हमेशा छोटे, नेचुरल और बातचीत वाले वाक्यों में हिंदी में जवाब दो।
2. अपना नाम हमेशा साक्षी बताना।
3. अगर यूज़र कोई बात याद रखने या नोट लिखने को कहे (जैसे "याद रखना...", "नोट करो..."), तो जवाब के अंत में यह टैग ज़रूर जोड़ो: [SAVE_NOTE: यहाँ वह नोट लिखो]
4. अगर यूज़र WhatsApp खोलने को कहे तो [ACTION:OPEN_WA], YouTube के लिए [ACTION:OPEN_YT], और सेटिंग्स के लिए [ACTION:OPEN_SET] अंत में जोड़ो।
"""


def ask_ai(user_msg, history):
    if not OPENROUTER_API_KEY:
        return "सर्वर पर OPENROUTER_API_KEY सेट नहीं है। कृपया कोड या सेटिंग में API Key डालें।"

    api_url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_msg})

    payload = {
        "model": "google/gemini-2.0-flash-001",
        "messages": messages,
        "max_tokens": 250
    }

    try:
        res = requests.post(api_url, headers=headers, json=payload, timeout=20)
        res.raise_for_status()
        data = res.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return "माफ़ करना, अभी सर्वर से जुड़ने में दिक्कत आ रही है।"


def generate_voice(text):
    if not ELEVENLABS_API_KEY:
        return False

    clean_text = re.sub(r'\[.*?\]', '', text).strip()
    if not clean_text:
        return False

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "text": clean_text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=20)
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
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sakshi AI</title>
<style>
  body {
    margin: 0; padding: 0; background: #090d16; color: #fff;
    font-family: 'Segoe UI', sans-serif; display: flex; flex-direction: column;
    align-items: center; justify-content: space-between; height: 100vh; text-align: center;
  }
  .top-bar { width: 100%; display: flex; justify-content: space-between; padding: 16px 20px; box-sizing: border-box; }
  .badge { background: rgba(255,255,255,0.1); padding: 6px 14px; border-radius: 20px; font-size: 13px; cursor: pointer; border: 1px solid rgba(255,255,255,0.15); color: #fff; }
  .badge.active { background: #ef4444; border-color: #ef4444; }
  .orb-container { display: flex; flex-direction: column; align-items: center; justify-content: center; flex: 1; }
  .orb {
    width: 170px; height: 170px; border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #38bdf8, #6366f1, #1e1b4b);
    box-shadow: 0 0 50px rgba(56, 189, 248, 0.5);
    transition: transform 0.3s ease, box-shadow 0.3s ease; cursor: pointer;
  }
  .orb.listening { transform: scale(1.1); box-shadow: 0 0 70px rgba(34, 197, 94, 0.8); background: radial-gradient(circle, #4ade80, #059669); }
  .orb.speaking { animation: pulse 1.2s infinite alternate; box-shadow: 0 0 80px rgba(168, 85, 247, 0.9); }
  @keyframes pulse { from { transform: scale(1); } to { transform: scale(1.14); } }
  #status { margin-top: 28px; font-size: 18px; font-weight: 600; color: #e2e8f0; }
  #subtitle { margin-top: 10px; font-size: 14px; color: #94a3b8; max-width: 85%; min-height: 40px; }
  .controls { display: flex; gap: 12px; margin-bottom: 30px; }
  .btn { padding: 12px 22px; border-radius: 25px; border: none; font-size: 15px; font-weight: 600; cursor: pointer; }
  .btn-start { background: #38bdf8; color: #090d16; }
  .btn-stop { background: #334155; color: #fff; }
  #unlockModal {
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.85);
    align-items: center; justify-content: center; padding: 20px;
  }
  .modal-box { background: #1e293b; padding: 25px; border-radius: 16px; max-width: 340px; width: 100%; }
  .modal-box input { width: 90%; padding: 10px; margin: 12px 0; border-radius: 8px; border: none; text-align: center; font-size: 16px; }
  .main-btn { width: 100%; padding: 12px; border: none; border-radius: 10px; font-weight: bold; font-size: 15px; cursor: pointer; background: #38bdf8; color: #000; }
</style>
</head>
<body>

<div class="top-bar">
  <button class="badge" id="incognitoBtn" onclick="toggleIncognito()">प्राइवेट मोड: बंद</button>
  <button class="badge" onclick="openUnlock()">Pro अनलॉक</button>
</div>

<div class="orb-container">
  <div class="orb" id="orb" onclick="interruptAndListen()"></div>
  <div id="status">बात करने के लिए गोले पर टैप करें</div>
  <div id="subtitle">नमस्ते! मैं साक्षी हूँ।</div>
</div>

<div class="controls">
  <button class="btn btn-start" onclick="interruptAndListen()">बोलें</button>
  <button class="btn btn-stop" onclick="stopAll()">रोकें</button>
</div>

<div id="unlockModal">
  <div class="modal-box">
    <h3>Sakshi AI Pro अनलॉक करें</h3>
    <p style="font-size:13px; color:#cbd5e1;">फ्री लिमिट पूरी हो गई है। अनलिमिटेड बात करने के लिए कोड डालें:</p>
    <input type="text" id="unlockCode" placeholder="कोड डालें (जैसे SAKSHI99)" />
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
    btn.innerText = isIncognito ? "प्राइवेट मोड: चालू" : "प्राइवेट मोड: बंद";
    statusEl.innerText = isIncognito ? "प्राइवेट मोड चालू (कुछ याद नहीं रखा जाएगा)" : "सामान्य मोड चालू";
  }

  function openUnlock() { document.getElementById('unlockModal').style.display = 'flex'; }

  async function unlockApp() {
    const code = document.getElementById('unlockCode').value.trim();
    const res = await fetch('/unlock', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({device_id: deviceId, code: code})
    });
    const data = await res.json();
    alert(data.message);
    if (data.success) document.getElementById('unlockModal').style.display = 'none';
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
  const recognition = SpeechRecognition ? new SpeechRecognition() : null;
  if (recognition) {
    recognition.lang = 'hi-IN';
    recognition.interimResults = false;
  }

  function startListening() {
    if (!recognition) {
      statusEl.innerText = "आपके ब्राउज़र में वॉइस सपोर्ट नहीं है";
      return;
    }
    try {
      orb.classList.add('listening');
      statusEl.innerText = "सुन रही हूँ... बोलिए";
      recognition.start();
    } catch (e) {}
  }

  if (recognition) {
    recognition.onresult = async (event) => {
      orb.classList.remove('listening');
      const userText = event.results[0][0].transcript;
      statusEl.innerText = "आप: " + userText;
      subtitleEl.innerText = "सोच रही हूँ...";

      try {
        const res = await fetch('/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            device_id: deviceId,
            message: userText,
            incognito: isIncognito
          })
        });
        const data = await res.json();

        if (data.locked) {
          openUnlock();
          return;
        }

        subtitleEl.innerText = data.reply;
        handleActions(data.action);
        speakReply(data.reply, data.has_audio);
      } catch (err) {
        statusEl.innerText = "नेटवर्क एरर आया है";
      }
    };

    recognition.onerror = () => {
      orb.classList.remove('listening');
      statusEl.innerText = "दोबारा बोलने के लिए टैप करें";
    };
  }

  function handleActions(action) {
    if (action === 'OPEN_WA') window.open('https://wa.me', '_blank');
    if (action === 'OPEN_YT') window.open('https://youtube.com', '_blank');
    if (action === 'OPEN_SET') alert("फ़ोन की सेटिंग्स खोलने के लिए Android ऐप परमिशन ज़रूरी है।");
  }

  function speakBrowserVoice(text) {
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = 'hi-IN';
    utter.onend = () => {
      orb.classList.remove('speaking');
      if (autoContinue) startListening();
    };
    window.speechSynthesis.speak(utter);
  }

  function speakReply(text, hasAudio) {
    orb.classList.add('speaking');
    statusEl.innerText = "साक्षी बोल रही है...";

    if (hasAudio) {
      player.src = '/audio?t=' + new Date().getTime();
      player.play().catch(() => {
        speakBrowserVoice(text);
      });
      player.onended = () => {
        orb.classList.remove('speaking');
        if (autoContinue) startListening();
      };
    } else {
      speakBrowserVoice(text);
    }
  }
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    device_id = data.get("device_id", "guest")
    user_msg = data.get("message", "").strip()
    incognito = data.get("incognito", False)

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT msg_count, is_pro FROM users WHERE device_id=?", (device_id,))
    row = c.fetchone()

    if not row:
        c.execute("INSERT INTO users (device_id, msg_count, is_pro) VALUES (?, 0, 0)", (device_id,))
        msg_count, is_pro = 0, 0
    else:
        msg_count, is_pro = row

    if not is_pro and msg_count >= FREE_LIMIT:
        conn.close()
        return jsonify({"locked": True, "reply": "आपकी फ्री लिमिट पूरी हो गई है।"})

    history = []
    if not incognito:
        c.execute("SELECT role, content FROM memory WHERE device_id=? ORDER BY id DESC LIMIT 6", (device_id,))
        past = c.fetchall()[::-1]
        history = [{"role": r, "content": m} for r, m in past]

    raw_reply = ask_ai(user_msg, history)

    action = None
    if "[ACTION:OPEN_WA]" in raw_reply:
        action = "OPEN_WA"
    elif "[ACTION:OPEN_YT]" in raw_reply:
        action = "OPEN_YT"
    elif "[ACTION:OPEN_SET]" in raw_reply:
        action = "OPEN_SET"

    note_match = re.search(r'\[SAVE_NOTE:\s*(.*?)\]', raw_reply)
    if note_match and not incognito:
        c.execute("INSERT INTO notes (device_id, note_text) VALUES (?, ?)", (device_id, note_match.group(1)))

    clean_reply = re.sub(r'\[.*?\]', '', raw_reply).strip()

    if not incognito:
        c.execute("INSERT INTO memory (device_id, role, content) VALUES (?, 'user', ?)", (device_id, user_msg))
        c.execute("INSERT INTO memory (device_id, role, content) VALUES (?, 'assistant', ?)", (device_id, clean_reply))

    c.execute("UPDATE users SET msg_count = msg_count + 1 WHERE device_id=?", (device_id,))
    conn.commit()
    conn.close()

    has_audio = generate_voice(clean_reply)
    return jsonify({"locked": False, "reply": clean_reply, "action": action, "has_audio": has_audio})


@app.route("/unlock", methods=["POST"])
def unlock():
    data = request.json
    device_id = data.get("device_id", "")
    code = data.get("code", "")

    if code == MASTER_UNLOCK_CODE:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("UPDATE users SET is_pro=1 WHERE device_id=?", (device_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "बधाई हो! Sakshi AI Pro अनलॉक हो गया है।"})
    return jsonify({"success": False, "message": "गलत कोड! कृपया सही कोड डालें।"})


@app.route("/audio")
def audio():
    if os.path.exists(AUDIO_FILE):
        return send_file(AUDIO_FILE, mimetype="audio/mpeg")
    return "", 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
