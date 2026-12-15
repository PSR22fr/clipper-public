"""plan_batch.py PREFIX N YT_ID... - plan Shorts without rendering: licence check, captions, Gemini picks the moment (auto_short.prep).
Writes shorts/plan-PREFIX.json; render later with auto_short.py PREFIX01 YT_ID ..."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src = (Path(__file__).parent / "auto_short.py").read_text(encoding="utf-8").split("\ndef gh(")[0]
g = {"__file__": str(Path(__file__).parent / "auto_short.py"), "__name__": "prep"}; exec(compile(src, "auto_short", "exec"), g)
ROOT = g["ROOT"]; pre, n, ids = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
def one(a):
    sid, yt = a; u = ROOT / "shorts" / sid / "upload.json"
    try:
        if not u.exists(): g["prep"](sid, yt)
        d = json.loads(u.read_text(encoding="utf-8")); v = json.loads((u.parent / "voice.json").read_text(encoding="utf-8")); s = json.loads((u.parent / "spec.json").read_text(encoding="utf-8"))
        r = {"id": sid, "source": yt, "yt_title": d["title"], "top": s["title"], "hook": v["hook"]["q"], "shout": v["hook"]["shout"], "section": d["section"],
             "seconds": round(sum(c["out"] - c["in"] for c in d["cuts"])), "by": d["description"].split('"')[-1].split("\n")[0], "says": [c.get("says", "") for c in d["cuts"]]}
        g["job"](f"Short {sid}", 100, "planned", "done"); print("OK", sid, yt, d["title"], flush=True); return r
    except Exception as e:
        g["job"](f"Short {sid}", 100, f"skipped: {e}"[:80], "failed"); print("SKIP", sid, yt, str(e)[:150], flush=True)
with ThreadPoolExecutor(2) as ex: rows = [r for r in ex.map(one, [(f"{pre}{i+int(os.environ.get("START","1")):02d}", y) for i, y in enumerate(ids)]) if r][:n]
(ROOT / "shorts" / f"plan-{pre}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8"); print("PLANNED", len(rows))
