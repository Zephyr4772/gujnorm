# -*- coding: utf-8 -*-
"""Apply the native-speaker review (SCORING_SPEC addendum C) and re-score all comparisons with the reviewed references.

Inputs: review/answers_partA.json (Part A, downloaded 16 Dec 2026), review/answers.json (Parts B and C), review/key.json.
Output: benchmark/results_reviewed/{scores.json, tables.md, listening.json}. The pre-registered results are not replaced.
  python review/apply_review.py
"""
import json, re, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark")); sys.path.insert(0, str(ROOT / "benchmark" / "fresh")); sys.path.insert(0, str(ROOT / "review"))
import score  # noqa: E402
from refs import SPANS as BS, WHOLE as BW  # noqa: E402
from refs_fresh import SPANS as FS, WHOLE as FW  # noqa: E402

L = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
BC = L(ROOT / "review" / "answers.json")
KEY = L(ROOT / "review" / "key.json")

from reviewed_refs import SPANS_B as BSr, SPANS_F as FSr, LOG, SPANS_B_POSTHOC as BSp, SPANS_F_POSTHOC as FSp  # noqa: E402


def score_run(run, SP, WH, cats):
    score.CATS_ACTIVE = cats
    sents = L(run / "sentences.json"); res = L(run / "transcripts.json")
    T = {p.stem: L(p) for p in (run / "batch").glob("*.json")}
    refs, problems = score.build_refs(sents, SP, WH)
    assert not problems, problems
    voices = sorted({r["voice"] for r in res})
    head = score.clip_scores(res, refs, T["verbatim_1"])
    out = {"v011": score.summarise(head, voices), "v011_permutation": score.permutation_test(head)}
    held = L(run / "transcripts_heldout.json")
    v010 = {s["i"]: s["v010_changed"] for s in L(run / "sentences_v010.json")}
    raw_rows = {(r["i"], r["voice"], r["sample"]): r for r in res + held if r["arm"] == "raw"}
    res_h = list(raw_rows.values()) + [{**r, "arm": "gujnorm"} for r in held if r["arm"] == "gujnorm_v010"]
    refs_h = {i: {**R, "changed": v010[i]} for i, R in refs.items()}
    for i, ch in v010.items():
        if not ch:
            res_h = [r for r in res_h if not (r["i"] == i and r["sample"] == 2)]
    head_h = score.clip_scores(res_h, refs_h, T["verbatim_1"])
    out["v010"] = score.summarise(head_h, voices)
    out["v010_permutation"] = score.permutation_test(head_h)
    return out


B = ROOT / "out" / "bench_run_20261214"; F = ROOT / "out" / "fresh_run"
fcats = list(dict.fromkeys(s["category"] for s in L(F / "sentences.json")))
res = {"benchmark": {"pre_registered": score_run(B, BS, BW, list(score.CATS)), "reviewed": score_run(B, BSr, BW, list(score.CATS))},
       "fresh": {"pre_registered": score_run(F, FS, FW, fcats), "reviewed": score_run(F, FSr, FW, fcats)}}
res["benchmark"]["posthoc_not_blind"] = score_run(B, BSp, BW, list(score.CATS))
res["fresh"]["posthoc_not_blind"] = score_run(F, FSp, FW, fcats)

# sanity: the pre-registered deltas must equal the published ones
pub_b = L(ROOT / "benchmark" / "results" / "scores.json"); pub_f = L(ROOT / "benchmark" / "results_fresh" / "scores.json")
for mine, pub in ((res["benchmark"]["pre_registered"]["v011"], pub_b["headline_verbatim"]),
                  (res["benchmark"]["pre_registered"]["v010"], pub_b["heldout_v010"]["summary"]),
                  (res["fresh"]["pre_registered"]["v011"], pub_f["headline_verbatim"])):
    for v in mine:
        for c in mine[v]:
            assert mine[v][c]["delta"] == pub[v][c]["delta"], (v, c)

# Part B
counts = {"gujnorm only": 0, "raw only": 0, "both": 0, "neither": 0}; per = []
for q, k in sorted(KEY.items()):
    a = BC["listen"][q]
    verdict = {"both": "both", "neither": "neither"}.get(a) or f"{k[a]} only"
    counts[verdict] += 1
    per.append({"q": q, "set": k["set"], "i": k["i"], "voice": k["voice"], "A": k["A"], "B": k["B"], "answer": a, "correct": verdict})

outd = ROOT / "benchmark" / "results_reviewed"; outd.mkdir(exist_ok=True)
(outd / "listening.json").write_text(json.dumps({"counts": counts, "pairs": per}, ensure_ascii=False, indent=1), encoding="utf-8")
(outd / "changes.json").write_text(json.dumps([{"change": c, "span_id": s, "reading": r} for c, s, r in LOG],
                                              ensure_ascii=False, indent=1), encoding="utf-8")
(outd / "scores.json").write_text(json.dumps({**res, "policy": BC["policy"]}, ensure_ascii=False, indent=1, default=float), encoding="utf-8")


def row(name, p, r):
    f = lambda x: f"{x['cer_raw']*100:.2f}% → {x['cer_gujnorm']*100:.2f}%, Δ {x['delta']*100:+.2f} [{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}]"
    return f"| {name} | {f(p)} | {f(r)} |"


md = ["### Native-reviewed readings (SCORING_SPEC addendum C), all voices, verbatim pass 1", "",
      f"Changes to the accepted readings: {sum(c == 'rejected' for c, _, _ in LOG)} rejected by the reviewer, "
      f"{sum(c.startswith('rejected (ru') for c, _, _ in LOG)} more by the 'રૂ read as ru' rule, "
      f"{sum(c == 'added' for c, _, _ in LOG)} added (see changes.json).", "",
      "| Comparison | pre-registered readings | native-reviewed readings |", "|---|---|---|"]
for setname, label, cats in (("benchmark", "Benchmark", ["Numerics", "STEM", "ALL", "ALL (changed only)"]), ("fresh", "News", fcats + ["ALL"])):
    for arm, armlab in (("v010", "v0.1.0 (held out)"), ("v011", "v0.1.1")):
        for c in cats:
            p = res[setname]["pre_registered"][arm]["all voices"][c]; r = res[setname]["reviewed"][arm]["all voices"][c]
            md.append(row(f"{label}, {armlab}, {c}", p, r))
md += ["", "Post-hoc, not blind (reviewer shown 4 forms gujnorm writes; 3 accepted, see reviewed_refs.POSTHOC), all voices:"]
for setname, label, arm, c in (("benchmark", "Benchmark", "v011", "Numerics"), ("benchmark", "Benchmark", "v011", "ALL"),
                               ("fresh", "News", "v011", "time"), ("fresh", "News", "v011", "ALL"), ("fresh", "News", "v010", "ALL")):
    x = res[setname]["posthoc_not_blind"][arm]["all voices"][c]
    md.append(f"- {label}, {arm}, {c}: {x['cer_raw']*100:.2f}% → {x['cer_gujnorm']*100:.2f}%, Δ {x['delta']*100:+.2f} "
              f"[{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}]")
md += ["", f"Permutation p (reviewed): benchmark v0.1.0 {res['benchmark']['reviewed']['v010_permutation']['p_two_sided']:.4f}, "
       f"v0.1.1 {res['benchmark']['reviewed']['v011_permutation']['p_two_sided']:.4f}; news v0.1.0 "
       f"{res['fresh']['reviewed']['v010_permutation']['p_two_sided']:.4f}, v0.1.1 {res['fresh']['reviewed']['v011_permutation']['p_two_sided']:.4f}",
       "", f"### Blind listening (Part B, 11 pairs, raw vs v0.1.1, one voice, sample 1)", "",
       f"gujnorm correct only {counts['gujnorm only']}, raw correct only {counts['raw only']}, both {counts['both']}, neither {counts['neither']}. "
       "Key: listening.json.", "", f"Policy answers (Part C): {BC['policy']}"]
(outd / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
