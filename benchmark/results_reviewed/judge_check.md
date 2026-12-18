### Judge check on a random sample (SCORING_SPEC addendum E)

Listener (native speaker, blind) vs scorer (CER, native-reviewed readings; a gap of at most 1 pt is a tie).

| Set | pairs | listener and scorer agree | (exact-tie variant) | listener: gujnorm only / as-is only / tie | sign test p |
|---|---|---|---|---|---|
| benchmark | 15 | 7/15 | 5/15 | 2 / 1 / 12 | 1.000 |
| news | 15 | 10/15 | 10/15 | 3 / 0 / 12 | 0.250 |
| pooled | 30 | 17/30 | 15/30 | 5 / 1 / 24 | 0.219 |

Pooled, listener (rows) by scorer (columns):

| | scorer: gujnorm better | scorer: tie | scorer: as-is better |
|---|---|---|---|
| listener: gujnorm better | 3 | 1 | 1 |
| listener: tie | 7 | 14 | 3 |
| listener: as-is better | 0 | 1 | 0 |

Disagreements (set, sentence, voice: listener vs scorer, CER as-is → gujnorm):
- news #33 pooja_gu_conversational: listener tie, scorer raw (0.0% → 5.1%)
- news #31 pooja_gu_conversational: listener tie, scorer gujnorm (19.7% → 8.2%)
- benchmark #9 pooja_gu_conversational: listener raw, scorer tie (7.0% → 6.4%)
- news #38 pooja_gu_conversational: listener gujnorm, scorer raw (7.9% → 11.1%)
- benchmark #7 bhavik_gu_conversation: listener tie, scorer gujnorm (10.3% → 7.2%)
- benchmark #74 pooja_gu_customer: listener tie, scorer gujnorm (51.3% → 35.9%)
- benchmark #77 bhavik_gu_conversation: listener tie, scorer gujnorm (24.2% → 22.5%)
- benchmark #76 pooja_gu_conversational: listener tie, scorer raw (36.9% → 39.7%)
- benchmark #7 pooja_gu_customer: listener tie, scorer gujnorm (9.3% → 7.2%)
- benchmark #55 bhavik_gu_conversation: listener tie, scorer gujnorm (2.3% → 0.0%)
- news #23 bhavik_gu_conversation: listener tie, scorer gujnorm (12.2% → 1.4%)
- benchmark #22 bhavik_gu_conversation: listener gujnorm, scorer tie (4.3% → 4.7%)
- news #21 pooja_gu_conversational: listener tie, scorer raw (19.4% → 37.1%)
