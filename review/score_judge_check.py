# -*- coding: utf-8 -*-
"""Score the random-sample judge check (SCORING_SPEC addendum E).
  python review/score_judge_check.py <judge_answers.json>
Writes benchmark/results_reviewed/judge_check.{json,md}. Transcripts go only to the private run folders' share/.
"""
import json, sys, pathlib
from math import comb
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark")); sys.path.insert(0, str(ROOT / "benchmark" / "fresh")); sys.path.insert(0, str(ROOT / "review"))
import score  # noqa: E402
from refs import WHOLE as BW  # noqa: E402
from refs_fresh import WHOLE as FW  # noqa: E402
from reviewed_refs import SPANS_B, SPANS_F  # noqa: E402
L = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
ans = L(sys.argv[1])["answers"]
key = L(ROOT / "review" / "judge" / "key.json")
RUNS = {"benchmark": (ROOT / "out" / "bench_run_20261214", SPANS_B, BW), "news": (ROOT / "out" / "fresh_run", SPANS_F, FW)}
refs, T = {}, {}
for s, (run, SP, WH) in RUNS.items():
    refs[s], _ = score.build_refs(L(run / "sentences.json"), SP, WH)
    T[s] = L(run / "batch" / "verbatim_1.json")


def cer(setname, i, wav):
    R = refs[setname][i]; h = score.norm(T[setname][wav])
    return min([score.dist_lattice(h, R["segs"])] + [score.dist_lattice(h, [[w]]) for w in R["whole"]]) / R["len"]


def sign_test(k, n):                                 # two-sided exact binomial, p = 0.5
    if n == 0:
        return None
    t = min(k, n - k)
    return min(1.0, 2 * sum(comb(n, j) for j in range(t + 1)) / 2 ** n)


rows = []
for q, k in sorted(key.items()):
    a = ans.get(q)
    if a is None:
        continue
    human = {"both": "tie", "neither": "tie"}.get(a) or ("gujnorm" if k[a] == "gujnorm" else "raw")
    c = {arm: cer(k["set"], k["i"], k["wav"][arm]) for arm in ("raw", "gujnorm")}
    d = c["gujnorm"] - c["raw"]
    scorer = "tie" if abs(d) <= 0.01 else ("gujnorm" if d < 0 else "raw")
    scorer_exact = "tie" if d == 0 else ("gujnorm" if d < 0 else "raw")
    rows.append({"q": q, "set": k["set"], "i": k["i"], "voice": k["voice"], "answer": a, "note": ans.get(q + "_note", ""),
                 "listener": human, "scorer": scorer, "scorer_exact": scorer_exact,
                 "cer_raw": c["raw"], "cer_gujnorm": c["gujnorm"]})


def summary(rs):
    lab = ["gujnorm", "tie", "raw"]
    tab = {h: {s: sum(r["listener"] == h and r["scorer"] == s for r in rs) for s in lab} for h in lab}
    g = sum(r["listener"] == "gujnorm" for r in rs); w = sum(r["listener"] == "raw" for r in rs)
    return {"n": len(rs), "agree": sum(r["listener"] == r["scorer"] for r in rs),
            "agree_exact_tie": sum(r["listener"] == r["scorer_exact"] for r in rs),
            "table_listener_by_scorer": tab, "listener_gujnorm_only": g, "listener_raw_only": w,
            "listener_ties": len(rs) - g - w, "sign_test_p": sign_test(g, g + w),
            "answers": {a: sum(r["answer"] == a for r in rs) for a in ("A", "B", "both", "neither")}}


out = {s: summary([r for r in rows if r["set"] == s]) for s in ("benchmark", "news")}
out["pooled"] = summary(rows)
outd = ROOT / "benchmark" / "results_reviewed"
pub = [{k: v for k, v in r.items() if k != "note"} for r in rows]       # notes may quote benchmark text
(outd / "judge_check.json").write_text(json.dumps({"summary": out, "pairs": pub}, ensure_ascii=False, indent=1), encoding="utf-8")
for s, (run, _, _) in RUNS.items():
    sh = run / "share"; sh.mkdir(exist_ok=True)
    (sh / "judge_check_detail.json").write_text(json.dumps(
        [{**r, "transcript_raw": T[s][key[r["q"]]["wav"]["raw"]], "transcript_gujnorm": T[s][key[r["q"]]["wav"]["gujnorm"]]}
         for r in rows if r["set"] == s], ensure_ascii=False, indent=1), encoding="utf-8")
md = ["### Judge check on a random sample (SCORING_SPEC addendum E)", "",
      "Listener (native speaker, blind) vs scorer (CER, native-reviewed readings; a gap of at most 1 pt is a tie).", "",
      "| Set | pairs | listener and scorer agree | (exact-tie variant) | listener: gujnorm only / as-is only / tie | sign test p |",
      "|---|---|---|---|---|---|"]
for s in ("benchmark", "news", "pooled"):
    x = out[s]
    p = "n/a" if x["sign_test_p"] is None else f"{x['sign_test_p']:.3f}"
    md.append(f"| {s} | {x['n']} | {x['agree']}/{x['n']} | {x['agree_exact_tie']}/{x['n']} | "
              f"{x['listener_gujnorm_only']} / {x['listener_raw_only']} / {x['listener_ties']} | {p} |")
md += ["", "Pooled, listener (rows) by scorer (columns):", "", "| | scorer: gujnorm better | scorer: tie | scorer: as-is better |", "|---|---|---|---|"]
for h, name in (("gujnorm", "listener: gujnorm better"), ("tie", "listener: tie"), ("raw", "listener: as-is better")):
    t = out["pooled"]["table_listener_by_scorer"][h]
    md.append(f"| {name} | {t['gujnorm']} | {t['tie']} | {t['raw']} |")
md += ["", "Disagreements (set, sentence, voice: listener vs scorer, CER as-is → gujnorm):"]
md += [f"- {r['set']} #{r['i']} {r['voice']}: listener {r['listener']}, scorer {r['scorer']} "
       f"({r['cer_raw']*100:.1f}% → {r['cer_gujnorm']*100:.1f}%)" for r in rows if r["listener"] != r["scorer"]]
(outd / "judge_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
