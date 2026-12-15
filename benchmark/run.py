# -*- coding: utf-8 -*-
"""Sarvam tts-robustness-benchmark (Gujarati split, 81 sentences): Bulbul v4-flash as-is vs with gujnorm.

Fresh audio only: everything goes to its own folder (out/bench_run_<date>/), never to the shared out/cache.
  python bench_run.py fresh      # 5 known failures x 3 voices + a determinism check (prints transcripts)
  python bench_run.py audio      # full run: 81 raw + changed-only gujnorm texts, 3 voices, STT transcribe + verbatim

Design (decided before looking at any benchmark audio):
- gujnorm is frozen at the version below; no rule is changed after seeing these outputs.
- Sentences gujnorm leaves unchanged are synthesized once and shared by both arms (difference there is exactly 0).
- Same model / speaker / preprocessing / sample rate in both arms.
"""
import base64, json, os, sys, pathlib, datetime, hashlib, subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent      # repo root (this file lives in benchmark/)
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402
import gujnorm  # noqa: E402
import sv  # noqa: E402

BENCH_URL = ("https://huggingface.co/datasets/sarvamai/tts-robustness-benchmark/resolve/main/"
             "data/train-00000-of-00001.parquet")   # the copy used here has md5 a004c1efb83e4e5d25f57b9b4da76bbc


def bench():
    p = ROOT / "out" / "bench" / "bench.parquet"
    if not p.exists():
        import urllib.request
        p.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(BENCH_URL, p)
    return pd.read_parquet(p)

RUN = pathlib.Path(os.environ["BENCH_RUN"]) if os.environ.get("BENCH_RUN") else ROOT / "out" / f"bench_run_{datetime.date.today():%Y%m%d}"
(RUN / "wav").mkdir(parents=True, exist_ok=True)
(RUN / "stt").mkdir(parents=True, exist_ok=True)
MODEL = "bulbul:v4-flash"
VOICES = ["pooja_gu_customer", "bhavik_gu_conversation", "pooja_gu_conversational"]
PARAMS = dict(model=MODEL, language_code="gu-IN", enable_preprocessing=True, speech_sample_rate=16000,
              output_audio_codec="wav")
STT_MODES = ["transcribe", "verbatim", "codemix"]


def _k(*parts):
    return hashlib.sha1(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:16]


def tts(text, voice, tag=""):
    p = RUN / "wav" / f"{_k(text, voice, PARAMS, tag)}.wav"
    if not p.exists():
        r = sv.retry(lambda: sv.client.text_to_speech.convert(text=text, speaker=voice, **PARAMS))
        p.write_bytes(b"".join(base64.b64decode(a) for a in r.audios))
    return p


def _chunks(path, max_s=28.0):
    """The STT REST endpoint takes <= 30 s. Split longer audio at the quietest 50 ms window in the last 8 s before
    each max_s boundary; return a list of WAV byte strings (the same split is applied to both arms)."""
    import io
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32")
    if len(x) <= max_s * sr:
        return [path.read_bytes()]
    out, start, win = [], 0, int(0.05 * sr)
    while len(x) - start > max_s * sr:
        lo, hi = start + int((max_s - 8) * sr), start + int(max_s * sr)
        seg = x[lo:hi]
        energy = np.convolve(seg ** 2, np.ones(win), "valid")
        cut = lo + int(np.argmin(energy)) + win // 2
        out.append(x[start:cut]); start = cut
    out.append(x[start:])
    blobs = []
    for c in out:
        b = io.BytesIO(); sf.write(b, c, sr, format="WAV", subtype="PCM_16"); blobs.append(b.getvalue())
    return blobs


def stt(path, mode):
    p = RUN / "stt" / f"{path.stem}_{mode}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))["transcript"]
    parts = []
    for data in _chunks(path):
        r = sv.retry(lambda: sv.client.speech_to_text.transcribe(
            file=("a.wav", data, "audio/wav"), model="saaras:v4", mode=mode, language_code="gu-IN"))
        parts.append(r.transcript.strip())
    t = " ".join(parts)
    p.write_text(json.dumps({"transcript": t, "chunks": len(parts)}, ensure_ascii=False), encoding="utf-8")
    return t


def fresh():
    known = ["સવારે 9:30 વાગ્યે આવજો.", "લોન ₹1.5 લાખની છે.", "10-15 દિવસ લાગશે.", "તે 1લા નંબરે આવ્યો.",
             "તમારે ₹500 ભરવાના છે."]
    jobs = [(t, v) for t in known for v in VOICES]
    with ThreadPoolExecutor(4) as ex:
        paths = list(ex.map(lambda tv: tts(*tv), jobs))
        outs = list(ex.map(lambda p: stt(p, "verbatim"), paths))
    for (t, v), o in zip(jobs, outs):
        print(f"{v:24} {t}\n{'':24} -> {o}")
    # determinism: same text, same voice, two separate requests
    a = tts(known[0], VOICES[0], tag="rep1"); b = tts(known[0], VOICES[0], tag="rep2")
    print("\ndeterminism: identical bytes" if a.read_bytes() == b.read_bytes() else
          f"\ndeterminism: audio differs ({a.stat().st_size} vs {b.stat().st_size} bytes); "
          f"verbatim: {stt(a, 'verbatim')} | {stt(b, 'verbatim')}")


def audio():
    d = bench()
    g = d[d.language == "gu"].reset_index(drop=True)
    rows = []
    for i, r in g.iterrows():
        norm = gujnorm.normalize(r.text)
        rows.append({"i": i, "category": r.category, "text": r.text, "gujnorm_text": norm, "changed": norm != r.text})
    # Bulbul's audio is not byte-deterministic (fresh check), so changed sentences get 2 samples per arm;
    # unchanged sentences get 1 sample, shared by both arms.
    jobs = []
    for row in rows:
        for v in VOICES:
            for s in ((1, 2) if row["changed"] else (1,)):
                jobs.append((row["i"], v, "raw", row["text"], s))
                if row["changed"]:
                    jobs.append((row["i"], v, "gujnorm", row["gujnorm_text"], s))

    def run(job):
        i, v, arm, text, s = job
        p = tts(text, v, tag=f"s{s}")
        return {"i": i, "voice": v, "arm": arm, "sample": s, "tts_text": text, "wav": p.name,
                **{f"stt_{m}": stt(p, m) for m in STT_MODES}}
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(run, jobs))
    meta = {"date": str(datetime.date.today()), "gujnorm_version": gujnorm.__version__,
            "gujnorm_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                             text=True).stdout.strip(),
            "tts": {**PARAMS, "voices": VOICES}, "stt": {"model": "saaras:v4", "modes": STT_MODES},
            "n_sentences": len(rows), "n_changed": sum(r["changed"] for r in rows), "n_tts_calls": len(jobs)}
    (RUN / "sentences.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "transcripts.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (RUN / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"fresh": fresh, "audio": audio}[sys.argv[1]]()
