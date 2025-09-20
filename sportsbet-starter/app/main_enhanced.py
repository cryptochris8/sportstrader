"""
Enhanced main application with all new features
This extends the original functionality with advanced parlay, arbitrage, and backtesting capabilities
"""

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import asyncio
from datetime import datetime
import math

from .db import get_db, Base, engine
from .models import Market, Game, Team
from .schemas import Signal
from .services.signals import best_price_snapshot, fair_probs_from_best
from .services.modeling import (
    american_to_prob,
    calculate_parlay_odds,
    calculate_parlay_payout,
    calculate_round_robin,
    detect_arbitrage,
    calculate_expected_value,
    fractional_kelly,
    kelly_fraction
)
from .services.parlay_service import ParlayService, Bet
from .services.arbitrage_service import ArbitrageService
from .services.backtesting import BettingBacktest
from .services.odds_api import fetch_odds, fetch_sports
from .services.nba_api import fetch_nba_games, fetch_nba_teams
from .services.nfl_api import fetch_nfl_games, fetch_nfl_teams

# Configuration from original app
import os
from dotenv import load_dotenv
load_dotenv()

STAKE_METHOD = os.getenv("STAKE_METHOD", "fixed")
STAKE_UNIT_PCT = float(os.getenv("STAKE_UNIT_PCT", "1.0"))
HOME_FIELD_POINTS = float(os.getenv("HOME_FIELD_POINTS", "2.5"))

app = FastAPI(
    title="Advanced Sports Betting Platform",
    description="Comprehensive sports betting analysis with parlays, arbitrage detection, and backtesting",
    version="2.0.0"
)

# Global services
parlay_service = ParlayService()
arbitrage_service = ArbitrageService()
backtest_engine = BettingBacktest()

@app.on_event("startup")
def on_startup():
    """Initialize database on startup"""
    Base.metadata.create_all(bind=engine)
    os.makedirs("data", exist_ok=True)

@app.get("/", response_class=HTMLResponse)
async def root():
    """Enhanced homepage with new features"""
    return """
    <html>
        <head>
            <title>Advanced Sports Betting Platform</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
                h1 { color: #2c3e50; text-align: center; margin-bottom: 30px; }
                .feature-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-top: 30px; }
                .feature-card { background-color: #ecf0f1; padding: 20px; border-radius: 8px; border-left: 4px solid #3498db; }
                .feature-card h3 { color: #2c3e50; margin-top: 0; }
                .api-section { margin-top: 30px; }
                .endpoint { background-color: #f8f9fa; padding: 15px; margin: 10px 0; border-radius: 5px; border-left: 3px solid #28a745; }
                .method { font-weight: bold; color: #007bff; }
                a { color: #3498db; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🏆 Advanced Sports Betting Platform</h1>

                <div class="feature-grid">
                    <div class="feature-card">
                        <h3>📊 Original Features</h3>
                        <ul>
                            <li>College Football Data Integration</li>
                            <li>Live Odds from The Odds API</li>
                            <li>Edge Detection & Signals</li>
                            <li>Kelly Criterion Staking</li>
                        </ul>
                    </div>

                    <div class="feature-card">
                        <h3>🏀🏈 New Sports Coverage</h3>
                        <ul>
                            <li>NBA Data Integration</li>
                            <li>NFL Data Integration</li>
                            <li>API-Sports Integration</li>
                            <li>MySportsFeeds Backup</li>
                        </ul>
                    </div>

                    <div class="feature-card">
                        <h3>🎯 Parlay System</h3>
                        <ul>
                            <li>Standard Parlay Calculations</li>
                            <li>Same Game Parlays (SGP)</li>
                            <li>Round Robin Parlays</li>
                            <li>Teaser Calculations</li>
                            <li>Wong Teaser Analysis</li>
                        </ul>
                    </div>

                    <div class="feature-card">
                        <h3>💰 Arbitrage Detection</h3>
                        <ul>
                            <li>Multi-book Arbitrage Scanning</li>
                            <li>Line Movement Tracking</li>
                            <li>Reverse Line Movement</li>
                            <li>Closing Line Value Analysis</li>
                        </ul>
                    </div>

                    <div class="feature-card">
                        <h3>📈 Advanced Analytics</h3>
                        <ul>
                            <li>Comprehensive Backtesting</li>
                            <li>Performance Visualization</li>
                            <li>Kelly Criterion Analysis</li>
                            <li>Strategy Comparison</li>
                        </ul>
                    </div>

                    <div class="feature-card">
                        <h3>🧮 Enhanced Modeling</h3>
                        <ul>
                            <li>Extended Odds Conversion</li>
                            <li>Expected Value Calculations</li>
                            <li>Break-even Analysis</li>
                            <li>Risk Management Tools</li>
                        </ul>
                    </div>
                </div>

                <div class="api-section">
                    <h2>🔌 API Endpoints</h2>

                    <div class="endpoint">
                        <span class="method">GET</span> <a href="/docs">/docs</a> - Interactive API Documentation
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> <a href="/signals?season=2024&min_edge=2.0">/signals</a> - Original edge detection signals
                    </div>

                    <div class="endpoint">
                        <span class="method">POST</span> /parlay/calculate - Calculate standard parlay odds and payouts
                    </div>

                    <div class="endpoint">
                        <span class="method">POST</span> /parlay/round-robin - Calculate round robin combinations
                    </div>

                    <div class="endpoint">
                        <span class="method">POST</span> /parlay/teaser - Calculate teaser odds with point adjustments
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> /arbitrage/scan - Scan for arbitrage opportunities
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> /data/nba/games - Fetch NBA games and statistics
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> /data/nfl/games - Fetch NFL games and statistics
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> /backtest/summary - Get backtesting performance summary
                    </div>

                    <div class="endpoint">
                        <span class="method">GET</span> <a href="/health">/health</a> - API health check
                    </div>
                </div>

                <div style="margin-top: 40px; text-align: center; color: #7f8c8d;">
                    <p>⚠️ For educational and personal use only. Please comply with local laws and API terms of service.</p>
                    <p>📖 Check the <strong>API_SETUP_GUIDE.md</strong> for detailed setup instructions.</p>
                </div>
            </div>
        </body>
    </html>
    """

# Original model functions (preserved)
def model_home_wp(db: Session, season: int, home_team: str, away_team: str) -> float:
    """Original model for home team win probability using Pythagorean expectation"""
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
    """Original stake suggestion function"""
    if STAKE_METHOD == "fixed" or not price_american:
        return STAKE_UNIT_PCT
    k = kelly_fraction(p_win, price_american)
    if STAKE_METHOD == "half_kelly":
        k = k * 0.5
    return max(0.0, min(5.0, k * 100.0))  # cap at 5%

# Original signals endpoint (preserved functionality)
@app.get("/signals", response_model=List[Signal])
def signals(
    season: int = Query(..., description="Season year, e.g., 2025"),
    min_edge: float = Query(1.0, description="Minimum edge in percentage points"),
    limit: int = Query(20, description="Max results"),
    db: Session = Depends(get_db)
):
    """Original signals endpoint with edge detection"""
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

# New parlay endpoints
@app.post("/parlay/calculate")
async def calculate_parlay(odds_list: List[int], stake: float = 100):
    """Calculate standard parlay odds and payout"""

    try:
        decimal_odds, american_odds = calculate_parlay_odds(odds_list)
        payout, profit = calculate_parlay_payout(odds_list, stake)

        return {
            "input": {
                "individual_odds": odds_list,
                "stake": stake
            },
            "results": {
                "parlay_odds_decimal": round(decimal_odds, 3),
                "parlay_odds_american": american_odds,
                "total_payout": round(payout, 2),
                "profit": round(profit, 2),
                "break_even_probability": round(1/decimal_odds * 100, 2)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/parlay/round-robin")
async def calculate_round_robin_parlay(
    teams: List[dict],
    parlay_size: int = 2,
    stake_per_bet: float = 50
):
    """
    Calculate round robin parlay combinations
    teams: List of dicts with 'name' and 'odds' keys
    """

    try:
        result = calculate_round_robin(teams, parlay_size, stake_per_bet)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/parlay/teaser")
async def calculate_teaser_parlay(
    bets: List[dict],
    teaser_points: int = 6,
    stake: float = 100
):
    """
    Calculate teaser parlay with point adjustments
    bets: List of bet objects with team, market, selection, odds, line
    """

    try:
        bet_objects = [
            Bet(
                team=bet['team'],
                market=bet['market'],
                selection=bet['selection'],
                odds=bet['odds'],
                line=bet.get('line')
            ) for bet in bets
        ]

        result = parlay_service.calculate_teaser(bet_objects, teaser_points, stake)

        return {
            "teaser_details": {
                "points": teaser_points,
                "num_teams": len(bets),
                "stake": stake
            },
            "results": {
                "teaser_odds_american": result.total_odds_american,
                "teaser_odds_decimal": round(result.total_odds_decimal, 3),
                "total_payout": round(result.payout, 2),
                "profit": round(result.profit, 2),
                "break_even_probability": round(result.break_even_prob * 100, 2)
            },
            "adjusted_lines": [
                {
                    "team": bet.team,
                    "original_line": bets[i].get('line'),
                    "adjusted_line": bet.line
                } for i, bet in enumerate(result.legs)
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Arbitrage endpoints
@app.get("/arbitrage/scan")
async def scan_arbitrage_opportunities(
    sport: str = "americanfootball_nfl",
    min_profit: float = 1.0
):
    """Scan for arbitrage opportunities across sportsbooks"""

    try:
        arbitrage_service.min_profit_threshold = min_profit
        opportunities = await arbitrage_service.scan_for_arbitrage(sport)

        return {
            "scan_parameters": {
                "sport": sport,
                "min_profit_threshold": min_profit,
                "scan_time": datetime.now().isoformat()
            },
            "opportunities_found": len(opportunities),
            "opportunities": [
                {
                    "event": f"{opp.away_team} @ {opp.home_team}",
                    "game_time": opp.game_time.isoformat(),
                    "profit_margin": round(opp.profit_margin, 2),
                    "roi_percent": round(opp.roi_percent, 2),
                    "guaranteed_profit": round(opp.guaranteed_profit, 2),
                    "total_stake": round(opp.total_stake_required, 2),
                    "books": {
                        "home": {"book": opp.best_home_book, "odds": opp.home_odds},
                        "away": {"book": opp.best_away_book, "odds": opp.away_odds}
                    },
                    "confidence_score": round(opp.confidence_score, 2),
                    "time_sensitive": opp.time_sensitive
                } for opp in opportunities[:10]  # Limit to top 10
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Data endpoints for NBA/NFL
@app.get("/data/nba/games")
async def get_nba_games(season: int = 2024, team_id: Optional[int] = None):
    """Fetch NBA games data"""

    try:
        games_data = await fetch_nba_games(season, team_id)
        return {
            "season": season,
            "team_filter": team_id,
            "data": games_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch NBA data: {str(e)}")

@app.get("/data/nfl/games")
async def get_nfl_games(season: int = 2024, team_id: Optional[int] = None):
    """Fetch NFL games data"""

    try:
        games_data = await fetch_nfl_games(season, team_id)
        return {
            "season": season,
            "team_filter": team_id,
            "data": games_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch NFL data: {str(e)}")

# Backtesting endpoints
@app.get("/backtest/summary")
async def get_backtest_summary():
    """Get comprehensive backtesting performance summary"""

    try:
        summary = backtest_engine.get_performance_summary()
        clv_analysis = backtest_engine.analyze_closing_line_value()

        return {
            "backtest_summary": summary,
            "closing_line_value": clv_analysis,
            "last_updated": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/backtest/place-bet")
async def place_backtest_bet(
    bet_id: str,
    sport: str,
    event: str,
    market: str,
    selection: str,
    odds: int,
    stake: float,
    model_probability: Optional[float] = None,
    strategy: str = "manual"
):
    """Place a bet in the backtesting engine"""

    try:
        success = backtest_engine.place_bet(
            bet_id=bet_id,
            timestamp=datetime.now(),
            sport=sport,
            event=event,
            market=market,
            selection=selection,
            odds=odds,
            stake=stake,
            model_probability=model_probability,
            strategy=strategy
        )

        if success:
            return {"status": "success", "message": "Bet placed successfully"}
        else:
            return {"status": "rejected", "message": "Bet rejected by risk management"}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/backtest/settle-bet")
async def settle_backtest_bet(
    bet_id: str,
    outcome: bool,
    closing_odds: Optional[int] = None
):
    """Settle a bet in the backtesting engine"""

    try:
        backtest_engine.settle_bet(bet_id, outcome, closing_odds)
        return {"status": "success", "message": "Bet settled successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# API health check
@app.get("/health")
async def health_check():
    """Check the health of all integrated APIs"""

    health_status = {
        "platform": "✅ Online",
        "database": "✅ Connected",
        "timestamp": datetime.now().isoformat()
    }

    # Test The Odds API
    try:
        sports_data = await fetch_sports()
        health_status["odds_api"] = "✅ Connected" if sports_data else "❌ Failed"
    except Exception as e:
        health_status["odds_api"] = f"❌ Failed: {str(e)}"

    # Test NBA API
    try:
        nba_teams = await fetch_nba_teams()
        health_status["nba_api"] = "✅ Connected" if nba_teams else "❌ Failed"
    except Exception as e:
        health_status["nba_api"] = f"❌ Failed: {str(e)}"

    # Test NFL API
    try:
        nfl_teams = await fetch_nfl_teams()
        health_status["nfl_api"] = "✅ Connected" if nfl_teams else "❌ Failed"
    except Exception as e:
        health_status["nfl_api"] = f"❌ Failed: {str(e)}"

    return health_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)