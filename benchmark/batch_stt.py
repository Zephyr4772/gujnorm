# -*- coding: utf-8 -*-
"""Transcribe every benchmark clip with Saaras v4 through Sarvam's batch STT API (no splitting, any length).

  python benchmark/batch_stt.py <run_dir> verbatim_1 verbatim_2 transcribe codemix

Each pass name is "<mode>" or "<mode>_<n>"; results go to <run_dir>/batch/<pass>.json as {wav_name: transcript}.
Already-finished passes are skipped. Jobs are split into groups of GROUP files.
"""
import json, os, sys, pathlib, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import sv  # noqa: E402  (reads SARVAM_API_KEY from .env; never prints it)

GROUP = 20   # the batch API accepts at most 20 files per job


def run_pass(run, name):
    out = run / "batch" / f"{name}.json"
    result = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}   # incremental: keep what is done
    mode = name.split("_")[0]
    used = set()
    for f in ("transcripts.json", "transcripts_heldout.json"):    # benchmark clips only (not the fresh-check clips)
        if (run / f).exists():
            used |= {r["wav"] for r in json.loads((run / f).read_text(encoding="utf-8"))}
    wavs = [w for w in sorted((run / "wav").glob("*.wav")) if w.name in used and w.name not in result]
    if not wavs:
        print(f"{name}: done already"); return
    print(f"{name}: {len(wavs)} clips to transcribe", flush=True)

    def one_job(part):
        job = sv.retry(lambda: sv.client.speech_to_text_job.create_job(model="saaras:v4", mode=mode,
                                                                       language_code="gu-IN"))
        job.upload_files(file_paths=[str(p) for p in part], timeout=300)
        job.start()
        job.wait_until_complete()
        tmp = tempfile.mkdtemp(dir=str(run / "batch"))
        job.download_outputs(output_dir=tmp)
        got = {}
        for f in os.listdir(tmp):
            d = json.loads(pathlib.Path(tmp, f).read_text(encoding="utf-8"))
            got[f.removesuffix(".json")] = d.get("transcript", "")
        return job.job_id, got

    parts = [wavs[k:k + GROUP] for k in range(0, len(wavs), GROUP)]
    with ThreadPoolExecutor(6) as ex:
        for n, (jid, got) in enumerate(ex.map(lambda p: sv.retry(lambda: one_job(p), tries=5), parts), 1):
            result.update(got)
            print(f"{name}: job {n}/{len(parts)} done ({jid})", flush=True)
    missing = [w.name for w in wavs if w.name not in result]
    if missing:
        raise SystemExit(f"{name}: {len(missing)} clips missing from the job outputs, e.g. {missing[:3]}")
    out.write_text(json.dumps(result, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    run = pathlib.Path(sys.argv[1])
    (run / "batch").mkdir(exist_ok=True)
    for name in sys.argv[2:]:
        run_pass(run, name)
