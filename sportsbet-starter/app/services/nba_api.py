import os, httpx
from dotenv import load_dotenv
load_dotenv()

API_SPORTS_KEY = os.getenv("API_SPORTS_KEY")
NBA_BASE = "https://v2.nba.api-sports.io"

headers = {
    "X-API-Key": API_SPORTS_KEY
} if API_SPORTS_KEY else {}

async def fetch_nba_games(season: int = 2024, team_id: int = None):
    """
    Fetch NBA games for a specific season and optionally team
    season: NBA season year (e.g., 2024 for 2024-25 season)
    team_id: Optional team ID to filter games
    """
    params = {"season": season}
    if team_id:
        params["team"] = team_id

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NBA_BASE}/games", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_nba_teams():
    """Fetch all NBA teams"""
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NBA_BASE}/teams")
        r.raise_for_status()
        return r.json()

async def fetch_nba_standings(season: int = 2024, league: str = "standard"):
    """
    Fetch NBA standings
    season: NBA season year
    league: 'standard' for main league
    """
    params = {"season": season, "league": league}

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NBA_BASE}/standings", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_nba_team_statistics(season: int = 2024, team_id: int = None):
    """
    Fetch NBA team statistics for modeling
    season: NBA season year
    team_id: Optional specific team ID
    """
    params = {"season": season}
    if team_id:
        params["team"] = team_id

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NBA_BASE}/teams/statistics", params=params)
        r.raise_for_status()
        return r.json()

async def fetch_nba_player_statistics(season: int = 2024, team_id: int = None, player_id: int = None):
    """
    Fetch NBA player statistics
    season: NBA season year
    team_id: Optional team filter
    player_id: Optional specific player
    """
    params = {"season": season}
    if team_id:
        params["team"] = team_id
    if player_id:
        params["id"] = player_id

    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        r = await client.get(f"{NBA_BASE}/players/statistics", params=params)
        r.raise_for_status()
        return r.json()

# Alternative: MySportsFeeds NBA API (backup)
MSF_USERNAME = os.getenv("MSF_USERNAME")
MSF_PASSWORD = os.getenv("MSF_PASSWORD")
MSF_BASE = "https://api.mysportsfeeds.com/v2.1/pull/nba"

async def fetch_msf_nba_games(season: str = "current"):
    """
    MySportsFeeds NBA games (backup API)
    season: 'current', 'latest', or specific like '2024-2025-regular'
    """
    if not MSF_USERNAME or not MSF_PASSWORD:
        raise ValueError("MySportsFeeds credentials not configured")

    auth = (MSF_USERNAME, MSF_PASSWORD)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        r = await client.get(f"{MSF_BASE}/{season}/games.json")
        r.raise_for_status()
        return r.json()

async def fetch_msf_nba_standings(season: str = "current"):
    """MySportsFeeds NBA standings (backup API)"""
    if not MSF_USERNAME or not MSF_PASSWORD:
        raise ValueError("MySportsFeeds credentials not configured")

    auth = (MSF_USERNAME, MSF_PASSWORD)

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        r = await client.get(f"{MSF_BASE}/{season}/standings.json")
        r.raise_for_status()
        return r.json()