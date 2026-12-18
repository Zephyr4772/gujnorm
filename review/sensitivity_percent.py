# -*- coding: utf-8 -*-
"""Post-hoc sensitivity analysis after the judge check (SCORING_SPEC addendum E). Not pre-registered.

In the blind judge check the listener accepted a Gujarati number followed by the English word "percent"
(e.g. "આઠ દશાંશ બે પર્સેન્ટ"); the references only credit ટકા, or a fully English reading. Asked afterwards,
the listener said the mixed percent form is heard in everyday speech but is adopted, not standard Gujarati, and that
a Gujarati number followed by English "rupees" (રૂપીસ) is wrong. This script scores the everyday-speech view. This script adds, to the native-reviewed references, a copy of every reading that
contains ટકા with ટકા replaced by પર્સેન્ટ / પરસેન્ટ, and re-scores. Nothing else changes.

  python review/sensitivity_percent.py
Output: benchmark/results_reviewed/sensitivity_percent.{json,md}
"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark")); sys.path.insert(0, str(ROOT / "benchmark" / "fresh")); sys.path.insert(0, str(ROOT / "review"))
import score  # noqa: E402
from refs import WHOLE as BW  # noqa: E402
from refs_fresh import WHOLE as FW  # noqa: E402
from reviewed_refs import SPANS_B, SPANS_F  # noqa: E402

L = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
MIXED = ("પર્સેન્ટ", "પરસેન્ટ")


def with_mixed_percent(spans):
    out, added = {}, 0
    for i, lst in spans.items():
        new = []
        for span, readings in lst:
            extra = [r.replace("ટકા", m) for r in readings if "ટકા" in r for m in MIXED]
            extra = [r for r in dict.fromkeys(extra) if r not in readings]
            added += len(extra)
            new.append((span, list(readings) + extra))
        out[i] = new
    return out, added


def score_run(run, SP, WH, cats):
    """Same as review/apply_review.py: v0.1.1 headline and v0.1.0 held out, verbatim pass 1."""
    score.CATS_ACTIVE = cats
    sents = L(run / "sentences.json"); res = L(run / "transcripts.json")
    T = {p.stem: L(p) for p in (run / "batch").glob("*.json")}
    refs, problems = score.build_refs(sents, SP, WH)
    assert not problems, problems
    voices = sorted({r["voice"] for r in res})
    out = {"v011": score.summarise(score.clip_scores(res, refs, T["verbatim_1"]), voices)}
    held = L(run / "transcripts_heldout.json")
    v010 = {s["i"]: s["v010_changed"] for s in L(run / "sentences_v010.json")}
    raw_rows = {(r["i"], r["voice"], r["sample"]): r for r in res + held if r["arm"] == "raw"}
    res_h = list(raw_rows.values()) + [{**r, "arm": "gujnorm"} for r in held if r["arm"] == "gujnorm_v010"]
    refs_h = {i: {**R, "changed": v010[i]} for i, R in refs.items()}
    for i, ch in v010.items():
        if not ch:
            res_h = [r for r in res_h if not (r["i"] == i and r["sample"] == 2)]
    out["v010"] = score.summarise(score.clip_scores(res_h, refs_h, T["verbatim_1"]), voices)
    return out


B = ROOT / "out" / "bench_run_20261214"; F = ROOT / "out" / "fresh_run"
fcats = list(dict.fromkeys(s["category"] for s in L(F / "sentences.json")))
SB2, nb = with_mixed_percent(SPANS_B); SF2, nf = with_mixed_percent(SPANS_F)
reviewed = L(ROOT / "benchmark" / "results_reviewed" / "scores.json")
res = {"benchmark": score_run(B, SB2, BW, list(score.CATS)), "fresh": score_run(F, SF2, FW, fcats)}

f = lambda x: (f"{x['cer_raw']*100:.2f}% → {x['cer_gujnorm']*100:.2f}%, Δ {x['delta']*100:+.2f} "
               f"[{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}]")
md = ["### Post-hoc sensitivity: Gujarati number + English 'percent' accepted (not pre-registered)", "",
      f"Readings added: {nb} (benchmark), {nf} (news). All voices, verbatim pass 1.", "",
      "| Comparison | native-reviewed readings | + mixed percent |", "|---|---|---|"]
rows = [("benchmark", "Benchmark", a, c) for a in ("v010", "v011") for c in ("Numerics", "ALL")] + \
       [("fresh", "News", a, c) for a in ("v010", "v011") for c in ("percent", "money", "ALL")]
for s, lab, a, c in rows:
    r = reviewed[s]["reviewed"][a]["all voices"][c]; x = res[s][a]["all voices"][c]
    md.append(f"| {lab}, {'v0.1.0 (held out)' if a == 'v010' else 'v0.1.1'}, {c} | {f(r)} | {f(x)} |")
md += ["", "News, v0.1.1, ALL, per voice (+ mixed percent):"]
for v, tab in res["fresh"]["v011"].items():
    if v != "all voices":
        md.append(f"- {v}: {f(tab['ALL'])}")
outd = ROOT / "benchmark" / "results_reviewed"
(outd / "sensitivity_percent.json").write_text(json.dumps({"added": {"benchmark": nb, "news": nf}, **res}, ensure_ascii=False,
                                                          indent=1, default=float), encoding="utf-8")
(outd / "sensitivity_percent.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
