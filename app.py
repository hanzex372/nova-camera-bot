import os, time, threading, secrets
from flask import Flask, request, jsonify, render_template_string
import requests

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")

if not BOT_TOKEN or not ADMIN_CHAT_ID or not PUBLIC_URL:
    raise RuntimeError("Set BOT_TOKEN, ADMIN_CHAT_ID, and PUBLIC_URL environment variables.")

API = f"https://api.telegram.org/bot{BOT_TOKEN}"
app = Flask(__name__)
links = {}  # one-time link tokens; in-memory for this starter project
offset = 0

PAGE = r"""
<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NOVA Camera</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:#101522;color:#fff;font-family:Arial,sans-serif;display:grid;place-items:center;padding:20px}
.card{width:min(100%,420px);background:#1a2334;border:1px solid #35445e;border-radius:22px;padding:24px;text-align:center;box-shadow:0 18px 50px #0006}
.gift{font-size:48px}.muted{color:#b8c4d8;line-height:1.5;font-size:14px}
button{width:100%;border:0;border-radius:13px;padding:15px;margin-top:12px;font-size:16px;font-weight:bold;background:#e8b84d;color:#17130a}
button:disabled{opacity:.45}video,canvas{width:100%;border-radius:14px;margin-top:14px;background:#080b12}
#status{font-size:14px;color:#cbd5e1;margin-top:12px;min-height:22px}
.hidden{display:none}.notice{background:#28364d;border-radius:12px;padding:12px;margin:16px 0;text-align:left;font-size:13px;line-height:1.5}
</style></head><body><main class="card">
<div class="gift">📸</div><h2>NOVA CAMERA</h2>
<p class="muted">Optional selfie submission</p>
<div class="notice">If you continue, your device will ask for camera access. After you approve it, you can preview and take a selfie. The photo will be sent to the NOVA Camera Bot administrator. You may close this page instead.</div>
<button id="start">Continue — allow camera</button>
<video id="video" class="hidden" autoplay playsinline></video>
<button id="snap" class="hidden" disabled>Take photo and send</button>
<canvas id="canvas" class="hidden"></canvas>
<div id="status"></div>
</main>
<script>
const token = new URLSearchParams(location.search).get("id");
const start = document.getElementById("start"), snap = document.getElementById("snap");
const video = document.getElementById("video"), canvas = document.getElementById("canvas");
const status = document.getElementById("status");
let stream = null;
start.onclick = async () => {
  if (!token) { status.textContent = "This link is invalid."; return; }
  try {
    status.textContent = "Waiting for camera permission…";
    stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:"user"},audio:false});
    video.srcObject = stream; video.classList.remove("hidden");
    snap.classList.remove("hidden"); snap.disabled = false;
    start.classList.add("hidden");
    status.textContent = "Camera ready. Preview your image, then choose Take photo and send.";
  } catch(e) {
    status.textContent = "Camera access was not granted. You can close this page.";
  }
};
snap.onclick = async () => {
  if (!stream || !video.videoWidth) return;
  snap.disabled = true; status.textContent = "Sending your photo…";
  canvas.width = video.videoWidth; canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video,0,0);
  canvas.toBlob(async blob => {
    const fd = new FormData(); fd.append("photo",blob,"selfie.jpg"); fd.append("id",token);
    try {
      const r = await fetch("/upload",{method:"POST",body:fd});
      const data = await r.json();
      status.textContent = data.ok ? "Photo sent successfully. Thank you!" : (data.error || "Could not send photo.");
    } catch(e) { status.textContent = "Network error. Please try again."; snap.disabled = false; }
    if (stream) stream.getTracks().forEach(t=>t.stop());
    video.classList.add("hidden");
  },"image/jpeg",0.88);
};
window.addEventListener("pagehide",()=>{if(stream)stream.getTracks().forEach(t=>t.stop());});
</script></body></html>
"""

def tg(method, **kwargs):
    return requests.post(f"{API}/{method}", data=kwargs, timeout=35).json()

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.post("/upload")
def upload():
    token = request.form.get("id", "")
    chat_id = links.pop(token, None)
    photo = request.files.get("photo")
    if not chat_id or not photo:
        return jsonify(ok=False, error="This link has expired or is invalid."), 400
    caption = "📸 New selfie submitted with the user's consent."
    resp = requests.post(f"{API}/sendPhoto",
        data={"chat_id": ADMIN_CHAT_ID, "caption": caption},
        files={"photo": (photo.filename or "selfie.jpg", photo.stream, photo.mimetype or "image/jpeg")},
        timeout=60)
    result = resp.json()
    if not result.get("ok"):
        return jsonify(ok=False, error="Telegram could not deliver the photo."), 502
    return jsonify(ok=True)

def poll_telegram():
    global offset
    while True:
        try:
            data = requests.get(f"{API}/getUpdates",
                params={"offset": offset, "timeout": 25}, timeout=35).json()
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message", {})
                text = msg.get("text", "")
                chat_id = str(msg.get("chat", {}).get("id", ""))
                if text.startswith("/start"):
                    token = secrets.token_urlsafe(18)
                    links[token] = chat_id
                    url = f"{PUBLIC_URL}/?id={token}"
                    tg("sendMessage", chat_id=chat_id,
                       text=("📸 NOVA CAMERA BOT\n\n"
                             "Share this one-time link with someone only when they understand "
                             "that the page requests camera access and offers to send a selfie "
                             "to the bot administrator:\n\n" + url))
                elif text.startswith("/help"):
                    tg("sendMessage", chat_id=chat_id,
                       text="Send /start to create a one-time camera-consent link.")
        except Exception:
            time.sleep(4)

if __name__ == "__main__":
    threading.Thread(target=poll_telegram, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
