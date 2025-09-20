from typing import List, Dict, Tuple
from sqlalchemy.orm import Session
from ..models import Market
from .modeling import american_to_prob, remove_vig, kelly_fraction

def best_price_snapshot(db: Session, event_id: str) -> Dict[str, dict]:
    # returns best available prices per side for h2h market
    q = db.query(Market).filter(Market.event_id == event_id, Market.market_type == "h2h")
    best = {"home": {"odds": None, "book": None}, "away": {"odds": None, "book": None}}
    for m in q:
        if m.price1 is not None:
            if (best["home"]["odds"] is None) or (m.price1 > best["home"]["odds"]):
                best["home"] = {"odds": int(m.price1), "book": m.book}
        if m.price2 is not None:
            if (best["away"]["odds"] is None) or (m.price2 > best["away"]["odds"]):
                best["away"] = {"odds": int(m.price2), "book": m.book}
    return best

def fair_probs_from_best(best: Dict[str, dict]) -> Tuple[float, float]:
    p_home, p_away = 0.5, 0.5
    if best["home"]["odds"] is not None and best["away"]["odds"] is not None:
        p_home_ = american_to_prob(best["home"]["odds"])
        p_away_ = american_to_prob(best["away"]["odds"])
        p_home, p_away = remove_vig(p_home_, p_away_)
    return p_home, p_away
