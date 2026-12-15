# -*- coding: utf-8 -*-
"""Fresh out-of-sample test (SCORING_SPEC.md addendum B): synthesise the 66 news sentences as-is, with gujnorm v0.1.1
(current code) and with gujnorm v0.1.0, using the same TTS function and settings as the benchmark run.

  BENCH_RUN=out/fresh_run python benchmark/fresh_run.py

Writes, in the same layout as the benchmark run (so score.py works unchanged): sentences.json, transcripts.json
(raw + v0.1.1), sentences_v010.json and transcripts_heldout.json (v0.1.0), meta.json.
"""
import json, os, sys, pathlib, subprocess, datetime
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
assert os.environ.get("BENCH_RUN"), "set BENCH_RUN to the fresh run folder"
import run as R  # noqa: E402
import heldout as H  # noqa: E402
import gujnorm  # noqa: E402


def main():
    R.RUN.mkdir(parents=True, exist_ok=True); (R.RUN / "wav").mkdir(exist_ok=True)
    data = json.loads((HERE / "fresh" / "sentences.json").read_text(encoding="utf-8"))["sentences"]
    P = H.load_v010()
    sents, v010 = [], []
    for r in data:
        g = gujnorm.normalize(r["text"]); p = P.normalize(r["text"])
        sents.append({"i": r["i"], "category": r["category"], "text": r["text"], "gujnorm_text": g, "changed": g != r["text"]})
        v010.append({"i": r["i"], "v010_text": p, "v010_changed": p != r["text"]})
    jobs, held_jobs = [], []
    for s, v in zip(sents, v010):
        for voice in R.VOICES:
            raw_samples = (1, 2) if (s["changed"] or v["v010_changed"]) else (1,)
            for k in raw_samples:
                jobs.append((s["i"], voice, "raw", s["text"], k))
            if s["changed"]:
                for k in (1, 2):
                    jobs.append((s["i"], voice, "gujnorm", s["gujnorm_text"], k))
            if v["v010_changed"]:
                for k in (1, 2):
                    held_jobs.append((s["i"], voice, "gujnorm_v010", v["v010_text"], k))

    def go(job):
        i, voice, arm, text, k = job
        p = R.tts(text, voice, tag=f"s{k}")
        return {"i": i, "voice": voice, "arm": arm, "sample": k, "tts_text": text, "wav": p.name}
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(go, jobs)); held = list(ex.map(go, held_jobs))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE.parent, capture_output=True, text=True).stdout.strip()
    for name, obj in [("sentences.json", sents), ("sentences_v010.json", v010), ("transcripts.json", rows),
                      ("transcripts_heldout.json", held),
                      ("meta.json", {"date": str(datetime.date.today()), "gujnorm_version": gujnorm.__version__,
                                     "repo_commit": commit, "tts": {**R.PARAMS, "voices": R.VOICES},
                                     "n_sentences": len(sents), "n_changed_v011": sum(s["changed"] for s in sents),
                                     "n_changed_v010": sum(v["v010_changed"] for v in v010)})]:
        (R.RUN / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(sents)} sentences; v0.1.1 changes {sum(s['changed'] for s in sents)}, v0.1.0 changes "
          f"{sum(v['v010_changed'] for v in v010)}; {len(rows)} raw/v0.1.1 clips, {len(held)} v0.1.0 clips")


if __name__ == "__main__":
    main()
