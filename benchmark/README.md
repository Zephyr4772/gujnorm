# Bulbul v4-flash on Sarvam's tts-robustness-benchmark (Gujarati): as-is vs with gujnorm

Per-domain CER on the Gujarati split of Sarvam's public
[`sarvamai/tts-robustness-benchmark`](https://huggingface.co/datasets/sarvamai/tts-robustness-benchmark) (81
sentences), Bulbul as-is against Bulbul with gujnorm, on the three Gujarati v4-flash voices.

**Run:** 14–15 Dec 2026 · `bulbul:v4-flash` · `pooja_gu_customer`, `bhavik_gu_conversation`, `pooja_gu_conversational`
· `enable_preprocessing=True` · judge: Saaras v4 batch STT, `verbatim` mode. **Method:** [SCORING_SPEC.md](SCORING_SPEC.md),
committed before scoring (`fb8524c`), with addendum A for the held-out arm committed before that arm's audio existed
(`55d8e4f`).

## Two versions of gujnorm, and why both are reported
- **v0.1.0 (commit `3646f4b`, 19 Nov 21:21 IST) is held out.** It was written before the benchmark's sentences were
  downloaded (21:26). At that point only the dataset card's category descriptions had been read ("phone numbers,
  currency, dates, time, complex decimals", "chemical formulas, SI units…"); no Gujarati sentence had been seen. Its
  code contains none of the benchmark's specific tokens (101325, bbl, Cr, km/l, 7/12, …).
- **v0.1.1 (current code) is not held out.** Commit `c7f5aa7` (21:32, "Close benchmark gaps") added rules after reading
  the benchmark **text**: SI units, Cr, $ amounts, English month order, 7/12, and others. Its result shows what the
  current code does on these sentences; it is not evidence that those rules generalise.

## Result 1, held out: gujnorm v0.1.0 (all three voices)

Δ = gujnorm − as-is, in CER points. The 95% CI is a bootstrap that resamples whole sentences (a sentence's three voices
stay together). n and "better / worse / same" count (sentence, voice) pairs.

| Domain | n | CER as-is | CER with v0.1.0 | Δ | 95% CI | better / worse / same |
|---|---|---|---|---|---|---|
| Numerics | 69 | 13.30% | 9.42% | −3.88 pt | [−6.54, −1.66] | 47 / 7 / 15 |
| STEM | 66 | 12.35% | 15.57% | **+3.22 pt (worse)** | [−0.03, +7.78] | 5 / 14 / 47 |
| Indian Named Entities | 45 | 7.15% | 7.15% | 0 | | unchanged |
| Abbreviations | 18 | 0.93% | 0.93% | 0 | | unchanged |
| Code-mixed | 21 | 6.99% | 6.71% | −0.28 pt | [−0.95, +0.10] | 4 / 2 / 15 |
| Romanized | 15 | 2.26% | 2.26% | 0 | | unchanged |
| URLs/Emails/Handles | 9 | 67.45% | 67.45% | 0 | | unchanged |
| **All 81 sentences** | 243 | 11.77% | 11.52% | −0.25 pt | [−1.57, +1.31] | 56 / 23 / 164 |
| The 36 sentences v0.1.0 changes | 108 | 12.91% | 12.34% | −0.56 pt | [−3.52, +2.89] | 56 / 23 / 29 |

- **Overall, the held-out version shows no effect** (permutation test over all changed cells, p = 0.31). It helps
  Numerics and hurts STEM, and the two roughly cancel.
- **Numerics improve on every voice:** −3.97 (pooja_gu_customer), −3.66 (bhavik) and −4.00 (pooja_gu_conversational)
  points, each with a CI excluding 0. A second verbatim pass gives −3.87.
- **The misreadings Sarvam listed are removed even by the held-out version.** In the transcripts of its 36 changed
  sentences (216 clips per arm), English "rupees" goes from 65 to 0, "percent" from 24 to 0, and
  "…વાગ્યે ત્રીસ મિનિટ વાગ્યે" from 11 to 0. The decimal word (દશાંશ / પોઇન્ટ) goes from 42 to 30.
- **Why v0.1.0 makes STEM worse.** The three sentences that are worse beyond sample noise on all voices show how a
  normaliser fails on technical text it wasn't built for:
  - **#55 "101325 Pa":** the 6-digit value is read digit by digit, as if it were a PIN code.
  - **#48 "3 x 10^8 m/s":** only the digits are rewritten ("ત્રણ x દસ^આઠ m/s"), and Bulbul then says "એક્સ… ટુ ધ
    પાવર… એમ બાય એસ". **Rewriting part of a technical expression is worse than leaving it alone.**
  - **#76 "1,3-butadiene":** it becomes "એક,3-butadiene", and Bulbul then spells the chemical name letter by letter.

  All three were fixed in v0.1.1, in the commit made after reading the benchmark, so the v0.1.1 STEM result below
  is in-sample.

## Result 2, current code: gujnorm v0.1.1 (not held out, see above)

| Domain | n | CER as-is | CER with v0.1.1 | Δ | 95% CI | better / worse / same |
|---|---|---|---|---|---|---|
| Numerics | 69 | 13.30% | 8.22% | −5.08 pt | [−8.04, −2.52] | 52 / 7 / 10 |
| STEM | 66 | 12.34% | 7.27% | −5.07 pt | [−9.57, −1.36] | 17 / 4 / 45 |
| Code-mixed | 21 | 6.99% | 6.71% | −0.28 pt | [−0.95, +0.10] | 4 / 2 / 15 |
| Other four domains | 87 | | | 0 | | unchanged |
| All 81 sentences | 243 | 11.76% | 8.92% | −2.84 pt | [−4.42, −1.47] | 73 / 13 / 157 |
| The 35 sentences v0.1.1 changes | 105 | 12.54% | 5.96% | −6.58 pt | [−9.69, −3.76] | 73 / 13 / 19 |

- **Gap to the held-out version.** On Numerics, v0.1.1 is 1.2 points better than v0.1.0 (8.22% vs 9.42%). Part of
  that, and the whole STEM swing, comes from rules written against these sentences.
- **Per voice:** [results/tables.md](results/tables.md). Permutation p < 0.0001.
- **Audit:** 13 of 105 pairs are worse. The 4 beyond sample noise are #76 on three voices (gujnorm says
  "ચાર **વત્તા** બે", the standard Gujarati for "+", and the accepted readings missed it; with it accepted, STEM is
  Δ −5.20 pt [−9.66, −1.43], post-hoc), and #22 on bhavik (raw says "સાત વાગ્યે ત્રીસ મિનિટ વાગ્યે", gujnorm says
  "સવારે સાડા સાત વાગ્યે"; the ~1 pt gap comes from unrelated words). The other 9 overlap within sample noise
  (largest +1.85 pt, the rest ≤ +0.71 pt).

## Checks that apply to both
- **STT repeatability:** 552 of 558 clips got identical transcripts on two separate verbatim passes.
- **No digits:** no verbatim transcript of a changed sentence contained digits, so none had to be left out.
- **Only `verbatim` can judge number reading.** Saaras `transcribe` and `codemix` write spoken numbers back as digits in
  every changed clip, in both arms. For example, in clip `80233ea9642edf66` (#74) the voice says
  "સવારે સાડા નવ વાગ્યાથી સાંજે સાડા છ વાગ્યા સુધી", and `transcribe` writes "9:30 … 6:30".
- **Why the first scorer was dropped:** see SCORING_SPEC.md (`score_v0.py` is kept).

## Limitations
- **The current code still needs an out-of-sample test.** v0.1.1 has not yet been tested on text that no version was
  written against. Until it is, only the held-out Numerics result supports a claim that the approach generalises.
- **Not comparable to Sarvam's published numbers:** those use Gemini 2.5 Pro for transcription and spoken-form
  variants.
- **References:** the accepted readings (`refs.py`) were drafted by the author with an AI assistant, from the benchmark
  text and not from gujnorm's output, and **have not been reviewed by a native speaker**. Gujarati-script forms of
  English words come from Sarvam's Transliterate API.
- **CER measures content, not naturalness:** "એક દશાંશ પાંચ" counts as correct, so the દોઢ/અઢી/સાડા readings get no
  credit.
- **URLs (n = 3):** Bulbul spells addresses letter by letter and the readings were word-level, so the absolute CER there
  is not meaningful (Δ = 0).
- **Small domains,** and a single run date.

## Files
- **Code:** `run.py` (audio), `heldout.py` (the v0.1.0 arm, restored from git), `batch_stt.py` (batch STT),
  `translit.py` (English → Gujarati forms), `refs.py` (accepted readings), `score.py` (scoring).
- **Results:** `results/scores.json` holds every table, CI, permutation test, audit and sensitivity run, and the
  error-word counts for both versions. `results/clip_scores_verbatim*.json` has per-clip CER, keyed by benchmark
  sentence index.
- **Not in this repo:** the transcripts, the Transliterate cache and the audio contain the benchmark's text (license
  "other", no terms stated). They are available on request, and are being shared with Sarvam.

Reproduce: `python benchmark/run.py audio` → `python benchmark/heldout.py` → `python benchmark/batch_stt.py <run_dir>
verbatim_1 verbatim_2 transcribe codemix` → `python benchmark/score.py <run_dir>` (set `BENCH_RUN=<run_dir>`;
`SARVAM_API_KEY` in `.env`).
