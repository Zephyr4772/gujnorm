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
   CER **6.84% → 4.51%** (Δ −2.32 pt, 95% CI over sentences [−4.57, +0.03], so whether it holds on new sentences is
   borderline). Percent improves with a CI well clear of 0 by the standard-Gujarati readings (ટકા). A Gujarati number
   + English "percent" is common in everyday speech but not standard; if it is accepted, the percent gain disappears
   and the overall CI is [−4.14, +0.29] (judge check below). Counted numbers just clear 0. Money and decimals
   barely change, and units get very slightly worse. The "time" gain is **not real** (see Result 3). The test found
   **three gujnorm bugs**: hyphenated banknote pairs ("500-1000ની નોટ") read digit by digit, a half-rewritten "1.5GB"
   that loses its decimal point, and news-style times with a dot ("11.55 વાગ્યા") read as decimals. The native review
   adds smaller ones (below).
2. **Held out, on Sarvam's benchmark** (gujnorm v0.1.0, written before the benchmark's sentences were seen; Result 1):
   Numerics improve (−3.88 pt [−6.54, −1.65]), STEM gets worse (+3.22 pt), and the overall result is null.
3. **Current code on Sarvam's benchmark** (Result 2): large gains (all 81: −2.84 pt; Numerics −5.08, STEM −5.07), but in
   sample, because the STEM rules were written after reading the benchmark text.
4. **With native-reviewed readings** (addendum C; see "Native-speaker review" below), every conclusion above stays the
   same. The news result moves to −2.66 pt [−4.96, −0.37]. A blind listening test of the 11 sentences where gujnorm
   scored worse found gujnorm correct in 4, Bulbul alone in 4, both in 1 and neither in 2. The automatic audit
   overstates harm.
5. **Across every test**, the misreadings Sarvam listed disappear: English "rupees", "percent" (31 → 0 on news,
   24 → 0 on the benchmark) and "…વાગ્યે ત્રીસ મિનિટ વાગ્યે". The native listener counts English "rupees" after a
   Gujarati number as wrong. English "percent" after one is adopted in everyday speech but is not standard Gujarati,
   so that fix counts only under the standard-Gujarati view (the one these readings and Sarvam's list use).
6. **Judge check** (addendum E, 30 random changed pairs, blind): the listener heard no difference in correctness in
   24 of 30; scorer and listener agree on 17 of 30. Most disagreements come from the readings, not the audio: while
   listening, the reviewer accepted everyday forms that the standard-Gujarati readings reject. See "Judge check" below.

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
| Numerics | 69 | 13.30% | 9.42% | −3.88 pt | [−6.54, −1.65] | 47 / 7 / 15 |
| STEM | 66 | 12.35% | 15.57% | **+3.22 pt (worse)** | [−0.02, +7.75] | 5 / 14 / 47 |
| Indian Named Entities | 45 | 7.15% | 7.15% | 0 | | unchanged |
| Abbreviations | 18 | 0.93% | 0.93% | 0 | | unchanged |
| Code-mixed | 21 | 6.99% | 6.71% | −0.28 pt | [−0.95, +0.10] | 4 / 2 / 15 |
| Romanized | 15 | 2.26% | 2.26% | 0 | | unchanged |
| URLs/Emails/Handles | 9 | 67.45% | 67.45% | 0 | | unchanged |
| **All 81 sentences** | 243 | 11.77% | 11.52% | −0.25 pt | [−1.59, +1.22] | 56 / 23 / 164 |
| The 36 sentences v0.1.0 changes | 108 | 12.91% | 12.34% | −0.56 pt | [−3.50, +2.85] | 56 / 23 / 29 |

- **Overall, the held-out version shows no effect** (permutation test over all changed cells, p = 0.32). It helps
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
| Numerics | 69 | 13.30% | 8.22% | −5.08 pt | [−7.92, −2.53] | 52 / 7 / 10 |
| STEM | 66 | 12.34% | 7.27% | −5.07 pt | [−9.54, −1.27] | 17 / 4 / 45 |
| Code-mixed | 21 | 6.99% | 6.71% | −0.28 pt | [−0.95, +0.10] | 4 / 2 / 15 |
| Other four domains | 87 | | | 0 | | unchanged |
| All 81 sentences | 243 | 11.76% | 8.92% | −2.84 pt | [−4.42, −1.47] | 73 / 13 / 157 |
| The 35 sentences v0.1.1 changes | 105 | 12.54% | 5.96% | −6.58 pt | [−9.83, −3.72] | 73 / 13 / 19 |

- **Gap to the held-out version.** On Numerics, v0.1.1 is 1.2 points better than v0.1.0 (8.22% vs 9.42%). Part of
  that, and the whole STEM swing, comes from rules written against these sentences.
- **Per voice:** [results/tables.md](results/tables.md). Permutation p < 0.0001.
- **Audit:** 13 of 105 pairs are worse. The 4 beyond sample noise are #76 on three voices (gujnorm says
  "ચાર **વત્તા** બે", the standard Gujarati for "+", and the accepted readings missed it; with it accepted, STEM is
  Δ −5.20 pt [−9.60, −1.46], post-hoc), and #22 on bhavik (raw says "સાત વાગ્યે ત્રીસ મિનિટ વાગ્યે", gujnorm says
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
| time (not a real gain, see below) | 12 | 17.18% | 14.24% | −2.94 pt | [−5.66, −1.50] | 12 / 0 / 0 |
| percent | 36 | 5.72% | 1.40% | −4.32 pt | [−7.38, −1.52] | 18 / 2 / 16 |
| other numbers | 24 | 6.44% | 2.34% | −4.09 pt | [−9.21, −0.08] | 10 / 2 / 12 |
| range | 24 | 16.09% | 10.12% | −5.96 pt | [−20.50, +11.19] | 18 / 6 / 0 |
| decimal | 36 | 5.32% | 4.40% | −0.92 pt | [−5.05, +3.00] | 12 / 11 / 13 |
| money | 36 | 4.23% | 4.21% | −0.02 pt | [−1.95, +1.79] | 7 / 9 / 20 |
| unit | 30 | 1.90% | 2.09% | **+0.19 pt (worse)** | [+0.00, +0.40] | 0 / 4 / 26 |
| **All 66 sentences** | 198 | 6.84% | 4.51% | **−2.32 pt** | [−4.57, +0.03] | 77 / 34 / 87 |

- **Two different questions.** Is the difference on *these* 66 sentences bigger than the variation between recordings?
  Yes: the permutation test gives p < 0.0001, and 778 of 783 transcripts were identical across two STT passes. Would it
  hold for *new* sentences? Borderline: the bootstrap CI over sentences, [−4.57, +0.03], just reaches 0. The second
  question is the one that matters for adoption. Per voice: −2.42 [−4.70, −0.02] (pooja_gu_customer), −2.24
  [−4.53, +0.13] (bhavik) and −2.31 [−4.54, +0.04] (pooja_gu_conversational) points.
- **The "time" gain is a scoring artifact, and hides a gujnorm bug.** Three of the four time sentences write the time
  with a dot ("11.55 વાગ્યા", "3.30 વાગ્યે", "4.15 કલાકે"). gujnorm reads these as decimals ("અગિયાર દશાંશ પાંચ પાંચ
  વાગ્યા"), and Bulbul alone says the same with "પોઇન્ટ". Both are wrong. gujnorm "wins" these 9 pairs (−1.4 to −1.7 pt
  each) only because દશાંશ is one character shorter than પોઇન્ટ. The one real gain is #1 ("11:50 વાગ્યે"), where Bulbul
  alone says "વાગ્યે" twice. The harm audit below looks only for pairs where gujnorm is worse, so it could not catch this.
- **Misreadings:** "percent" 31 → 0 (but see the judge check: the native listener accepts it), "…વાગ્યે ત્રીસ મિનિટ વાગ્યે" 5 → 0, decimal word 90 → 72. (Raw Bulbul said "rupees"
  0 times here, because the news text writes રૂપિયા in words.)
- **v0.1.0 gives the same result here** (−2.28 pt [−4.53, +0.07]), so on news text the benchmark-era rules neither add
  to nor take away from the result.
- **Audit: what gets worse (9 sentences, 22 sentence-voice pairs beyond sample noise), every case listed.** The native
  speaker then listened to each of these blind (one voice, as-is vs gujnorm in random order); the verdicts are in
  brackets.
  - **#19, #21 "500-1000ની નોટ" / "રૂ.500-1000ની", +30 to +34 pt on all voices. A gujnorm bug.** A hyphenated banknote
    pair is treated as an ID and read digit by digit ("પાંચ શૂન્ય શૂન્ય, એક શૂન્ય શૂન્ય શૂન્ય"), and a stray "₹" is
    left behind. Bulbul alone reads #19 correctly [listening: Bulbul alone correct]. In #21 it reads "રૂ." as the bare
    syllable "ru" [listening: neither correct]. These two sentences account for about 1 point of
    the average: without them the mean Δ is −3.39 pt (descriptive only).
  - **#39, #44 "1.5GB", +7 to +12 pt. A gujnorm bug** [listening: Bulbul alone correct, in both]. Only the "1" is rewritten ("એક.5GB"), so Bulbul says
    "એક પાંચ જીબી", **losing the decimal point**. This is the same failure as v0.1.0's "1,3-butadiene": rewriting part
    of a token is worse than leaving it alone.
  - **#38 film title "2.0", +3 pt. A minor gujnorm bug.** gujnorm writes "બે", dropping ".0", and Bulbul alone says
    "બે શૂન્ય" [listening: gujnorm correct; blind again in the judge check, same verdict]. Asked directly afterwards, the
    reviewer ruled both wrong: the title is said "two point oh" (or, read literally, "બે દશાંશ શૂન્ય"). gujnorm should
    leave titles alone.
  - **#53 "KBC-10:", +7 pt.** gujnorm doesn't touch "KBC-10", but Bulbul reads it differently in the two texts
    ("દસથી" vs "વન ઝીરો"). A context effect in the voice, not a gujnorm change [listening: Bulbul alone correct].
  - **#52, #63, #5, ≤ +2.6 pt.** Transcription differences in unrelated words (spellings such as "બાઇક"/"બાઈક")
    [listening: #52 both correct; #63 neither, "B'Day" is an abbreviation; #5 gujnorm correct].
- **Following the spec, gujnorm was not changed in response.** Fixes belong in a later version, and that version will
  need a new fresh sample to validate it.

## Native-speaker review (addendum C)
The accepted readings were drafted with an AI assistant. A native Gujarati speaker (the author) then reviewed them,
without being shown which arm or voice produced anything ([review/](../review/)). Following addendum C, the review
**does not replace** the results above; it is reported next to them.

- **What was reviewed.** For the 160 number spans in sentences that some gujnorm version changes, every reading was
  first checked against every transcript (all arms, voices and both verbatim passes). Only readings that changed some
  clip's score were shown: 189 of 486. The other 297 either contain digits, which the scorer ignores, or are never the
  closest match, so keeping or rejecting them changes nothing. After the rejections, 10 hidden readings became the
  closest match for some clip; the reviewer judged those too (9 kept, 1 rejected). A third check found none left.
- **Changes.** 23 readings rejected, plus 3 more by a rule the reviewer confirmed: "રૂ." read as the bare syllable
  "ru" is wrong. 6 added. Every change: [results_reviewed/changes.json](results_reviewed/changes.json).
  Policy answers: literal decimals such as "એક દશાંશ પાંચ" count as correct; English "rupees" does not; English readings
  in code-mixed sentences were left as drafted.

| Comparison (all voices) | Pre-registered readings | Native-reviewed readings |
|---|---|---|
| Benchmark, v0.1.0 (held out), Numerics | −3.88 [−6.54, −1.65] | −3.96 [−6.48, −1.80] |
| Benchmark, v0.1.0 (held out), STEM | +3.22 [−0.02, +7.75] | +3.22 [−0.02, +7.75] |
| Benchmark, v0.1.0 (held out), all 81 | −0.25 [−1.59, +1.22] | −0.27 [−1.58, +1.21] |
| Benchmark, v0.1.1, Numerics | −5.08 [−7.92, −2.53] | −5.17 [−8.22, −2.48] |
| Benchmark, v0.1.1, STEM | −5.07 [−9.54, −1.27] | −6.12 [−10.76, −1.97] |
| Benchmark, v0.1.1, all 81 | −2.84 [−4.42, −1.47] | −3.15 [−4.83, −1.68] |
| News, v0.1.1, all 66 | −2.32 [−4.57, +0.03] | −2.66 [−4.96, −0.37] |
| News, v0.1.0, all 66 | −2.28 [−4.53, +0.07] | −2.61 [−4.90, −0.34] |
| News, v0.1.1, time | −2.94 [−5.66, −1.50] | −0.74 [−3.36, +1.99] |

- **Every conclusion stays the same.** The held-out version still helps Numerics, hurts STEM and is null overall; the
  current code still helps on the benchmark (in sample); on news text it still helps by about 2.5 points. Most rejected
  readings were lenient forms that the as-is audio relied on, so the review moves results slightly in gujnorm's favour.
  The news CI now excludes 0, but that change is small and comes from the readings; treat the news result as
  "probably helps", not as newly proven. The permutation test (p < 0.0001 either way) is the firmer claim.
- **Blind listening** (the 11 sentences where gujnorm scored worse beyond noise): gujnorm correct, Bulbul alone wrong
  in 4; Bulbul alone correct, gujnorm wrong in 4; both correct in 1; neither in 2. Key:
  [results_reviewed/listening.json](results_reviewed/listening.json). The automatic audit counts all 11 as harm, so it
  overstates it.
- **New gaps found in review:** Bulbul reads "રૂ." as "ru" (#21); gujnorm leaves "કિમી" (without dots) unexpanded.
- **gujnorm's own text, checked against the reviewed readings.** The readings were written from the source text, not
  from gujnorm's output. Scored as if read perfectly, gujnorm's text loses points in 7 of 35 changed benchmark sentences
  and 21 of 65 news sentences. Every case was sorted:
  - **gujnorm errors (12 news sentences):** the bugs above (#0, #2, #3 dot times; #19, #21 banknotes; #39, #44
    "1.5GB"; #38 "2.0"), plus forms the reviewer rejected: "2016-17" → "બે હજાર સોળ-સત્તર", "6.40 લાખ" → "છ દશાંશ ચાર શૂન્ય
    લાખ", "73.34" spelled "તોતેર" (for "તોંતેર"), and "100%" → "એકસો ટકા" ("just use સો ટકા").
  - **Left for the voice (5):** gujnorm doesn't rewrite "p.a.", "per bbl", "32KM", a number right after a comma
    (",80 ટકા") or one joined to a word ("51ગામો"). Whatever Bulbul says there counts for both arms.
  - **Correct forms missing from the list (4):** "ચાર વત્તા બે" for "[4+2]" (#76, the post-hoc check in Result 2),
    "અગિયાર ને પચાસ વાગ્યે" (11:50), "સાંજે છ વાગ્યા" (6 PM) and "સવારે સાડા નવ વાગ્યા" (09:30 AM). The reviewer accepted the last three when asked, but was told they came from gujnorm, so this
    check is **post-hoc and not blind**. With them (and "સાંજે સાડા છ વાગ્યા", same sentence and pattern), the news result is
    −2.87 [−5.18, −0.59] and the benchmark −3.47 [−5.43, −1.82]. These are not headline numbers.
  - **The rest (7)** differ only in Latin-script words that gujnorm leaves for the voice (model names, "MP", "KBC-10"); a
    text-level check can't judge those.

### Judge check on a random sample (addendum E)
Addendum E was committed before any listening. 30 changed (sentence, voice) pairs, 15 from each set, were drawn at
random (seed 20261217), and the reviewer marked each clip pair blind: only A correct, only B, both, or neither. The
scorer's direction for the same two clips uses CER with the reviewed readings (a gap of at most 1 pt is a tie). Results
as scored: [results_reviewed/judge_check.md](results_reviewed/judge_check.md).

| | pairs | listener and scorer agree | listener: gujnorm only / as-is only / no difference |
|---|---|---|---|
| Benchmark | 15 | 7 | 2 / 1 / 12 |
| News | 15 | 10 | 3 / 0 / 12 |
| **Pooled** | 30 | **17** | **5 / 1 / 24** (sign test p = 0.22) |

- **The listener heard no difference in correctness in 24 of 30 changed pairs.** In 13, the scorer found a gap over
  1 point. So most of the measured CER gain is in readings the listener accepts either way.
- **All 13 disagreements, by cause:**
  - **English "rupees" / "percent" after a Gujarati number (5).** The listener marked both clips correct (#7 twice,
    #77; news #23, #31); the readings credit only રૂપિયા / ટકા. Asked afterwards, the reviewer said "rupees" does not go
    with a Gujarati number, and "percent" after one is heard in everyday speech but is adopted, not standard Gujarati.
    By the standard-Gujarati view the scorer was right on all five; by the everyday-speech view, on the three rupees
    pairs only.
  - **Correct forms missing from the reviewed readings (2):** #74 times and #76 "વત્તા", both already in the post-hoc
    list above.
  - **STT spelling noise in other words (2):** news #33 ("પગાર" agreement), #55 ("પસ્કલ"/"પાસ્કલ").
  - **A clear error under the 1-point tie (1):** in #22, Bulbul alone says "સાત વાગ્યે ત્રીસ મિનિટ વાગ્યે"; the listener
    heard it, but in a long sentence it costs under 1 point of CER. Whole-sentence CER dilutes single errors.
  - **Both clips wrong (1):** news #21, the banknote sentence; the listener said neither, the scorer ranks one above
    the other.
  - **Opposite verdicts (1):** news #38, "2.0" (see the audit above; the reviewer later ruled both wrong).
  - **Unexplained (1):** #9, the listener marked only the as-is clip correct, but both transcripts read the numbers the
    same, apart from "રૂપીઝ" in the as-is clip. STT may have missed something audible; not resolved.
- **Post-hoc (not pre-registered), everyday-speech view:** with a Gujarati number + "પર્સેન્ટ"/"પરસેન્ટ" accepted (62 readings added,
  `review/sensitivity_percent.py`), the two percent pairs become ties, and the results change as follows (reviewed
  readings → + mixed percent, all voices; [results_reviewed/sensitivity_percent.md](results_reviewed/sensitivity_percent.md)):

| Comparison | reviewed readings | + mixed percent |
|---|---|---|
| News, v0.1.1, percent | −4.32 [−7.38, −1.52] | **−0.16 [−0.61, +0.18]** |
| News, v0.1.1, all 66 | −2.66 [−4.96, −0.37] | **−1.90 [−4.14, +0.29]** |
| News, v0.1.0, all 66 | −2.61 [−4.90, −0.34] | −1.86 [−4.06, +0.31] |
| Benchmark, v0.1.0 (held out), Numerics | −3.96 [−6.48, −1.80] | −2.75 [−4.76, −1.15] |
| Benchmark, v0.1.0 (held out), all 81 | −0.27 [−1.58, +1.21] | +0.07 [−1.10, +1.47] |
| Benchmark, v0.1.1, Numerics | −5.17 [−8.22, −2.48] | −3.96 [−6.73, −1.72] |
| Benchmark, v0.1.1, all 81 | −3.15 [−4.83, −1.68] | −2.81 [−4.43, −1.42] |

- **What this means.** The headline numbers use the standard-Gujarati view, and by that view the percent gain is real.
  If everyday mixed speech is the target instead, gujnorm's percent rule changes style, not correctness, and the news
  result is borderline (about −1.9 pt, CI includes 0); the held-out Numerics gain on the benchmark survives (−2.75
  [−4.76, −1.15]). Which standard Bulbul should follow is Sarvam's call; both are reported.

## Checks that apply to all results
- **STT repeatability:** 552 of 558 clips (benchmark) and 778 of 783 (fresh) got identical transcripts on two separate
  verbatim passes.
- **What the two statistics mean.** The permutation test shuffles the arm label within each (sentence, voice). It asks
  whether the as-is/gujnorm difference is bigger than the variation between recordings of the same sentences, and
  says nothing about other sentences. The bootstrap CI resamples whole sentences, and estimates how the average
  would vary on a new sample of sentences. Claims about generalising rest on the CI.
- **Reproducible CIs:** every bootstrap and permutation test draws from its own generator with the fixed seed. Until
  16 Dec 2026 they shared one generator, so a CI depended on how many draws came before it. The fix moved bounds by up
  to 0.25 points; all tables here are from the fixed code.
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
- **References:** the accepted readings (`refs.py`, `fresh/refs_fresh.py`) were drafted by the author with an AI
  assistant, from the source text and not from gujnorm's output. The native-speaker review covered every reading that
  changes a score (see above); readings that cannot change a score were not reviewed. Gujarati-script forms of English
  words come from Sarvam's Transliterate API.
- **CER measures content, not naturalness:** "એક દશાંશ પાંચ" counts as correct, so the દોઢ/અઢી/સાડા readings get no
  credit.
- **URLs (n = 3):** Bulbul spells addresses letter by letter and the readings were word-level, so the absolute CER there
  is not meaningful (Δ = 0).
- **Small domains,** and a single run date.

## Files
- **Code:** `run.py` (audio), `heldout.py` (the v0.1.0 arm, restored from git), `fresh_sample.py` and `fresh_run.py`
  (the fresh test), `batch_stt.py` (batch STT),
  `translit.py` (English → Gujarati forms), `refs.py` (accepted readings), `score.py` (scoring).
- **Review:** [review/](../review/) has the page builders, the answers, `reviewed_refs.py` (the reviewed readings) and
  `apply_review.py`; `results_reviewed/` has the re-scored tables, every change, and the listening key. The judge
  check: `build_judge_check.py`, `score_judge_check.py` → `results_reviewed/judge_check.{json,md}`; the post-hoc
  percent check: `sensitivity_percent.py` → `results_reviewed/sensitivity_percent.{json,md}`.
- **Results:** `results/scores.json` holds every table, CI, permutation test, audit and sensitivity run, and the
  error-word counts for both versions. `results/clip_scores_verbatim*.json` has per-clip CER, keyed by benchmark
  sentence index. `results_fresh/` has the same for the fresh test, and `fresh/` holds its sentences and readings.
- **Not in this repo:** the transcripts, the Transliterate cache and the audio contain the benchmark's text (license
  "other", no terms stated). They are available on request, and are being shared with Sarvam.

Reproduce: `python benchmark/run.py audio` → `python benchmark/heldout.py` → `python benchmark/batch_stt.py <run_dir>
verbatim_1 verbatim_2 transcribe codemix` → `python benchmark/score.py <run_dir>` (set `BENCH_RUN=<run_dir>`;
`SARVAM_API_KEY` in `.env`).
