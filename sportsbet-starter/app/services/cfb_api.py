import os, httpx
from dotenv import load_dotenv
load_dotenv()

CFB_API_KEY = os.getenv("CFB_API_KEY")
BASE = "https://api.collegefootballdata.com"

headers = {"Authorization": f"Bearer {CFB_API_KEY}"} if CFB_API_KEY else {}

async def fetch_games(year: int, week: int | None = None):
    params = {"year": year}
    if week is not None:
        params["week"] = week
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{BASE}/games", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_team_games(year: int, team: str):
    params = {"year": year, "team": team}
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{BASE}/games", params=params)
        r.raise_for_status()
        return r.json()
