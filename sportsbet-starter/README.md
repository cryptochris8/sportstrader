# SportsBet Starter (FastAPI + SQLite)

A minimal personal-use starter that:
- pulls **college football** stats from CollegeFootballData (CFB)
- pulls **odds** from The Odds API
- computes implied probabilities, removes vig, compares to a simple model
- emits **edge** signals via a `/signals` endpoint

> ⚠️ Educational starter. Verify legality where you live. Respect API terms. No warranties.

## Quick Start

1) **Install** (Python 3.10+ recommended):
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

2) **Set environment** (create `.env` from example and fill keys):
```bash
cp .env.example .env
# edit with your keys:
# ODDS_API_KEY=...
# CFB_API_KEY=...
```

3) **Initialize DB** and ingest data:
```bash
uvicorn app.main:app --reload  # in one terminal
# (optional) or just to init DB once: `python -m app.main --init-db`

# In another terminal, run one-off ingestions:
python scripts/ingest_cfb.py --year 2025 --weeks 1-4
python scripts/ingest_odds.py --sport americanfootball_ncaaf --markets h2h,spreads,totals
```

4) **See signals** in your browser:
- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/signals?min_edge=2.0&limit=20

## What it does (baseline math)

- Converts American odds → implied probabilities
- **Removes vig** for 2-way markets by normalizing both sides to sum to 1
- **Toy model**: Pythagorean expectation from season-to-date PF/PA (exponent 2.37), with a small home-field bump (~2.5 pts via logistic)
- **Edge** = (Model Win% − Fair Price Win%) × 100
- Suggests fixed %-stake (configurable) or fractional Kelly (optional, conservative half-Kelly shown)

## Config

`.env` keys:
```
ODDS_API_KEY=your_the_odds_api_key
CFB_API_KEY=your_collegefootballdata_key
DATABASE_URL=sqlite:///./data/app.db
DEFAULT_SPORT=americanfootball_ncaaf
DEFAULT_MARKETS=h2h,spreads,totals
REGION=us
STAKE_METHOD=fixed   # fixed | kelly | half_kelly
STAKE_UNIT_PCT=1.0   # for fixed, % of bankroll per play
HOME_FIELD_POINTS=2.5
```

## Notes & Next steps

- Add cron (or Celery) to refresh odds at a cadence you like
- Add bankroll tracking + betslip UI
- Broaden sports/leagues (NFL, NBA, soccer) by swapping sport keys in ingest_odds.py
- Upgrade model (injuries, QB changes, QB ELO, EPA/play, tempo, weather, etc.)
- Add auto-betting only if legal for you (e.g., exchange APIs).

## Legal & Terms

- For **personal use** only.
- Comply with local laws.
- Respect API ToS (don’t scrape/redistribute).
