#!/usr/bin/env python3
"""Build "All stocks ever researched.xlsx" from every snapshot in monthly/.

Usage: python3 make_history.py OUT.xlsx [EXISTING.xlsx]
EXISTING = the copy on Charlie's computer: whatever he typed in "My notes" is carried over by ticker.
Order: oldest batch first, newest companies at the bottom.
"""
import json, sys, glob, os, datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
here = os.path.dirname(os.path.abspath(__file__))
S = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(here, "monthly", "*.json")))]
out = sys.argv[1]
mine = {}
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
    ws = load_workbook(sys.argv[2])["All stocks"]
    hr = next(r for r in range(1, 15) if ws.cell(r, 1).value == "#")
    col = {c.value: c.column for c in ws[hr]}
    for r in range(hr + 1, ws.max_row + 1):
        if ws.cell(r, col["My notes"]).value:
            mine[ws.cell(r, col["Ticker"]).value] = ws.cell(r, col["My notes"]).value
D = lambda s: datetime.date.fromisoformat(s)
E = {}
for i, s in enumerate(S):
    for x in s["stocks"]:
        e = E.setdefault(x["ticker"], {"first": s["date"], "batch": i, "scores": {}, "gone": None, "why": None})
        e.update(name=x["name"], section=x["section"], category=x["category"], last=x); e["scores"][i] = x["score"]
        e["gone"] = None
    for a in s["added"]:
        if a.get("replaces"): E[a["ticker"]]["note"] = f"Took the place of {a['replaces']}"
    for r in s["removed"]:
        by = next((a["ticker"] for a in s["added"] if a.get("replaces") == r["ticker"]), None)
        E[r["ticker"]].update(gone=s["date"], why=r["reason"] + (f"; replaced by {by}" if by else ""))
        E[r["ticker"]]["scores"][i] = r["score"]
rows = sorted(E.items(), key=lambda kv: (kv[1]["batch"], -kv[1]["scores"][kv[1]["batch"]]))
F, NAVY = "Arial", "1F3A5F"
wb = Workbook(); ws = wb.active; ws.title = "All stocks"
ws["A1"] = "Every stock researched for the TCH30 project"; ws["A1"].font = Font(name=F, size=14, bold=True, color=NAVY)
ws["A2"] = (f"Last updated {D(S[-1]['date']):%B} {D(S[-1]['date']).day}, {S[-1]['date'][:4]}. Newest companies are at the bottom. "
            "Type only in the yellow My notes column; everything else is rewritten each month. Not financial advice.")
ws["A2"].font = Font(name=F, size=9, color="666666")
H = ["#", "Ticker", "Company", "Status", "Sector", "What it does", "First researched", "Left the list", "First score", "Latest score", "Change",
     *[f"Score {D(s['date']):%b} {D(s['date']).day}, {s['date'][:4]}" for s in S], "Details", "My notes"]
HR = 4; n0 = 12; nS = len(S)
for c, h in enumerate(H, 1):
    k = ws.cell(HR, c, h); k.font = Font(name=F, size=10, bold=True, color="FFFFFF"); k.fill = PatternFill("solid", fgColor=NAVY)
    k.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if c in (2, 3, 4, 5, 6, 12 + nS, 13 + nS) else "center")
ws.row_dimensions[HR].height = 32
fills = {"In TCH30": ("DDEBF7", "1F3A5F"), "Watchlist": (None, "000000"), "Removed": ("F2F2F2", "808080")}
a, z = L(n0), L(n0 + nS - 1)
line = Border(bottom=Side(style="thin", color="E3E6EA"))
for i, (t, e) in enumerate(rows, 1):
    r = HR + i
    st = "Removed" if e["gone"] else "In TCH30" if e["last"]["member_rank"] else "Watchlist"
    # first and latest score are formulas over the score columns: first and last filled cell in the row
    vals = [i, t, e["name"], st, e["section"], e["category"], D(e["first"]), D(e["gone"]) if e["gone"] else None,
            f"=INDEX({a}{r}:{z}{r},MATCH(TRUE,INDEX(ISNUMBER({a}{r}:{z}{r}),0),0))", f"=LOOKUP(9.9E+307,{a}{r}:{z}{r})", f"=J{r}-I{r}",
            *[e["scores"].get(k) for k in range(nS)], e["why"] or e.get("note"), mine.get(t)]
    fill, color = fills[st]
    for c, v in enumerate(vals, 1):
        k = ws.cell(r, c, v); k.font = Font(name=F, size=10, color=color, bold=c == 2); k.border = line
        if fill and c <= 4: k.fill = PatternFill("solid", fgColor=fill)
        if c in (7, 8): k.number_format = "mmm d, yyyy"
        if c == 11: k.number_format = "+0;-0;0"
        k.alignment = Alignment(horizontal="center" if c in (1, 7, 8) or 9 <= c < n0 + nS else "left", vertical="top", wrap_text=c >= n0 + nS)
    ws.cell(r, len(H)).fill = PatternFill("solid", fgColor="FFF9DB")
last = HR + len(rows)
for c, w in enumerate([5, 9, 27, 11, 41, 31, 13, 13, 9, 9, 9, *[11] * nS, 44, 34], 1): ws.column_dimensions[L(c)].width = w
ws.freeze_panes = ws.cell(HR + 1, 4); ws.auto_filter.ref = f"A{HR}:{L(len(H))}{last}"
ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.print_title_rows = f"{HR}:{HR}"

w2 = wb.create_sheet("By update")
w2["A1"] = "What changed at each update"; w2["A1"].font = Font(name=F, size=14, bold=True, color=NAVY)
H2 = ["Update", "Prices as of", "Stocks on list", "Added", "Removed", "Total ever researched", "TCH30 index", "Index change", "QQQ change", "Joined TCH30", "Left TCH30", "Stocks added", "Stocks removed"]
for c, h in enumerate(H2, 1):
    k = w2.cell(3, c, h); k.font = Font(name=F, size=10, bold=True, color="FFFFFF"); k.fill = PatternFill("solid", fgColor=NAVY)
    k.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center" if c < 10 else "left")
mem = lambda s: {x["ticker"] for x in s["stocks"] if x["member_rank"]}
rng = f"'All stocks'!$G${HR+1}:$G${last}"; gone = f"'All stocks'!$H${HR+1}:$H${last}"
for i, s in enumerate(S):
    r = 4 + i; p = S[i - 1] if i else None
    vals = [D(s["date"]), D(s["base_date"]), f"=F{r}-SUM(E$4:E{r})", f"=COUNTIF({rng},A{r})", f"=COUNTIF({gone},A{r})", f'=COUNTIF({rng},"<="&A{r})',
            s["index_value"], s["index_chg_pct"] / 100 if p else None, s["qqq_chg_pct"] / 100 if s["qqq_chg_pct"] is not None else None,
            ", ".join(sorted(mem(s) - mem(p))) if p else "First 30", ", ".join(sorted(mem(p) - mem(s))) if p else None,
            ", ".join(x["ticker"] for x in s["added"]) if p else "First 100", ", ".join(x["ticker"] for x in s["removed"])]
    for c, v in enumerate(vals, 1):
        k = w2.cell(r, c, v or None if isinstance(v, str) else v); k.font = Font(name=F, size=10); k.border = line
        k.number_format = {1: "mmm d, yyyy", 2: "mmm d, yyyy", 7: "#,##0.00", 8: "+0.0%;-0.0%;0.0%", 9: "+0.0%;-0.0%;0.0%"}.get(c, "General")
        k.alignment = Alignment(horizontal="center" if c < 10 else "left", vertical="top", wrap_text=c >= 10)
for c, w in enumerate([13, 13, 10, 8, 10, 12, 11, 10, 10, 26, 26, 34, 34], 1): w2.column_dimensions[L(c)].width = w
w2.row_dimensions[3].height = 32; w2.freeze_panes = "A4"
k = w2.cell(6 + nS, 1, "A company that leaves and later comes back keeps its first research date. Index and QQQ changes are since the previous update, from the project's saved prices.")
k.font = Font(name=F, size=9, color="666666")
wb.save(out)
print(f"{out}: {len(rows)} stocks ever, {len(S)} updates, {len(mine)} personal notes kept")
