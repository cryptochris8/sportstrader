#!/usr/bin/env python3
"""
NFL data ingestion script for sports betting platform
Usage: python scripts/ingest_nfl.py --season 2024
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.nfl_api import (
    fetch_nfl_games,
    fetch_nfl_teams,
    fetch_nfl_standings,
    fetch_nfl_team_statistics
)
from app.db import get_db
from app.models import Game, Team

async def ingest_nfl_teams():
    """Ingest NFL teams data"""
    print("Fetching NFL teams...")
    try:
        teams_data = await fetch_nfl_teams()

        if 'response' in teams_data:
            teams = teams_data['response']
            print(f"Found {len(teams)} NFL teams")

            # Store in database (extend your existing Team model)
            db = next(get_db())
            for team_data in teams:
                team = Team(
                    external_id=str(team_data.get('id')),
                    name=team_data.get('name'),
                    city=team_data.get('city'),
                    conference=team_data.get('conference'),
                    division=team_data.get('division'),
                    sport="americanfootball_nfl"
                )
                db.merge(team)

            db.commit()
            db.close()
            print("✅ NFL teams ingested successfully")
        else:
            print("❌ No teams data in response")

    except Exception as e:
        print(f"❌ Error ingesting NFL teams: {e}")

async def ingest_nfl_games(season: int = 2024):
    """Ingest NFL games for a specific season"""
    print(f"Fetching NFL games for {season} season...")
    try:
        games_data = await fetch_nfl_games(season)

        if 'response' in games_data:
            games = games_data['response']
            print(f"Found {len(games)} NFL games")

            # Store in database (extend your existing Game model)
            db = next(get_db())
            for game_data in games:
                # Extract week from game data (NFL uses weeks)
                week = game_data.get('week')

                game = Game(
                    external_id=str(game_data.get('id')),
                    sport="americanfootball_nfl",
                    season=season,
                    week=week,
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
            print("✅ NFL games ingested successfully")
        else:
            print("❌ No games data in response")

    except Exception as e:
        print(f"❌ Error ingesting NFL games: {e}")

async def ingest_nfl_statistics(season: int = 2024):
    """Ingest NFL team statistics for modeling"""
    print(f"Fetching NFL team statistics for {season} season...")
    try:
        stats_data = await fetch_nfl_team_statistics(season)

        if 'response' in stats_data:
            teams_stats = stats_data['response']
            print(f"Found statistics for {len(teams_stats)} NFL teams")

            # Process and store statistics for modeling
            for team_stats in teams_stats:
                team_name = team_stats.get('team', {}).get('name')
                games_played = team_stats.get('games', {}).get('played', 0)

                if games_played > 0:
                    points_for = team_stats.get('points', {}).get('for', {}).get('total', 0) / games_played
                    points_against = team_stats.get('points', {}).get('against', {}).get('total', 0) / games_played

                    # NFL specific stats
                    rushing_yards = team_stats.get('rushing', {}).get('yards', {}).get('for', {}).get('total', 0) / games_played
                    passing_yards = team_stats.get('passing', {}).get('yards', {}).get('for', {}).get('total', 0) / games_played
                    turnovers = team_stats.get('turnovers', {}).get('total', 0) / games_played

                    print(f"{team_name}: {points_for:.1f} PPG, {points_against:.1f} PAPG")
                    print(f"  Rushing: {rushing_yards:.1f} YPG, Passing: {passing_yards:.1f} YPG")

            print("✅ NFL statistics processed successfully")
        else:
            print("❌ No statistics data in response")

    except Exception as e:
        print(f"❌ Error ingesting NFL statistics: {e}")

async def main():
    parser = argparse.ArgumentParser(description="Ingest NFL data")
    parser.add_argument("--season", type=int, default=2024, help="NFL season year")
    parser.add_argument("--teams-only", action="store_true", help="Only ingest teams")
    parser.add_argument("--games-only", action="store_true", help="Only ingest games")
    parser.add_argument("--stats-only", action="store_true", help="Only ingest statistics")

    args = parser.parse_args()

    print(f"🏈 NFL Data Ingestion for {args.season} season")
    print("=" * 50)

    if args.teams_only:
        await ingest_nfl_teams()
    elif args.games_only:
        await ingest_nfl_games(args.season)
    elif args.stats_only:
        await ingest_nfl_statistics(args.season)
    else:
        # Ingest everything
        await ingest_nfl_teams()
        await ingest_nfl_games(args.season)
        await ingest_nfl_statistics(args.season)

    print("=" * 50)
    print("✅ NFL data ingestion completed!")

if __name__ == "__main__":
    asyncio.run(main())