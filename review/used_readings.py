# For every Part A reading: does rejecting it change any clip's edit distance (any arm, any voice, verbatim passes 1+2)?
# python review/used_readings.py <out.json> [reviewed]   (reviewed: start from the native-reviewed readings)
import json, sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/"benchmark")); sys.path.insert(0, str(ROOT/"benchmark"/"fresh"))
import score
from refs import SPANS as BS, WHOLE as BW
from refs_fresh import SPANS as FS, WHOLE as FW
if len(sys.argv) > 2 and sys.argv[2] == "reviewed":
    sys.path.insert(0, str(ROOT/"review")); from reviewed_refs import SPANS_B as BS, SPANS_F as FS  # noqa: E402
out = {}
for tag, run, SP, WH in (("B", ROOT/"out"/"bench_run_20261214", BS, BW), ("F", ROOT/"out"/"fresh_run", FS, FW)):
    L = lambda p: json.loads(p.read_text(encoding="utf-8"))
    sents = {s["i"]: s for s in L(run/"sentences.json")}
    v010 = {s["i"]: s["v010_changed"] for s in L(run/"sentences_v010.json")}
    clips = L(run/"transcripts.json") + L(run/"transcripts_heldout.json")
    T = [L(run/"batch"/"verbatim_1.json"), L(run/"batch"/"verbatim_2.json")]
    for i, s in sents.items():
        if not (s["changed"] or v010.get(i)): continue
        hyps = sorted({score.norm(t[c["wav"]]) for c in clips if c["i"] == i for t in T
                       if c["wav"] in t and not score.DIGIT.search(t[c["wav"]])})
        whole = [score.norm(w) for w in WH.get(i, [])]
        def dists(spans):
            segs, _ = score.lattice(s["text"], spans)
            return [min([score.dist_lattice(h, segs)] + [score.dist_lattice(h, [[w]]) for w in whole]) for h in hyps]
        base = dists(SP.get(i, []))
        for k, (span, alts) in enumerate(SP.get(i, [])):
            for r in alts:
                rid = f"{tag}{i}:{span}"
                if score.DIGIT.search(r):
                    out.setdefault(rid, {})[r] = "ignored (digits)"; continue
                new = [(sp, [a for a in al if a != r]) if j == k else (sp, al) for j, (sp, al) in enumerate(SP[i])]
                try:
                    d = dists(new)
                except AssertionError:
                    out.setdefault(rid, {})[r] = "only reading"; continue
                hit = sum(a > b for a, b in zip(d, base))
                out.setdefault(rid, {})[r] = f"used by {hit} transcript(s)" if hit else "unused"
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
c = Counter(v.split(" by")[0] if v.startswith("used") else v for d in out.values() for v in d.values())
spans_needing = [k for k, d in out.items() if any(v.startswith("used") or v == "only reading" for v in d.values())]
print(c, "spans:", len(out), "spans with a used/only reading:", len(spans_needing))
