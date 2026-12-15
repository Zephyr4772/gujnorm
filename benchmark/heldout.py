# -*- coding: utf-8 -*-
"""Held-out arm (SCORING_SPEC.md, addendum A): gujnorm v0.1.0 at commit 3646f4b, written before the benchmark was
downloaded, run through the same TTS pipeline.

  BENCH_RUN=out/bench_run_20261214 python benchmark/heldout.py

Restores gujnorm/ from 3646f4b into <run>/gujnorm_v010/ (via git show), synthesises 2 samples per voice for every
sentence v0.1.0 changes (and 2 raw samples for those sentences), and writes <run>/transcripts_heldout.json with the
new rows (arm "gujnorm_v010", plus any extra raw samples). Recordings are shared through run.py's cache whenever the
text, voice and sample tag are the same.
"""
import json, os, subprocess, sys, pathlib, importlib
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import run as R  # noqa: E402

COMMIT = "3646f4b"


def load_v010():
    pkg = R.RUN / "gujnorm_v010" / "gujnorm_v010"
    pkg.mkdir(parents=True, exist_ok=True)
    for f in ("__init__.py", "numbers.py", "rules.py"):
        src = subprocess.run(["git", "show", f"{COMMIT}:gujnorm/{f}"], cwd=ROOT, capture_output=True, check=True).stdout
        (pkg / f).write_bytes(src)
    sys.path.insert(0, str(pkg.parent))
    return importlib.import_module("gujnorm_v010")


def main():
    P = load_v010()
    sents = json.loads((R.RUN / "sentences.json").read_text(encoding="utf-8"))
    old = json.loads((R.RUN / "transcripts.json").read_text(encoding="utf-8"))
    have_raw = {(r["i"], r["voice"], r["sample"]) for r in old if r["arm"] == "raw"}
    jobs = []
    for s in sents:
        t010 = P.normalize(s["text"])
        s["v010_text"], s["v010_changed"] = t010, t010 != s["text"]
        if not s["v010_changed"]:
            continue
        for v in R.VOICES:
            for k in (1, 2):
                jobs.append((s["i"], v, "gujnorm_v010", t010, k))
                if (s["i"], v, k) not in have_raw:
                    jobs.append((s["i"], v, "raw", s["text"], k))

    def go(job):
        i, v, arm, text, k = job
        p = R.tts(text, v, tag=f"s{k}")
        return {"i": i, "voice": v, "arm": arm, "sample": k, "tts_text": text, "wav": p.name}
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(go, jobs))
    (R.RUN / "sentences_v010.json").write_text(json.dumps(
        [{"i": s["i"], "v010_text": s["v010_text"], "v010_changed": s["v010_changed"]} for s in sents],
        ensure_ascii=False, indent=1), encoding="utf-8")
    (R.RUN / "transcripts_heldout.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"gujnorm {COMMIT} (v{P.__version__}) changes {sum(s['v010_changed'] for s in sents)} sentences; "
          f"{len(rows)} clips ({sum(r['arm'] == 'raw' for r in rows)} extra raw)")


if __name__ == "__main__":
    main()
