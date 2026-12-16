# -*- coding: utf-8 -*-
"""Score the benchmark run by SCORING_SPEC.md (v1).

  python benchmark/score.py <run_dir>

Reads <run_dir>/{sentences,transcripts}.json, <run_dir>/batch/<pass>.json (batch Saaras v4 transcripts),
benchmark/refs.py and benchmark/translit_cache.json. Writes benchmark/results/*.json and prints the tables.
"""
import itertools, json, re, sys, pathlib, unicodedata, collections
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from refs import SPANS, WHOLE  # noqa: E402
from translit import LATIN_RUN  # noqa: E402

SEED = 20261215   # every bootstrap and permutation draws from a fresh generator with this seed, so results
                  # do not depend on how many draws came before (fixed 16 Dec 2026; earlier CIs shared one generator)
CATS = ["Numerics", "STEM", "Indian Named Entities", "Abbreviations", "Code-mixed", "Romanized", "URLs/Emails/Handles"]
CATS_ACTIVE = list(CATS)   # replaced by the sample's own categories when another reference file is used
_C = HERE / "translit_cache.json"            # full cache (not committed: contains benchmark text)
_F = HERE / "fresh" / "translit_fresh.json"   # the fresh-set part, committed (MIT text)
TRANSLIT = {**(json.loads(_F.read_text(encoding="utf-8")) if _F.exists() else {}),
            **(json.loads(_C.read_text(encoding="utf-8")) if _C.exists() else {})}
DIGIT = re.compile(r"\d")


# ---------- text and references ----------
def norm(s):
    s = unicodedata.normalize("NFC", s).lower()
    s = "".join(c for c in s if unicodedata.category(c)[0] not in "PS")
    return re.sub(r"\s+", "", s)


def script_forms(s):
    """s with each Latin run in Gujarati script (Sarvam Transliterate) or in Latin: all combinations, Gujarati first."""
    parts, pos = [], 0
    for m in LATIN_RUN.finditer(s):
        parts.append([s[pos:m.start()]])
        parts.append([TRANSLIT.get(m.group(0), m.group(0)), m.group(0)])
        pos = m.end()
    parts.append([s[pos:]])
    out = []
    for combo in itertools.product(*parts):
        f = norm("".join(combo))
        if f not in out:
            out.append(f)
    return out


def fixed_segments(s):
    """Fixed text as lattice segments: each Latin run is its own two-way choice (Gujarati script / Latin), so a
    sentence with k English runs costs k segments, not 2^k strings."""
    segs, pos = [], 0
    for m in LATIN_RUN.finditer(s):
        if m.start() > pos and norm(s[pos:m.start()]):
            segs.append([norm(s[pos:m.start()])])
        forms = []
        for f in (TRANSLIT.get(m.group(0), m.group(0)), m.group(0)):
            if norm(f) not in forms:
                forms.append(norm(f))
        segs.append(forms)
        pos = m.end()
    if norm(s[pos:]):
        segs.append([norm(s[pos:])])
    return segs


def lattice(text, spans):
    """Segments of the written sentence; each a list of accepted normalised forms, canonical form first."""
    segs, pos, fixed_digits = [], 0, []
    for span, alts in spans:
        k = text.find(span, pos)
        if k < 0:
            raise ValueError(f"span {span!r} not in {text!r}")
        if k > pos:
            segs += fixed_segments(text[pos:k])
        cands = [a for a in alts if not DIGIT.search(a)]          # spoken forms only (spec 2)
        if not DIGIT.search(span) and norm(span):
            cands.append(span)                                    # an abbreviation may be written back as is
        forms = []
        for a in cands:
            forms += [f for f in script_forms(a) if f not in forms]
        assert forms, f"no accepted spoken form for {span!r}"
        segs.append(forms)
        pos = k + len(span)
    segs += fixed_segments(text[pos:])
    for seg in segs:
        if any(DIGIT.search(f) for f in seg):
            fixed_digits.append(seg[0])
    return segs, fixed_digits


def dist_lattice(hyp, segs):
    """Exact minimum Levenshtein distance between hyp and any path through the segments (vectorised DP)."""
    h = np.frombuffer(hyp.encode("utf-32-le"), dtype=np.uint32)
    n = len(h)
    ar = np.arange(n + 1)
    V = ar.copy()
    for seg in segs:
        best = None
        for alt in seg:
            row = V.copy()
            for ch in alt:
                cand = np.empty(n + 1, dtype=np.int64)
                cand[0] = row[0] + 1
                cand[1:] = np.minimum(row[1:] + 1, row[:-1] + (h != ord(ch)))
                row = np.minimum.accumulate(cand - ar) + ar
            best = row if best is None else np.minimum(best, row)
        V = best
    return int(V[n])


# ---------- scoring ----------
def build_refs(sents, spans=None, whole=None):
    spans = SPANS if spans is None else spans
    whole_d = WHOLE if whole is None else whole
    refs, problems = {}, []
    for s in sents:
        segs, fixed_digits = lattice(s["text"], spans.get(s["i"], []))
        if fixed_digits:
            problems.append((s["i"], fixed_digits))
        whole = [norm(w) for w in whole_d.get(s["i"], [])]
        refs[s["i"]] = {"segs": segs, "whole": whole, "len": sum(len(seg[0]) for seg in segs),
                        "cat": s["category"], "changed": s["changed"]}
    return refs, problems


def clip_scores(res, refs, transcripts, include_digits=False):
    """One row per clip: CER, or None if the transcript has digits (undetermined) and include_digits is False."""
    rows = []
    for r in res:
        R = refs[r["i"]]
        t = transcripts[r["wav"]]
        undet = bool(DIGIT.search(t))
        cer = None
        if include_digits or not undet:
            h = norm(t)
            d = dist_lattice(h, R["segs"])
            for w in R["whole"]:
                d = min(d, dist_lattice(h, [[w]]))
            cer = d / R["len"]
        rows.append({"i": r["i"], "voice": r["voice"], "arm": r["arm"], "sample": r["sample"], "wav": r["wav"],
                     "cat": R["cat"], "changed": R["changed"], "undetermined": undet, "cer": cer})
    # an unchanged sentence has one clip, used for both arms
    for r in list(rows):
        if not r["changed"]:
            rows.append({**r, "arm": "gujnorm"})
    return rows


def cells(rows):
    """(i, voice) -> {arm: [cer of each determined sample]}."""
    c = collections.defaultdict(lambda: {"raw": [], "gujnorm": []})
    meta = {}
    for r in rows:
        meta[(r["i"], r["voice"])] = (r["cat"], r["changed"])
        if r["cer"] is not None:
            c[(r["i"], r["voice"])][r["arm"]].append(r["cer"])
    return c, meta


def boot_ci(x, groups=None, n=10000):
    """95% bootstrap CI of the mean of x. With groups (the benchmark sentence of each value), whole sentences are
    resampled, so the three voices of one sentence stay together (they are not independent)."""
    x = np.asarray(x, dtype=float)
    RNG = np.random.default_rng(SEED)
    if len(x) == 0:
        return (None, None)
    if groups is None:
        m = x[RNG.integers(0, len(x), size=(n, len(x)))].mean(1)
    else:
        ids = sorted(set(groups))
        sums = np.array([x[[g == i for g in groups]].sum() for i in ids])
        cnts = np.array([sum(g == i for g in groups) for i in ids])
        pick = RNG.integers(0, len(ids), size=(n, len(ids)))
        m = sums[pick].sum(1) / cnts[pick].sum(1)
    return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


def summarise(rows, voices):
    c, meta = cells(rows)
    out = {}
    for v in voices + ["all voices"]:
        tab = {}
        for cat in CATS_ACTIVE + ["ALL", "ALL (changed only)"]:
            keys = [k for k in c if (v == "all voices" or k[1] == v)
                    and (cat.startswith("ALL") or meta[k][0] == cat)
                    and (cat != "ALL (changed only)" or meta[k][1])]
            paired = [k for k in keys if c[k]["raw"] and c[k]["gujnorm"]]
            raw = [np.mean(c[k]["raw"]) for k in paired]
            gn = [np.mean(c[k]["gujnorm"]) for k in paired]
            delta = [g - r for g, r in zip(gn, raw)]
            lo, hi = boot_ci(delta, groups=[k[0] for k in paired])
            tab[cat] = {"n_pairs": len(paired), "n_dropped": len(keys) - len(paired),
                        "cer_raw": float(np.mean(raw)) if raw else None, "cer_gujnorm": float(np.mean(gn)) if gn else None,
                        "delta": float(np.mean(delta)) if delta else None, "ci95": [lo, hi],
                        "better": int(sum(d < 0 for d in delta)), "worse": int(sum(d > 0 for d in delta)),
                        "same": int(sum(d == 0 for d in delta))}
        out[v] = tab
    return out


def permutation_test(rows, n=10000):
    """Arm label permuted within each changed (sentence, voice) cell; statistic = mean over cells of (gujnorm - raw)."""
    c, meta = cells(rows)
    cl = [(np.array(c[k]["raw"] + c[k]["gujnorm"]), len(c[k]["raw"])) for k in c
          if meta[k][1] and c[k]["raw"] and c[k]["gujnorm"]]
    RNG = np.random.default_rng(SEED)
    obs = np.mean([x[nr:].mean() - x[:nr].mean() for x, nr in cl])
    null = np.empty(n)
    for b in range(n):
        s = 0.0
        for x, nr in cl:
            p = RNG.permutation(len(x))
            s += x[p[nr:]].mean() - x[p[:nr]].mean()
        null[b] = s / len(cl)
    return {"cells": len(cl), "observed_mean_delta": float(obs), "p_two_sided": float(np.mean(np.abs(null) >= abs(obs)))}


def repeatability(res, refs, t1, t2):
    same = sum(norm(t1[r["wav"]]) == norm(t2[r["wav"]]) for r in res)
    d = []
    for a, b in zip(clip_scores(res, refs, t1, True), clip_scores(res, refs, t2, True)):
        if a["arm"] == b["arm"] and a["cer"] is not None and b["cer"] is not None and a is not None:
            d.append(abs(a["cer"] - b["cer"]))
    return {"clips": len(res), "identical_transcripts": same, "mean_abs_cer_diff": float(np.mean(d)),
            "p95_abs_cer_diff": float(np.percentile(d, 95))}


def undetermined_counts(rows):
    c = collections.Counter((r["arm"], r["undetermined"]) for r in rows if r["changed"])
    return {arm: {"undetermined": c[(arm, True)], "of": c[(arm, True)] + c[(arm, False)]} for arm in ("raw", "gujnorm")}


def audit(rows, res, transcripts, sents):
    """Changed cells where every gujnorm sample scored worse than every raw sample."""
    c, meta = cells(rows)
    by = {(r["i"], r["voice"], r["arm"], r["sample"]): r["wav"] for r in res}
    out = []
    for k, v in c.items():
        if meta[k][1] and v["raw"] and v["gujnorm"] and min(v["gujnorm"]) > max(v["raw"]):
            i, voice = k
            out.append({"i": i, "voice": voice, "cat": meta[k][0], "cer_raw": v["raw"], "cer_gujnorm": v["gujnorm"],
                        "text": sents[i]["text"], "gujnorm_text": sents[i]["gujnorm_text"],
                        "raw_transcripts": [transcripts[by[(i, voice, "raw", s)]] for s in (1, 2) if (i, voice, "raw", s) in by],
                        "gujnorm_transcripts": [transcripts[by[(i, voice, "gujnorm", s)]] for s in (1, 2)
                                                if (i, voice, "gujnorm", s) in by]})
    return sorted(out, key=lambda a: -(np.mean(a["cer_gujnorm"]) - np.mean(a["cer_raw"])))


MARKERS = {
    "english_rupees": r"રૂપીસ|રૂપીઝ",
    "percent": r"પર્સેન્ટ|પરસેન્ટ",
    "decimal_word": r"દશાંશ|પોઇન્ટ|પોઈન્ટ",
    "oclock_twice": r"વાગ્યે \S+ મિનિટ વાગ્યે",
}


def markers(res, refs, transcripts):
    """Count specific misreadings in the transcripts of changed sentences, per arm (all voices and samples)."""
    c = {k: {"raw": 0, "gujnorm": 0} for k in MARKERS}
    n = {"raw": 0, "gujnorm": 0}
    for r in res:
        if not refs[r["i"]]["changed"] or r["arm"] not in n:
            continue
        n[r["arm"]] += 1
        for k, p in MARKERS.items():
            c[k][r["arm"]] += len(re.findall(p, transcripts[r["wav"]]))
    return {"clips": n, "counts": c}


def table(summary, title):
    lines = [f"### {title}"]
    for v, tab in summary.items():
        lines += ["", f"**{v}**", "", "| Domain | n | CER raw | CER gujnorm | Δ (gujnorm − raw) | 95% CI | better / worse / same |",
                  "|---|---|---|---|---|---|---|"]
        for cat, x in tab.items():
            if x["cer_raw"] is None:
                lines.append(f"| {cat} | 0 | | | | | |"); continue
            drop = f" ({x['n_dropped']} undet.)" if x["n_dropped"] else ""
            lines.append(f"| {cat} | {x['n_pairs']}{drop} | {x['cer_raw']*100:.2f}% | {x['cer_gujnorm']*100:.2f}% | "
                         f"{x['delta']*100:+.2f} pt | [{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}] | "
                         f"{x['better']} / {x['worse']} / {x['same']} |")
    return "\n".join(lines)


def main():
    global CATS_ACTIVE
    import argparse, importlib.util
    ap = argparse.ArgumentParser()
    ap.add_argument("run"); ap.add_argument("--refs", help="reference module (default: benchmark/refs.py)")
    ap.add_argument("--out", default="results", help="output folder name under benchmark/")
    args = ap.parse_args()
    run = pathlib.Path(args.run)
    custom = None
    if args.refs:
        spec = importlib.util.spec_from_file_location("custom_refs", args.refs)
        custom = importlib.util.module_from_spec(spec); spec.loader.exec_module(custom)
    sents = json.loads((run / "sentences.json").read_text(encoding="utf-8"))
    res = json.loads((run / "transcripts.json").read_text(encoding="utf-8"))
    sdict = {s["i"]: s for s in sents}
    T = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (run / "batch").glob("*.json")}
    if custom:
        refs, problems = build_refs(sents, custom.SPANS, custom.WHOLE)
        CATS_ACTIVE = list(dict.fromkeys(x["category"] for x in sents))
    else:
        refs, problems = build_refs(sents)
    if problems:
        raise SystemExit(f"digits left outside the accepted-reading spans: {problems}")
    voices = sorted({r["voice"] for r in res})
    out_dir = HERE / args.out; out_dir.mkdir(exist_ok=True)
    results, md = {}, []

    head = clip_scores(res, refs, T["verbatim_1"])
    results["headline_verbatim"] = summarise(head, voices)
    results["undetermined_verbatim"] = undetermined_counts(head)
    results["permutation_verbatim"] = permutation_test(head)
    results["repeatability_verbatim"] = repeatability(res, refs, T["verbatim_1"], T["verbatim_2"])
    md.append(table(results["headline_verbatim"], "Current code, gujnorm v0.1.1 (out of sample on this set): Saaras v4 verbatim (pass 1)"
                    if custom else "Current code, gujnorm v0.1.1 (NOT held out: rules partly written after reading the benchmark text): "
                    "Saaras v4 verbatim (pass 1)"))

    sens = {"verbatim_2": ("verbatim_2", False), "transcribe": ("transcribe", False),
            "codemix": ("codemix", False), "verbatim_1, digits scored as is": ("verbatim_1", True)}
    for name, (pass_name, inc) in sens.items():
        if pass_name not in T:
            print(f"(sensitivity {name}: pass not available yet)"); continue
        tr = T[pass_name]
        rows = clip_scores(res, refs, tr, include_digits=inc)
        results[f"sensitivity: {name}"] = {"summary": summarise(rows, voices), "undetermined": undetermined_counts(rows)}
        s = summarise(rows, voices)["all voices"]
        u = undetermined_counts(rows)

        def f(x):
            if x["delta"] is None:
                return "n/a (no determined pairs)"
            return f"{x['delta']*100:+.2f} pt [{x['ci95'][0]*100:+.2f}, {x['ci95'][1]*100:+.2f}] (n={x['n_pairs']})"
        md.append(f"- sensitivity **{name}**: all voices, ALL Δ {f(s['ALL'])}; changed-only Δ "
                  f"{f(s['ALL (changed only)'])}" + (f"; Numerics Δ {f(s['Numerics'])}" if "Numerics" in s else "") + "; undetermined clips (digits in "
                  f"transcript): raw {u['raw']['undetermined']}/{u['raw']['of']}, gujnorm "
                  f"{u['gujnorm']['undetermined']}/{u['gujnorm']['of']}")
    share = run / "share"; share.mkdir(exist_ok=True)       # for Sarvam, not committed: contains benchmark text
    full_audit = audit(head, res, T["verbatim_1"], sdict)
    (share / "audit_verbatim.json").write_text(json.dumps(full_audit, ensure_ascii=False, indent=1, default=float),
                                               encoding="utf-8")
    results["audit_verbatim"] = [{k: a[k] for k in ("i", "voice", "cat", "cer_raw", "cer_gujnorm")} for a in full_audit]

    # Post-hoc check, labelled as such and NOT part of the headline (SCORING_SPEC rule 2 forbids adding readings
    # after seeing transcripts): the audit found "ચાર વત્તા બે" (વત્તા = the standard Gujarati word for "+")
    # missing from the accepted readings of "[4+2]" in sentence 76.
    if not custom:
        import refs as _refs
        saved = list(_refs.SPANS[76])
        _refs.SPANS[76] = [(s, a + ["ચાર વત્તા બે"]) if s == "[4+2]" else (s, a) for s, a in saved]
        refs_ph, _ = build_refs(sents)
        _refs.SPANS[76] = saved
        ph = summarise(clip_scores(res, refs_ph, T["verbatim_1"]), voices)["all voices"]
        results["posthoc_vatta_76"] = {"STEM": ph["STEM"], "ALL": ph["ALL"]}
        md.append(f"- post-hoc (not headline): with 'ચાર વત્તા બે' accepted for #76, all voices STEM Δ "
                  f"{ph['STEM']['delta']*100:+.2f} pt [{ph['STEM']['ci95'][0]*100:+.2f}, {ph['STEM']['ci95'][1]*100:+.2f}], "
                  f"better/worse/same {ph['STEM']['better']}/{ph['STEM']['worse']}/{ph['STEM']['same']}")

    results["markers_v011"] = markers(res, refs, T["verbatim_1"])

    # Held-out arm (SCORING_SPEC addendum A): gujnorm v0.1.0 @3646f4b, written before the benchmark was downloaded.
    if (run / "transcripts_heldout.json").exists():
        held = json.loads((run / "transcripts_heldout.json").read_text(encoding="utf-8"))
        v010 = {s["i"]: s["v010_changed"] for s in json.loads((run / "sentences_v010.json").read_text(encoding="utf-8"))}
        raw_rows = {(r["i"], r["voice"], r["sample"]): r for r in res + held if r["arm"] == "raw"}
        res_h = list(raw_rows.values()) + [{**r, "arm": "gujnorm"} for r in held if r["arm"] == "gujnorm_v010"]
        refs_h = {i: {**R, "changed": v010[i]} for i, R in refs.items()}   # same references, v0.1.0's changed set
        for i, ch in v010.items():                     # an unchanged sentence: its raw clip(s) stand for both arms
            if not ch:
                res_h = [r for r in res_h if not (r["i"] == i and r["sample"] == 2)]
        head_h = clip_scores(res_h, refs_h, T["verbatim_1"])
        results["heldout_v010"] = {
            "summary": summarise(head_h, voices), "undetermined": undetermined_counts(head_h),
            "permutation": permutation_test(head_h),
            "verbatim_2": summarise(clip_scores(res_h, refs_h, T["verbatim_2"]), voices)["all voices"],
            "audit": [{k: a[k] for k in ("i", "voice", "cat", "cer_raw", "cer_gujnorm")}
                      for a in audit(head_h, res_h, T["verbatim_1"], sdict)],
            "markers": markers(res_h, refs_h, T["verbatim_1"]),
            "n_changed": sum(v010.values())}
        md.insert(0, table(results["heldout_v010"]["summary"],
                           "gujnorm v0.1.0 (@3646f4b; both versions are out of sample on this set), verbatim pass 1" if custom else
                           "Held-out: gujnorm v0.1.0 (@3646f4b, written before the benchmark was downloaded), verbatim pass 1"))
        (out_dir / "clip_scores_verbatim_heldout.json").write_text(json.dumps(head_h, ensure_ascii=False, indent=0),
                                                                   encoding="utf-8")

    # transcripts of every clip and pass, keyed by benchmark sentence index (no benchmark text copied)
    export = [{"i": r["i"], "voice": r["voice"], "arm": r["arm"], "sample": r["sample"], "wav": r["wav"],
               **{p: T[p][r["wav"]] for p in sorted(T)}} for r in res]
    (share / "transcripts.json").write_text(json.dumps(export, ensure_ascii=False, indent=0), encoding="utf-8")
    (out_dir / "scores.json").write_text(json.dumps(results, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    (out_dir / "clip_scores_verbatim.json").write_text(json.dumps(head, ensure_ascii=False, indent=0), encoding="utf-8")
    (out_dir / "tables.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print("\n\n".join(md))
    print("\nundetermined (verbatim):", results["undetermined_verbatim"])
    print("permutation (verbatim):", results["permutation_verbatim"])
    print("repeatability (verbatim pass 1 vs 2):", results["repeatability_verbatim"])
    print("audit cells (every gujnorm sample worse than every raw sample):", len(results["audit_verbatim"]))


if __name__ == "__main__":
    main()
