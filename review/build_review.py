# -*- coding: utf-8 -*-
"""Build the native-speaker review page (review/index.html) and its hidden key (review/key.json).

Part A: every accepted reading of every number/symbol span in a sentence that some gujnorm version changes (benchmark
and fresh news set). Arms and voices are not shown. Part B: blind A/B listening on the sentences where gujnorm scored
worse beyond sample noise (fresh audit + benchmark #76, #22). Part C: three policy questions.
  python review/build_review.py
"""
import json, random, shutil, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "review"
sys.path.insert(0, str(ROOT / "benchmark")); sys.path.insert(0, str(ROOT / "benchmark" / "fresh"))
from refs import SPANS as BS  # noqa: E402
from refs_fresh import SPANS as FS  # noqa: E402

rng = random.Random(20261216)
B = ROOT / "out" / "bench_run_20261214"; F = ROOT / "out" / "fresh_run"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
bs = {s["i"]: s for s in load(B / "sentences.json")}
bv = {s["i"]: s for s in load(B / "sentences_v010.json")}
fs = {s["i"]: s for s in load(F / "sentences.json")}

items = []
for i in sorted(bs):
    if bs[i]["changed"] or bv[i]["v010_changed"]:
        for span, alts in BS.get(i, []):
            items.append({"id": f"B{i}:{span}", "set": "benchmark", "i": i, "sentence": bs[i]["text"], "span": span,
                          "readings": alts})
for i in sorted(fs):
    if fs[i]["changed"]:
        for span, alts in FS.get(i, []):
            items.append({"id": f"F{i}:{span}", "set": "news", "i": i, "sentence": fs[i]["text"], "span": span,
                          "readings": alts})

# Part B: blind A/B, one voice, sample 1, raw vs gujnorm v0.1.1
listen, key = [], {}
(OUT / "audio").mkdir(parents=True, exist_ok=True)
cases = [("news", F, fs, i) for i in (19, 21, 39, 44, 38, 53, 52, 63, 5)] + [("benchmark", B, bs, i) for i in (76, 22)]
for k, (setname, run, sents, i) in enumerate(cases):
    rows = load(run / "transcripts.json")
    voice = "bhavik_gu_conversation" if (setname, i) == ("benchmark", 22) else "pooja_gu_customer"
    pick = {arm: next(r["wav"] for r in rows if r["i"] == i and r["voice"] == voice and r["arm"] == arm and r["sample"] == 1)
            for arm in ("raw", "gujnorm")}
    order = ["raw", "gujnorm"]; rng.shuffle(order)
    clip = {}
    for lab, arm in zip("AB", order):
        name = f"q{k + 1:02d}_{lab}.wav"
        shutil.copy(run / "wav" / pick[arm], OUT / "audio" / name)
        clip[lab] = name
    qid = f"L{k + 1:02d}"
    listen.append({"id": qid, "sentence": sents[i]["text"], "A": clip["A"], "B": clip["B"]})
    key[qid] = {"set": setname, "i": i, "voice": voice, "A": order[0], "B": order[1]}

(OUT / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
data = json.dumps({"items": items, "listen": listen}, ensure_ascii=False)
html = (OUT / "template.html").read_text(encoding="utf-8").replace("__DATA__", data)
(OUT / "index.html").write_text(html, encoding="utf-8")
print(f"{len(items)} spans, {sum(len(x['readings']) for x in items)} readings, {len(listen)} listening pairs")
