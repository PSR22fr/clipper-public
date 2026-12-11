"""cuts_by_words.py - write shorts/ID/cuts.json from quoted start/end phrases (no webai/browser needed).
shorts/picks.json: {ID: {"hook_src": s, "cuts": [["first words", "last words", zoom?], ...]}}"""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
W = json.load(open(R / "shorts/d06/assets/src_words.json", encoding="utf-8"))
W = [(ms / 1000, w) for ms, w in W]
n = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
B = {b["id"]: b["range"] for b in json.load(open(R / "shorts/briefs.json", encoding="utf-8"))}
P = json.load(open(R / "shorts/picks.json", encoding="utf-8"))
for i in sys.argv[1:] or P:
    lo, hi = B[i]
    S = [(k, t, n(w)) for k, (t, w) in enumerate(W) if lo - 1 <= t <= hi + 15 and n(w) and not w.startswith("[")]
    def find(phrase, frm):
        p = [n(x) for x in phrase.split() if n(x)]
        for j in range(frm, len(S) - len(p) + 1):
            if [S[j + q][2] for q in range(len(p))] == p: return j, j + len(p) - 1
        raise SystemExit(f"{i}: not found: {phrase}")
    pos, cuts = 0, []
    for a, b, *z in P[i]["cuts"]:
        s, _ = find(a, pos); _, e = find(b, s)
        t0, last = S[s][1], S[e][1]; nxt = S[e + 1][1] if e + 1 < len(S) else last + 1
        c = {"in": round(t0 - 0.05, 2), "out": round(min(nxt - 0.03, last + 0.9) , 2), "says": " ".join(w for _, w in W[S[s][0]:S[e][0] + 1])}
        if z: c["zoom"] = 1.18
        cuts.append(c); pos = e + 1
    tot = sum(c["out"] - c["in"] for c in cuts)
    d = R / "shorts" / i; d.mkdir(exist_ok=True)
    (d / "cuts.json").write_text(json.dumps({"hook_src": P[i]["hook_src"], "cuts": cuts}, indent=1), encoding="utf-8")
    print(f"\n{i} total {tot:.1f}s"); [print(f"  {c['in']}-{c['out']} {c['says']}") for c in cuts]
