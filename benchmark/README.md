# Bulbul v4-flash on Sarvam's tts-robustness-benchmark (Gujarati): as-is vs with gujnorm

Per-domain CER on the Gujarati split of Sarvam's public
[`sarvamai/tts-robustness-benchmark`](https://huggingface.co/datasets/sarvamai/tts-robustness-benchmark), for
Bulbul as-is against Bulbul with gujnorm, on the three Gujarati v4-flash voices.

**Run:** 14–15 Dec 2026 · `bulbul:v4-flash` · `pooja_gu_customer`, `bhavik_gu_conversation`, `pooja_gu_conversational`
· `enable_preprocessing=True` · gujnorm v0.1.1 (commit `65d8d92`, frozen before any benchmark audio was made)
· judge: Saaras v4 batch STT, `verbatim` mode. **The full method is in [SCORING_SPEC.md](SCORING_SPEC.md)**; it was
committed before scoring (`fb8524c`).

## Result (all three voices, 81 sentences each)

CER per sentence, averaged per domain. Δ = gujnorm − raw, in percentage points. The 95% CI is a bootstrap that
resamples whole sentences (a sentence's three voices stay together). n and "better / worse / same" count
(sentence, voice) pairs.

| Domain | n | CER as-is | CER with gujnorm | Δ | 95% CI | better / worse / same |
|---|---|---|---|---|---|---|
| Numerics | 69 | 13.30% | 8.22% | -5.08 pt | [-8.04, -2.52] | 52 / 7 / 10 |
| STEM | 66 | 12.34% | 7.27% | -5.07 pt | [-9.57, -1.36] | 17 / 4 / 45 |
| Indian Named Entities | 45 | 7.15% | 7.15% | +0.00 pt | [+0.00, +0.00] | 0 / 0 / 45 |
| Abbreviations | 18 | 0.93% | 0.93% | +0.00 pt | [+0.00, +0.00] | 0 / 0 / 18 |
| Code-mixed | 21 | 6.99% | 6.71% | -0.28 pt | [-0.95, +0.10] | 4 / 2 / 15 |
| Romanized | 15 | 2.26% | 2.26% | +0.00 pt | [+0.00, +0.00] | 0 / 0 / 15 |
| URLs/Emails/Handles | 9 | 67.45% | 67.45% | +0.00 pt | [+0.00, +0.00] | 0 / 0 / 9 |
| ALL | 243 | 11.76% | 8.92% | -2.84 pt | [-4.42, -1.47] | 73 / 13 / 157 |
| ALL (changed only) | 105 | 12.54% | 5.96% | -6.58 pt | [-9.69, -3.76] | 73 / 13 / 19 |

- **On the 35 sentences gujnorm changes:** CER **12.54% → 5.96%** (Δ −6.58 pt, 95% CI [−9.69, −3.76]); 73 pairs
  better, 13 worse, 19 the same. The other 46 sentences use one shared recording, so their Δ is 0 by construction.
- **Noise:** a permutation test on the arm label within each (sentence, voice) gives p < 0.0001 (10,000 permutations).
  The STT itself is nearly deterministic: 552 of 558 clips got identical transcripts on two separate passes.
- **Per voice:** the result is the same on all three voices: changed-only Δ −6.29 (bhavik), −6.93
  (pooja_gu_conversational) and −6.52 (pooja_gu_customer) points. Tables per voice: [results/tables.md](results/tables.md).
- **Where it comes from**, counted in the verbatim transcripts of the 35 changed sentences (3 voices × 2 samples = 210
  clips per arm):

  | What the voice said | raw | gujnorm |
  |---|---|---|
  | English "rupees" (રૂપીસ / રૂપીઝ) | 65 | 0 |
  | "percent" (પર્સેન્ટ) | 24 | 0 |
  | "…વાગ્યે ત્રીસ મિનિટ વાગ્યે" (o'clock said twice) | 11 | 0 |
  | decimal word (દશાંશ / પોઇન્ટ) | 42 | 18 (decimals such as 1.2% and 0.9%, where that reading is right) |

**Sensitivity checks**
- A second, independent verbatim pass gives the same result: all Δ −2.84 pt, changed-only −6.56 pt, Numerics −5.08 pt.
- Scoring transcripts that contain digits as they are, instead of leaving them out, changes nothing (no verbatim
  transcript of a changed sentence contained digits).
- **Saaras `transcribe` and `codemix` cannot judge number reading.** They write numbers back as digits in every changed
  clip, in both arms (raw 210/210, gujnorm 209–210/210), even when the voice said the number in words. For example, in clip
  `80233ea9642edf66` (#74) the voice says "સવારે સાડા નવ વાગ્યાથી સાંજે સાડા છ વાગ્યા સુધી", and `transcribe` writes
  "9:30 … 6:30". So they cannot show how a number was spoken; only `verbatim` can. This is why `verbatim` is the headline mode.
- Post-hoc only, not the headline: accepting "ચાર વત્તા બે" for #76 (see the audit) gives all-voice STEM
  Δ −5.20 pt [−9.66, −1.43], 18 better / 1 worse.

## What is worse with gujnorm, and why (audit)
13 of 105 (sentence, voice) pairs score worse with gujnorm. In **4** of them every gujnorm sample is worse than every
raw sample (beyond sample noise), and all 4 are explained below. The other 9 are within sample noise: their raw and
gujnorm samples overlap, the largest gap is +1.85 pt (#75, one gujnorm sample at 3.7% against 0.0% for the other
three), and the other 8 are +0.71 pt or less (#17, #28, #31, #60).
- **#76 (3 voices): a gap in the reference, not a misreading.** gujnorm reads "[4+2]" as "ચાર **વત્તા** બે" (વત્તા is
  the standard Gujarati word for "+"), and the accepted readings listed only "ચાર પ્લસ બે". The spec forbids adding
  readings after seeing transcripts, so the headline keeps this. With વત્તા accepted, all-voice STEM is
  Δ −5.20 pt [−9.66, −1.43], 18 better / 1 worse (post-hoc, not the headline).
- **#22 (bhavik):** the raw clip has the known bug ("સાત વાગ્યે ત્રીસ મિનિટ વાગ્યે"), and the gujnorm clip says
  "સવારે સાડા સાત વાગ્યે". The ~1 pt gap comes from transcription differences in unrelated words ("દાલ"/"ડલ").

## Limitations
- **Not comparable to Sarvam's published numbers:** those use Gemini 2.5 Pro for transcription and for the spoken-form
  variants; this run uses Saaras v4 and hand-drafted readings.
- **Who wrote the references:** the accepted readings ([refs.py](refs.py)) were drafted by the author with an AI
  assistant, from the benchmark text and not from gujnorm's output, and **have not been reviewed by a native speaker**.
  Gujarati-script forms of English words come from Sarvam's Transliterate API ([translit_cache.json](translit_cache.json)).
- **CER measures content, not naturalness:** "એક દશાંશ પાંચ" counts as correct, so the gain from દોઢ/અઢી/સાડા readings is
  not credited. The Nov 2026 misread counts and blind listening test (repo root) measure that.
- **URLs/Emails/Handles (n = 3):** Bulbul spells addresses letter by letter ("એચ ઈ એલ પી ડી ઈ એસ કે…"), and the
  accepted readings were word-level, so the absolute CER there (~67%) is not meaningful. gujnorm doesn't change these
  sentences, so Δ = 0.
- **Small domains:** URLs 3, Romanized 5, Abbreviations 6 sentences.

## Files
- `run.py` synthesises the audio. `batch_stt.py` transcribes it with the batch API. `translit.py` builds the English → Gujarati
  forms. `refs.py` holds the accepted readings, and `score.py` does the scoring.
- `results/scores.json` holds every table, the CIs, the permutation test, the repeatability check, the audit and the
  sensitivity runs. `results/clip_scores_verbatim.json` has per-clip CER, keyed by benchmark sentence index.
- **Not in this repo:** the transcripts and the Transliterate cache contain the benchmark's text, whose license is
  marked "other" without terms. They are shared with Sarvam together with the audio, and `translit.py` regenerates
  the cache.
- `score_v0.py` is the first scorer, which was dropped. See SCORING_SPEC.md for why.
- The audio (558 WAV clips, 193 MB zipped) and the transcripts are available on request.

Reproduce: `python benchmark/run.py audio` → `python benchmark/batch_stt.py <run_dir> verbatim_1 verbatim_2 transcribe codemix`
→ `python benchmark/score.py <run_dir>` (needs `SARVAM_API_KEY` in `.env`).
