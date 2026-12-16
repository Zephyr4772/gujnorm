# -*- coding: utf-8 -*-
"""Focused Part A page (review/focus.html): only the readings whose rejection changes some clip's edit distance
(any arm incl. held-out v0.1.0, any voice, verbatim passes 1-2), from review/used_readings.json. Same answer storage
as index.html, so ticks made on either page are shared. Readings with digits (ignored by the scorer) and readings no
transcript needs are hidden: rejecting them cannot change a score.
  python review/build_focus.py
"""
import json, re, pathlib
R = pathlib.Path(__file__).resolve().parent
used = json.loads((R / "used_readings.json").read_text(encoding="utf-8"))
html = (R / "index.html").read_text(encoding="utf-8")
m = re.search(r"const DATA = (.*);\nconst KEY", html)
data = json.loads(m.group(1))
items = []
for it in data["items"]:
    u = used[it["id"]]
    need = [j for j, r in enumerate(it["readings"]) if u[r].startswith("used") or u[r] == "only reading"]
    if not need:
        continue
    spoken = [j for j, r in enumerate(it["readings"]) if u[r] != "ignored (digits)"]
    it["need"] = need
    it["alt"] = any(j != spoken[0] for j in need)
    items.append(it)
items.sort(key=lambda it: not it["alt"])
data["items"] = items
html = html[:m.start(1)] + json.dumps(data, ensure_ascii=False) + html[m.end(1):]
html = html.replace("const rs = it.readings.map((r, j) => {",
                    "const rs = it.readings.map((r, j) => { if (!it.need.includes(j)) return '';")
html = html.replace("${n+1} / ${DATA.items.length} · ${it.set}",
                    "${n+1} / ${DATA.items.length} · ${it.alt ? 'look carefully: an alternative reading earns credit' : 'quick check: is the main reading right?'}")
html = html.replace("<h2>Part A · Accepted readings (about 20 minutes)</h2>",
                    "<h2>Part A · Accepted readings, short version</h2><p><b>Only readings that change a score are shown.</b> "
                    "Hidden readings cannot change any result whether you keep them or not. Cards with an alternative "
                    "that earns credit come first.</p>")
(R / "focus.html").write_text(html, encoding="utf-8")
alt = sum(it["alt"] for it in items)
print(f"{len(items)} spans ({alt} with a credited alternative, {len(items)-alt} main reading only), "
      f"{sum(len(it['need']) for it in items)} readings shown")
