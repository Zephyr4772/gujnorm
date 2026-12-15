# -*- coding: utf-8 -*-
"""Gujarati-script forms of the benchmark's Latin-script words, from one fixed tool (Sarvam Transliterate,
en-IN -> gu-IN), run on the written benchmark text and on the accepted readings in refs.py only, never on a
transcript. Output: benchmark/translit_cache.json ({latin_run: gujarati}). Run once; the cache is committed.
  python benchmark/translit.py            # benchmark
  python benchmark/translit.py --fresh    # fresh news sample
"""
import json, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import pandas as pd  # noqa: E402
from refs import SPANS  # noqa: E402

CACHE = HERE / "translit_cache.json"
# a run of Latin-script words: letters with internal - ' . _ allowed, separated by single spaces; no digits
LATIN_RUN = re.compile(r"[A-Za-z](?:[A-Za-z'’\-._]*[A-Za-z])?(?:\s+[A-Za-z](?:[A-Za-z'’\-._]*[A-Za-z])?)*")


def latin_runs(text):
    return [m.group(0) for m in LATIN_RUN.finditer(text)]


def all_runs():
    from run import bench          # downloads the benchmark parquet on a fresh clone
    d = bench()
    g = d[d.language == "gu"].reset_index(drop=True)
    runs = set()
    for i, t in enumerate(g.text):
        rest = t
        for span, alts in SPANS.get(i, []):
            rest = rest.replace(span, " ", 1)
            for a in [span] + alts:
                runs.update(latin_runs(a))
        runs.update(latin_runs(rest))
    return sorted(runs)


def fresh_runs():
    """Latin runs in the fresh news sample and its accepted readings (benchmark/fresh/)."""
    sys.path.insert(0, str(HERE / "fresh"))
    from refs_fresh import SPANS as FS
    d = json.loads((HERE / "fresh" / "sentences.json").read_text(encoding="utf-8"))["sentences"]
    runs = set()
    for r in d:
        rest = r["text"]
        for span, alts in FS.get(r["i"], []):
            rest = rest.replace(span, " ", 1)
            for a in [span] + alts:
                runs.update(latin_runs(a))
        runs.update(latin_runs(rest))
    return sorted(runs)


def main():
    import sv
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    runs = fresh_runs() if "--fresh" in sys.argv else all_runs()
    todo = [r for r in runs if r not in cache]
    for k, r in enumerate(todo, 1):
        out = sv.retry(lambda: sv.client.text.transliterate(
            input=r, source_language_code="en-IN", target_language_code="gu-IN"))
        cache[r] = out.transliterated_text
        if k % 25 == 0:
            print(f"{k}/{len(todo)}", flush=True)
    CACHE.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(cache)} runs in {CACHE.name}")


if __name__ == "__main__":
    main()
