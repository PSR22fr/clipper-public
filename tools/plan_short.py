"""plan_short.py PLAN.json [ID ...] - turn a plan into shorts/ID/{spec,voice}.json + word-timed captions.
Plan: {ID: {title, preview, outro: [5 lines], outro_src, avatar_from, hook: {q, shout, src}, lines: {...}, parts: [...]}}
part = [in, out, "exact caption text", {pic, zoom, crop}?] for the creator's audio, or {"vo": name, "src": s, "crop"?: [...]}.
Each cut is transcribed by Whisper; its timings are mapped onto the caption text and differences are printed."""
import difflib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parents[1]; P = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
n = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
def heard(src, a, d):
    t = R / "out/prev/_cut.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", src, "-vn", "-ac", "1", "-ar", "16000", t], check=True)
    for _ in range(8):
        r = subprocess.run(["curl", "-s", "https://api.groq.com/openai/v1/audio/transcriptions", "-H", f"Authorization: Bearer {os.environ['GROQ_API_KEY']}",
            "-F", f"file=@{t}", "-F", "model=whisper-large-v3", "-F", "language=en", "-F", "response_format=verbose_json", "-F", "timestamp_granularities[]=word",
            "-F", "prompt=Maksha, Finbex, Giraffy, Kibax, netherite, god mace"], capture_output=True, text=True, encoding="utf-8")
        j = json.loads(r.stdout or "{}")
        if "text" in j: return [(w["word"].strip(), w["start"], w["end"]) for w in j.get("words") or []]
        time.sleep(15)  # rate limit
    raise SystemExit(f"Whisper failed: {r.stdout[:300]}")
for i in sys.argv[2:] or P:
    p = P[i]; D = R / "shorts" / i; A = D / "assets"; A.mkdir(parents=True, exist_ok=True)
    for f in ["music.mp3", "whoosh.mp3", "Inter-Black.ttf", "Inter-Bold.ttf", "avatar.jpg"]: shutil.copy(R / "shorts" / p["avatar_from"] / "assets" / f, A / f)
    words, segs, tot = [], [{"kind": "vo", "vo": "hook", "src": p["hook"]["src"], "norm": False, "gain_db": 6}], 0
    print(f"\n### {i} {p['title']}")
    for x in p["parts"]:
        if isinstance(x, dict): segs.append({"kind": "vo", **x}); continue
        a, b, text, *o = x; d = round(b - a, 2); tot += d
        segs.append({"kind": "az", "in": a, "out": b, **(o[0] if o else {})})
        H = heard(R / p["preview"], a, d); T = text.split()
        print(f"  {a}-{b} heard: {' '.join(h[0] for h in H)}" + ("" if [n(h[0]) for h in H] == [n(t) for t in T] else f"\n      caption: {text}"))
        if not T: continue
        st = [None] * len(T)
        for m in difflib.SequenceMatcher(None, [n(t) for t in T], [n(h[0]) for h in H], autojunk=False).get_matching_blocks():
            for k in range(m.size): st[m.a + k] = H[m.b + k][1]
        pts = [(-1, 0.0)] + [(k, s) for k, s in enumerate(st) if s is not None] + [(len(T), d - 0.1)]
        for k in range(len(T)):  # fill unmatched words between their neighbours
            if st[k] is None:
                l = max(q for q in pts if q[0] < k); r = min(q for q in pts if q[0] > k)
                st[k] = l[1] + (r[1] - l[1]) * (k - l[0]) / (r[0] - l[0])
        last = -0.05
        for s, t in zip(st, T): last = min(max(s, last + 0.05), d - 0.08); words.append([int((a + last) * 1000) + 1, t])
    segs.append({"kind": "outro", "vo": "vo_outro", "dur": 4.0, "src": p["outro_src"], "lines": p["outro"]})
    (A / "src_words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    (D / "voice.json").write_text(json.dumps({"hook": {k: p["hook"][k] for k in ("q", "shout")}, "lines": p.get("lines", {})}, indent=1), encoding="utf-8")
    (D / "spec.json").write_text(json.dumps({"title": p["title"], "source": "src/full.mp4", "segments": segs, "music": {"file": "music.mp3", "vol": 0.1},
        "whoosh": {"file": "whoosh.mp3", "vol": 0.35}}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"  creator audio {tot:.1f}s")
