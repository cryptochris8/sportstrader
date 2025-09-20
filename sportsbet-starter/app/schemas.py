from pydantic import BaseModel
from typing import Optional, List

class Signal(BaseModel):
    event_id: str
    home_team: str
    away_team: str
    model_home_wp: float
    fair_home_wp: float
    edge_home_pct: float
    best_home_price: Optional[int]
    best_away_price: Optional[int]
    suggested_stake_pct: float
    book_for_home: Optional[str]
    book_for_away: Optional[str]
