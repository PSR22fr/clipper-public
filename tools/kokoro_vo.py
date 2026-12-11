"""kokoro_vo.py SHORT_DIR - voice shorts/ID/voice.json with Kokoro (free, commercial OK). Runs on GitHub Actions.
voice.json: {"voice": "am_puck", "hook": {"q": "...", "shout": "..."}, "lines": {"vo_outro": "..."}}
Writes assets/hook.mp3 + hook.json and assets/<line>.mp3 + .json (word times spread by characters)."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
D = Path(sys.argv[1]); A = D / "assets"; v = json.loads((D / "voice.json").read_text(encoding="utf-8"))
k = Kokoro("models/kokoro-v1.0.onnx", "models/voices-v1.0.bin"); VOICE = v.get("voice", "am_puck")
def say(text, speed):
    a, sr = k.create(re.sub(r"\[.*?\]\s*", "", text), voice=VOICE, speed=speed, lang="en-us")
    nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 800): nz[-1] + 2400] if len(nz) else a
    return a, sr
def timed(text, n, sr, off=0.0, upper=False):
    ws = re.sub(r"\[.*?\]\s*", "", text).split(); tot = sum(len(w) + 1 for w in ws); d = n / sr; t = 0.0; out = []
    for w in ws:
        dd = d * (len(w) + 1) / tot; out.append([w.upper() if upper else w, round(off + t, 3), round(off + t + dd * 0.9, 3)]); t += dd
    return out
def mp3(a, sr, p, gain=0):
    w = A / "_t.wav"; sf.write(w, a, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, "-af", f"volume={gain}dB,alimiter=limit=0.97,aresample=44100", "-b:a", "192k", p], check=True); w.unlink()
q, sr = say(v["hook"]["q"], 1.05); s, _ = say(v["hook"]["shout"], 1.12)
gap = np.zeros(int(sr * 0.12), dtype=q.dtype)
mp3(np.concatenate([q, gap, s * 1.8]), sr, A / "hook.mp3")
words = timed(v["hook"]["q"], len(q), sr) + timed(v["hook"]["shout"], len(s), sr, (len(q) + len(gap)) / sr, True)
(A / "hook.json").write_text(json.dumps({"text": v["hook"]["q"] + " " + v["hook"]["shout"], "words": words}), encoding="utf-8")
for name, text in v.get("lines", {}).items():
    a, sr = say(text, 1.0); mp3(a, sr, A / f"{name}.mp3")
    (A / f"{name}.json").write_text(json.dumps({"text": text, "words": timed(text, len(a), sr)}), encoding="utf-8")
print("voiced", D)
