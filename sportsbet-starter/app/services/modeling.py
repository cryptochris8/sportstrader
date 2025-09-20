import math
from typing import Tuple, Optional, List, Dict
from itertools import combinations

# Odds conversion
def american_to_prob(odds: int) -> float:
    if odds > 0:
        return 100.0 / (odds + 100.0)
    else:
        return (-odds) / ((-odds) + 100.0)

def prob_to_american(p: float) -> int:
    if p <= 0 or p >= 1:
        return 0
    if p >= 0.5:
        return int(round(- (p / (1 - p)) * 100))
    else:
        return int(round(((1 - p) / p) * 100))

def american_to_decimal(odds: int) -> float:
    """Convert American odds to decimal format"""
    if odds > 0:
        return (odds / 100.0) + 1.0
    else:
        return (100.0 / abs(odds)) + 1.0

def decimal_to_american(decimal_odds: float) -> int:
    """Convert decimal odds to American format"""
    if decimal_odds >= 2.0:
        return int((decimal_odds - 1) * 100)
    else:
        return int(-100 / (decimal_odds - 1))

def remove_vig(p1: float, p2: float) -> Tuple[float, float]:
    s = p1 + p2
    if s <= 0:
        return (0.5, 0.5)
    return (p1 / s, p2 / s)

def remove_vig_multiple(probs: List[float]) -> List[float]:
    """Remove vig from multiple outcome market (e.g., 3-way soccer)"""
    total = sum(probs)
    if total <= 0:
        return [1.0 / len(probs)] * len(probs)
    return [p / total for p in probs]

# Toy model: Pythagorean expectation (season-to-date PF/PA) -> rating in [0,1]
def pythag_expectation(points_for: float, points_against: float, exp: float = 2.37) -> float:
    pf = max(points_for, 0.1) ** exp
    pa = max(points_against, 0.1) ** exp
    return pf / (pf + pa)

def logistic_win_prob(rating_diff_points: float) -> float:
    # Convert a notional "point" diff to win prob via logistic slope ~0.41 (heuristic for CFB)
    return 1.0 / (1.0 + math.exp(-0.41 * rating_diff_points))

def home_adjust_prob(prob: float, home_field_points: float = 2.5) -> float:
    # Convert prob->points->prob for a small home bump
    # Invert logistic locally (approx): points = logit(prob)/0.41
    if prob <= 0 or prob >= 1:
        return prob
    points = math.log(prob/(1-prob))/0.41
    points += home_field_points
    return logistic_win_prob(points)

def kelly_fraction(edge_prob: float, price_american: int) -> float:
    # Edge prob is model p; convert to decimal odds b
    if price_american == 0:
        return 0.0
    if price_american > 0:
        b = price_american / 100.0
    else:
        b = 100.0 / (-price_american)
    p = edge_prob
    q = 1 - p
    f = (b*p - q) / b
    return max(0.0, f)

def fractional_kelly(edge_prob: float, price_american: int, fraction: float = 0.5) -> float:
    """Calculate fractional Kelly for more conservative betting"""
    full_kelly = kelly_fraction(edge_prob, price_american)
    return full_kelly * fraction

# Parlay calculations
def calculate_parlay_odds(american_odds_list: List[int]) -> Tuple[float, int]:
    """
    Calculate parlay odds from list of American odds
    Returns: (decimal_odds, american_odds)
    """
    decimal_multiplier = 1.0
    for odds in american_odds_list:
        decimal_multiplier *= american_to_decimal(odds)

    american_parlay = decimal_to_american(decimal_multiplier)
    return decimal_multiplier, american_parlay

def calculate_parlay_payout(american_odds_list: List[int], stake: float) -> Tuple[float, float]:
    """
    Calculate parlay payout and profit
    Returns: (total_payout, profit)
    """
    decimal_odds, _ = calculate_parlay_odds(american_odds_list)
    total_payout = stake * decimal_odds
    profit = total_payout - stake
    return total_payout, profit

def calculate_round_robin(teams: List[Dict], parlay_size: int, stake_per_bet: float) -> Dict:
    """
    Calculate round robin combinations and payouts
    teams: List of {'name': str, 'odds': int}
    parlay_size: Size of each parlay (e.g., 2 for 2-team parlays)
    """
    combinations_list = list(combinations(teams, parlay_size))
    total_parlays = len(combinations_list)
    total_stake = total_parlays * stake_per_bet

    results = []
    total_max_payout = 0

    for combo in combinations_list:
        odds_list = [team['odds'] for team in combo]
        payout, profit = calculate_parlay_payout(odds_list, stake_per_bet)
        total_max_payout += payout

        results.append({
            'teams': [team['name'] for team in combo],
            'odds': odds_list,
            'stake': stake_per_bet,
            'potential_payout': payout,
            'potential_profit': profit
        })

    return {
        'total_parlays': total_parlays,
        'total_stake': total_stake,
        'max_potential_payout': total_max_payout,
        'parlays': results
    }

def calculate_teaser_odds(num_teams: int, teaser_points: int) -> int:
    """
    Calculate teaser odds based on number of teams and points
    Standard NFL teaser payouts
    """
    teaser_payouts = {
        6: {2: -110, 3: 180, 4: 300, 5: 450, 6: 600},
        6.5: {2: -120, 3: 160, 4: 250, 5: 400, 6: 550},
        7: {2: -130, 3: 140, 4: 200, 5: 350, 6: 500}
    }

    return teaser_payouts.get(teaser_points, {}).get(num_teams, 0)

# Arbitrage detection
def detect_arbitrage(odds_sets: List[List[int]]) -> Dict:
    """
    Detect arbitrage opportunities across multiple books
    odds_sets: List of [book1_odds, book2_odds, ...] for each outcome
    """
    if len(odds_sets) < 2:
        return {'arbitrage_found': False, 'reason': 'Need at least 2 outcomes'}

    # Find best odds for each outcome
    best_odds = []
    best_books = []

    for i, outcome_odds in enumerate(odds_sets):
        if not outcome_odds:
            return {'arbitrage_found': False, 'reason': f'No odds for outcome {i+1}'}

        # Find highest American odds (best payout)
        best_odds_idx = 0
        for j, odds in enumerate(outcome_odds):
            if odds > best_odds_idx or (odds < 0 and abs(odds) < abs(outcome_odds[best_odds_idx])):
                best_odds_idx = j

        best_odds.append(outcome_odds[best_odds_idx])
        best_books.append(best_odds_idx)

    # Convert to implied probabilities
    implied_probs = [american_to_prob(odds) for odds in best_odds]
    total_prob = sum(implied_probs)

    if total_prob < 1.0:
        profit_margin = 1.0 - total_prob

        # Calculate optimal stakes for guaranteed profit
        bankroll = 1000  # Example bankroll
        stakes = []
        for prob in implied_probs:
            stake = (prob / total_prob) * bankroll
            stakes.append(stake)

        guaranteed_profit = bankroll * profit_margin

        return {
            'arbitrage_found': True,
            'profit_margin_percent': profit_margin * 100,
            'total_implied_probability': total_prob * 100,
            'best_odds': best_odds,
            'optimal_stakes': stakes,
            'guaranteed_profit': guaranteed_profit,
            'roi_percent': (guaranteed_profit / bankroll) * 100
        }

    return {
        'arbitrage_found': False,
        'total_implied_probability': total_prob * 100,
        'overround_percent': (total_prob - 1.0) * 100
    }

# Advanced expected value calculations
def calculate_expected_value(win_prob: float, american_odds: int, stake: float) -> float:
    """Calculate expected value of a bet"""
    if american_odds > 0:
        win_amount = stake * (american_odds / 100.0)
    else:
        win_amount = stake * (100.0 / abs(american_odds))

    lose_amount = -stake

    ev = (win_prob * win_amount) + ((1 - win_prob) * lose_amount)
    return ev

def calculate_break_even_probability(american_odds: int) -> float:
    """Calculate break-even win probability for given odds"""
    return american_to_prob(american_odds)

def calculate_value_bet_threshold(american_odds: int, edge_threshold: float = 0.05) -> float:
    """Calculate minimum win probability needed for value bet"""
    break_even_prob = calculate_break_even_probability(american_odds)
    return break_even_prob + edge_threshold
