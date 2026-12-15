# -*- coding: utf-8 -*-
"""Per-domain CER for the benchmark run (bench_run.py), Bulbul as-is vs with gujnorm.

Per transcript: the minimum edit distance to any accepted reading of the sentence (bench_refs.py: every span may be
any of its accepted readings, computed exactly over the reference lattice), taken over the STT candidates
(transcribe / verbatim / codemix). CER = that distance / length of the written sentence (same denominator for both
arms). Text is NFC-normalised, punctuation removed, Latin lower-cased, and all whitespace removed (Gujarati
postpositions are written both joined and split). gujnorm is never applied to transcripts or references.
  python bench_score.py [run_dir]
"""
import json, re, sys, unicodedata, pathlib, collections
import numpy as np

from bench_refs import SPANS, WHOLE

ROOT = pathlib.Path(__file__).parent
RUN = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((ROOT / "out").glob("bench_run_*"))[-1]
MODES = ["transcribe", "verbatim", "codemix"]


def norm(s):
    s = unicodedata.normalize("NFC", s).lower()
    s = "".join(c for c in s if not unicodedata.category(c).startswith("P"))
    return re.sub(r"\s+", "", s)


def lattice(text, spans):
    """Split the written text into segments: fixed text, or a span with its alternatives (the original included)."""
    segs, pos = [], 0
    for span, alts in spans:
        k = text.find(span, pos)
        if k < 0:
            raise ValueError(f"span {span!r} not found in {text!r}")
        if k > pos:
            segs.append([text[pos:k]])
        segs.append([span] + alts)
        pos = k + len(span)
    segs.append([text[pos:]])
    return [sorted({norm(a) for a in seg}) for seg in segs]


def dist_lattice(hyp, segs):
    """Exact min Levenshtein distance between hyp and any path through the lattice (vectorised DP)."""
    h = np.frombuffer(hyp.encode("utf-32-le"), dtype=np.uint32)
    n = len(h)
    ar = np.arange(n + 1)
    V = ar.copy()                                   # cost of consuming hyp[:j] with an empty reference prefix
    for seg in segs:
        best = None
        for alt in seg:
            row = V.copy()
            for ch in alt:
                c = ord(ch)
                cand = np.empty(n + 1, dtype=np.int64)
                cand[0] = row[0] + 1                                         # delete ref char
                cand[1:] = np.minimum(row[1:] + 1, row[:-1] + (h != c))      # delete / substitute-or-match
                row = np.minimum.accumulate(cand - ar) + ar                  # insertions along hyp
            best = row if best is None else np.minimum(best, row)
        V = best
    return int(V[n])


def main():
    sents = json.loads((RUN / "sentences.json").read_text(encoding="utf-8"))
    res = json.loads((RUN / "transcripts.json").read_text(encoding="utf-8"))
    refs = {}
    for s in sents:
        i = s["i"]
        refs[i] = {"lat": lattice(s["text"], SPANS.get(i, [])), "whole": [norm(w) for w in WHOLE.get(i, [])],
                   "len": len(norm(s["text"])), "cat": s["category"], "changed": s["changed"]}
    rows = []
    for r in res:
        R = refs[r["i"]]
        best = None
        for m in MODES:
            t = norm(r.get(f"stt_{m}", "") or "")
            d = dist_lattice(t, R["lat"])
            for w in R["whole"]:
                d = min(d, dist_lattice(t, [[w]]))
            if best is None or d < best[0]:
                best = (d, m)
        digits = any(re.search(r"\d", r.get(f"stt_{m}", "") or "") for m in MODES if m != "codemix")
        rows.append({**r, "dist": best[0], "best_mode": best[1], "cer": best[0] / R["len"], "cat": R["cat"],
                     "len": R["len"], "changed": R["changed"], "digits_in_transcript": digits})
    # unchanged sentences: one shared clip counts for both arms
    full = []
    for r in rows:
        full.append(r)
        if not r["changed"]:
            full.append({**r, "arm": "gujnorm"})
    out = {"run": RUN.name, "by_voice": {}}
    voices = sorted({r["voice"] for r in full})
    cats = ["Numerics", "STEM", "Indian Named Entities", "Abbreviations", "Code-mixed", "Romanized", "URLs/Emails/Handles"]
    for v in voices:
        tab = {}
        for cat in cats + ["ALL"]:
            cell = {}
            for arm in ("raw", "gujnorm"):
                rs = [r for r in full if r["voice"] == v and r["arm"] == arm and (cat == "ALL" or r["cat"] == cat)]
                per_sent = collections.defaultdict(list)
                for r in rs:
                    per_sent[r["i"]].append(r)
                cers = [np.mean([x["cer"] for x in g]) for g in per_sent.values()]
                cell[arm] = {"n": len(per_sent), "mean_cer": float(np.mean(cers)) if cers else None,
                             "pooled_cer": (sum(np.mean([x["dist"] for x in g]) for g in per_sent.values())
                                            / sum(g[0]["len"] for g in per_sent.values())) if per_sent else None,
                             "transcripts_with_digits": sum(r["digits_in_transcript"] for r in rs)}
            tab[cat] = cell
        out["by_voice"][v] = tab
    (RUN / "scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "scored_rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for v, tab in out["by_voice"].items():
        print(f"\n{v}")
        print(f"  {'domain':24} {'n':>3}  {'CER raw':>8}  {'CER gujnorm':>11}")
        for cat, cell in tab.items():
            a, b = cell["raw"], cell["gujnorm"]
            print(f"  {cat:24} {a['n']:>3}  {a['mean_cer']*100:7.2f}%  {b['mean_cer']*100:10.2f}%")


if __name__ == "__main__":
    main()
