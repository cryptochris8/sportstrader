import argparse, asyncio
from sqlalchemy.orm import Session
from app.db import SessionLocal, Base, engine
from app.models import Game
from app.services.cfb_api import fetch_games

async def ingest(year: int, weeks: list[int] | None):
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    targets = weeks if weeks else [None]
    for wk in targets:
        games = await fetch_games(year, wk)
        for g in games:
            # Some fields vary in API, handle defensively
            home = g.get("home_team") or g.get("homeTeam") or ""
            away = g.get("away_team") or g.get("awayTeam") or ""
            home_pts = g.get("home_points") if g.get("home_points") is not None else g.get("home_points")  # same
            away_pts = g.get("away_points") if g.get("away_points") is not None else g.get("away_points")
            start = g.get("start_date") or g.get("start_date_time") or g.get("start_date")
            rec = Game(
                season=year, week=g.get("week"), start_date=str(start),
                home_team=home, away_team=away,
                home_points=home_pts, away_points=away_pts,
                home_conference=g.get("home_conference"), away_conference=g.get("away_conference")
            )
            db.merge(rec)
        db.commit()
    db.close()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--weeks", type=str, help="e.g., 1-4 or 3,7,12", default=None)
    args = p.parse_args()

    weeks = None
    if args.weeks:
        if "-" in args.weeks:
            a, b = args.weeks.split("-")
            weeks = list(range(int(a), int(b)+1))
        else:
            weeks = [int(x) for x in args.weeks.split(",")]
    asyncio.run(ingest(args.year, weeks))
