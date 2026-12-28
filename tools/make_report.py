#!/usr/bin/env python3
"""Build one month's PDF report from the snapshots. Usage: python3 make_report.py YYYY-MM OUT.pdf
A month with several updates gets one report, ending at the latest one."""
import json, sys, glob, os, datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor as C, white
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, CondPageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape as X
R, B = "Helvetica", "Helvetica-Bold"
for d in ("/usr/share/fonts/truetype/liberation/", "/usr/share/fonts/truetype/liberation2/"):
    if os.path.exists(d + "LiberationSans-Regular.ttf"):
        pdfmetrics.registerFont(TTFont("LS", d + "LiberationSans-Regular.ttf")); pdfmetrics.registerFont(TTFont("LSB", d + "LiberationSans-Bold.ttf"))
        pdfmetrics.registerFontFamily("LS", normal="LS", bold="LSB", italic="LS", boldItalic="LSB"); R, B = "LS", "LSB"; break
month, out = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
S = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(here, "monthly", "*.json")))]
M = [s for s in S if s["month"] == month]
if not M: sys.exit(f"no snapshot for {month}")
prev = ([s for s in S if s["month"] < month] or [None])[-1]
cur = M[-1]
first = prev is None
added = [a for s in M for a in s["added"]]; removed = [r for s in M for r in s["removed"]]
now = {x["ticker"]: x for x in cur["stocks"]}; old = {x["ticker"]: x for x in prev["stocks"]} if prev else {}
mem = lambda d: {t for t, x in d.items() if x["member_rank"]}
joined, left = sorted(mem(now) - mem(old), key=lambda t: -now[t]["score"]) if prev else [], sorted(mem(old) - mem(now)) if prev else []
NAVY, INK, MUT, RULE, SOFT, UP, DN = C("#1F3A5F"), C("#1C2430"), C("#5B6878"), C("#D9DEE5"), C("#F3F6FA"), C("#1E7B4A"), C("#B3362B")
st = lambda n, **k: ParagraphStyle(n, **{**dict(fontName=R, fontSize=10, leading=14, textColor=INK), **k})
T, H, P, SM, CELL, HD = st("t", fontName=B, fontSize=22, leading=27, textColor=NAVY), st("h", fontName=B, fontSize=13, leading=17, textColor=NAVY, spaceBefore=14, spaceAfter=6), st("p", spaceAfter=5), st("s", fontSize=8.5, leading=11.5, textColor=MUT), st("c", fontSize=9, leading=11.5), st("hd", fontName=B, fontSize=8.5, leading=11, textColor=white)
BU = st("b", leftIndent=12, bulletIndent=1, spaceAfter=4)
sg = lambda v, d=1, u="%": "n/a" if v is None else f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{d}f}{u}"
col = lambda v: "#1E7B4A" if (v or 0) > 0 else "#B3362B" if (v or 0) < 0 else "#5B6878"
day = lambda s: (lambda d: f"{d:%b} {d.day}, {d.year}")(datetime.date.fromisoformat(s))
def tbl(head, rows, w):
    data = [[Paragraph(h, HD) for h in head]] + [[c if not isinstance(c, str) else Paragraph(c, CELL) for c in r] for r in rows]
    t = Table(data, colWidths=[x * inch for x in w], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, -1), .5, RULE),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, SOFT]), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    return t
def delta(t):
    if t not in old: return f'<font color="#2347C5">new</font>'
    d = now[t]["score"] - old[t]["score"]; return f'<font color="{col(d)}">{sg(d, 0, "")}</font>'
title = datetime.date.fromisoformat(month + "-01").strftime("%B %Y")
s = [Paragraph(f"TCH30 report: {title}", T), Paragraph(f"Updated {day(cur['date'])}, using prices at the {day(cur['base_date'])} close. For learning and research, not financial advice.", SM), Spacer(1, 12)]
def kpi(big, small): return [Paragraph(big, st("k", fontName=B, fontSize=17, leading=21, textColor=NAVY)), Paragraph(small, SM)]
s.append(Table([[kpi(f"{cur['index_value']:,.2f}", "TCH30 index"),
                 kpi(f'<font color="{col(cur["index_chg_pct"])}">{sg(cur["index_chg_pct"])}</font>' if not first else "Start", f"since {day(cur['prev_base_date'])}" if cur.get("prev_base_date") else "index begins at 1,000"),
                 kpi(sg(cur["qqq_chg_pct"]) if not first else "n/a", "QQQ, same period"), kpi(str(len(now)), f"stocks on the list ({len(added)} in, {len(removed)} out)" if not first else "stocks on the list")]],
               colWidths=[1.78 * inch] * 4, style=[("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
hl = [(m, h) for m in M for h in m["highlights"]]
if hl:
    s.append(Paragraph("What happened", H))
    for m, h in hl: s.append(Paragraph((f"<b>{day(m['date'])[:-6]}:</b> " if len(M) > 1 else "") + X(h), BU, bulletText="•"))
if not first:
    s.append(Paragraph("Changes to the TCH30", H))
    if joined or left:
        g = lambda ts: "<br/>".join(f"<b>{t}</b> {X((now.get(t) or old[t])['name'])}, {now[t]['score'] if t in now else 'left the list'}" for t in ts) or "None"
        s.append(tbl(["Joined (score now)", "Left (score now)"], [[g(joined), g(left)]], [3.56, 3.56]))
        if len(M) > 1: s.append(Spacer(1, 4)); s.append(Paragraph(f"Compared with the end of the previous month's report. This month had {len(M)} updates, so a stock that joined and then left does not appear.", SM))
    else: s.append(Paragraph("No members changed this month.", P))
    for m in M:
        if m.get("held_back"): s.append(Spacer(1, 4)); s.append(Paragraph(f"<b>Close calls, {day(m['date'])[:-6]}:</b> {X(m['held_back'])}", P))
hist = [x for x in S if x["date"] <= cur["date"]][-13:]
if not first:
    s.append(KeepTogether([Paragraph("Index against QQQ", H), tbl(["Prices as of", "TCH30", "TCH30 change", "QQQ change", "Difference"],
        [[day(x["base_date"]), f"{x['index_value']:,.2f}", *( [f'<font color="{col(x["index_chg_pct"])}">{sg(x["index_chg_pct"])}</font>', sg(x["qqq_chg_pct"]), sg(x["index_chg_pct"] - x["qqq_chg_pct"], 1, " pts") if x["qqq_chg_pct"] is not None else "n/a"] if x["index_chg_pct"] is not None else ["start", "", ""])] for x in hist], [1.6, 1.3, 1.5, 1.4, 1.32])]))
nw = [n for m in M for n in m["news"]]
if nw:
    s.append(CondPageBreak(1.3 * inch)); s.append(Paragraph("News behind the changes", H))
    for n in nw: s.append(Paragraph(X(n), BU, bulletText="•"))
if added:
    s.append(CondPageBreak(3 * inch)); s.append(Paragraph(f"New stocks this month ({len(added)})", H))
    s.append(tbl(["Stock", "Score", "What it does", "Why it could matter", "Main risk", "Replaced"],
        [[f"<b>{a['ticker']}</b><br/>{X(now.get(a['ticker'], {}).get('name', ''))}", str(now.get(a["ticker"], {}).get("score", "–")), X(a.get("what") or "–"), X(a.get("why") or "–"), X(a.get("risk") or "–"), a.get("replaces") or "–"] for a in sorted(added, key=lambda a: -now.get(a["ticker"], {}).get("score", 0))],
        [1.05, .5, 1.45, 1.85, 1.5, .77]))
if removed:
    s.append(CondPageBreak(2 * inch)); s.append(Paragraph(f"Stocks removed ({len(removed)})", H))
    s.append(tbl(["Stock", "Last score", "Reason"], [[f"<b>{r['ticker']}</b> {X(r['name'])}", str(r["score"]), X(r["reason"])] for r in removed], [2.8, 1, 3.32]))
if not first:
    mv = sorted((now[t]["score"] - old[t]["score"], t) for t in now if t in old)
    f = lambda L_: "<br/>".join(f'<b>{t}</b> {X(now[t]["name"])}: {old[t]["score"]} to {now[t]["score"]} (<font color="{col(d)}">{sg(d, 0, "")}</font>)' for d, t in L_)
    s.append(KeepTogether([Paragraph(f"Biggest score changes since {day(prev['date'])}", H), tbl(["Up most", "Down most"], [[f([m for m in mv[::-1][:8] if m[0] > 0]), f([m for m in mv[:8] if m[0] < 0])]], [3.56, 3.56])]))
    for m in M:
        if m.get("caveat"): s.append(Spacer(1, 4)); s.append(Paragraph(X(m["caveat"]), SM))
s.append(CondPageBreak(4 * inch)); s.append(Paragraph("The 30 members", H))
s.append(tbl(["#", "Stock", "Sector", "Score", "Change", "Weight"], [[str(x["member_rank"]), f"<b>{x['ticker']}</b> {X(x['name'])}", X(x["section"]), str(x["score"]), delta(x["ticker"]) if not first else "–", f"{x['weight'] * 100:.1f}%"] for x in sorted((x for x in now.values() if x["member_rank"]), key=lambda x: x["member_rank"])], [.35, 2.05, 2.9, .55, .65, .62]))
rest = sorted((x for x in now.values() if not x["member_rank"]), key=lambda x: x["rank"])
s.append(CondPageBreak(3 * inch)); s.append(Paragraph(f"The other {len(rest)}", H))
half = (len(rest) + 1) // 2
c4 = lambda x: [str(x["rank"]), f"<b>{x['ticker']}</b> {X(x['name'])}", str(x["score"]), delta(x["ticker"]) if not first else "–"] if x else [""] * 4
s.append(tbl(["Rank", "Stock", "Score", "Change"] * 2, [c4(a) + c4(b) for a, b in zip(rest[:half], rest[half:] + [None])], [.45, 1.95, .52, .64] * 2))
s += [Spacer(1, 8), Paragraph("Scores run from 0 to 1,000 and measure business quality, not whether a stock is cheap. Most figures come from company earnings releases, which are written to look good. Durability, cross-industry use and boom-risk ratings are judgment calls. These are the scores on the day of the update; the website's can move a little each week with the news.", SM)]
def foot(c, d):
    c.setFont(R, 8); c.setFillColor(MUT); c.drawString(.69 * inch, .45 * inch, f"TCH30 report, {title}"); c.drawRightString(letter[0] - .69 * inch, .45 * inch, f"Page {d.page}")
SimpleDocTemplate(out, pagesize=letter, leftMargin=.69 * inch, rightMargin=.69 * inch, topMargin=.7 * inch, bottomMargin=.75 * inch, title=f"TCH30 report: {title}", author="Charlie Gantcher").build(s, onFirstPage=foot, onLaterPages=foot)
print("wrote", out)
