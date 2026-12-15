# Scoring spec: Bulbul v4-flash with and without gujnorm on Sarvam's tts-robustness-benchmark (gu)

Written on 15 Dec 2026, **after** a first scoring (v0) was dropped and **before** the re-score. Every rule below states a
reason that does not depend on which arm it helps. The v0 code (`score_v0.py`) and its numbers are kept in this folder.

## What is compared
- **Text:** the 81 Gujarati sentences of `sarvamai/tts-robustness-benchmark` (7 domains).
- **Arms:** `raw` is the written sentence. `gujnorm` is `gujnorm.normalize(sentence)`, frozen at v0.1.1, commit `65d8d92`.
  No rule was changed after seeing benchmark audio. gujnorm changes 35 of the 81 sentences. The other 46 use one shared
  recording for both arms, so their difference is exactly 0.
- **TTS:** `bulbul:v4-flash`, voices `pooja_gu_customer`, `bhavik_gu_conversation` and `pooja_gu_conversational`,
  `enable_preprocessing=True`, 16 kHz WAV. The same settings for both arms.
- **Samples:** Bulbul's audio is not byte-identical across identical requests, so every changed sentence has 2
  recordings per arm per voice. Unchanged sentences have 1.

## Why v0 was dropped (found on 14 Dec, before this spec)
1. **Taking the minimum CER across STT modes was biased by chance.** For the same clip, Saaras `codemix` sometimes writes
   the benchmark's English words in Latin script (about 60% Latin) and sometimes entirely in Gujarati script (0%).
   This happens in both arms, e.g. #17 raw [0.68, 0.0] and #14 raw [0.0, 0.52]. The references had English only in
   Latin script, so a per-clip minimum over modes rewarded whichever arm happened to get a Latin transcript.
2. **The digits of the original sentence were accepted as a correct reading.** A raw clip that mispronounced "9:30"
   still scored as perfect whenever Saaras wrote "9:30" back.
3. **Splitting audio over 30 s by hand hit gujnorm more often.** Spelled-out numbers make gujnorm's audio longer: 30 of
   210 gujnorm clips (14%) were over 30 s, against 33 of 348 raw clips (9.5%). Those were cut at a point chosen by my
   own code.

## Scoring rules (v1)
1. **Transcription:** Saaras v4 through Sarvam's **batch** STT API, for every clip, with no splitting.
   - **Headline mode:** `verbatim`, which writes what was actually said; this is also what the Nov 2026 report used.
   - **Sensitivity tables:** `transcribe` and `codemix`.
   - **Repeatability:** a second `verbatim` pass over every clip measures the STT's own run-to-run noise.
2. **References:** the written sentence, with each segment allowed in any of its accepted forms. Distance is computed
   exactly over that set of forms.
   - **Latin tokens:** every run of Latin-script words may appear in Latin, or in Gujarati script as produced by one
     fixed tool: Sarvam's Transliterate API, en-IN → gu-IN, run on the written text only. Its outputs are committed
     (`translit_cache.json`). No form is added after seeing an arm's transcript.
   - **Numbers, symbols, abbreviations:** the accepted spoken readings in `refs.py`. They are generous on purpose:
     natural (દોઢ), literal (એક દશાંશ પાંચ), and English readings where the sentence is already code-mixed.
     **Spoken forms only:** the written digits are not an accepted reading.
   - **Provenance:** the readings were drafted by the author with an AI assistant and **have not been checked by a
     native speaker**. They were written from the benchmark text and not from gujnorm's output, and gujnorm's output is
     never used as a reference.
3. **Digits in transcripts:** a transcript with any digit (ASCII or Gujarati) is **undetermined**, because Saaras may
   have turned spoken words back into digits. Such clips are counted per arm and left out of the headline CER. A
   sensitivity table scores them as they are.
4. **Text normalisation, the same for references and transcripts:** NFC, lower-case Latin, remove punctuation, remove
   all whitespace (Gujarati postpositions are written both joined and split).
5. **CER per clip:** the minimum edit distance to any accepted form of the sentence, divided by the length of the
   sentence's canonical spoken form (the first form of every segment). The denominator is the same for both arms.
6. **Unit of analysis:** one (sentence, voice) pair, averaging its samples.
   - **Per domain:** mean CER per arm, the paired difference (gujnorm − raw) with a 95% bootstrap CI over sentences
     (10,000 resamples), and n.
   - **Changed-only:** the 35 changed sentences reported separately, since the other 46 are 0 by construction.
   - **Noise floor:** a permutation test on the arm label within each (sentence, voice): 4 clips, 2 per arm.
7. **Audit:** every (sentence, voice) where gujnorm is worse beyond the noise floor is listed and explained in
   `RESULTS.md`. gujnorm is not changed in response.

## Limitations
- Saaras-based CER is **not comparable** to Sarvam's published Gemini-based numbers.
- CER measures content errors, not naturalness. "એક દશાંશ પાંચ" counts as correct, and "રૂપીસ" (English "rupees")
  costs only a few characters. The Nov 2026 misread counts and the blind listening test measure the readings directly.
- Domain sizes are small: URLs 3, Romanized 5, Abbreviations 6.
- Audio and transcripts are published so the results can be re-scored with Sarvam's own pipeline.
