#!/usr/bin/env python3
"""Print what this monthly run should do. Usage: python3 plan.py YYYY-MM-DD   (run it BEFORE changing companies.json)

Growing phase: list starts below 150 -> add 10 (never past 150), remove nobody for score, members and weights update.
Slow phase: list starts at 150 -> 10 in / 10 out; members change Jun and Dec only; weights reset Mar, Jun, Sep, Dec only.
"""
import json, sys, datetime
TARGET, STEP = 150, 10

def plan(n, month):
    if n < TARGET:
        end = min(n + STEP, TARGET)
        return dict(phase="growing", start=n, end=end, add=end - n, remove=0, members=True, weights=True)
    return dict(phase="slow", start=n, end=n, add=STEP, remove=STEP, members=month in (6, 12), weights=month in (3, 6, 9, 12))

if __name__ == "__main__":
    d = datetime.date.fromisoformat(sys.argv[1])
    p = plan(len(json.load(open("companies.json"))), d.month)
    print(f"Phase: {p['phase']}. The list starts at {p['start']} and must end at exactly {p['end']}.")
    if p["phase"] == "growing":
        print(f"Add {p['add']} new companies. Do NOT remove anyone for a low score. If a company was acquired or delisted, remove it and add one extra to replace it.")
    else:
        print("Add 10 new companies and remove the 10 lowest scores, skipping current TCH30 members. Companies acquired or delisted count toward the 10.")
    print("TCH30 members:", "can change" if p["members"] else "HELD (next change June 1 or December 1)")
    print("TCH30 weights:", "reset" if p["weights"] else "HELD (next reset Mar 1, Jun 1, Sep 1 or Dec 1)")
    print("Commands:")
    print("  python3 apply_scores.py companies.json scores.json" + ("" if p["members"] else " --hold-members"))
    print('  python3 build.py "<Mon D, YYYY> close"' + ("" if p["weights"] else " --hold-weights"))
