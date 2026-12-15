# -*- coding: utf-8 -*-
"""Fresh out-of-sample test set: real Gujarati news sentences with numbers, never seen while writing any gujnorm version.

Source: mteb/GujaratiNewsClassification (MIT), pinned revision. Sentences are split from the texts, kept if they contain
a digit and are 15-200 characters long, deduplicated, given one category by a fixed priority, and sampled per category
with a fixed seed. Writes benchmark/fresh/sentences.json. Run once; the output is committed BEFORE gujnorm is run on it.
  python benchmark/fresh_sample.py
"""
import json, re, random, pathlib, hashlib

HERE = pathlib.Path(__file__).resolve().parent
REPO, REV = "mteb/GujaratiNewsClassification", "7f438910e374d37b9136d4ded9888edb3551a494"
SEED = 20261215
# category priority (first match wins) and how many to sample from each
CATS = [("time", r"\d{1,2}[:.]\d{2}\s*(વાગ્યે|વાગે|વાગ્યા|AM|PM|am|pm|કલાકે)", 10),
        ("unit", r"\d\s?(km|kg|mm|cm|ml|°|મીટર|કિ\.?મી|કિલો|ગ્રામ|લીટર|લિટર)", 10),
        ("range", r"\d\s?[-–]\s?\d", 8),
        ("percent", r"%|ટકા", 12),
        ("decimal", r"\d\.\d", 12),
        ("money", r"₹|રૂ\.|રૂપિયા|કરોડ|લાખ", 12),
        ("other", r"\d", 8)]


def load():
    import pandas as pd
    from huggingface_hub import hf_hub_download
    texts = []
    for f in ("data/train-00000-of-00001.parquet", "data/test-00000-of-00001.parquet"):
        p = hf_hub_download(REPO, f, repo_type="dataset", revision=REV)
        texts += pd.read_parquet(p)["text"].astype(str).tolist()
    return texts


def main():
    seen, pool = set(), {c: [] for c, _, _ in CATS}
    for t in load():
        for s in re.split(r"(?<=[.!?।])\s+", t):
            s = s.strip()
            if not (15 < len(s) <= 200) or not re.search(r"[0-9૦-૯]", s) or s in seen:
                continue
            seen.add(s)
            for c, pat, _ in CATS:
                if re.search(pat, s):
                    pool[c].append(s); break
    rng = random.Random(SEED)
    out = []
    for c, _, n in CATS:
        pick = rng.sample(sorted(pool[c]), min(n, len(pool[c])))
        out += [{"i": len(out) + k, "category": c, "text": s} for k, s in enumerate(pick)]
    out = [{**r, "i": k} for k, r in enumerate(out)]
    d = HERE / "fresh"; d.mkdir(exist_ok=True)
    (d / "sentences.json").write_text(json.dumps({"source": f"{REPO}@{REV}", "license": "MIT", "seed": SEED,
                                                  "pool_sizes": {c: len(v) for c, v in pool.items()},
                                                  "sentences": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    h = hashlib.sha256(json.dumps(out, ensure_ascii=False).encode()).hexdigest()
    print(len(out), "sentences", {c: sum(r['category'] == c for r in out) for c, _, _ in CATS}, "sha256", h[:16])


if __name__ == "__main__":
    main()
