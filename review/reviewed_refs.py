# -*- coding: utf-8 -*-
"""Reviewed references (SCORING_SPEC addendum C): the pre-registered accepted readings with the native-speaker review
applied. Exposes SPANS_B / SPANS_F (benchmark / news set) and LOG (every change)."""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark")); sys.path.insert(0, str(ROOT / "benchmark" / "fresh"))
from refs import SPANS as BS  # noqa: E402
from refs_fresh import SPANS as FS  # noqa: E402
L = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
A = L(ROOT / "review" / "answers_partA.json")

# Part A additions. The review page took free text; each note is turned into readings here, as interpreted
# (and confirmed where ambiguous) with the reviewer on 16 Dec 2026. Notes that name a reading already accepted add nothing.
ADD = {
    "B9:5 out of 10": ["દસમાંથી પાંચ"],
    "B19:$76.50": ["છોતેર દશાંશ પચાસ ડોલર", "છોતેર પોઇન્ટ પચાસ ડોલર"],   # "should be panchas" (confirmed)
    "F41:રૂ.3.60નો": ["ત્રણ રૂપિયા સાઈઠ પૈસાનો"],                        # "saheeth paisa": the સાઈઠ form of 60
    # follow-up round (16 Dec 2026): "reading it as 43 as a whole isn't wrong either and it sounds better"
    "F41:રૂ.2.43": ["રૂપિયા બે પોઇન્ટ તેતાલીસ", "બે પોઇન્ટ તેતાલીસ રૂપિયા"],
}
NOTE_ONLY = {
    "B50:11.5 %": "already accepted (અગિયાર પોઇન્ટ પાંચ ટકા)",
    "F32:2.19 ટકા": "already accepted (બે પોઇન્ટ ઓગણીસ ટકા)",
    "F38:2.0નું": "already accepted (બે પોઇન્ટ શૂન્યનું)",
    "F21:રૂ.500-1000ની": "comment on a reading that was rejected anyway",
    "B52:TMS, Si(CH3)4": "comment, no change",
}
assert set(A["add"]) <= set(ADD) | set(NOTE_ONLY), set(A["add"]) - (set(ADD) | set(NOTE_ONLY))
# "રૂ." read as the bare syllable "ru": rejected in two cards and judged wrong in listening (L02); the reviewer
# confirmed on 16 Dec 2026 that it is wrong everywhere, so it is removed from every span.
RU = re.compile(r"(^|\s)રૂ(\s|$)")
REJ = {(it["id"], r) for it in A["items"] for r in it["rejected"]}
# Follow-up round (16 Dec 2026): after the rejections above, 10 readings that the short review page had hidden (they
# earned no credit while every reading was accepted) started to earn credit. The reviewer judged them; one was rejected
# ("500-1000 should be read separately, with a separator like thi"), nine accepted.
REJ |= {("F21:રૂ.500-1000ની", "રૂપિયા પાંચસો હજારની")}


def reviewed(SP, tag):
    out, log = {}, []
    for i, spans in SP.items():
        new = []
        for span, alts in spans:
            sid = f"{tag}{i}:{span}"
            keep = []
            for a in alts:
                if (sid, a) in REJ:
                    log.append(("rejected", sid, a))
                elif RU.search(a):
                    log.append(("rejected (ru rule)", sid, a))
                else:
                    keep.append(a)
            for a in ADD.get(sid, []):
                keep.append(a); log.append(("added", sid, a))
            new.append((span, keep))
        out[i] = new
    return out, log



SPANS_B, _lb = reviewed(BS, "B")
SPANS_F, _lf = reviewed(FS, "F")
LOG = _lb + _lf

# Post-hoc, NOT part of the reviewed results above (16 Dec 2026). The reviewer was shown four forms that gujnorm writes
# and that were never on the review list, knowing they came from gujnorm, so this check is not blind. Accepted:
# "અગિયાર ને પચાસ વાગ્યે", "સાંજે છ વાગ્યા (સુધીમાં)", "સવારે સાડા નવ વાગ્યા(થી)". Rejected: "એકસો ટકા" ("just use સો ટકા").
# "સાંજે સાડા છ વાગ્યા" (#74, same sentence and pattern as the accepted 9:30 form) is added with them.
# Also judged: gujnorm's "બે" for the film title "2.0" is "technically correct but sparsely used ... no one uses
# robot બે", so it stays unaccepted and is listed as a gujnorm bug.
POSTHOC = {
    "F1:11:50 વાગ્યે": ["અગિયાર ને પચાસ વાગ્યે"],
    "B31:6 PM": ["સાંજે છ વાગ્યા"],
    "B74:09:30 AM": ["સવારે સાડા નવ વાગ્યા"],
    "B74:06:30 PM": ["સાંજે સાડા છ વાગ્યા"],
}


def with_posthoc(SP, tag):
    return {i: [(span, alts + POSTHOC.get(f"{tag}{i}:{span}", [])) for span, alts in spans] for i, spans in SP.items()}


SPANS_B_POSTHOC = with_posthoc(SPANS_B, "B")
SPANS_F_POSTHOC = with_posthoc(SPANS_F, "F")
assert sum(f"{t}{i}:{s}" in POSTHOC for t, SP in (("B", SPANS_B), ("F", SPANS_F)) for i, sp in SP.items() for s, _ in sp) == len(POSTHOC)
