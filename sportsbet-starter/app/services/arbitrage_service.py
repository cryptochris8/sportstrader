"""
Arbitrage detection and line shopping service
Identifies profitable arbitrage opportunities across multiple sportsbooks
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio

from .modeling import american_to_prob, detect_arbitrage
from .odds_api import fetch_odds

@dataclass
class BookOdds:
    """Odds from a specific sportsbook"""
    book_name: str
    home_odds: int
    away_odds: int
    last_updated: datetime

@dataclass
class ArbitrageOpportunity:
    """Detected arbitrage opportunity"""
    event_id: str
    sport: str
    home_team: str
    away_team: str
    game_time: datetime
    best_home_book: str
    best_away_book: str
    home_odds: int
    away_odds: int
    profit_margin: float
    roi_percent: float
    optimal_stakes: List[float]
    guaranteed_profit: float
    total_stake_required: float
    time_sensitive: bool
    confidence_score: float

@dataclass
class LineMovement:
    """Track line movement for value detection"""
    book_name: str
    market: str
    selection: str
    old_odds: int
    new_odds: int
    movement_time: datetime
    movement_direction: str  # "up", "down"
    movement_size: int

class ArbitrageService:
    """Service for detecting arbitrage and line shopping opportunities"""

    def __init__(self, min_profit_threshold: float = 1.0, max_stake: float = 1000):
        self.min_profit_threshold = min_profit_threshold  # Minimum profit %
        self.max_stake = max_stake
        self.historical_odds = {}  # Store for line movement tracking
        self.alert_thresholds = {
            'arbitrage_found': 1.0,      # 1%+ guaranteed profit
            'soft_arbitrage': 0.5,       # 0.5%+ soft arbitrage
            'line_movement': 10,         # 10+ point movement
            'reverse_line': True         # Reverse line movement alert
        }

    async def scan_for_arbitrage(
        self,
        sport: str,
        markets: str = "h2h",
        time_window_hours: int = 24
    ) -> List[ArbitrageOpportunity]:
        """
        Scan for arbitrage opportunities across all available books
        """
        opportunities = []

        try:
            # Fetch odds from multiple sources
            odds_data = await fetch_odds(sport, markets)

            if not odds_data:
                return opportunities

            # Group by event
            events = self._group_odds_by_event(odds_data)

            for event_id, event_data in events.items():
                # Check if event is within time window
                game_time = self._parse_game_time(event_data.get('commence_time'))
                if not self._is_within_time_window(game_time, time_window_hours):
                    continue

                # Extract odds from all books for this event
                book_odds = self._extract_book_odds(event_data)

                if len(book_odds) < 2:
                    continue  # Need at least 2 books for arbitrage

                # Check for arbitrage
                arb_result = self._check_arbitrage_opportunity(
                    event_id,
                    event_data,
                    book_odds
                )

                if arb_result and arb_result.profit_margin >= self.min_profit_threshold:
                    opportunities.append(arb_result)

        except Exception as e:
            print(f"Error scanning for arbitrage: {e}")

        return sorted(opportunities, key=lambda x: x.profit_margin, reverse=True)

    def detect_line_movement(
        self,
        current_odds: Dict,
        lookback_minutes: int = 60
    ) -> List[LineMovement]:
        """
        Detect significant line movements that may indicate value
        """
        movements = []
        current_time = datetime.now()

        for event_id, odds_data in current_odds.items():
            if event_id in self.historical_odds:
                historical = self.historical_odds[event_id]

                for book_name, current_book_odds in odds_data.get('bookmakers', {}).items():
                    if book_name in historical:
                        # Check each market
                        for market, current_market_odds in current_book_odds.items():
                            if market in historical[book_name]:
                                historical_market_odds = historical[book_name][market]

                                # Check each outcome
                                for outcome, current_price in current_market_odds.items():
                                    if outcome in historical_market_odds:
                                        old_price = historical_market_odds[outcome]
                                        movement = current_price - old_price

                                        if abs(movement) >= self.alert_thresholds['line_movement']:
                                            movements.append(LineMovement(
                                                book_name=book_name,
                                                market=market,
                                                selection=outcome,
                                                old_odds=old_price,
                                                new_odds=current_price,
                                                movement_time=current_time,
                                                movement_direction="up" if movement > 0 else "down",
                                                movement_size=abs(movement)
                                            ))

        return movements

    def detect_reverse_line_movement(
        self,
        odds_data: Dict,
        betting_percentages: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Detect reverse line movement (line moves opposite to public betting)
        Indicates sharp money on the other side
        """
        reverse_movements = []

        if not betting_percentages:
            return reverse_movements

        for event_id, event_odds in odds_data.items():
            public_side = self._determine_public_side(betting_percentages.get(event_id, {}))

            if public_side:
                line_movement = self._calculate_line_movement_direction(event_id)

                if line_movement and line_movement != public_side:
                    reverse_movements.append({
                        'event_id': event_id,
                        'public_side': public_side,
                        'line_movement': line_movement,
                        'sharp_indicator': True,
                        'confidence': self._calculate_reverse_line_confidence(
                            betting_percentages.get(event_id, {}),
                            line_movement
                        )
                    })

        return reverse_movements

    def calculate_optimal_arbitrage_stakes(
        self,
        home_odds: int,
        away_odds: int,
        total_bankroll: float
    ) -> Tuple[float, float, float]:
        """
        Calculate optimal stakes for arbitrage opportunity
        Returns: (home_stake, away_stake, guaranteed_profit)
        """
        home_prob = american_to_prob(home_odds)
        away_prob = american_to_prob(away_odds)

        total_prob = home_prob + away_prob

        if total_prob >= 1.0:
            return 0, 0, 0  # No arbitrage opportunity

        # Calculate optimal stakes
        home_stake = (home_prob / total_prob) * total_bankroll
        away_stake = (away_prob / total_prob) * total_bankroll

        # Calculate guaranteed profit
        if home_odds > 0:
            home_payout = home_stake * (1 + home_odds / 100)
        else:
            home_payout = home_stake * (1 + 100 / abs(home_odds))

        if away_odds > 0:
            away_payout = away_stake * (1 + away_odds / 100)
        else:
            away_payout = away_stake * (1 + 100 / abs(away_odds))

        guaranteed_profit = min(home_payout, away_payout) - total_bankroll

        return home_stake, away_stake, guaranteed_profit

    def analyze_closing_line_value(
        self,
        bet_odds: int,
        closing_odds: int,
        bet_time_hours_before_game: float
    ) -> Dict:
        """
        Analyze closing line value (CLV) - key metric for long-term profitability
        """
        bet_prob = american_to_prob(bet_odds)
        closing_prob = american_to_prob(closing_odds)

        clv = closing_prob - bet_prob
        clv_percentage = (clv / bet_prob) * 100

        # Calculate value rating
        if clv_percentage > 5:
            rating = "Excellent"
        elif clv_percentage > 2:
            rating = "Good"
        elif clv_percentage > 0:
            rating = "Positive"
        elif clv_percentage > -2:
            rating = "Neutral"
        else:
            rating = "Poor"

        return {
            'bet_odds': bet_odds,
            'closing_odds': closing_odds,
            'closing_line_value': clv_percentage,
            'value_rating': rating,
            'bet_timing_hours_before': bet_time_hours_before_game,
            'timing_score': self._calculate_timing_score(bet_time_hours_before_game),
            'long_term_expected_roi': clv_percentage * 0.8  # Rough estimation
        }

    def _group_odds_by_event(self, odds_data: List[Dict]) -> Dict:
        """Group odds data by event ID"""
        events = {}
        for game in odds_data:
            event_id = game.get('id')
            if event_id:
                events[event_id] = game
        return events

    def _parse_game_time(self, commence_time: str) -> datetime:
        """Parse game commence time"""
        try:
            return datetime.fromisoformat(commence_time.replace('Z', '+00:00'))
        except:
            return datetime.now() + timedelta(hours=24)  # Default to 24 hours ahead

    def _is_within_time_window(self, game_time: datetime, window_hours: int) -> bool:
        """Check if game is within specified time window"""
        now = datetime.now(game_time.tzinfo) if game_time.tzinfo else datetime.now()
        return game_time > now and game_time < now + timedelta(hours=window_hours)

    def _extract_book_odds(self, event_data: Dict) -> List[BookOdds]:
        """Extract odds from all bookmakers for an event"""
        book_odds = []

        for bookmaker in event_data.get('bookmakers', []):
            book_name = bookmaker.get('title', 'Unknown')

            for market in bookmaker.get('markets', []):
                if market.get('key') == 'h2h':
                    outcomes = market.get('outcomes', [])

                    if len(outcomes) >= 2:
                        home_odds = None
                        away_odds = None

                        for outcome in outcomes:
                            if outcome.get('name') == event_data.get('home_team'):
                                home_odds = outcome.get('price')
                            elif outcome.get('name') == event_data.get('away_team'):
                                away_odds = outcome.get('price')

                        if home_odds and away_odds:
                            book_odds.append(BookOdds(
                                book_name=book_name,
                                home_odds=home_odds,
                                away_odds=away_odds,
                                last_updated=datetime.now()
                            ))

        return book_odds

    def _check_arbitrage_opportunity(
        self,
        event_id: str,
        event_data: Dict,
        book_odds: List[BookOdds]
    ) -> Optional[ArbitrageOpportunity]:
        """Check for arbitrage opportunity in the odds"""

        best_home_odds = max(book_odds, key=lambda x: x.home_odds)
        best_away_odds = max(book_odds, key=lambda x: x.away_odds)

        # Use the enhanced arbitrage detection from modeling.py
        odds_sets = [
            [best_home_odds.home_odds],
            [best_away_odds.away_odds]
        ]

        arb_result = detect_arbitrage(odds_sets)

        if arb_result.get('arbitrage_found'):
            game_time = self._parse_game_time(event_data.get('commence_time'))
            time_until_game = (game_time - datetime.now()).total_seconds() / 3600

            return ArbitrageOpportunity(
                event_id=event_id,
                sport=event_data.get('sport_key', ''),
                home_team=event_data.get('home_team', ''),
                away_team=event_data.get('away_team', ''),
                game_time=game_time,
                best_home_book=best_home_odds.book_name,
                best_away_book=best_away_odds.book_name,
                home_odds=best_home_odds.home_odds,
                away_odds=best_away_odds.away_odds,
                profit_margin=arb_result['profit_margin_percent'],
                roi_percent=arb_result['roi_percent'],
                optimal_stakes=arb_result['optimal_stakes'],
                guaranteed_profit=arb_result['guaranteed_profit'],
                total_stake_required=sum(arb_result['optimal_stakes']),
                time_sensitive=time_until_game < 2,  # Less than 2 hours
                confidence_score=self._calculate_confidence_score(
                    arb_result['profit_margin_percent'],
                    len(book_odds),
                    time_until_game
                )
            )

        return None

    def _determine_public_side(self, betting_percentages: Dict) -> Optional[str]:
        """Determine which side the public is betting"""
        if not betting_percentages:
            return None

        home_pct = betting_percentages.get('home_percent', 50)
        away_pct = betting_percentages.get('away_percent', 50)

        if home_pct > 65:
            return 'home'
        elif away_pct > 65:
            return 'away'

        return None

    def _calculate_line_movement_direction(self, event_id: str) -> Optional[str]:
        """Calculate the direction of line movement"""
        # This would compare current odds to historical odds
        # Simplified implementation
        return None

    def _calculate_reverse_line_confidence(
        self,
        betting_percentages: Dict,
        line_movement: str
    ) -> float:
        """Calculate confidence score for reverse line movement"""
        public_percentage = max(
            betting_percentages.get('home_percent', 50),
            betting_percentages.get('away_percent', 50)
        )

        # Higher public percentage + opposite line movement = higher confidence
        return min((public_percentage - 50) / 50, 1.0)

    def _calculate_confidence_score(
        self,
        profit_margin: float,
        num_books: int,
        time_until_game: float
    ) -> float:
        """Calculate confidence score for arbitrage opportunity"""
        base_score = min(profit_margin / 5.0, 1.0)  # Max 1.0 at 5% profit

        # Adjust for number of books (more books = higher confidence)
        book_factor = min(num_books / 10.0, 1.0)

        # Adjust for time (too close to game = lower confidence due to volatility)
        if time_until_game < 1:
            time_factor = 0.5
        elif time_until_game < 4:
            time_factor = 0.8
        else:
            time_factor = 1.0

        return base_score * book_factor * time_factor

    def _calculate_timing_score(self, hours_before_game: float) -> str:
        """Calculate timing score for bet placement"""
        if hours_before_game > 48:
            return "Early Bird"
        elif hours_before_game > 24:
            return "Good Timing"
        elif hours_before_game > 4:
            return "Average Timing"
        elif hours_before_game > 1:
            return "Late"
        else:
            return "Very Late"