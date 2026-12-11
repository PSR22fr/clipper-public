"""make_short.py ID - build one context Short end to end with almost no Claude involvement:
DeepSeek (webai) picks the cuts from the transcript, ElevenLabs/Cartesia makes the hook, Whisper checks it,
GitHub Actions renders it, the result is downloaded with a frame sheet. Template: shorts/d06."""
import base64, json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, r"C:\Users\rauna\Code\webai")
JOB = [sys.executable, r"C:\Users\rauna\.claude\jobs-tools\job.py", "set"]
bid = sys.argv[1]
brief = next(b for b in json.load(open(ROOT / "shorts/briefs.json", encoding="utf-8")) if b["id"] == bid)
D = ROOT / "shorts" / bid; A = D / "assets"; A.mkdir(parents=True, exist_ok=True)
T = ROOT / "shorts/d06/assets"
def status(pct, detail, state="running"):
    subprocess.run(JOB + [f"Short {bid}: {brief['title'].replace('|', ' ')}", "--pct", str(pct), "--detail", detail, "--state", state])
for f in ["music.mp3", "whoosh.mp3", "Inter-Black.ttf", "Inter-Bold.ttf", "avatar.jpg", "src_words.json",
          "vo_end_bet.mp3", "vo_end_bet.json", "vo_outro.mp3", "vo_outro.json"]:
    shutil.copy(T / f, A / f)
words = json.load(open(T / "src_words.json", encoding="utf-8"))

# 1. cuts from DeepSeek
status(5, "DeepSeek: picking the cuts")
lo, hi = brief["range"]
wl = " ".join(f"{ms/1000:.1f}:{w}" for ms, w in words if lo <= ms / 1000 <= hi)
prompt = f"""You are editing a vertical YouTube Short from a Minecraft video (the creator is named in the spec). Below are the creator's words with start times in seconds (time:word).
Story to tell: {brief['about']}.
Pick 4 to 9 continuous cuts of the creator's own speech that tell this story clearly: setup, attempt, failure if any, payoff. Rules:
- total length of all cuts 28 to 42 seconds; each cut 1.5 to 12 seconds
- start each cut at the start time of a word and end it 0.3 s after the last word's start time + its length (use the next word's start time when in doubt)
- cut out filler, long farming parts, sponsor/subscribe talk and anything about the 5 challenges or the bet with his friend
- cuts in chronological order, not overlapping
- also pick hook_src: the start time of the most visual payoff moment (the hook footage plays 6 seconds from there)
- zoom: set "zoom": 1.18 on the single payoff cut
Reply with ONLY this JSON, no prose: {{"hook_src": 0.0, "cuts": [{{"in": 0.0, "out": 0.0, "says": "short quote"}}]}}

WORDS:
{wl}"""
spec_cuts = None
if (D / "cuts.json").exists():  # already picked (e.g. tools/cuts_by_words.py): no browser needed
    spec_cuts = json.loads((D / "cuts.json").read_text(encoding="utf-8"))
else:
    import ai
    if not ai.up(): ai.start()
for attempt in range(0 if spec_cuts else 3):
    try:
        txt = ai.ask("ds", prompt, False, None)
    except Exception:
        txt = "[webai error]"
    if "[webai error" in txt:  # webai returns browser errors as text: restart it and retry
        subprocess.run([sys.executable, r"C:\Users\rauna\Code\webai\ai.py", "stop"], capture_output=True)
        ai.start(); continue
    m = re.search(r"\{.*\}", txt, re.S)
    try:
        c = json.loads(m.group(0))
        cuts = [x for x in c["cuts"] if lo - 1 <= x["in"] < x["out"] <= hi + 1]
        total = sum(x["out"] - x["in"] for x in cuts)
        if cuts and 20 <= total <= 50 and all(cuts[i]["out"] <= cuts[i + 1]["in"] + 0.05 for i in range(len(cuts) - 1)):
            spec_cuts = c; break
        prompt += f"\n\nYour last answer totalled {total:.0f} s or broke a rule. Try again, JSON only."
    except Exception:
        prompt += "\n\nReply with valid JSON only."
if not spec_cuts:
    status(5, "DeepSeek could not pick valid cuts", "failed"); sys.exit(1)
(D / "cuts.json").write_text(json.dumps(spec_cuts, indent=1), encoding="utf-8")

# 2. hook voice: question + shout, checked by Whisper
status(20, "Voice: hook takes")
def parse(al):
    out, cur, st, tag = [], "", None, False
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "[": tag = True; continue
        if ch == "]": tag = False; continue
        if tag: continue
        if ch == " ":
            if cur: out.append([cur, st, last]); cur = ""
            continue
        if not cur: st = s
        cur += ch; last = e
    if cur: out.append([cur, st, last])
    return out
def eleven(text):
    req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/TX3LPaxmHKxFdv7VOQHJ/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": "eleven_v3", "voice_settings": {"stability": 0.0, "similarity_boost": 0.75}}).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req, timeout=120))
    return base64.b64decode(d["audio_base64"]), parse(d["alignment"])
def cartesia(text):  # fallback when ElevenLabs credits run out
    clean = re.sub(r"\[.*?\]\s*", "", text)
    req = urllib.request.Request("https://api.cartesia.ai/tts/bytes", data=json.dumps({
        "model_id": "sonic-latest", "transcript": clean, "voice": {"mode": "id", "id": "a0e99841-438c-4a64-b679-ae501e7d6091"},
        "output_format": {"container": "mp3", "sample_rate": 44100, "bit_rate": 128000},
        "generation_config": {"emotion": ["surprise:high"] if clean.isupper() or "!" in clean else []}}).encode(),
        headers={"X-API-Key": os.environ["CARTESIA_API_KEY"], "Cartesia-Version": "2025-04-16", "Content-Type": "application/json"})
    audio = urllib.request.urlopen(req, timeout=120).read()
    p = A / "_tmp.mp3"; p.write_bytes(audio)
    return audio, whisper_words(p)
def whisper(p, words=False):
    args = ["curl", "-s", "https://api.groq.com/openai/v1/audio/transcriptions", "-H", f"Authorization: Bearer {os.environ['GROQ_API_KEY']}",
            "-F", f"file=@{p}", "-F", "model=whisper-large-v3", "-F", "language=en"]
    if words: args += ["-F", "response_format=verbose_json", "-F", "timestamp_granularities[]=word"]
    return json.loads(subprocess.run(args, capture_output=True, text=True).stdout)
def whisper_words(p):
    return [[w["word"].strip(), w["start"], w["end"]] for w in whisper(p, True).get("words", [])]
def tts(text):
    try: return eleven(text)
    except urllib.error.HTTPError as e:
        print("ElevenLabs failed", e.code, "-> Cartesia"); return cartesia(text)
def good(p, text):
    heard = whisper(p).get("text", "").lower()
    need = [w for w in ("minecraft",) if w in text.lower()]
    return all(heard.count(w) >= text.lower().count(w) for w in need), heard
best = None
for take in range(3):
    qa, qw = tts(f"[curious, slightly suspicious] {brief['q']}")
    sa, sw = tts(f"[shouting at the top of his lungs, in total disbelief] {brief['shout']}")
    (A / "q.mp3").write_bytes(qa); (A / "s.mp3").write_bytes(sa)
    ok1, h1 = good(A / "q.mp3", brief["q"]); ok2, h2 = good(A / "s.mp3", brief["shout"])
    print(f"take {take+1}: q='{h1}' shout='{h2}'")
    if ok1 and ok2: best = (qw, sw); break
if not best:
    best = (qw, sw); print("using last take (Whisper check not passed)")
qw, sw = best; qd = qw[-1][2] + 0.12
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A / "q.mp3", "-i", A / "s.mp3", "-filter_complex",
    f"[0:a]atrim=0:{qd},asetpts=N/SR/TB,aresample=44100[a];[1:a]aresample=44100,volume=6dB,alimiter=limit=0.98[b];[a][b]concat=n=2:v=0:a=1[o]",
    "-map", "[o]", "-b:a", "192k", A / "hook.mp3"], check=True)
hw = qw + [[w.upper(), s + qd, e + qd] for w, s, e in sw]
(A / "hook.json").write_text(json.dumps({"text": brief["q"] + " " + brief["shout"], "words": hw}), encoding="utf-8")

# 3. spec from the d06 template
segs = [{"kind": "vo", "vo": "hook", "src": spec_cuts["hook_src"], "norm": False, "gain_db": 6}]
for c in spec_cuts["cuts"]:
    seg = {"kind": "az", "in": round(c["in"], 2), "out": round(c["out"], 2)}
    if c.get("zoom"): seg["zoom"] = 1.18
    segs.append(seg)
tmpl = json.load(open(ROOT / "shorts/d06/spec.json", encoding="utf-8"))
segs += [s for s in tmpl["segments"] if s.get("vo") == "vo_end_bet" or s["kind"] == "outro" or (s["kind"] == "az" and s["in"] > 2000)]
spec = {**tmpl, "title": brief["title"], "segments": segs}
(D / "spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")

# 4. render on GitHub Actions
status(30, "GitHub: pushing")
git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
git("add", "-A", f"shorts/{bid}"); git("commit", "-qm", f"Short {bid}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
for _ in range(3):
    if git("push", "-q").returncode == 0: break
    git("pull", "--rebase", "-q")
before = subprocess.run(["gh", "run", "list", "-R", "PSR22fr/clipper-public", "-w", "short.yml", "-L", "1", "--json", "databaseId", "--jq", ".[0].databaseId"], capture_output=True, text=True).stdout.strip()
subprocess.run(["gh", "workflow", "run", "short.yml", "-R", "PSR22fr/clipper-public", "-f", f"spec=shorts/{bid}/spec.json"], check=True)
rid = before
while rid == before:
    time.sleep(5)
    rid = subprocess.run(["gh", "run", "list", "-R", "PSR22fr/clipper-public", "-w", "short.yml", "-L", "1", "--json", "databaseId", "--jq", ".[0].databaseId"], capture_output=True, text=True).stdout.strip()
t0 = time.time()
while True:
    st = subprocess.run(["gh", "run", "view", rid, "-R", "PSR22fr/clipper-public", "--json", "status,conclusion", "--jq", '.status+" "+.conclusion'], capture_output=True, text=True).stdout.strip()
    if st.startswith("completed"): break
    el = time.time() - t0
    subprocess.run(JOB + [f"Short {bid}: {brief['title'].replace('|', ' ')}", "--pct", str(min(95, 30 + el / 280 * 65)), "--eta", str(max(5, 280 - el)), "--detail", "GitHub: rendering"])
    time.sleep(10)
if not st.endswith("success"):
    status(95, f"render failed (run {rid})", "failed"); sys.exit(1)
out = ROOT / "out" / bid; shutil.rmtree(out, ignore_errors=True)
subprocess.run(["gh", "run", "download", rid, "-R", "PSR22fr/clipper-public", "-n", "short", "-D", out], check=True)
final = next(out.rglob("final.mp4")); mp4 = out / f"{bid}.mp4"; final.replace(mp4)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4], capture_output=True, text=True).stdout)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"fps=10/{dur:.1f},scale=160:-1,tile=10x1", "-frames:v", "1", out / "sheet.jpg"])
status(100, f"done, {dur:.0f} s", "done")
print(f"DONE {mp4} {dur:.1f}s")
