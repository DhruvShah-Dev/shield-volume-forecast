"""Builds docs/index.html, docs/images/forecast.svg and reports/revision_note.md."""
from html import escape

from . import model as m

CONF = ("https://www.investing.com/news/transcripts/guardant-health-at-piper-sandler-"
        "conference-shield-gains-momentum-93CH-5059250")
CALL = ("https://www.fool.com/earnings/call-transcripts/2026/11/06/"
        "guardant-health-gh-q3-2026-earnings-call-transcript/")
PRELIM = "https://www.businesswire.com/news/home/20260111909115/en/"
PRELIM25 = "https://www.businesswire.com/news/home/20250113396781/en/"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def k(x):
    return f"{x:g}K"


def sg(x, unit="K"):
    return f"{'+' if x > 0 else '−' if x < 0 else ''}{abs(x):g}{unit}"


def day(iso):
    y, mo, d = iso.split("-")
    return f"{MONTHS[int(mo) - 1]} {int(d)}, {y}"


def qn(q):
    return f"{q[4:]} {q[:4]}"


def reason(r, prev):
    if not prev:
        return (f"Starting point. Q4 2025 had added {k(r['step'])} tests, so the rule added "
                f"{k(r['step'])} every quarter.")
    q, hit = r["after_quarter"][4:], r["actual"] - r["expected"]
    side = "above" if hit > 0 else "below"
    return (f"{q} came in at {k(r['actual'])}, {k(abs(hit))} {side} the {k(r['expected'])} the rule expected. "
            f"Carrying the {'higher' if hit > 0 else 'lower'} level forward moves the year by {sg(r['level'])}; "
            f"the {'faster' if r['pace'] > 0 else 'slower'} pace moves it by {sg(r['pace'])}.")


def context(a, g, f):
    live = f[-1]
    ytd = sum(a[f"2026Q{n}"] for n in (1, 2, 3))
    g3 = next(x for x in g if x["after_quarter"] == "2026Q3")
    return live, ytd, m.implied_rest(g3, a), m.revisions(a, g, 2026), m.score(live, a, g)


def track(a, g):
    out = []
    for x in (x for x in g if x["year"] == "2025"):
        lo, hi = m.implied_rest(x, a)
        got = sum(v for q, v in a.items() if q[:4] == "2025" and q > x["after_quarter"])
        out.append((x, lo, hi, got, round((got / hi - 1) * 100)))
    return out


def note(a, g, f):
    live, ytd, (lo, hi), rev, s = context(a, g, f)
    lines = [
        "# Shield forecast: revision note", "",
        f"Forecast v{live['version']}, made {day(live['made_on'])}, using results through "
        f"{qn(live['data_through'])}. Volumes are thousands of Shield tests.", "",
        "| Q4 2026 | Low | Base | High | Company guidance implies |", "|---|---|---|---|---|",
        f"| Quarter | {k(live['low_k'])} | **{k(live['base_k'])}** | {k(live['high_k'])} | {k(lo)}–{k(hi)} |",
        f"| Full year | {k(ytd + live['low_k'])} | **{k(ytd + live['base_k'])}** | {k(ytd + live['high_k'])} | "
        f"{k(ytd + lo)}–{k(ytd + hi)} |", ""]
    if s:
        lines += [f"**Result:** {k(s['actual'])}. Base miss {sg(s['miss'])}; guidance midpoint miss "
                  f"{sg(s['guide_miss'])}; {'inside' if s['in_range'] else 'outside'} the low-high range.", ""]
    lines += ["## Published forecasts", ""]
    lines += [f"- **v{x['version']}, {day(x['made_on'])}:** {qn(x['quarter'])} {k(x['low_k'])} / {k(x['base_k'])} / "
              f"{k(x['high_k'])}. {x['reason']}" for x in f]
    lines += ["", "## How the full-year number would have moved in 2026", "",
              "**Rebuilt afterwards, not published at the time.** This runs the base rule using only what was "
              "known at each report: every remaining quarter adds as many tests as the last one did.", "",
              "| After | Company guidance | Base rule | Change | Why |", "|---|---|---|---|---|"]
    prev = None
    for r in rev:
        ch = sg(r["fy"] - prev["fy"]) if prev else "–"
        lines.append(f"| {day(r['known_from'])} | {k(r['low_k'])}–{k(r['high_k'])} | {k(r['fy'])} | {ch} | {reason(r, prev)} |")
        prev = r
    lines += ["", "## What this shows", "",
              "- The rule swings a lot early in the year because one unusual quarter is repeated several times. "
              "With only Q4 left, it is repeated once.",
              "- Guidance rose at every report in 2026, by 20K, 40K and then 10K at the midpoint.", ""]
    return "\n".join(lines)


def svg(a, g, f):
    """Static chart for the README."""
    live, _, (lo, hi), _, s = context(a, g, f)
    qs = [q for q in sorted(a) if q < live["quarter"]]
    W, H, L, B, T = 860, 380, 48, 322, 64
    y = lambda v: B - v / 120 * (B - T)
    slot = (W - L - 20) / (len(qs) + 1)
    x = lambda i: L + slot * (i + .5)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" font-family="Segoe UI,Arial,sans-serif" font-size="13" fill="#101418">',
         f'<title>Shield tests per quarter, with a Q4 2026 forecast of {k(live["base_k"])}, range {k(live["low_k"])} to {k(live["high_k"])}</title>',
         f'<rect width="{W}" height="{H}" fill="#fff"/>',
         '<text x="16" y="26" font-size="17" font-weight="700">Shield tests per quarter (thousands)</text>',
         '<rect x="16" y="38" width="11" height="11" rx="2" fill="#5b6975"/><text x="33" y="48">Reported</text>',
         '<rect x="112" y="38" width="11" height="11" rx="2" fill="#ffd84a"/><text x="129" y="48">Base forecast, line shows low to high</text>',
         '<rect x="372" y="38" width="11" height="11" rx="2" fill="#257de0"/><text x="389" y="48">Implied by company guidance</text>']
    for t in (0, 40, 80, 120):
        p.append(f'<line x1="{L}" x2="{W-20}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#dfe3e6"/>'
                 f'<text x="{L-8}" y="{y(t)+4:.1f}" text-anchor="end" fill="#55606a">{t}K</text>')

    def bar(cx, v, col):
        t = y(v)
        return f'<path d="M{cx-12:.1f} {B}V{t+4:.1f}q0-4 4-4h16q4 0 4 4V{B}z" fill="{col}"/>'
    for i, q in enumerate(qs):
        p.append(bar(x(i), a[q], "#5b6975") + f'<text x="{x(i):.1f}" y="{y(a[q])-7:.1f}" text-anchor="middle">{a[q]:g}</text>'
                 f'<text x="{x(i):.1f}" y="{B+20}" text-anchor="middle" fill="#55606a">{qn(q)}</text>')
    c = x(len(qs)) - 8
    p.append(bar(c, live["base_k"], "#ffd84a"))
    p.append(f'<path d="M{c:.1f} {y(live["low_k"]):.1f}V{y(live["high_k"]):.1f}M{c-6:.1f} {y(live["low_k"]):.1f}h12M{c-6:.1f} {y(live["high_k"]):.1f}h12" stroke="#101418" stroke-width="2"/>')
    p.append(f'<rect x="{c+17:.1f}" y="{y(hi):.1f}" width="9" height="{y(lo)-y(hi):.1f}" rx="2" fill="#257de0"/>')
    for v, name, weight in ((live["high_k"], "High", 400), (live["base_k"], "Base", 700), (live["low_k"], "Low", 400)):
        p.append(f'<text x="{c-18:.1f}" y="{y(v)+4:.1f}" text-anchor="end" font-weight="{weight}">{name} {v:g}</text>')
    p.append(f'<text x="{c+8:.1f}" y="{B+20}" text-anchor="middle" font-weight="700">{qn(live["quarter"])}</text>')
    if s:
        p.append(f'<circle cx="{c:.1f}" cy="{y(s["actual"]):.1f}" r="6" fill="#ec4647" stroke="#fff" stroke-width="2"/>'
                 f'<text x="16" y="{H-8}">Dot: actual {k(s["actual"])}</text>')
    p.append("</svg>\n")
    return "\n".join(p)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#101418);--ink:light-dark(#101418,#f1f3f4);--mute:light-dark(#55606a,#a5afb8);--rule:light-dark(#dfe3e6,#333c44);--bar:light-dark(#5b6975,#8794a0);--guide:light-dark(#257de0,#4a9bf0);--key:#ffd84a;--red:light-dark(#ec4647,#eb6263)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,"Segoe UI",sans-serif;overflow-x:clip}
section,header,footer{max-width:1120px;margin:auto;padding:clamp(24px,4vw,48px) max(5vw,16px)}
section{border-top:1px solid var(--rule)}
h1{font-size:clamp(30px,5vw,48px);line-height:1.08;margin:0 0 14px;max-width:20ch;text-wrap:balance}
h2{font-size:clamp(22px,3vw,30px);line-height:1.15;margin:0 0 10px}h3{font-size:17px;margin:0 0 4px}
p{max-width:68ch;margin:0 0 14px}a{color:inherit;text-underline-offset:3px}
small,.mute{color:var(--mute);font-size:14px}
.top{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:clamp(24px,4vw,56px);align-items:end}
.key{background:var(--key);color:#101418;padding:16px 20px;margin:18px 0}
.key b{display:block;font-size:clamp(48px,8vw,76px);line-height:1;letter-spacing:-.03em}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;margin:0 0 30px}
.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px}
.cols{display:flex;height:300px;border-bottom:1px solid var(--mute)}
.col{flex:1;position:relative}.col:last-child{flex:2.1}
.col>i{position:absolute;bottom:0;left:50%;width:min(24px,72%);transform:translateX(-50%);border-radius:4px 4px 0 0;background:var(--bar)}
.col>b{position:absolute;left:0;right:0;text-align:center;font-size:14px;padding-bottom:3px}
.col:last-child>i{left:62%;width:24px;background:var(--key)}
.col .rng{position:absolute;left:62%;width:12px;transform:translateX(-50%);border-top:2px solid var(--ink);border-bottom:2px solid #101418}
.col .rng:after{content:"";position:absolute;left:5px;width:2px;inset-block:0;background:linear-gradient(to top,#101418 var(--b),var(--ink) var(--b))}
.col .gd{position:absolute;left:calc(62% + 17px);width:9px;border-radius:2px;background:var(--guide)}
.col .t{position:absolute;right:calc(38% + 18px);transform:translateY(50%);font-size:14px;white-space:nowrap}
.col .act{position:absolute;left:62%;width:14px;height:14px;border-radius:50%;background:var(--red);border:2px solid var(--bg);transform:translate(-50%,50%)}
.x{display:flex;font-size:13px;color:var(--mute);line-height:1.25;padding-top:6px;text-align:center}.x span{flex:1}.x span:last-child{flex:2.1;color:var(--ink);font-weight:700;transform:translateX(12%)}
.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:28px;margin-top:20px}.three b{font-size:36px;line-height:1.1;display:block}
.line{display:grid;grid-template-columns:150px minmax(0,1fr);gap:4px 20px;padding:18px 0;border-top:1px solid var(--rule)}
.trk{position:relative;height:26px;margin:22px 0 6px;border-bottom:1px solid var(--rule)}
.trk i{position:absolute;top:5px;height:14px;border-radius:4px;background:var(--guide)}
.trk u{position:absolute;top:5px;width:14px;height:14px;border-radius:50%;background:var(--key);border:2px solid var(--ink);transform:translateX(-50%)}
.trk span{position:absolute;top:-19px;font-size:13px;transform:translateX(-50%);white-space:nowrap}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:9px 8px;border-bottom:1px solid var(--rule)}th:first-child,td:first-child{text-align:left}th{color:var(--mute);font-weight:500;vertical-align:bottom}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(24px,5vw,64px)}li{margin-bottom:8px;max-width:66ch}ul{padding-left:20px;margin:0}
@media(max-width:800px){.top,.two,.three{grid-template-columns:minmax(0,1fr)}.line{grid-template-columns:minmax(0,1fr)}}
@media(max-width:600px){.col:last-child,.x span:last-child{flex:3.6}table{font-size:13px}th,td{padding:8px 4px}.col>b{font-size:13px}}
"""


def page(a, g, f):
    live, ytd, (lo, hi), rev, s = context(a, g, f)
    L, B, H = live["low_k"], live["base_k"], live["high_k"]
    qs = [q for q in sorted(a) if q < live["quarter"]]
    pc = lambda v: f"{v / 120 * 100:.2f}%"
    cols = "".join(f'<div class="col" title="{qn(q)}: {k(a[q])} reported"><i style="height:{pc(a[q])}"></i>'
                   f'<b style="bottom:{pc(a[q])}">{a[q]:g}</b></div>' for q in qs)
    act = f'<span class="act" style="bottom:{pc(s["actual"])}"></span>' if s else ""
    cols += (f'<div class="col" title="{qn(live["quarter"])}: base {k(B)}, low {k(L)}, high {k(H)}; guidance implies {k(lo)} to {k(hi)}">'
             f'<i style="height:{pc(B)}"></i><span class="rng" style="bottom:{pc(L)};height:{pc(H-L)};--b:{(B-L)/(H-L)*100:.0f}%"></span>'
             f'<span class="gd" style="bottom:{pc(lo)};height:{pc(hi-lo)}"></span>{act}'
             + "".join(f'<span class="t" style="bottom:{pc(v)}">{n}</span>' for v, n in
                       ((H, f"High {H:g}"), (B, f"<b>Base {B:g}</b>"), (L, f"Low {L:g}"))) + "</div>")
    xs = "".join(f"<span>{q[4:]}<br>’{q[2:4]}</span>" for q in [*qs, live["quarter"]])
    if s:
        status = (f"<p><strong>Actual: {k(s['actual'])}.</strong> The base missed by {sg(s['miss'])}; the guidance midpoint "
                  f"missed by {sg(s['guide_miss'])}. The result was {'inside' if s['in_range'] else 'outside'} the range.</p>")
        actkey = '<span><i style="background:var(--red)"></i>Actual</span>'
    else:
        status = "<p class=mute>Status: waiting for Q4. The score will appear here once Guardant reports.</p>"
        actkey = ""
    P = lambda v: f"{(v - 190) / 140 * 100:.2f}%"
    steps, prev = "", None
    for r in rev:
        ch = f" ({sg(r['fy'] - prev['fy'])})" if prev else ""
        steps += (f'<div class="line"><div><h3>{day(r["known_from"])}</h3><small>After {qn(r["after_quarter"])}</small></div><div>'
                  f'<div class="trk"><i style="left:{P(r["low_k"])};width:{(r["high_k"]-r["low_k"])/1.4:.2f}%"></i><u style="left:{P(r["fy"])}"></u>'
                  f'<span style="left:{P(r["fy"])}">{k(r["fy"])}</span></div>'
                  f'<p><strong>Guidance {k(r["low_k"])}–{k(r["high_k"])}; rule {k(r["fy"])}{ch}.</strong> {reason(r, prev)}</p></div></div>')
        prev = r
    trk = "".join(f"<tr><td>{'Early 2025*' if x['after_quarter']=='2024Q4' else day(x['known_from'])}</td><td>{k(l)}–{k(h)}</td><td>{k(got)}</td><td>{sg(b,'%')}</td></tr>"
                  for x, l, h, got, b in track(a, g))
    bt = "".join(f"<tr><td>{escape(r['rule'])}</td><td>{r['avg']:.1f}K</td><td>{m.rnd(r['next'])}K</td></tr>" for r in m.backtest(a))
    pub = "".join(f"<tr><td>v{x['version']}, {day(x['made_on'])}</td><td>{k(x['low_k'])}</td><td>{k(x['base_k'])}</td><td>{k(x['high_k'])}</td></tr>" for x in f)
    src = "".join(f'<li>{qn(r["quarter"])}, {k(r["tests_k"])}: <a href="{r["copy_read"]}">release</a>, <a href="{r["sec_exhibit"]}">SEC exhibit</a></li>'
                  for r in m.rows("actuals"))
    where = (f"{k(B - hi)} above the top of that range" if B > hi else
             f"{k(lo - B)} below the bottom of that range" if B < lo else "inside that range")
    head = (f"Shield finished Q4 at {k(s['actual'])}, against a {k(B)} forecast" if s
            else "Shield is on pace to finish 2026 just above guidance")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Shield volume forecast</title>
<meta name="claude:search" content="Forecast tracker for quarterly Shield blood test volume at Guardant Health. Shows low, base and high scenarios for Q4 2026 beside reported results and company guidance, with an explanation of each revision. A one-page white report with a column chart and a yellow key figure.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;700&display=swap">
<style>{CSS}</style></head><body>
<header><div class="top"><div>
<h1>{head}</h1>
<div class="key">Q4 2026 base forecast<b>{k(B)}</b>tests, with a range of {k(L)} to {k(H)}</div>
<p>That makes {k(ytd + B)} for the year. Guardant's guidance of {k(ytd + lo)}–{k(ytd + hi)} leaves {k(lo)}–{k(hi)} for Q4, so the base is {where}.</p>
{status}<small>Forecast v{live['version']}, made {day(live['made_on'])}, before Q4 results.</small></div>
<div><h3>Shield tests per quarter, thousands</h3>
<div class="legend"><span><i style="background:var(--bar)"></i>Reported</span><span><i style="background:var(--key)"></i>Base, line shows low to high</span><span><i style="background:var(--guide)"></i>Implied by guidance</span>{actkey}</div>
<div class="cols">{cols}</div><div class="x">{xs}</div></div></div></header>
<section><h2>Three scenarios, each tied to something that already happened</h2>
<div class="three"><div><h3>Low</h3><b>{k(L)}</b><p>Growth slows to the +6K seen in Q1 2026, the weakest of the last four quarters. Holidays could do this. The year ends at {k(ytd + L)}, short of guidance.</p></div>
<div><h3>Base</h3><b>{k(B)}</b><p>Q4 adds 17K tests, the same as Q3. The year ends at {k(ytd + B)}.</p></div>
<div><h3>High</h3><b>{k(H)}</b><p>Guardant beats the top of its implied Q4 range by 15%, as it did in Q4 2025. The year ends at {k(ytd + H)}.</p></div></div>
<p class="mute">These are scenarios, not probabilities. Eight quarters are too few to put odds on them.</p></section>
<section><h2>What changed after each report</h2>
<p>These four points were <strong>rebuilt afterwards</strong>; they were not published at the time. Each uses only what was known then and assumes every remaining quarter adds as many tests as the last one did.</p>
<div class="legend"><span><i style="background:var(--guide)"></i>Company full-year guidance</span><span><i style="background:var(--key);border:1px solid var(--ink);border-radius:50%"></i>Base rule, full year (scale 190K to 330K)</span></div>
{steps}<p>The rule swings widely early in the year because it repeats one unusual quarter several times. With only Q4 left, it repeats it once.</p></section>
<section class="two"><div><h2>Guidance was too low all through 2025</h2>
<div class="scroll"><table><tr><th>Guidance from</th><th>Implied for rest of year</th><th>Actual</th><th>Above top end</th></tr>{trk}</table></div>
<p class="mute" style="margin-top:12px">*Quoted as the prior range in the April 2025 release. The gap shrank as the year went on, and one year is not a pattern.</p></div>
<div><h2>Simple rules land close together</h2>
<div class="scroll"><table><tr><th>Rule</th><th>Average miss, last 5 quarters</th><th>Q4 2026</th></tr>{bt}</table></div>
<p class="mute" style="margin-top:12px">Averaging the last two steps did slightly better than the rule used here. Five quarters cannot separate them, so the simpler rule stays.</p></div></section>
<section class="two"><div><h2>What could prove this wrong</h2><ul>
<li><strong>Upside:</strong> <a href="{CONF}">coverage of a December 1 conference</a> says management expects to end the year with close to 300,000 units. That would mean about 107K in Q4. It is a news summary, not formal guidance, so it did not set the base.</li>
<li><strong>Upside:</strong> on the <a href="{CALL}">Q3 call</a>, management said sales rep productivity was still rising and that the American Cancer Society guideline had yet to show fully in volume.</li>
<li><strong>Downside:</strong> holidays may slow visits. Management did not discuss that on the call, and one earlier Q4 at this scale is not enough to measure it.</li>
<li><strong>Rounding:</strong> Guardant rounds volumes to about 1,000 tests, so the implied Q4 range could be off by up to 1.5K either way.</li></ul></div>
<div><h2>Published forecasts</h2><div class="scroll"><table><tr><th>Version</th><th>Low</th><th>Base</th><th>High</th></tr>{pub}</table></div>
<p style="margin-top:14px">Published rows are never edited. A new view gets a new row and a reason.</p>
<p>Results may come before February: Guardant released preliminary Q4 numbers in mid-January in both <a href="{PRELIM25}">2025</a> and <a href="{PRELIM}">2026</a>.</p></div></section>
<footer><details><summary>Sources for every quarter</summary><ul style="margin-top:12px">{src}</ul></details>
<p class="mute" style="margin-top:16px">Independent project using public information. Not affiliated with or endorsed by Guardant Health, and not investment advice.</p></footer>
</body></html>
"""


def outputs():
    data = m.load()
    return {m.ROOT / "docs/index.html": page(*data), m.ROOT / "docs/images/forecast.svg": svg(*data),
            m.ROOT / "reports/revision_note.md": note(*data)}


if __name__ == "__main__":
    for path, text in outputs().items():
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(m.ROOT))
