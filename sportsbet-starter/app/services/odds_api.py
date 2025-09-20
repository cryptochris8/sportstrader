import os, httpx, datetime
from dotenv import load_dotenv
load_dotenv()

ODDS_API_KEY = os.getenv("ODDS_API_KEY")
REGION = os.getenv("REGION", "us")
DEFAULT_SPORT = os.getenv("DEFAULT_SPORT", "americanfootball_ncaaf")

BASE = "https://api.the-odds-api.com/v4"

async def fetch_odds(sport: str | None = None, markets: str = "h2h,spreads,totals"):
    sport = sport or DEFAULT_SPORT
    url = f"{BASE}/sports/{sport}/odds"
    params = {
        "apiKey": ODDS_API_KEY,
        "regions": REGION,
        "markets": markets,
        "oddsFormat": "american"
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()

async def fetch_sports():
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(f"{BASE}/sports")
        r.raise_for_status()
        return r.json()
