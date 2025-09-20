import argparse, os, math
from fastapi import FastAPI, Depends, Query
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from typing import List, Optional

from .db import Base, engine, get_db
from .models import Team, Game, Market
from .schemas import Signal
from .services import odds_api, cfb_api
from .services.modeling import home_adjust_prob, kelly_fraction
from .services.signals import best_price_snapshot, fair_probs_from_best

load_dotenv()

STAKE_METHOD = os.getenv("STAKE_METHOD", "fixed")
STAKE_UNIT_PCT = float(os.getenv("STAKE_UNIT_PCT", "1.0"))
HOME_FIELD_POINTS = float(os.getenv("HOME_FIELD_POINTS", "2.5"))

app = FastAPI(title="SportsBet Starter", version="0.1.0")

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    os.makedirs("data", exist_ok=True)

@app.get("/health")
def health():
    return {"status": "ok"}

def model_home_wp(db: Session, season: int, home_team: str, away_team: str) -> float:
    # Compute season-to-date PF/PA
    def pf_pa(team: str):
        games = db.query(Game).filter(Game.season == season).filter(
            ((Game.home_team == team) | (Game.away_team == team))
        ).all()
        pf, pa = 0.0, 0.0
        for g in games:
            if g.home_team == team and g.home_points is not None and g.away_points is not None:
                pf += g.home_points
                pa += g.away_points
            elif g.away_team == team and g.home_points is not None and g.away_points is not None:
                pf += g.away_points
                pa += g.home_points
        return pf, pa

    pf_h, pa_h = pf_pa(home_team)
    pf_a, pa_a = pf_pa(away_team)

    # Pythag ratings in [0,1]
    def pyth(pf, pa):
        pf = max(pf, 1.0)
        pa = max(pa, 1.0)
        exp = 2.37
        return (pf**exp) / ((pf**exp) + (pa**exp))

    r_home = pyth(pf_h, pa_h)
    r_away = pyth(pf_a, pa_a)

    # Map rating diff to points scale (simple scaling 25 pts span)
    points_diff = (r_home - r_away) * 25.0 + HOME_FIELD_POINTS
    # Logistic to win prob
    prob = 1.0 / (1.0 + math.exp(-0.41 * points_diff))
    return prob

def suggest_stake(p_win: float, price_american: Optional[int]) -> float:
    if STAKE_METHOD == "fixed" or not price_american:
        return STAKE_UNIT_PCT
    k = kelly_fraction(p_win, price_american)
    if STAKE_METHOD == "half_kelly":
        k = k * 0.5
    return max(0.0, min(5.0, k * 100.0))  # cap at 5%

@app.get("/signals", response_model=List[Signal])
def signals(
    season: int = Query(..., description="Season year, e.g., 2025"),
    min_edge: float = Query(1.0, description="Minimum edge in percentage points"),
    limit: int = Query(20, description="Max results")
    , db: Session = Depends(get_db)
):
    # Find unique events we have markets for
    events = db.query(Market.event_id, Market.home_team, Market.away_team).distinct().all()
    out = []
    for event_id, home, away in events:
        best = best_price_snapshot(db, event_id)
        fair_home, fair_away = fair_probs_from_best(best)
        if fair_home in (None,) or fair_away in (None,):
            continue

        m_home = model_home_wp(db, season, home, away)
        # Edge vs fair price
        edge_home_pct = (m_home - fair_home) * 100.0

        if edge_home_pct >= min_edge or edge_home_pct <= -min_edge:
            # pick side with positive edge
            take_home = edge_home_pct >= min_edge
            chosen_price = best["home"]["odds"] if take_home else best["away"]["odds"]
            stake_pct = suggest_stake(m_home if take_home else (1 - m_home), chosen_price)

            out.append(Signal(
                event_id=event_id,
                home_team=home, away_team=away,
                model_home_wp=round(m_home, 4),
                fair_home_wp=round(fair_home, 4),
                edge_home_pct=round(edge_home_pct, 2),
                best_home_price=best["home"]["odds"],
                best_away_price=best["away"]["odds"],
                book_for_home=best["home"]["book"],
                book_for_away=best["away"]["book"],
                suggested_stake_pct=round(stake_pct, 2)
            ))
        if len(out) >= limit:
            break
    return out

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-db", action="store_true")
    args = parser.parse_args()
    if args.init_db:
        Base.metadata.create_all(bind=engine)
        print("DB initialized.")
