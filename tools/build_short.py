"""build_short.py SPEC.json - assemble a context Short (blur layout, VO, karaoke captions with a yellow
highlight box, fixed top title, cliffhanger, creator outro) from a source video. Runs on GitHub Actions."""
import json, re, subprocess, sys
from pathlib import Path

spec_p = Path(sys.argv[1]); spec = json.loads(spec_p.read_text(encoding="utf-8"))
A = spec_p.parent / "assets"; W = spec_p.parent / "work"; W.mkdir(exist_ok=True)
SRC = spec["source"]; FPS = 30
src_words = json.loads((A / "src_words.json").read_text(encoding="utf-8"))  # [[ms, word], ...]
run = lambda *a: subprocess.run([str(x) for x in a], check=True)

def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout)

BLUR = ("[0:v]split[a][b];[a]scale=-2:1920,crop=1080:1920,boxblur=24:2,eq=brightness=-0.12[bg];"
        "[b]scale={fw}:-2,crop=1080:ih{zc}[fg];[bg][fg]overlay=0:(H-h)/2,fps=30,format=yuv420p[v]")
def layout(s):
    """Blur layout; s["crop"] = [x, y, w, h] as fractions zooms the source into one area (e.g. the game chat)."""
    vf = BLUR.format(fw=int(1080 * s.get("zoom", 1.0)) // 2 * 2, zc="")
    if s.get("crop"):
        x, y, w, h = s["crop"]
        vf = vf.replace("[0:v]split", f"[0:v]crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},split", 1)
    return vf
def dead(at, d, freeze=False):
    """Black (and, if asked, frozen) stretches of the source picture between at and at + d, as [(start, end)] from 0."""
    vf = "blackdetect=d=0.3:pic_th=0.97:pix_th=0.08" + (",freezedetect=n=0.001:d=1" if freeze else "")
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(at), "-t", str(d), "-i", SRC, "-an", "-vf", vf, "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    b = [(float(x), float(y)) for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)]
    return b + [(float(x), d) for x in re.findall(r"freeze_start: ([\d.]+)", e)]
def cover(at, d, fc, n):
    """Some sources go black while the creator talks: show moving footage from another cut there. n = index of the extra input."""
    bad = dead(at, d)
    if not bad: return [], fc
    for c in sorted((x for x in spec["segments"] if x["kind"] == "az"), key=lambda x: x["out"] - x["in"], reverse=True):
        p = c.get("pic", c["in"])
        if abs(p - at) > d and not dead(p, d, True): break
    else: print(f"WARNING black picture at {at}, nothing to cover it"); return [], fc
    print(f"covering black picture at {at} {bad} with footage from {p}")
    en = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in bad)
    return ["-ss", p, "-t", d, "-i", SRC], f"[0:v]fps=30[m];[{n}:v]fps=30[c];[m][c]overlay=enable='{en}'[pic];" + fc.replace("[0:v]", "[pic]", 1)
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]

segs, words, t = [], [], 0.0
for i, s in enumerate(spec["segments"]):
    out = W / f"seg{i:02d}.mp4"
    if s["kind"] == "az":
        d = s["out"] - s["in"]; vf = layout(s)
        # s["pic"]: show the picture from another time while this cut's own audio plays
        ex, vf = cover(s.get("pic", s["in"]), d, vf, 2)
        run("ffmpeg", "-v", "error", "-y", "-ss", s.get("pic", s["in"]), "-t", d, "-i", SRC, "-ss", s["in"], "-t", d, "-i", SRC, *ex, "-filter_complex", vf + ";[1:a]aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]",
            "-map", "[v]", "-map", "[a]", *ENC, out)
        ws = [(ms / 1000, w) for ms, w in src_words if s["in"] <= ms / 1000 < s["out"] - 0.05 and not w.startswith("[")]
        for k, (st, w) in enumerate(ws):
            en = ws[k + 1][0] if k + 1 < len(ws) else min(st + 0.6, s["out"])
            words.append([w.lstrip(">").strip(), t + st - s["in"], t + en - s["in"]])
    elif s["kind"] in ("vo", "outro"):
        vo = A / f"{s['vo']}.mp3"; vw = json.loads((A / f"{s['vo']}.json").read_text())["words"]
        d = s.get("dur", dur(vo) + 0.4)
        if s.get("black"):
            v_in = ["-f", "lavfi", "-t", d, "-i", f"color=black:s=1080x1920:r={FPS}"]
            fc = "[0:v]format=yuv420p[v];[1:a]aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]"
            ins = v_in + ["-i", vo]
        elif s["kind"] == "outro":
            ins = ["-ss", s["src"], "-t", d, "-i", SRC, "-i", vo, "-i", A / "avatar.jpg"]
            font_b, font_k = (A / "Inter-Bold.ttf").as_posix(), (A / "Inter-Black.ttf").as_posix()
            L = s["lines"]
            def dt(text, y, size, color, font):
                return (f"drawtext=fontfile='{font}':text='{text}':fontsize={size}:fontcolor={color}:"
                        f"borderw=5:bordercolor=black:x=(w-text_w)/2:y={y}")
            fc = ("[0:v]scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.3[bg];"
                  "[2:v]crop=760:760,scale=420:420,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                  "a='if(lte(hypot(X-210,Y-210),206),255,0)'[av];"
                  "[bg][av]overlay=(W-w)/2:470," + ",".join([
                      dt(L[0], 990, 64, "white", font_k), dt(L[1], 1075, 96, "0xFFE600", font_k),
                      dt(L[2], 1230, 58, "white", font_b), dt(L[3], 1300, 58, "white", font_b),
                      dt(L[4], 1440, 50, "0xBBBBBB", font_b)]) +
                  ",fade=t=in:st=0:d=0.25,fps=30,format=yuv420p[v];[1:a]aresample=48000,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[a]")
        else:
            ins = ["-ss", s["src"], "-t", d, "-i", SRC, "-i", vo]
            fc = (layout(s) +
                  f";[0:a]aresample=48000,volume={s.get('src_vol', 0.0)}[o];[1:a]aresample=48000,apad[n];"
                  "[o][n]amix=inputs=2:normalize=0:duration=first," +
                  # norm: false keeps a line's own dynamics (the hook's quiet question -> loud shout)
                  (f"volume={s.get('gain_db', 0)}dB,alimiter=limit=0.95" if s.get("norm") is False
                   else "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000") + "[a]")
        if not s.get("black"):
            ex, fc = cover(s["src"], d, fc, ins.count("-i")); ins = [*ins, *ex]
        run("ffmpeg", "-v", "error", "-y", *ins, "-t", d, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", *ENC, out)
        for w, st, en in vw:
            words.append([w, t + st, t + en])
    d_real = dur(out); segs.append((out, t, d_real, s["kind"])); t += d_real

total = t
(W / "list.txt").write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p, *_ in segs))
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", W / "list.txt", "-c", "copy", W / "joined.mp4")

# --- captions + title (ASS) ---
def ts(x):
    x = max(0, x); h, r = divmod(x, 3600); m, s_ = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s_:05.2f}"
esc = lambda w: w.replace("{", "(").replace("}", ")").replace("\\", "")
outro_start = next(st for _, st, _, k in segs if k == "outro")
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Title,Inter Black,100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,7,3,8,60,60,330,1",
       "Style: Cap,Inter Black,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,6,2,2,70,70,560,1",
       "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
       f"Dialogue: 3,{ts(0)},{ts(outro_start)},Title,,0,0,0,,{{\\fad(150,150)}}{spec['title'].replace('|', chr(92) + 'N')}"]
cap = [w for w in words if w[1] < outro_start - 0.05]
groups, g = [], []
for w in cap:  # phrases of up to 3 words, broken at sentence ends and pauses
    if g and (len(g) == 3 or w[1] - g[-1][2] > 0.45 or g[-1][0][-1:] in ".?!,"):
        groups.append(g); g = []
    g.append(w)
if g: groups.append(g)
for g in groups:
    for k, (w, st, en) in enumerate(g):
        en = g[k + 1][1] if k + 1 < len(g) else en
        base = " ".join(esc(x[0]).upper() for x in g)
        hl = " ".join((f"{{\\alpha&H00&\\c&H000000&\\3c&H00E6FF&\\bord9\\shad0}}{esc(x[0]).upper()}{{\\alpha&HFF&}}"
                       if j == k else esc(x[0]).upper()) for j, x in enumerate(g))
        ass.append(f"Dialogue: 1,{ts(st)},{ts(en)},Cap,,0,0,0,,{base}")
        ass.append(f"Dialogue: 2,{ts(st)},{ts(en)},Cap,,0,0,0,,{{\\alpha&HFF&}}{hl}")
(W / "subs.ass").write_text("\n".join(ass), encoding="utf-8")

# --- music bed + whooshes on every cut ---
cuts = [st for _, st, _, _ in segs[1:]]
m, wh = spec["music"], spec["whoosh"]
fa = [f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{total},volume={m['vol']},afade=t=out:st={total-1.5}:d=1.5[m]"]
for k, c in enumerate(cuts):
    fa.append(f"[2:a]volume={wh['vol']},adelay={int(max(0, c - 0.15) * 1000)}:all=1[w{k}]")
mix = "[0:a][m]" + "".join(f"[w{k}]" for k in range(len(cuts)))
fa.append(f"{mix}amix=inputs={2 + len(cuts)}:normalize=0:duration=first,alimiter=limit=0.95[a]")
fa.append(f"[0:v]subtitles='{(W / 'subs.ass').as_posix()}':fontsdir='{A.as_posix()}'[v]")
out = spec_p.parent / "final.mp4"
run("ffmpeg", "-v", "error", "-y", "-i", W / "joined.mp4", "-i", A / m["file"], "-i", A / wh["file"],
    "-filter_complex", ";".join(fa), "-map", "[v]", "-map", "[a]", *ENC, "-movflags", "+faststart", out)
print(f"made {out} ({total:.1f} s, {len(segs)} segments, {len(groups)} caption phrases)")
