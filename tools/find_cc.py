"""find_cc.py - find CC BY Minecraft videos: YouTube search with the Creative Commons filter,
then confirm each video's licence with yt-dlp. Writes sources/candidates.json (ranked by views)."""
import json, subprocess, sys, datetime
from concurrent.futures import ThreadPoolExecutor
Q = ["minecraft smp", "minecraft but", "minecraft manhunt", "minecraft challenge", "minecraft hardcore",
     "minecraft 100 days", "minecraft pvp", "minecraft lifesteal smp", "minecraft bounty", "minecraft speedrunner",
     "minecraft prank", "minecraft war", "minecraft trolling", "minecraft survival", "minecraft anarchy"]
CC = "EgIwAQ%253D%253D"
def search(q):
    url = f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}&sp={CC}"
    r = subprocess.run(["yt-dlp", "--flat-playlist", "-I", "1:40", "-j", "--no-warnings", url], capture_output=True, text=True, encoding="utf-8")
    return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
seen = {}
with ThreadPoolExecutor(5) as ex:
    for res in ex.map(search, Q):
        for v in res:
            if v.get("id") and (v.get("duration") or 0) >= 480:  # long videos only: enough moments to clip
                seen[v["id"]] = v
print(len(seen), "long CC-filtered videos", file=sys.stderr)
def check(vid):
    r = subprocess.run(["yt-dlp", "-j", "--skip-download", "--no-warnings", f"https://www.youtube.com/watch?v={vid}"], capture_output=True, text=True, encoding="utf-8")
    try: j = json.loads(r.stdout)
    except Exception: return None
    return {k: j.get(k) for k in ("id", "title", "channel", "uploader_id", "channel_id", "license", "upload_date", "duration", "view_count", "channel_follower_count")}
top = sorted(seen.values(), key=lambda v: -(v.get("view_count") or 0))[:120]
with ThreadPoolExecutor(6) as ex:
    rows = [r for r in ex.map(check, [v["id"] for v in top]) if r and "Creative Commons" in (r.get("license") or "")]
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
for r in rows: r["checked_at"] = now
rows.sort(key=lambda r: -(r["view_count"] or 0))
json.dump(rows, open("sources/candidates.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
ch = {}
for r in rows: ch.setdefault(r["channel"], []).append(r)
for c, vs in sorted(ch.items(), key=lambda kv: -sum(v["view_count"] or 0 for v in kv[1])):
    print(f"{c} ({vs[0]['uploader_id']}, {vs[0].get('channel_follower_count') or '?'} subs): {len(vs)} CC videos, top {vs[0]['view_count']:,} views")
