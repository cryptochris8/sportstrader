import os, httpx
from dotenv import load_dotenv
load_dotenv()

API_SPORTS_KEY = os.getenv("API_SPORTS_KEY")
NFL_BASE = "https://v1.american-football.api-sports.io"

headers = {
    "X-API-Key": API_SPORTS_KEY
} if API_SPORTS_KEY else {}

async def fetch_nfl_games(season: int = 2024, team_id: int = None):
    """
    Fetch NFL games for a specific season and optionally team
    season: NFL season year (e.g., 2024)
    team_id: Optional team ID to filter games
    """
    params = {"season": season}
    if team_id:
        params["team"] = team_id

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NFL_BASE}/games", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_nfl_teams():
    """Fetch all NFL teams"""
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NFL_BASE}/teams")
        r.raise_for_status()
        return r.json()

async def fetch_nfl_standings(season: int = 2024):
    """
    Fetch NFL standings
    season: NFL season year
    """
    params = {"season": season}

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NFL_BASE}/standings", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_nfl_team_statistics(season: int = 2024, team_id: int = None):
    """
    Fetch NFL team statistics for modeling
    season: NFL season year
    team_id: Optional specific team ID
    """
    params = {"season": season}
    if team_id:
        params["team"] = team_id

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NFL_BASE}/teams/statistics", params=params)
        r.raise_for_status()
        return r.json()

# MySportsFeeds NFL API (backup)
MSF_USERNAME = os.getenv("MSF_USERNAME")
MSF_PASSWORD = os.getenv("MSF_PASSWORD")
MSF_BASE = "https://api.mysportsfeeds.com/v2.1/pull/nfl"

async def fetch_msf_nfl_games(season: str = "current"):
    """
    MySportsFeeds NFL games (backup API)
    season: 'current', 'latest', or specific like '2024-regular'
    """
    if not MSF_USERNAME or not MSF_PASSWORD:
        raise ValueError("MySportsFeeds credentials not configured")

    auth = (MSF_USERNAME, MSF_PASSWORD)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        r = await client.get(f"{MSF_BASE}/{season}/games.json")
        r.raise_for_status()
        return r.json()

async def fetch_msf_nfl_standings(season: str = "current"):
    """MySportsFeeds NFL standings (backup API)"""
    if not MSF_USERNAME or not MSF_PASSWORD:
        raise ValueError("MySportsFeeds credentials not configured")

    auth = (MSF_USERNAME, MSF_PASSWORD)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        r = await client.get(f"{MSF_BASE}/{season}/standings.json")
        r.raise_for_status()
        return r.json()

async def fetch_msf_nfl_team_stats(season: str = "current"):
    """MySportsFeeds NFL team statistics (backup API)"""
    if not MSF_USERNAME or not MSF_PASSWORD:
        raise ValueError("MySportsFeeds credentials not configured")

    auth = (MSF_USERNAME, MSF_PASSWORD)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        r = await client.get(f"{MSF_BASE}/{season}/team_stats_totals.json")
        r.raise_for_status()
        return r.json()