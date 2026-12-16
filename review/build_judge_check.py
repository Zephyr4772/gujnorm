# -*- coding: utf-8 -*-
"""Random-sample check of the STT judge (SCORING_SPEC addendum E): builds review/judge/index.html, its audio and its
hidden key (review/judge/key.json). 15 changed (sentence, voice) cells from each set, seed 20261217.
  python review/build_judge_check.py
"""
import json, random, shutil, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "review" / "judge"
L = lambda p: json.loads(p.read_text(encoding="utf-8"))
rng = random.Random(20261217)
sets = [("benchmark", ROOT / "out" / "bench_run_20261214"), ("news", ROOT / "out" / "fresh_run")]
(OUT / "audio").mkdir(parents=True, exist_ok=True)
pairs, key = [], {}
for setname, run in sets:
    sents = {s["i"]: s for s in L(run / "sentences.json")}
    rows = L(run / "transcripts.json")
    voices = sorted({r["voice"] for r in rows})
    frame = [(i, v) for i in sorted(sents) if sents[i]["changed"] for v in voices]
    for i, v in rng.sample(frame, 15):
        pick = {arm: next(r["wav"] for r in rows if r["i"] == i and r["voice"] == v and r["arm"] == arm and r["sample"] == 1)
                for arm in ("raw", "gujnorm")}
        pairs.append((setname, run, sents[i]["text"], i, v, pick))
rng.shuffle(pairs)                                   # mix the two sets in the page
items = []
for k, (setname, run, text, i, v, pick) in enumerate(pairs):
    order = ["raw", "gujnorm"]; rng.shuffle(order)
    qid = f"J{k + 1:02d}"; clip = {}
    for lab, arm in zip("AB", order):
        name = f"{qid}_{lab}.wav"
        shutil.copy(run / "wav" / pick[arm], OUT / "audio" / name)
        clip[lab] = name
    items.append({"id": qid, "sentence": text, "A": clip["A"], "B": clip["B"]})
    key[qid] = {"set": setname, "i": i, "voice": v, "A": order[0], "B": order[1],
                "wav": {order[0]: pick[order[0]], order[1]: pick[order[1]]}}
(OUT / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
tpl = (ROOT / "review" / "template.html").read_text(encoding="utf-8")
head = tpl[:tpl.index("<body>")].replace("<title>Gujarati readings review</title>", "<title>Judge check (30 pairs)</title>")
body = """<body>
<main>
  <h1>Judge check: 30 random pairs</h1>
  <p class="muted">Each card has one sentence read twice, A and B, in random order. You are not told which version is which.
  Mark which clips read <b>every number, symbol and abbreviation</b> in a way a Gujarati listener would accept. Ignore
  voice quality and small accent differences. If something is wrong, a short note helps. About 15 minutes.</p>
  <div id="items"></div>
</main>
<div class="bar"><span id="progress" class="muted"></span><button onclick="download()">Download answers</button></div>
<script>
const DATA = __DATA__;
const KEY = "guj_judge_v1";
let ans = {}; try { ans = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { ans = {}; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(ans)); } catch (e) {} progress(); };
const esc = s => s.replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]));
document.getElementById("items").innerHTML = DATA.map((q, n) => `
  <div class="card"><div class="tag">${n + 1} / ${DATA.length}</div><div class="sent">${esc(q.sentence)}</div>
  <div class="grid2"><div><b>A</b><audio controls preload="none" src="audio/${q.A}"></audio></div>
  <div><b>B</b><audio controls preload="none" src="audio/${q.B}"></audio></div></div>
  <div class="opts">${[["A","only A is correct"],["B","only B is correct"],["both","both correct"],["neither","neither correct"]].map(([v,t]) =>
  `<label><input type="radio" name="${q.id}" value="${v}" ${ans[q.id]===v?"checked":""} onchange="ans['${q.id}']=this.value;save()"> ${t}</label>`).join("")}</div>
  <input type="text" placeholder="optional note: what was wrong?" value="${esc(ans[q.id+'_note']||'')}" oninput="ans['${q.id}_note']=this.value;save()"></div>`).join("");
function progress() { document.getElementById("progress").textContent = `Answered ${DATA.filter(q => ans[q.id]).length} / ${DATA.length}`; }
progress();
function download() {
  const out = { answers: ans, saved_at: new Date().toISOString() };
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "judge_answers.json"; a.click();
}
</script>
</body>
</html>
"""
(OUT / "index.html").write_text(head + body.replace("__DATA__", json.dumps(items, ensure_ascii=False)), encoding="utf-8")
print(len(items), "pairs:", sum(key[q]["set"] == "benchmark" for q in key), "benchmark,", sum(key[q]["set"] == "news" for q in key), "news")
