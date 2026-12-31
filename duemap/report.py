"""Write a local HTML plan and a compact SVG demo, with no external assets."""
import html
import json
from pathlib import Path

LABELS = {"scheduled":"Scheduled", "capacity_risk":"Capacity risk", "verify_today":"Verify cutoff today",
          "confirm_date":"Ask for date", "overdue":"Overdue", "done":"Done", "beyond_horizon":"Beyond horizon"}
COLORS = {"scheduled":"#278374","capacity_risk":"#c18129","verify_today":"#a86e37",
          "confirm_date":"#6874a4","overdue":"#b64d50","done":"#8a9b92","beyond_horizon":"#587990"}

def esc(value): return html.escape(str(value),quote=True)

def draw_svg(data):
    totals=data["totals"]
    slots=data["slots"]
    width=1000
    height=230+34*len(slots)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
           '<title id="title">DueMap planner capacity</title>',
           '<desc id="desc">Daily available work time versus assigned tasks and the current deadline review counts.</desc>',
           f'<rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="#f4f8fa"/>',
           '<g font-family="Arial,sans-serif" fill="#193a48">',
           '<text x="28" y="37" font-size="24" font-weight="bold">DueMap · study plan</text>',
           f'<text x="28" y="65" font-size="15">As of {esc(data["as_of"][:16].replace("T"," "))} · {esc(data["timezone"])}</text>']
    cards=[("Planned min",totals["planned_minutes"],"#278374"),("Free min",totals["available_minutes"]-totals["planned_minutes"],"#647f93"),
           ("Capacity risk",totals["at_risk"],"#c18129"),("Need confirmation",totals["verify"],"#6874a4"),("Overdue",totals["overdue"],"#b64d50")]
    for i,(label,value,color) in enumerate(cards):
        x=28+190*i
        parts += [f'<rect x="{x}" y="88" width="177" height="80" rx="9" fill="#fff" stroke="#dce6e8"/>',
                  f'<text x="{x+13}" y="120" font-size="26" font-weight="bold" fill="{color}">{value}</text>',
                  f'<text x="{x+13}" y="148" font-size="13">{label}</text>']
    parts += ['<text x="28" y="199" font-size="16" font-weight="bold">Daily work windows</text>',
              '<rect x="700" y="185" width="14" height="14" rx="3" fill="#278374"/><text x="721" y="197" font-size="12">planned</text>',
              '<rect x="804" y="185" width="14" height="14" rx="3" fill="#cfdce3"/><text x="825" y="197" font-size="12">available</text>']
    maximum=max(1,*(s["available"] for s in slots))
    for i,s in enumerate(slots):
        y=220+34*i
        avail=590*s["available"]/maximum
        plan=590*s["planned"]/maximum
        parts += [f'<text x="30" y="{y+16}" font-size="14">{esc(s["day"])}</text>',
                  f'<rect x="155" y="{y}" width="{avail:.2f}" height="21" rx="4" fill="#cfdce3"/>',
                  f'<rect x="155" y="{y}" width="{plan:.2f}" height="21" rx="4" fill="#278374"/>',
                  f'<text x="770" y="{y+16}" font-size="14">{s["planned"]} / {s["available"]} min</text>']
    return "".join(parts)+"</g></svg>"

def write_report(plan,out):
    data=plan.as_dict()
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    svg=draw_svg(data)
    rows=[]
    for task in data["tasks"]:
        state=task["classification"]
        cells=[task["title"],task["category"],task["deadline"],f'{task["planned"]}/{task["estimate"]}',task["remaining"]]
        rows.append('<tr>'+''.join(f'<td>{esc(v)}</td>' for v in cells)+
                    f'<td><span class="pill" style="--color:{COLORS[state]}">{LABELS[state]}</span></td></tr>')
    schedule=[]
    for slot in data["slots"]:
        day=slot["day"]
        today=[s for s in data["sessions"] if s["day"]==day]
        items="".join(f'<li><b>{esc(s["start"][11:16])}–{esc(s["end"][11:16])}</b> · {esc(s["title"])} ({s["minutes"]} min)</li>' for s in today)
        schedule.append(f'<article><h3>{day}</h3><p>{slot["planned"]}/{slot["available"]} minutes assigned</p>'+("<ul>"+items+"</ul>" if items else "<p>No allocated work.</p>")+"</article>")
    warnings="".join(f"<li>{esc(w)}</li>" for w in data["warnings"])
    page=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>DueMap weekly plan</title>
<style>
body{{font:16px system-ui,sans-serif;color:#1e3844;background:#eef4f6;max-width:1120px;margin:28px auto;padding:0 18px}} h1{{font-size:32px}} h2{{margin-top:32px}} svg{{width:100%;height:auto}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:12px}} article{{background:white;border:1px solid #d2e0e6;border-radius:9px;padding:14px}} article h3{{margin:0}} article p{{color:#4e6876}} ul{{padding-left:20px}} li{{margin:10px 0}} .table{{overflow:auto}} table{{border-collapse:collapse;background:white;width:100%;font-size:14px}} th,td{{text-align:left;padding:11px;border-bottom:1px solid #e3ebee}} th{{background:#204b5b;color:white}} .pill{{white-space:nowrap;color:var(--color);font-weight:700}} .notice{{border-left:5px solid #c18129;padding:10px 15px;background:#fff8e8}} footer{{color:#536976;font-size:13px;margin-top:28px}}
</style></head><body><main><h1>DueMap weekly plan</h1>
<p>Private, offline schedule based on your task estimates and work windows. Times are in {esc(data["timezone"])}.</p>
{svg}<p class="notice"><b>Dates without times are not midnight deadlines.</b> DueMap aims to finish before the announced date begins. Tasks already on their due date are marked for confirmation instead of assuming a cutoff. Unknown dates and overdue items need your decision.</p>
{"<ul>"+warnings+"</ul>" if warnings else ""}
<h2>Work sessions</h2><div class="grid">{"".join(schedule)}</div>
<h2>Task review</h2><div class="table"><table><thead><tr><th>Task</th><th>Category</th><th>Deadline</th><th>Planned / estimate (min)</th><th>Remaining (min)</th><th>Action</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<footer>Capacity plans use your estimates, not a promise of completion. Replan after editing an estimate or completing work.</footer>
</main></body></html>"""
    (out/"plan.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    (out/"plan.svg").write_text(svg,encoding="utf8")
    (out/"plan.html").write_text(page,encoding="utf8")
    return data["totals"]
