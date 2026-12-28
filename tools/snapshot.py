#!/usr/bin/env python3
"""Save this update to monthly/<date>.json, the permanent history used by make_history.py and make_report.py.

Usage (in tools/, after build.py): python3 snapshot.py YYYY-MM-DD BASE_DATE [notes.json]
  YYYY-MM-DD  date of the update; BASE_DATE = date of the market close used (YYYY-MM-DD)
notes.json (written by the monthly run, all keys optional):
  {"highlights": ["plain-English bullet", ...],
   "added":   [{"ticker","replaces" (or null),"what","why","risk"}],
   "removed": [{"ticker","score" (last score),"reason"}],
   "held_back": "text", "news": ["bullet", ...], "caveat": "text",
   "qqq_chg_pct": number (only if the script says QQQ is not available)}
Which companies are new or gone is worked out from the previous snapshot, so nothing can be missed.
"""
import json, sys, glob, os
date, base = sys.argv[1:3]
notes = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
comp = json.load(open("companies.json")); state = json.load(open("index_state.json"))
prev = [f for f in sorted(glob.glob("monthly/*.json")) if os.path.basename(f)[:10] < date]
prev = json.load(open(prev[-1])) if prev else None

def qqq(a, b):
    try:
        s = json.load(open("../prices.json"))["bench"]
        at = lambda d: [v for k, v in s if k <= d][-1]
        if s[-1][0] < b:                # prices must reach the new close
            raise ValueError(f"prices.json ends {s[-1][0]}, before {b}")
        return round((at(b) / at(a) - 1) * 100, 2)
    except Exception as e:
        print("QQQ change not available:", e); return None

stocks = [{"ticker": c["ticker"], "name": c["name"], "section": c["section"], "category": c["category"],
           "score": c["score"], "rank": c["score_rank"], "member_rank": c.get("rank") if c.get("tier") else None,
           "weight": round(state["weights"][c["ticker"]], 6) if c["ticker"] in state["weights"] else None}
          for c in sorted(comp, key=lambda c: c["score_rank"])]
now = {s["ticker"]: s for s in stocks}
members = [s for s in stocks if s["member_rank"]]
if len(members) != 30 or any(s["weight"] is None for s in members):
    sys.exit(f"TCH30 members and index_state.json do not match ({len(members)} members); run build.py first")
old = {s["ticker"]: s for s in prev["stocks"]} if prev else {}
info = lambda key: {x["ticker"]: x for x in notes.get(key, [])}
A, R = info("added"), info("removed")
added = [{"ticker": t, **{k: A.get(t, {}).get(k) for k in ("replaces", "what", "why", "risk")}} for t in now if prev and t not in old]
removed = [{"ticker": t, "name": old[t]["name"], "score": R.get(t, {}).get("score", old[t]["score"]),
            "reason": R.get(t, {}).get("reason", "Lowest TCH scores on the list")} for t in old if t not in now]
for t in set(A) - {a["ticker"] for a in added} | set(R) - {r["ticker"] for r in removed}:
    print(f"WARNING: notes mention {t}, but the list did not change for it")
snap = {"date": date, "month": date[:7], "asof": state["asof"], "base_date": base, "index_value": round(state["value"], 2),
        "index_chg_pct": round((state["value"] / prev["index_value"] - 1) * 100, 2) if prev else None,
        "qqq_chg_pct": (notes["qqq_chg_pct"] if notes.get("qqq_chg_pct") is not None else qqq(prev["base_date"], base)) if prev else None, "prev_base_date": prev["base_date"] if prev else None,
        "added": added, "removed": removed, "highlights": notes.get("highlights", []), "held_back": notes.get("held_back"),
        "news": notes.get("news", []), "caveat": notes.get("caveat"), "stocks": stocks}
os.makedirs("monthly", exist_ok=True)
json.dump(snap, open(f"monthly/{date}.json", "w"), indent=1, ensure_ascii=False)
print(f"monthly/{date}.json: {len(stocks)} stocks, +{len(added)} -{len(removed)}, index {snap['index_value']} ({snap['index_chg_pct']}% vs QQQ {snap['qqq_chg_pct']}%)")
