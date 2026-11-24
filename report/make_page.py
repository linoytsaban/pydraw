"""Turn report/out/report_data.json + report/narrative.json into a single self-contained HTML page."""
import json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "out", "report_data.json")))
N = json.load(open(os.path.join(HERE, "narrative.json")))
rows = D["summary"]
import re as _re
order = [r for r in rows if _re.fullmatch(r"v\d+[a-z]?", r["name"]) and r["name"] != "v2a"]
order.sort(key=lambda r: (len(r["name"]), r["name"]))
ref = next((r for r in rows if r["name"] == "ref_sd15"), None)
esc = html.escape


def fmt(v, p=3):
    return ("%.*f" % (p, v)) if isinstance(v, (int, float)) else "-"


table_rows = "".join(
    "<tr><td>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td></tr>" % (
        esc(r["name"] if r["name"] != "v12n" else "v12, variation off"), r["rules"] or "-", r["concepts"] or "-", fmt(r["geneval"]), fmt(r["diverse_heldout"]), fmt(r["parti"]),
        fmt(r["aes_parti"] or r["aes_diverse"], 2), fmt(r["secs"], 2)) for r in order)
if ref:
    table_rows += "<tr class=ref><td>SD 1.5 (reference)</td><td class=n>0 (weights)</td><td class=n>-</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td><td class=n>GPU</td></tr>" % (
        fmt(ref["geneval"]), fmt(ref["diverse_heldout"]), fmt(ref["parti"]), fmt(ref["aes_parti"], 2))

gal_cols = D["versions"]
gal_head = "".join("<th>%s</th>" % esc(N["version_labels"].get(v, v)) for v in gal_cols)
gal_rows = ""
for i, p in enumerate(D["show"]):
    cells = "".join('<td><img src="%s" alt="%s, %s" width="256" height="256" loading="lazy"></td>' % (D["gallery"][v][i], esc(p), esc(v)) for v in gal_cols)
    gal_rows += '<tr><th class="p" scope="row">%s</th>%s</tr>' % (esc(p), cells)
style_cells = "".join('<figure><img src="%s" alt="%s" width="256" height="256" loading="lazy"><figcaption>%s</figcaption></figure>' % (im, esc(p), esc(p)) for im, p in zip(D["style_imgs"], D["styles"]))
rules = sorted(D["rules"].items(), key=lambda kv: -kv[1])
total_rules = sum(v for _, v in rules)
maxr = max(v for _, v in rules) or 1
rule_bars = "".join('<div class=rb><span class=rn>%s</span><span class=bar style="--w:%.1f%%"></span><span class=rv>%d</span></div>' % (esc(k), 100 * v / maxr, v) for k, v in rules if v)

chart_data = json.dumps(dict(labels=[r["name"] for r in order], rules=[r["rules"] for r in order],
                             series={"GenEval": [r["geneval"] for r in order], "Own prompts (held-out)": [r["diverse_heldout"] for r in order],
                                     "Parti (unseen)": [r["parti"] for r in order]},
                             ref={"GenEval": ref and ref["geneval"], "Own prompts (held-out)": ref and ref["diverse_heldout"], "Parti (unseen)": ref and ref["parti"]}))
tpl = open(os.path.join(HERE, "template.html")).read()
out = (tpl.replace("{{TITLE}}", esc(N["title"])).replace("{{LEDE}}", N["lede"]).replace("{{KPIS}}", N["kpis"])
       .replace("{{TABLE}}", table_rows).replace("{{CHART}}", chart_data).replace("{{GAL_HEAD}}", gal_head)
       .replace("{{GAL_ROWS}}", gal_rows).replace("{{STYLES}}", style_cells).replace("{{RULE_BARS}}", rule_bars)
       .replace("{{TOTAL_RULES}}", str(total_rules)).replace("{{TRY}}", N["try"]).replace("{{FINDINGS}}", N["findings"])
       .replace("{{VARIATION}}", open(os.path.join(HERE, "out", "variation_rows.html")).read() if os.path.exists(os.path.join(HERE, "out", "variation_rows.html")) else "")
       .replace("{{METHOD}}", N["method"]).replace("{{GAPS}}", N["gaps"]).replace("{{NOTES}}", N["notes"]))
open(os.path.join(HERE, "out", "pydraw_report.html"), "w").write(out)
print("wrote", os.path.join(HERE, "out", "pydraw_report.html"), len(out) // 1024, "KB")
