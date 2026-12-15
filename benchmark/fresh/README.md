# Fresh out-of-sample test set

66 Gujarati news sentences with numbers. They come from
[`mteb/GujaratiNewsClassification`](https://huggingface.co/datasets/mteb/GujaratiNewsClassification), MIT license,
revision `7f438910e374d37b9136d4ded9888edb3551a494`, and were sampled by `../fresh_sample.py` (seed 20261215).

- `sentences.json` holds the frozen sample, committed in `cbb2456` before any gujnorm version was run on it.
- `refs_fresh.py` holds the accepted spoken readings, committed in `d142a72`, also before any gujnorm run. They were
  drafted with an AI assistant and have not been reviewed by a native speaker.

Results: `../results_fresh/`. Method: `../SCORING_SPEC.md` (addendum B).
