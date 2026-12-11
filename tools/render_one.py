"""render_one.py CLIP_ID SOURCE.mp4 - cut one clip from clips.json, render it 9:16 with karaoke captions
(kiy0ni/auto-video-editor), then burn the 3-second context line. Runs on GitHub Actions."""
import json, re, subprocess, sys
from pathlib import Path

cid, src = sys.argv[1], sys.argv[2]
clip = next(c for c in json.load(open("clips.json", encoding="utf-8")) if c["id"] == cid)
sec = lambda t: sum(int(x) * 60 ** i for i, x in enumerate(reversed(t.split(":"))))
start, end = sec(clip["start"]), sec(clip["end"])
length = end - start
pad = 6
work = Path("work") / cid
work.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run([str(x) for x in a], check=True)

piece = work / "piece.mp4"
run("ffmpeg", "-v", "error", "-y", "-ss", max(0, start - pad), "-i", src, "-t", length + 2 * pad,
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", piece)

run(sys.executable, "engine/main.py", piece, "-o", work / "out", "--preset", "gaming", "--no-highlight", "--no-clips",
    "--shorts", "1", "--shorts-min", max(12, length - 8), "--shorts-max", min(59, length + 8),
    "--layout", "crop", "--captions", "--caption-style", "karaoke", "--model", "small", "--language", "en",
    "--packs", "minecraft")

short = sorted((work / "out").rglob("short_*.mp4"))[0]
slug = re.sub(r"[^a-z0-9]+", "-", clip["hook"].lower()).strip("-")[:50]
final = Path("final") / f"{cid}_{slug}.mp4"
final.parent.mkdir(exist_ok=True)

if clip.get("context"):
    txt = work / "context.txt"
    import textwrap
    txt.write_text("
".join(textwrap.wrap(clip["context"], 26)), encoding="utf-8")
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    vf = (f"drawtext=fontfile={font}:textfile={txt.as_posix()}:fontsize=50:line_spacing=10:fontcolor=white:"
          f"box=1:boxcolor=black@0.75:boxborderw=24:x=(w-text_w)/2:y=h*0.13:enable='lt(t,3)'")
    run("ffmpeg", "-v", "error", "-y", "-i", short, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "19", "-c:a", "copy", final)
else:
    final.write_bytes(short.read_bytes())

(final.with_suffix(".json")).write_text(json.dumps(clip, ensure_ascii=False, indent=1), encoding="utf-8")
print("made", final)
