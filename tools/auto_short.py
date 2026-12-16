"""auto_short.py ID YT_ID [ID YT_ID ...] - make CC BY Minecraft Shorts with almost no Claude and no PC rendering.
Local (network only): licence check + captions (yt-dlp), Gemini picks the story and writes the hook, spec is written.
Cloud (GitHub Actions short.yml): downloads only the needed section, Kokoro voices the hook, renders.
Result: out/ID/ID.mp4 + sheet.jpg, and shorts/ID/upload.json (title + description for the uploader)."""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]; REPO = "PSR22fr/clipper-public"
JOB = [sys.executable, r"C:\Users\rauna\.claude\jobs-tools\job.py", "set"]
TPL = ROOT / "shorts/m01/assets"
def job(name, pct, detail, state="running"): subprocess.run(JOB + [name, "--pct", str(pct), "--detail", detail, "--state", state], capture_output=True)
def ytj(*a): return subprocess.run(["yt-dlp", "--no-warnings", *a], capture_output=True, text=True, encoding="utf-8")
def gemini(prompt):
    for m in ["gemini-3-flash-preview", "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3.1-flash-lite-preview"]:
        for _ in range(3):
            try:
                req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}",
                    data=json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6}}).encode(),
                    headers={"Content-Type": "application/json"})
                d = json.load(urllib.request.urlopen(req, timeout=240))
                return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                print("gemini", m, e)
                if "429" in str(e) or "404" in str(e): time.sleep(2); break  # daily quota used up: next model
                time.sleep(8)
    raise RuntimeError("Gemini failed")
def clean(s): return re.sub(r"[:%\\]", "", s.replace("'", "’")).strip()
def split2(t, n=22):
    w = clean(t).split(); a = ""
    while w and len(a + " " + w[0]) <= n: a = (a + " " + w.pop(0)).strip()
    b = " ".join(w); return a, (b[:n - 1] + "…" if len(b) > n else b)

def prep(sid, yt):
    name = f"Short {sid}"; D = ROOT / "shorts" / sid; A = D / "assets"
    job(name, 3, "licence + captions")
    meta = json.loads(ytj("-j", "--skip-download", f"https://www.youtube.com/watch?v={yt}").stdout)
    if "Creative Commons" not in (meta.get("license") or ""): raise RuntimeError("not CC BY: " + str(meta.get("license")))
    tmp = ROOT / "out" / "_cap" / yt; tmp.mkdir(parents=True, exist_ok=True)
    ytj("--skip-download", "--write-auto-subs", "--sub-langs", "en.*,en", "--sub-format", "json3", "-o", str(tmp / "c"), f"https://www.youtube.com/watch?v={yt}")
    cap = sorted(tmp.glob("*.json3"), key=lambda p: ("orig" not in p.name, len(p.name)))
    if not cap: raise RuntimeError("no English captions")
    words = []
    for e in json.load(open(cap[0], encoding="utf-8")).get("events", []):
        for s in e.get("segs", []) or []:
            w = s.get("utf8", "").strip()
            if w and w != "\n": words.append([e["tStartMs"] + s.get("tOffsetMs", 0), w])
    if len(words) < 300: raise RuntimeError("too few caption words")
    job(name, 10, "Gemini: picking the story")
    wl = " ".join(f"{ms/1000:.1f}:{w}" for ms, w in words)
    prompt = f"""You edit viral vertical YouTube Shorts from long Minecraft videos (clipping channel "Patched Soon"). Video: "{meta['title']}" by {meta['channel']}.
Below are the creator's words with start times in seconds (time:word), from auto captions.
Find the ONE most viral self-contained moment or mini-story (a clutch, a betrayal, a funny fail, a crazy trick, a big reveal) and cut it into a 30-45 second Short:
- 4 to 9 continuous cuts of the creator's own speech, chronological, not overlapping, each 1.5-12 s, total 28-45 s; the story must make sense to someone who never saw the video (setup, attempt, payoff)
- each cut starts at a word's start time and ends just after the last word (use the next word's start time)
- skip intros, sponsor, subscribe talk, long grinding
- hook_src: start time of the most visual payoff moment (6 s of it plays under the hook)
- zoom: true on the single payoff cut
- hook_q: a curious question in simple words, 7-14 words, mentioning Minecraft, ending in "...?" (e.g. "Did this Minecraft player really trap his friend in bedrock...?")
- shout: 2-5 shouted words that land the surprise, e.g. "WITH ONE BLOCK?!"
- title: 2 short lines for the top of the video, max 16 characters each, all caps, joined by "|" (e.g. "HE TRAPPED|HIS FRIEND?")
- yt_title: the YouTube Short title, max 60 characters, curiosity style, no clickbait lies
Reply with ONLY JSON: {{"hook_q": "", "shout": "", "title": "", "yt_title": "", "hook_src": 0.0, "cuts": [{{"in": 0.0, "out": 0.0, "says": "", "zoom": false}}]}}

WORDS:
{wl}"""
    for attempt in range(3):
        c = gemini(prompt)
        cuts = sorted(c.get("cuts", []), key=lambda x: x["in"]); tot = sum(x["out"] - x["in"] for x in cuts)
        ok = cuts and 24 <= tot <= 50 and all(0 < x["out"] - x["in"] <= 14 for x in cuts) and all(cuts[i]["out"] <= cuts[i + 1]["in"] + 0.05 for i in range(len(cuts) - 1))
        if ok: break
        prompt += f"\n\nYour last answer totalled {tot:.0f} s or broke a rule. Try again, JSON only."
    else: raise RuntimeError("Gemini cuts invalid")
    hs = float(c["hook_src"]); lo = max(0, int(min([hs] + [x["in"] for x in cuts])) - 3); hi = int(max([hs + 7] + [x["out"] for x in cuts])) + 3
    D.mkdir(parents=True, exist_ok=True); A.mkdir(exist_ok=True)
    for f in ["music.mp3", "whoosh.mp3", "Inter-Black.ttf", "Inter-Bold.ttf"]: shutil.copy(TPL / f, A / f)
    (A / "src_words.json").write_text(json.dumps([[ms - lo * 1000, w] for ms, w in words if lo * 1000 <= ms <= hi * 1000]), encoding="utf-8")
    ch = ytj("--flat-playlist", "-J", "--playlist-items", "0", meta["channel_url"])
    av = None
    try:
        th = json.loads(ch.stdout).get("thumbnails", [])
        av = next((t["url"] for t in th if t.get("id") == "avatar_uncropped"), None) or next((t["url"] for t in th if (t.get("width") or 0) == (t.get("height") or 1)), None)
    except Exception: pass
    if av: urllib.request.urlretrieve(av, A / "_av"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A / "_av", "-vf", "scale=760:760:force_original_aspect_ratio=increase,crop=760:760", A / "avatar.jpg"]); (A / "_av").unlink()
    else: shutil.copy(TPL / "avatar.jpg", A / "avatar.jpg")
    handle = meta.get("uploader_id") or meta["channel"]; l1, l2 = split2(meta["title"])
    segs = [{"kind": "vo", "vo": "hook", "src": round(hs - lo, 2), "norm": False, "gain_db": 6}]
    for x in cuts:
        s = {"kind": "az", "in": round(x["in"] - lo, 2), "out": round(x["out"] - lo, 2)}
        if x.get("zoom"): s["zoom"] = 1.18
        segs.append(s)
    segs.append({"kind": "outro", "vo": "vo_outro", "dur": 4.0, "src": round(hs - lo, 2), "lines": ["FULL VIDEO ON", clean(handle), l1, l2, "CC BY, link in description"]})
    title = "|".join(clean(p)[:18] for p in c["title"].upper().split("|")[:2])
    spec = {"title": title, "source": "src/full.mp4", "segments": segs, "music": {"file": "music.mp3", "vol": 0.1}, "whoosh": {"file": "whoosh.mp3", "vol": 0.35}}
    (D / "spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    who = re.sub(r"\s+", " ", meta["channel"]).strip()
    (D / "voice.json").write_text(json.dumps({"voice": "am_puck", "hook": {"q": c["hook_q"], "shout": c["shout"]},
        "lines": {"vo_outro": f"Watch the full video on {who}'s channel."}}, indent=1, ensure_ascii=False), encoding="utf-8")
    (D / "upload.json").write_text(json.dumps({"id": sid, "title": c["yt_title"][:100], "source": yt, "section": f"{lo}-{hi}",
        "description": f'Clip from "{meta["title"]}" by {who} ({handle}).\nFull video: https://www.youtube.com/watch?v={yt}\nLicensed under Creative Commons Attribution (CC BY). Edited (cut, captions, voiceover) by Patched Soon.\n\n#minecraft #shorts',
        "licence_checked": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "license": meta.get("license"), "cuts": cuts}, indent=1, ensure_ascii=False), encoding="utf-8")
    return f"{lo}-{hi}"

def gh(*a): return subprocess.run(["gh", *a], capture_output=True, text=True).stdout.strip()
def git(*a): return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
pairs = list(zip(sys.argv[1::2], sys.argv[2::2])); ready = {}
for sid, yt in pairs:
    try:
        u = ROOT / "shorts" / sid / "upload.json"
        sec = json.loads(u.read_text(encoding="utf-8"))["section"] if u.exists() else prep(sid, yt)
        ready[sid] = (yt, sec); print("prepped", sid, yt, sec)
    except Exception as e: print("SKIP", sid, yt, e); job(f"Short {sid}", 100, f"skipped: {e}"[:80], "failed")
git("add", "-A", "shorts", "tools", ".github"); git("commit", "-qm", f"Auto Shorts {' '.join(ready)}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
for _ in range(3):
    if git("push", "-q").returncode == 0: break
    git("pull", "--rebase", "-q")
def source(sid, yt):  # YouTube blocks GitHub's runners: download here (network only) and hand it over as a release
    tag = f"src-{yt}"
    if gh("release", "view", tag, "-R", REPO, "--json", "assets", "--jq", ".assets[].name") == "full.mp4": return tag
    job(f"Short {sid}", 25, "downloading source (network only)")
    d = ROOT / "out" / "_src" / yt; d.mkdir(parents=True, exist_ok=True)
    for n in range(4):  # YouTube sometimes answers 403 halfway: wait and continue from the partial file
        if subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]", "--merge-output-format", "mp4",
                           "-o", str(d / "full.mp4"), f"https://www.youtube.com/watch?v={yt}"]).returncode == 0: break
        time.sleep(30 * (n + 1))
    else: raise RuntimeError("YouTube download failed 4 times")
    job(f"Short {sid}", 32, "uploading source to GitHub")
    subprocess.run(["gh", "release", "create", tag, str(d / "full.mp4"), "-R", REPO, "-t", f"Source: {yt} (CC BY)", "-n", f"https://www.youtube.com/watch?v={yt}"], check=True)
    shutil.rmtree(d, ignore_errors=True); return tag
runs = {}
for sid, (yt, sec) in ready.items():
    try: tag = source(sid, yt)
    except Exception as e: print("SKIP source", sid, e); job(f"Short {sid}", 30, "source download failed", "failed"); continue
    before = gh("run", "list", "-R", REPO, "-w", "short.yml", "-L", "1", "--json", "databaseId", "--jq", ".[0].databaseId")
    subprocess.run(["gh", "workflow", "run", "short.yml", "-R", REPO, "-f", f"spec=shorts/{sid}/spec.json", "-f", f"source_release={tag}", "-f", f"section={sec}"], check=True)
    rid = before
    while rid == before:
        time.sleep(4); rid = gh("run", "list", "-R", REPO, "-w", "short.yml", "-L", "1", "--json", "databaseId", "--jq", ".[0].databaseId")
    runs[sid] = rid; job(f"Short {sid}", 40, f"GitHub: rendering (run {rid})")
left = dict(runs)
while left:
    time.sleep(20)
    for sid, rid in list(left.items()):
        st = gh("run", "view", rid, "-R", REPO, "--json", "status,conclusion", "--jq", '.status+" "+.conclusion')
        if not st.startswith("completed"): continue
        del left[sid]
        if not st.endswith("success"): print("FAILED", sid, rid); job(f"Short {sid}", 95, f"render failed (run {rid})", "failed"); continue
        out = ROOT / "out" / sid; shutil.rmtree(out, ignore_errors=True)
        subprocess.run(["gh", "run", "download", rid, "-R", REPO, "-n", "short", "-D", out])
        f = next(out.rglob("final.mp4")); mp4 = out / f"{sid}.mp4"; f.replace(mp4)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4], capture_output=True, text=True).stdout)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"fps=10/{dur:.1f},scale=160:-1,tile=10x1", "-frames:v", "1", out / "sheet.jpg"])
        job(f"Short {sid}", 100, f"done, {dur:.0f} s", "done"); print("DONE", sid, f"{dur:.1f}s", mp4)
print("ALL-DONE")
