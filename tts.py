import hashlib
from pathlib import Path
from flask import Blueprint, request, send_file, abort
from gtts import gTTS

tts = Blueprint("tts", __name__)
AUDIO = Path(__file__).with_name("audio")

@tts.route("/tts")
def speak():
    text = request.args.get("text", "").strip()
    if not text or len(text) > 300:
        abort(400)
    AUDIO.mkdir(exist_ok=True)
    path = AUDIO / (hashlib.sha1(text.encode()).hexdigest() + ".mp3")
    if not path.exists():
        temp = path.with_suffix(".tmp")
        try:
            gTTS(text, lang="fr", timeout=10).save(str(temp))
            temp.replace(path)
        except Exception as e:
            print("TTS failed:", e)
            temp.unlink(missing_ok=True)
            abort(503)
    return send_file(path, mimetype="audio/mpeg")
