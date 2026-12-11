"""voice_line.py SHORT_ID - voice shorts/ID/voice.json with ElevenLabs (Liam, eleven_v3) and check it with Whisper.
voice.json: {"hook": {"q": "...", "shout": "..."}, "lines": {"name": "[tone] text"}}. Existing files are kept."""
import base64, json, os, re, subprocess, sys, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
D = Path(__file__).resolve().parents[1] / "shorts" / sys.argv[1]; A = D / "assets"
V = json.loads((D / "voice.json").read_text(encoding="utf-8"))
def eleven(text, name):
    req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/TX3LPaxmHKxFdv7VOQHJ/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": "eleven_v3", "voice_settings": {"stability": 0.0, "similarity_boost": 0.75}}).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=120)); p = A / f"{name}.mp3"; p.write_bytes(base64.b64decode(d["audio_base64"]))
    al, out, cur, tag = d["alignment"], [], "", False
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "[": tag = True
        elif ch == "]": tag = False
        elif tag: pass
        elif ch == " ":
            if cur: out.append([cur, st, last]); cur = ""
        else:
            if not cur: st = s
            cur += ch; last = e
    if cur: out.append([cur, st, last])
    r = subprocess.run(["curl", "-s", "https://api.groq.com/openai/v1/audio/transcriptions", "-H", f"Authorization: Bearer {os.environ['GROQ_API_KEY']}",
        "-F", f"file=@{p}", "-F", "model=whisper-large-v3", "-F", "language=en"], capture_output=True, text=True, encoding="utf-8")
    print(f"{name}: {out[-1][2]:.1f}s heard: {json.loads(r.stdout).get('text')}")
    return p, out
save = lambda name, words: (A / f"{name}.json").write_text(json.dumps({"words": words}), encoding="utf-8")
if "hook" in V and not (A / "hook.mp3").exists():
    q, qw = eleven("[curious, slightly suspicious] " + V["hook"]["q"], "q")
    s, sw = eleven("[shouting at the top of his lungs, in total disbelief] " + V["hook"]["shout"], "s")
    qd = qw[-1][2] + 0.12
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", q, "-i", s, "-filter_complex",
        f"[0:a]atrim=0:{qd},asetpts=N/SR/TB,aresample=44100[a];[1:a]aresample=44100,volume=6dB,alimiter=limit=0.98[b];[a][b]concat=n=2:v=0:a=1[o]",
        "-map", "[o]", "-b:a", "192k", A / "hook.mp3"], check=True)
    save("hook", qw + [[w.upper(), a + qd, b + qd] for w, a, b in sw])
for name, text in V["lines"].items():
    if not (A / f"{name}.mp3").exists(): save(name, eleven(text, name)[1])
