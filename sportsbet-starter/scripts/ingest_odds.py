import argparse, asyncio
from sqlalchemy.orm import Session
from app.db import SessionLocal, Base, engine
from app.models import Market
from app.services.odds_api import fetch_odds

async def ingest(sport: str, markets: str):
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    data = await fetch_odds(sport, markets)
    for ev in data:
        event_id = ev.get("id") or ev.get("eventId") or ev.get("commence_time","")
        home = ev.get("home_team") or ev.get("homeTeam") or ""
        away = ev.get("away_team") or ev.get("awayTeam") or ""
        commence = ev.get("commence_time") or ""

        for bk in ev.get("bookmakers", []):
            book = bk.get("title") or bk.get("key")
            for mk in bk.get("markets", []):
                mkt_key = mk.get("key")  # h2h, spreads, totals
                price1 = None
                price2 = None
                line = None
                outcomes = mk.get("outcomes", [])
                # Try to map outcomes to home/away where possible
                if mkt_key == "h2h":
                    for o in outcomes:
                        name = o.get("name","")
                        odds = o.get("price") or o.get("odds")
                        if name == home:
                            price1 = int(odds)
                        elif name == away:
                            price2 = int(odds)
                elif mkt_key == "spreads":
                    # store home line/price as price1/line; away as price2 (sign flipped if needed)
                    for o in outcomes:
                        name = o.get("name","")
                        odds = o.get("price") or o.get("odds")
                        pt = o.get("point")
                        if name == home:
                            price1 = int(odds)
                            line = float(pt)
                        elif name == away:
                            price2 = int(odds)
                elif mkt_key == "totals":
                    # store OVER price in price1, UNDER in price2, line as total points
                    for o in outcomes:
                        name = (o.get("name") or "").lower()
                        odds = o.get("price") or o.get("odds")
                        pt = o.get("point")
                        if "over" in name:
                            price1 = int(odds); line = float(pt)
                        elif "under" in name:
                            price2 = int(odds)
                rec = Market(
                    sport_key=sport, event_id=event_id, commence_time=str(commence),
                    home_team=home, away_team=away,
                    market_type=mkt_key, book=book,
                    price1=price1, price2=price2, line=line
                )
                db.merge(rec)
    db.commit()
    db.close()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sport", type=str, required=True)
    p.add_argument("--markets", type=str, default="h2h,spreads,totals")
    args = p.parse_args()

    asyncio.run(ingest(args.sport, args.markets))
