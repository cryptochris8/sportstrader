#!/usr/bin/env python3
"""
NBA data ingestion script for sports betting platform
Usage: python scripts/ingest_nba.py --season 2024
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.nba_api import (
    fetch_nba_games,
    fetch_nba_teams,
    fetch_nba_standings,
    fetch_nba_team_statistics
)
from app.db import get_db
from app.models import Game, Team

async def ingest_nba_teams():
    """Ingest NBA teams data"""
    print("Fetching NBA teams...")
    try:
        teams_data = await fetch_nba_teams()

        if 'response' in teams_data:
            teams = teams_data['response']
            print(f"Found {len(teams)} NBA teams")

            # Store in database (extend your existing Team model)
            db = next(get_db())
            for team_data in teams:
                team = Team(
                    external_id=str(team_data.get('id')),
                    name=team_data.get('name'),
                    city=team_data.get('city'),
                    conference=team_data.get('conference'),
                    division=team_data.get('division'),
                    sport="basketball_nba"
                )
                db.merge(team)

            db.commit()
            db.close()
            print("✅ NBA teams ingested successfully")
        else:
            print("❌ No teams data in response")

    except Exception as e:
        print(f"❌ Error ingesting NBA teams: {e}")

async def ingest_nba_games(season: int = 2024):
    """Ingest NBA games for a specific season"""
    print(f"Fetching NBA games for {season} season...")
    try:
        games_data = await fetch_nba_games(season)

        if 'response' in games_data:
            games = games_data['response']
            print(f"Found {len(games)} NBA games")

            # Store in database (extend your existing Game model)
            db = next(get_db())
            for game_data in games:
                game = Game(
                    external_id=str(game_data.get('id')),
                    sport="basketball_nba",
                    season=season,
                    week=None,  # NBA doesn't use weeks
                    home_team=game_data.get('teams', {}).get('home', {}).get('name'),
                    away_team=game_data.get('teams', {}).get('away', {}).get('name'),
                    date=game_data.get('date'),
                    home_score=game_data.get('scores', {}).get('home', {}).get('total'),
                    away_score=game_data.get('scores', {}).get('away', {}).get('total'),
                    completed=game_data.get('status', {}).get('short') == 'FT'
                )
                db.merge(game)

            db.commit()
            db.close()
            print("✅ NBA games ingested successfully")
        else:
            print("❌ No games data in response")

    except Exception as e:
        print(f"❌ Error ingesting NBA games: {e}")

async def ingest_nba_statistics(season: int = 2024):
    """Ingest NBA team statistics for modeling"""
    print(f"Fetching NBA team statistics for {season} season...")
    try:
        stats_data = await fetch_nba_team_statistics(season)

        if 'response' in stats_data:
            teams_stats = stats_data['response']
            print(f"Found statistics for {len(teams_stats)} NBA teams")

            # Process and store statistics
            # This would extend your existing models to include NBA-specific stats
            for team_stats in teams_stats:
                team_name = team_stats.get('team', {}).get('name')
                games_played = team_stats.get('games', {}).get('played', 0)

                if games_played > 0:
                    points_for = team_stats.get('points', {}).get('for', {}).get('total', 0) / games_played
                    points_against = team_stats.get('points', {}).get('against', {}).get('total', 0) / games_played

                    print(f"{team_name}: {points_for:.1f} PPG, {points_against:.1f} PAPG")

            print("✅ NBA statistics processed successfully")
        else:
            print("❌ No statistics data in response")

    except Exception as e:
        print(f"❌ Error ingesting NBA statistics: {e}")

async def main():
    parser = argparse.ArgumentParser(description="Ingest NBA data")
    parser.add_argument("--season", type=int, default=2024, help="NBA season year")
    parser.add_argument("--teams-only", action="store_true", help="Only ingest teams")
    parser.add_argument("--games-only", action="store_true", help="Only ingest games")
    parser.add_argument("--stats-only", action="store_true", help="Only ingest statistics")

    args = parser.parse_args()

    print(f"🏀 NBA Data Ingestion for {args.season} season")
    print("=" * 50)

    if args.teams_only:
        await ingest_nba_teams()
    elif args.games_only:
        await ingest_nba_games(args.season)
    elif args.stats_only:
        await ingest_nba_statistics(args.season)
    else:
        # Ingest everything
        await ingest_nba_teams()
        await ingest_nba_games(args.season)
        await ingest_nba_statistics(args.season)

    print("=" * 50)
    print("✅ NBA data ingestion completed!")

if __name__ == "__main__":
    asyncio.run(main())