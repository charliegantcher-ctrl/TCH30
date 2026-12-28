# Build tools (used by Claude's scheduled tasks)

- `template.html`: the page template for the Claude copy only. The GitHub `index.html` is built from `../react-source`
  (`npm install && npm run build`); never replace it with a page made by `build.py`, `render.py` or `make_live.py`
- `prepare.py`: turns the monthly ranking doc into `companies.json`
- `build.py`: computes market-cap weights and the carried-forward index value; writes `site_data.json` and `index_state.json`
- `render.py`: re-renders the Claude page from `site_data_claude.json` + `../news.json` (weekly news refresh)
- `index_state.json`: index value, weights and prices at the last monthly rebalance
- `site_data_claude.json`: the data embedded in the Claude page (includes the monthly price snapshot)

The live site reads `../site_data.json`, `../prices.json` (daily, from GitHub Actions) and `../news.json` (weekly, from Claude).

## TCH score (added Nov 9, 2026)
- `score_data/*.json`: per-company inputs (see `score_data/SPEC.md` for fields)
- `score.py`: computes the 0-1000 score: `python3 score.py score_data companies.json scores.json ../news.json`
- `apply_scores.py`: attaches scores; monthly mode sets the top 30 and tiers by score; `--keep-members` (weekly) only updates scores
- `refresh_scores.py`: copies updated scores into `site_data_claude.json` and `../site_data.json` without changing members or the index
- `companies.json`: every company on the list with the 8 data points, signs, scores, tiers
- `market_batch*.json`: market data used for the current TCH30 weights (Nov 6, 2026 close)

## Membership rules (decided Nov 10, 2026)
- Research and scoring: every month, plus extra stocks Charlie asks for mid-month.
- TCH30 membership: 15-point buffer (apply_scores.py). An outsider only replaces the weakest member
  if it scores at least 15 points higher. Seats freed by companies removed from the list are refilled
  with the best outsiders.
- Growing phase (now, decided Dec 28, 2026): each monthly run adds 10 companies until the list reaches 150.
  Nobody is removed for a low score while growing; only companies that were acquired or delisted leave, and
  they are replaced on top of the 10. TCH30 membership and weights are updated every month.
- Slow phase (starts by itself on the first monthly run that BEGINS with 150 companies): the list stays at 150
  (10 in, 10 lowest out, never a TCH30 member), research and scoring stay monthly, but TCH30 membership changes
  only on June 1 and December 1, and weights reset only on Mar 1, Jun 1, Sep 1 and Dec 1.
- `plan.py YYYY-MM-DD` prints which phase applies and the exact flags to use. Always follow it.

## Monthly history (added Dec 28, 2026)
- `monthly/YYYY-MM-DD.json`: one snapshot per update (every company, score, rank, member, index value, notes).
  Written by `snapshot.py` after `build.py`. Never edit or delete old ones.
- `make_history.py`: builds "All stocks ever researched.xlsx" from the snapshots.
- `make_report.py YYYY-MM`: builds that month's PDF report from the snapshots.
- Both outputs go in Charlie's Investment folder on his computer, not in this repo.

## Where files live (Dec 27, 2026)
All scoring and rebalance data lives in `tools/` (companies.json, score_data/, scores.json, index_state.json,
market_batch*.json, changelog.md). The repo root holds only what the live site reads (index.html, site_data.json,
prices.json, news.json), fetch_prices.py and react-source/. If a scheduled run can't push and sends files to
upload instead, they belong in `tools/` (or `tools/score_data/` for g*.json), except site_data.json, which goes in the root.
