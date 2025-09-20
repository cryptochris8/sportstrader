from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from .db import Base

class Team(Base):
    __tablename__ = "teams"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    season: Mapped[int] = mapped_column(Integer, index=True)
    school: Mapped[str] = mapped_column(String, index=True)
    conference: Mapped[str | None] = mapped_column(String, nullable=True)

    __table_args__ = (UniqueConstraint("season", "school", name="uq_team_season_school"),)

class Game(Base):
    __tablename__ = "games"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    season: Mapped[int] = mapped_column(Integer, index=True)
    week: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[str | None] = mapped_column(String, nullable=True)  # ISO string
    home_team: Mapped[str] = mapped_column(String, index=True)
    away_team: Mapped[str] = mapped_column(String, index=True)
    home_points: Mapped[float | None] = mapped_column(Float, nullable=True)
    away_points: Mapped[float | None] = mapped_column(Float, nullable=True)
    home_conference: Mapped[str | None] = mapped_column(String, nullable=True)
    away_conference: Mapped[str | None] = mapped_column(String, nullable=True)

class Market(Base):
    __tablename__ = "markets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sport_key: Mapped[str] = mapped_column(String, index=True)  # e.g., americanfootball_ncaaf
    event_id: Mapped[str] = mapped_column(String, index=True)   # provider event id
    commence_time: Mapped[str | None] = mapped_column(String, nullable=True)
    home_team: Mapped[str] = mapped_column(String, index=True)
    away_team: Mapped[str] = mapped_column(String, index=True)
    market_type: Mapped[str] = mapped_column(String, index=True) # h2h, spreads, totals
    book: Mapped[str] = mapped_column(String, index=True)
    price1: Mapped[float | None] = mapped_column(Float)    # for h2h: home
    price2: Mapped[float | None] = mapped_column(Float)    # for h2h: away
    line: Mapped[float | None] = mapped_column(Float)      # spread or total line
    updated_at: Mapped[str] = mapped_column(String, server_default=func.now())

    __table_args__ = (UniqueConstraint("sport_key", "event_id", "market_type", "book", name="uq_market"),)
