# Bulbul v4-flash on Sarvam's tts-robustness-benchmark (Gujarati): as-is vs with gujnorm

Per-domain CER on the Gujarati split of Sarvam's public
[`sarvamai/tts-robustness-benchmark`](https://huggingface.co/datasets/sarvamai/tts-robustness-benchmark) (81
sentences), Bulbul as-is against Bulbul with gujnorm, on the three Gujarati v4-flash voices.

**Run:** 14–15 Dec 2026 · `bulbul:v4-flash` · `pooja_gu_customer`, `bhavik_gu_conversation`, `pooja_gu_conversational`
· `enable_preprocessing=True` · judge: Saaras v4 batch STT, `verbatim` mode. **Method:** [SCORING_SPEC.md](SCORING_SPEC.md),
committed before scoring (`fb8524c`), with addendum A for the held-out arm committed before that arm's audio existed
(`55d8e4f`).

## Summary
1. **Current code, out of sample** (66 real Gujarati news sentences that no version was written against; Result 3):
   CER **6.84% → 4.51%** (Δ −2.32 pt, 95% CI over sentences [−4.59, +0.05], so whether it holds on new sentences is
   borderline). Percent and time improve with CIs well clear of 0, and counted numbers just clear it. Money and decimals
   barely change, and units get very slightly worse. It found **three real bugs**:
   hyphenated banknote pairs ("500-1000ની નોટ") read digit by digit, a half-rewritten "1.5GB" that loses its decimal
   point, and the film title "2.0" read as "બે".
2. **Held out, on Sarvam's benchmark** (gujnorm v0.1.0, written before the benchmark's sentences were seen; Result 1):
   Numerics improve (−3.88 pt [−6.54, −1.66]), STEM gets worse (+3.22 pt), and the overall result is null.
3. **Current code on Sarvam's benchmark** (Result 2): large gains (all 81: −2.84 pt; Numerics −5.08, STEM −5.07), but in
   sample, because the STEM rules were written after reading the benchmark text.
4. **Across every test**, the misreadings Sarvam listed disappear: English "rupees", "percent" (31 → 0 on news,
   24 → 0 on the benchmark) and "…વાગ્યે ત્રીસ મિનિટ વાગ્યે".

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

## Result 3, out of sample: current code (v0.1.1) on fresh news text

**Data:** 66 Gujarati news sentences with numbers, from [`mteb/GujaratiNewsClassification`](https://huggingface.co/datasets/mteb/GujaratiNewsClassification)
(MIT, revision `7f43891`), sampled per category with a fixed seed ([fresh/](fresh/)). The sample (`cbb2456`) and its
accepted readings (`d142a72`) were both committed **before** any gujnorm version was run on them, and the spec
(addendum B, `c8021d5`) before any audio existed. No version of gujnorm was written against this text. Same TTS, STT
and scoring as above. gujnorm changes 65 of the 66 sentences.

| Category | n | CER as-is | CER with v0.1.1 | Δ | 95% CI | better / worse / same |
|---|---|---|---|---|---|---|
| time | 12 | 17.18% | 14.24% | −2.94 pt | [−5.66, −1.50] | 12 / 0 / 0 |
| percent | 36 | 5.72% | 1.40% | −4.32 pt | [−7.44, −1.52] | 18 / 2 / 16 |
| other numbers | 24 | 6.44% | 2.34% | −4.09 pt | [−9.25, −0.08] | 10 / 2 / 12 |
| range | 24 | 16.09% | 10.12% | −5.96 pt | [−20.27, +11.17] | 18 / 6 / 0 |
| decimal | 36 | 5.32% | 4.40% | −0.92 pt | [−4.95, +3.01] | 12 / 11 / 13 |
| money | 36 | 4.23% | 4.21% | −0.02 pt | [−1.96, +1.82] | 7 / 9 / 20 |
| unit | 30 | 1.90% | 2.09% | **+0.19 pt (worse)** | [+0.00, +0.39] | 0 / 4 / 26 |
| **All 66 sentences** | 198 | 6.84% | 4.51% | **−2.32 pt** | [−4.59, +0.05] | 77 / 34 / 87 |

- **Two different questions.** Is the difference on *these* 66 sentences bigger than the variation between recordings?
  Yes: the permutation test gives p < 0.0001, and 778 of 783 transcripts were identical across two STT passes. Would it
  hold for *new* sentences? Borderline: the bootstrap CI over sentences, [−4.59, +0.05], just reaches 0. The second
  question is the one that matters for adoption. Per voice: −2.42 [−4.69, −0.10], −2.24 [−4.49, +0.07] and −2.31 [−4.50, +0.05] points.
- **Misreadings:** "percent" 31 → 0, "…વાગ્યે ત્રીસ મિનિટ વાગ્યે" 5 → 0, decimal word 90 → 72. (Raw Bulbul said "rupees"
  0 times here, because the news text writes રૂપિયા in words.)
- **v0.1.0 gives the same result here** (−2.28 pt [−4.52, −0.02]), so on news text the benchmark-era rules neither add
  to nor take away from the result.
- **Audit: what gets worse (9 sentences, 22 sentence-voice pairs beyond sample noise), every case listed:**
  - **#19, #21 "500-1000ની નોટ" / "રૂ.500-1000ની", +30 to +34 pt on all voices. A gujnorm bug.** A hyphenated banknote
    pair is treated as an ID and read digit by digit ("પાંચ શૂન્ય શૂન્ય, એક શૂન્ય શૂન્ય શૂન્ય"), and a stray "₹" is
    left behind. Bulbul alone reads it correctly ("પાંચસો એક હજાર"). These two sentences account for about 1 point of
    the average: without them the mean Δ is −3.39 pt (descriptive only).
  - **#39, #44 "1.5GB", +7 to +12 pt. A gujnorm bug.** Only the "1" is rewritten ("એક.5GB"), so Bulbul says
    "એક પાંચ જીબી", **losing the decimal point**. This is the same failure as v0.1.0's "1,3-butadiene": rewriting part
    of a token is worse than leaving it alone.
  - **#38 film title "2.0", +3 pt. A gujnorm bug.** It becomes "બે", losing ".0"; Bulbul alone says "બે શૂન્ય".
  - **#53 "KBC-10:", +7 pt.** gujnorm doesn't touch "KBC-10", but Bulbul reads it differently in the two texts
    ("દસથી" vs "વન ઝીરો"). A context effect in the voice, not a gujnorm change.
  - **#52, #63, #5, ≤ +2.6 pt.** Transcription differences in unrelated words (spellings such as "બાઇક"/"બાઈક").
- **Following the spec, gujnorm was not changed in response.** Fixes belong in a later version, and that version will
  need a new fresh sample to validate it.

## Checks that apply to all results
- **STT repeatability:** 552 of 558 clips (benchmark) and 778 of 783 (fresh) got identical transcripts on two separate
  verbatim passes.
- **What the two statistics mean.** The permutation test shuffles the arm label within each (sentence, voice). It asks
  whether the as-is/gujnorm difference is bigger than the variation between recordings of the same sentences, and
  says nothing about other sentences. The bootstrap CI resamples whole sentences, and estimates how the average
  would vary on a new sample of sentences. Claims about generalising rest on the CI.
- **No digits:** no verbatim transcript of a changed sentence contained digits, so none had to be left out.
- **Only `verbatim` can judge number reading.** Saaras `transcribe` and `codemix` write spoken numbers back as digits in
  every changed clip, in both arms. For example, in clip `80233ea9642edf66` (#74) the voice says
  "સવારે સાડા નવ વાગ્યાથી સાંજે સાડા છ વાગ્યા સુધી", and `transcribe` writes "9:30 … 6:30".
- **Why the first scorer was dropped:** see SCORING_SPEC.md (`score_v0.py` is kept).

## Limitations
- **The fresh test is one kind of text:** 66 news headlines, with few units (10) and times (4; the corpus has only 4).
  Voice-agent text (EMIs, due dates, branch hours) would be a better match for Sarvam's use case.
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
- **Code:** `run.py` (audio), `heldout.py` (the v0.1.0 arm, restored from git), `fresh_sample.py` and `fresh_run.py`
  (the fresh test), `batch_stt.py` (batch STT),
  `translit.py` (English → Gujarati forms), `refs.py` (accepted readings), `score.py` (scoring).
- **Results:** `results/scores.json` holds every table, CI, permutation test, audit and sensitivity run, and the
  error-word counts for both versions. `results/clip_scores_verbatim*.json` has per-clip CER, keyed by benchmark
  sentence index. `results_fresh/` has the same for the fresh test, and `fresh/` holds its sentences and readings.
- **Not in this repo:** the transcripts, the Transliterate cache and the audio contain the benchmark's text (license
  "other", no terms stated). They are available on request, and are being shared with Sarvam.

Reproduce: `python benchmark/run.py audio` → `python benchmark/heldout.py` → `python benchmark/batch_stt.py <run_dir>
verbatim_1 verbatim_2 transcribe codemix` → `python benchmark/score.py <run_dir>` (set `BENCH_RUN=<run_dir>`;
`SARVAM_API_KEY` in `.env`).
