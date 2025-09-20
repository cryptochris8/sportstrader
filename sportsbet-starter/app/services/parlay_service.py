"""
Comprehensive parlay calculation and analysis service
Handles standard parlays, round robins, teasers, and advanced betting strategies
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from itertools import combinations
import math

from .modeling import (
    american_to_decimal,
    decimal_to_american,
    american_to_prob,
    calculate_parlay_odds,
    calculate_parlay_payout,
    calculate_round_robin,
    calculate_teaser_odds,
    kelly_fraction,
    fractional_kelly
)

@dataclass
class Bet:
    """Individual bet leg for parlay construction"""
    team: str
    market: str  # 'h2h', 'spread', 'total'
    selection: str  # 'home', 'away', 'over', 'under'
    odds: int  # American odds
    line: Optional[float] = None  # Spread or total line
    prob: Optional[float] = None  # Your model's probability

@dataclass
class ParlayResult:
    """Result of parlay calculation"""
    legs: List[Bet]
    total_odds_decimal: float
    total_odds_american: int
    payout: float
    profit: float
    break_even_prob: float
    expected_value: Optional[float] = None
    kelly_stake: Optional[float] = None

class ParlayService:
    """Service for advanced parlay calculations and analysis"""

    def __init__(self, bankroll: float = 10000):
        self.bankroll = bankroll

    def calculate_standard_parlay(
        self,
        bets: List[Bet],
        stake: float,
        include_analysis: bool = True
    ) -> ParlayResult:
        """Calculate standard parlay with optional advanced analysis"""

        odds_list = [bet.odds for bet in bets]
        decimal_odds, american_odds = calculate_parlay_odds(odds_list)
        payout, profit = calculate_parlay_payout(odds_list, stake)

        # Break-even probability calculation
        break_even_prob = 1.0 / decimal_odds

        result = ParlayResult(
            legs=bets,
            total_odds_decimal=decimal_odds,
            total_odds_american=american_odds,
            payout=payout,
            profit=profit,
            break_even_prob=break_even_prob
        )

        if include_analysis:
            # Calculate expected value if model probabilities provided
            if all(bet.prob is not None for bet in bets):
                model_prob = self._calculate_independent_prob(bets)
                result.expected_value = self._calculate_ev(model_prob, american_odds, stake)
                result.kelly_stake = self._calculate_kelly_stake(model_prob, american_odds)

        return result

    def calculate_same_game_parlay(
        self,
        bets: List[Bet],
        stake: float,
        correlation_matrix: Optional[Dict[Tuple[str, str], float]] = None
    ) -> ParlayResult:
        """
        Calculate Same Game Parlay with correlation adjustments
        correlation_matrix: Dict mapping (market1, market2) to correlation coefficient
        """

        # Start with standard calculation
        result = self.calculate_standard_parlay(bets, stake, include_analysis=False)

        # Apply correlation adjustments if provided
        if correlation_matrix and len(bets) >= 2:
            adjusted_prob = self._apply_correlation_adjustments(bets, correlation_matrix)

            # Recalculate with adjusted probability
            # This is a simplified model - real sportsbooks use more sophisticated methods
            fair_odds = 1.0 / adjusted_prob
            result.total_odds_decimal = fair_odds * 0.9  # Apply typical SGP reduction
            result.total_odds_american = decimal_to_american(result.total_odds_decimal)
            result.payout = stake * result.total_odds_decimal
            result.profit = result.payout - stake

        return result

    def calculate_round_robin_advanced(
        self,
        bets: List[Bet],
        parlay_sizes: List[int],
        stake_per_bet: float
    ) -> Dict:
        """
        Calculate advanced round robin with multiple parlay sizes
        parlay_sizes: List of parlay sizes (e.g., [2, 3] for 2-team and 3-team parlays)
        """

        results = {}
        total_stake = 0
        max_payout = 0
        min_payout = float('inf')

        teams_data = [{'name': bet.team, 'odds': bet.odds} for bet in bets]

        for size in parlay_sizes:
            if size <= len(bets):
                rr_result = calculate_round_robin(teams_data, size, stake_per_bet)
                results[f"{size}_team_parlays"] = rr_result
                total_stake += rr_result['total_stake']

                # Calculate scenario analysis
                for parlay in rr_result['parlays']:
                    max_payout = max(max_payout, parlay['potential_payout'])
                    min_payout = min(min_payout, parlay['potential_payout'])

        # Overall analysis
        results['summary'] = {
            'total_stake': total_stake,
            'max_potential_payout': max_payout,
            'min_potential_payout': min_payout if min_payout != float('inf') else 0,
            'total_combinations': sum(len(results[key]['parlays']) for key in results if key != 'summary')
        }

        return results

    def calculate_teaser(
        self,
        bets: List[Bet],
        teaser_points: int,
        stake: float,
        sport: str = "nfl"
    ) -> ParlayResult:
        """
        Calculate teaser bet with point adjustments
        teaser_points: Points to add/subtract (typically 6, 6.5, or 7 for NFL)
        """

        if sport.lower() not in ["nfl", "ncaaf"]:
            raise ValueError("Teasers only supported for football")

        # Adjust lines for teaser
        adjusted_bets = []
        for bet in bets:
            adjusted_bet = Bet(
                team=bet.team,
                market=bet.market,
                selection=bet.selection,
                odds=bet.odds,  # Will be overridden
                line=self._adjust_line_for_teaser(bet, teaser_points),
                prob=bet.prob
            )
            adjusted_bets.append(adjusted_bet)

        # Get teaser odds
        teaser_odds = calculate_teaser_odds(len(bets), teaser_points)

        if teaser_odds == 0:
            raise ValueError(f"Invalid teaser: {len(bets)} teams with {teaser_points} points")

        # Calculate payout
        decimal_odds = american_to_decimal(teaser_odds)
        payout = stake * decimal_odds
        profit = payout - stake

        return ParlayResult(
            legs=adjusted_bets,
            total_odds_decimal=decimal_odds,
            total_odds_american=teaser_odds,
            payout=payout,
            profit=profit,
            break_even_prob=1.0 / decimal_odds
        )

    def analyze_wong_teaser(self, bets: List[Bet], teaser_points: int = 6) -> Dict:
        """
        Analyze Wong teaser opportunities (crossing key numbers 3 and 7)
        """
        key_numbers = [3, 7]
        wong_opportunities = []

        for bet in bets:
            if bet.market == 'spread' and bet.line is not None:
                original_line = bet.line

                # Determine teaser direction based on selection
                if bet.selection == 'home':
                    adjusted_line = original_line + teaser_points
                else:
                    adjusted_line = original_line - teaser_points

                # Check if teaser crosses key numbers
                crosses_numbers = []
                for key in key_numbers:
                    if (original_line < key < adjusted_line) or (adjusted_line < key < original_line):
                        crosses_numbers.append(key)

                if len(crosses_numbers) >= 1:
                    wong_opportunities.append({
                        'team': bet.team,
                        'original_line': original_line,
                        'adjusted_line': adjusted_line,
                        'crosses_key_numbers': crosses_numbers,
                        'wong_value': len(crosses_numbers) >= 2  # True Wong crosses both 3 and 7
                    })

        return {
            'opportunities': wong_opportunities,
            'total_wong_legs': len([opp for opp in wong_opportunities if opp['wong_value']]),
            'recommendation': self._get_wong_recommendation(wong_opportunities)
        }

    def calculate_progressive_parlay(
        self,
        bets: List[Bet],
        stake: float,
        allowed_losses: int = 1
    ) -> Dict:
        """
        Calculate progressive parlay (can lose specified number of legs and still win)
        """
        total_legs = len(bets)
        required_wins = total_legs - allowed_losses

        if required_wins <= 0:
            raise ValueError("Required wins must be positive")

        # Calculate all possible winning combinations
        winning_scenarios = []
        total_scenarios = 2 ** total_legs

        for i in range(total_scenarios):
            scenario_bits = format(i, f'0{total_legs}b')
            wins = scenario_bits.count('1')

            if wins >= required_wins:
                winning_scenarios.append(scenario_bits)

        # Progressive parlay odds (simplified model)
        # Real sportsbooks use proprietary calculations
        base_parlay_odds = calculate_parlay_odds([bet.odds for bet in bets])[0]

        # Reduce odds based on insurance factor
        insurance_factor = len(winning_scenarios) / total_scenarios
        adjusted_odds = base_parlay_odds * (1 - insurance_factor * 0.3)  # Rough approximation

        payout = stake * adjusted_odds
        profit = payout - stake

        return {
            'total_legs': total_legs,
            'allowed_losses': allowed_losses,
            'required_wins': required_wins,
            'winning_scenarios': len(winning_scenarios),
            'total_scenarios': total_scenarios,
            'win_probability': insurance_factor,
            'adjusted_odds_decimal': adjusted_odds,
            'adjusted_odds_american': decimal_to_american(adjusted_odds),
            'payout': payout,
            'profit': profit
        }

    def _calculate_independent_prob(self, bets: List[Bet]) -> float:
        """Calculate probability assuming independence"""
        prob = 1.0
        for bet in bets:
            if bet.prob is not None:
                prob *= bet.prob
        return prob

    def _apply_correlation_adjustments(
        self,
        bets: List[Bet],
        correlation_matrix: Dict[Tuple[str, str], float]
    ) -> float:
        """
        Apply correlation adjustments to probability calculation
        This is a simplified model - real implementations use copulas or Monte Carlo
        """
        independent_prob = self._calculate_independent_prob(bets)

        # Simple correlation adjustment
        total_correlation = 0
        correlation_count = 0

        for i, bet1 in enumerate(bets):
            for j, bet2 in enumerate(bets[i+1:], i+1):
                key = (bet1.market, bet2.market)
                correlation = correlation_matrix.get(key, 0)
                total_correlation += abs(correlation)
                correlation_count += 1

        if correlation_count > 0:
            avg_correlation = total_correlation / correlation_count
            # Adjust probability based on average correlation
            # Positive correlation increases probability, negative decreases
            adjustment_factor = 1 + (avg_correlation * 0.1)  # Simple linear adjustment
            return min(independent_prob * adjustment_factor, 0.99)

        return independent_prob

    def _adjust_line_for_teaser(self, bet: Bet, teaser_points: int) -> Optional[float]:
        """Adjust betting line for teaser"""
        if bet.line is None:
            return None

        if bet.market == 'spread':
            # Favorite gets points, underdog gives points
            if bet.selection == 'home':
                return bet.line + teaser_points
            else:
                return bet.line - teaser_points

        elif bet.market == 'total':
            # Over gets points added to total, under gets points subtracted
            if bet.selection == 'over':
                return bet.line - teaser_points  # Easier to go over
            else:
                return bet.line + teaser_points   # Easier to go under

        return bet.line

    def _get_wong_recommendation(self, opportunities: List[Dict]) -> str:
        """Get recommendation for Wong teaser"""
        wong_count = len([opp for opp in opportunities if opp['wong_value']])

        if wong_count >= 2:
            return "STRONG BUY - Multiple Wong opportunities"
        elif wong_count == 1:
            return "CONSIDER - One Wong opportunity"
        elif len(opportunities) >= 2:
            return "WEAK CONSIDER - Crosses some key numbers"
        else:
            return "AVOID - No key number advantages"

    def _calculate_ev(self, model_prob: float, american_odds: int, stake: float) -> float:
        """Calculate expected value"""
        if american_odds > 0:
            win_amount = stake * (american_odds / 100.0)
        else:
            win_amount = stake * (100.0 / abs(american_odds))

        lose_amount = -stake
        return (model_prob * win_amount) + ((1 - model_prob) * lose_amount)

    def _calculate_kelly_stake(self, model_prob: float, american_odds: int) -> float:
        """Calculate Kelly Criterion stake"""
        kelly_pct = fractional_kelly(model_prob, american_odds, fraction=0.25)  # Conservative quarter-Kelly
        return self.bankroll * kelly_pct