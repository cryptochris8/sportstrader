"""
Comprehensive backtesting framework for sports betting strategies
Tracks performance, calculates metrics, and provides detailed analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import json
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

from .modeling import (
    american_to_prob,
    calculate_expected_value,
    kelly_fraction,
    fractional_kelly
)

@dataclass
class Bet:
    """Individual bet record for backtesting"""
    id: str
    timestamp: datetime
    sport: str
    event: str
    market: str
    selection: str
    odds: int
    stake: float
    model_probability: Optional[float]
    confidence: Optional[float]
    strategy: str
    outcome: Optional[bool] = None  # True = win, False = loss, None = pending
    profit: Optional[float] = None
    closing_odds: Optional[int] = None
    bet_type: str = "single"  # single, parlay, teaser, etc.

@dataclass
class BettingPeriod:
    """Performance metrics for a specific time period"""
    start_date: datetime
    end_date: datetime
    total_bets: int
    total_stake: float
    total_profit: float
    win_rate: float
    roi_percent: float
    max_drawdown: float
    sharpe_ratio: float
    profit_factor: float
    longest_winning_streak: int
    longest_losing_streak: int

class BettingBacktest:
    """Main backtesting engine for sports betting strategies"""

    def __init__(self, starting_bankroll: float = 10000, max_stake_percent: float = 0.05):
        self.starting_bankroll = starting_bankroll
        self.current_bankroll = starting_bankroll
        self.max_stake_percent = max_stake_percent
        self.bet_history: List[Bet] = []
        self.bankroll_history: List[Tuple[datetime, float]] = [(datetime.now(), starting_bankroll)]

        # Performance tracking
        self.performance_cache = {}
        self.strategy_performance = {}

        # Risk management
        self.daily_loss_limit = starting_bankroll * 0.02  # 2% daily loss limit
        self.consecutive_loss_limit = 5

    def place_bet(
        self,
        bet_id: str,
        timestamp: datetime,
        sport: str,
        event: str,
        market: str,
        selection: str,
        odds: int,
        stake: float,
        model_probability: Optional[float] = None,
        confidence: Optional[float] = None,
        strategy: str = "manual",
        bet_type: str = "single"
    ) -> bool:
        """
        Place a bet in the backtest
        Returns True if bet was placed, False if rejected by risk management
        """

        # Risk management checks
        if not self._check_risk_limits(stake, timestamp):
            return False

        bet = Bet(
            id=bet_id,
            timestamp=timestamp,
            sport=sport,
            event=event,
            market=market,
            selection=selection,
            odds=odds,
            stake=stake,
            model_probability=model_probability,
            confidence=confidence,
            strategy=strategy,
            bet_type=bet_type
        )

        self.bet_history.append(bet)
        self.current_bankroll -= stake
        self.bankroll_history.append((timestamp, self.current_bankroll))

        return True

    def settle_bet(
        self,
        bet_id: str,
        outcome: bool,
        closing_odds: Optional[int] = None
    ) -> None:
        """Settle a bet with its outcome"""

        for bet in self.bet_history:
            if bet.id == bet_id and bet.outcome is None:
                bet.outcome = outcome
                bet.closing_odds = closing_odds

                if outcome:  # Win
                    if bet.odds > 0:
                        profit = bet.stake * (bet.odds / 100.0)
                    else:
                        profit = bet.stake * (100.0 / abs(bet.odds))

                    bet.profit = profit
                    self.current_bankroll += bet.stake + profit
                else:  # Loss
                    bet.profit = -bet.stake

                self.bankroll_history.append((bet.timestamp, self.current_bankroll))
                break

    def get_performance_summary(self, start_date: Optional[datetime] = None) -> Dict:
        """Get comprehensive performance summary"""

        settled_bets = [bet for bet in self.bet_history if bet.outcome is not None]

        if not settled_bets:
            return {"error": "No settled bets found"}

        if start_date:
            settled_bets = [bet for bet in settled_bets if bet.timestamp >= start_date]

        total_bets = len(settled_bets)
        total_stake = sum(bet.stake for bet in settled_bets)
        total_profit = sum(bet.profit for bet in settled_bets)
        wins = len([bet for bet in settled_bets if bet.outcome])

        win_rate = wins / total_bets if total_bets > 0 else 0
        roi = (total_profit / total_stake) * 100 if total_stake > 0 else 0

        # Advanced metrics
        sharpe_ratio = self._calculate_sharpe_ratio(settled_bets)
        max_drawdown = self._calculate_max_drawdown()
        profit_factor = self._calculate_profit_factor(settled_bets)
        kelly_performance = self._analyze_kelly_performance(settled_bets)

        # Streaks
        win_streak, loss_streak = self._calculate_streaks(settled_bets)

        return {
            "overview": {
                "total_bets": total_bets,
                "total_stake": round(total_stake, 2),
                "total_profit": round(total_profit, 2),
                "current_bankroll": round(self.current_bankroll, 2),
                "bankroll_change": round(self.current_bankroll - self.starting_bankroll, 2),
                "win_rate": round(win_rate * 100, 2),
                "roi_percent": round(roi, 2)
            },
            "risk_metrics": {
                "max_drawdown_percent": round(max_drawdown * 100, 2),
                "sharpe_ratio": round(sharpe_ratio, 3),
                "profit_factor": round(profit_factor, 2),
                "longest_winning_streak": win_streak,
                "longest_losing_streak": loss_streak
            },
            "kelly_analysis": kelly_performance,
            "strategy_breakdown": self._get_strategy_breakdown(settled_bets),
            "monthly_performance": self._get_monthly_breakdown(settled_bets)
        }

    def analyze_closing_line_value(self) -> Dict:
        """Analyze closing line value across all bets"""

        clv_data = []
        for bet in self.bet_history:
            if bet.closing_odds and bet.outcome is not None:
                bet_prob = american_to_prob(bet.odds)
                closing_prob = american_to_prob(bet.closing_odds)
                clv = closing_prob - bet_prob
                clv_percentage = (clv / bet_prob) * 100

                clv_data.append({
                    'bet_id': bet.id,
                    'strategy': bet.strategy,
                    'clv_percentage': clv_percentage,
                    'outcome': bet.outcome,
                    'profit': bet.profit
                })

        if not clv_data:
            return {"error": "No closing odds data available"}

        df = pd.DataFrame(clv_data)

        return {
            "overall_clv": round(df['clv_percentage'].mean(), 2),
            "positive_clv_rate": round((df['clv_percentage'] > 0).mean() * 100, 2),
            "clv_vs_performance": {
                "positive_clv_roi": round(df[df['clv_percentage'] > 0]['profit'].sum() / len(df[df['clv_percentage'] > 0]), 2) if len(df[df['clv_percentage'] > 0]) > 0 else 0,
                "negative_clv_roi": round(df[df['clv_percentage'] < 0]['profit'].sum() / len(df[df['clv_percentage'] < 0]), 2) if len(df[df['clv_percentage'] < 0]) > 0 else 0
            },
            "strategy_clv": df.groupby('strategy')['clv_percentage'].mean().round(2).to_dict()
        }

    def generate_performance_chart(self, save_path: Optional[str] = None) -> plt.Figure:
        """Generate comprehensive performance visualization"""

        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Sports Betting Backtest Performance', fontsize=16)

        # Bankroll progression
        if self.bankroll_history:
            dates, bankrolls = zip(*self.bankroll_history)
            axes[0, 0].plot(dates, bankrolls, linewidth=2, color='blue')
            axes[0, 0].axhline(y=self.starting_bankroll, color='red', linestyle='--', alpha=0.7, label='Starting Bankroll')
            axes[0, 0].set_title('Bankroll Progression')
            axes[0, 0].set_ylabel('Bankroll ($)')
            axes[0, 0].legend()
            axes[0, 0].grid(True, alpha=0.3)

        # Win rate over time (rolling 20-bet window)
        settled_bets = [bet for bet in self.bet_history if bet.outcome is not None]
        if len(settled_bets) >= 20:
            outcomes = [1 if bet.outcome else 0 for bet in settled_bets]
            rolling_win_rate = pd.Series(outcomes).rolling(window=20).mean() * 100
            bet_numbers = range(20, len(settled_bets) + 1)
            axes[0, 1].plot(bet_numbers, rolling_win_rate, linewidth=2, color='green')
            axes[0, 1].set_title('Rolling Win Rate (20-bet window)')
            axes[0, 1].set_ylabel('Win Rate (%)')
            axes[0, 1].set_xlabel('Bet Number')
            axes[0, 1].grid(True, alpha=0.3)

        # Profit distribution
        if settled_bets:
            profits = [bet.profit for bet in settled_bets]
            axes[1, 0].hist(profits, bins=30, alpha=0.7, color='purple', edgecolor='black')
            axes[1, 0].axvline(x=0, color='red', linestyle='--', alpha=0.7)
            axes[1, 0].set_title('Profit Distribution per Bet')
            axes[1, 0].set_xlabel('Profit ($)')
            axes[1, 0].set_ylabel('Frequency')
            axes[1, 0].grid(True, alpha=0.3)

        # Strategy performance
        strategy_data = self._get_strategy_breakdown(settled_bets)
        if strategy_data:
            strategies = list(strategy_data.keys())
            rois = [strategy_data[s]['roi_percent'] for s in strategies]
            colors = plt.cm.Set3(np.linspace(0, 1, len(strategies)))
            bars = axes[1, 1].bar(strategies, rois, color=colors)
            axes[1, 1].set_title('ROI by Strategy')
            axes[1, 1].set_ylabel('ROI (%)')
            axes[1, 1].set_xlabel('Strategy')
            axes[1, 1].tick_params(axis='x', rotation=45)

            # Add value labels on bars
            for bar, roi in zip(bars, rois):
                height = bar.get_height()
                axes[1, 1].text(bar.get_x() + bar.get_width()/2., height + (1 if height >= 0 else -3),
                               f'{roi:.1f}%', ha='center', va='bottom' if height >= 0 else 'top')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def export_bet_history(self, file_path: str, format: str = "csv") -> None:
        """Export bet history to file"""

        bet_data = []
        for bet in self.bet_history:
            bet_dict = asdict(bet)
            bet_dict['timestamp'] = bet.timestamp.isoformat()
            bet_data.append(bet_dict)

        if format.lower() == "csv":
            df = pd.DataFrame(bet_data)
            df.to_csv(file_path, index=False)
        elif format.lower() == "json":
            with open(file_path, 'w') as f:
                json.dump(bet_data, f, indent=2)
        else:
            raise ValueError("Format must be 'csv' or 'json'")

    def simulate_kelly_strategy(
        self,
        bets_data: List[Dict],
        kelly_fraction: float = 0.25
    ) -> Dict:
        """
        Simulate Kelly Criterion betting strategy on historical data
        bets_data: List of dicts with keys: odds, model_prob, outcome
        """

        simulated_bankroll = self.starting_bankroll
        bet_results = []

        for i, bet_data in enumerate(bets_data):
            odds = bet_data['odds']
            model_prob = bet_data['model_prob']
            outcome = bet_data['outcome']

            # Calculate Kelly stake
            kelly_pct = fractional_kelly(model_prob, odds, kelly_fraction)
            stake = simulated_bankroll * kelly_pct

            # Apply bet
            if outcome:  # Win
                if odds > 0:
                    profit = stake * (odds / 100.0)
                else:
                    profit = stake * (100.0 / abs(odds))
                simulated_bankroll += profit
            else:  # Loss
                simulated_bankroll -= stake

            bet_results.append({
                'bet_number': i + 1,
                'kelly_percentage': kelly_pct * 100,
                'stake': stake,
                'profit': profit if outcome else -stake,
                'bankroll': simulated_bankroll
            })

        final_roi = ((simulated_bankroll - self.starting_bankroll) / self.starting_bankroll) * 100

        return {
            'final_bankroll': round(simulated_bankroll, 2),
            'final_roi': round(final_roi, 2),
            'max_bankroll': round(max(result['bankroll'] for result in bet_results), 2),
            'min_bankroll': round(min(result['bankroll'] for result in bet_results), 2),
            'bet_details': bet_results
        }

    def _check_risk_limits(self, stake: float, timestamp: datetime) -> bool:
        """Check if bet passes risk management rules"""

        # Check maximum stake percentage
        if stake > self.current_bankroll * self.max_stake_percent:
            return False

        # Check daily loss limit
        daily_loss = self._calculate_daily_loss(timestamp)
        if daily_loss >= self.daily_loss_limit:
            return False

        # Check consecutive losses
        recent_losses = self._count_recent_consecutive_losses()
        if recent_losses >= self.consecutive_loss_limit:
            return False

        return True

    def _calculate_daily_loss(self, date: datetime) -> float:
        """Calculate losses for a specific day"""
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        daily_bets = [
            bet for bet in self.bet_history
            if start_of_day <= bet.timestamp < end_of_day and bet.outcome is not None
        ]

        return sum(abs(bet.profit) for bet in daily_bets if bet.profit < 0)

    def _count_recent_consecutive_losses(self) -> int:
        """Count consecutive losses from most recent bets"""
        consecutive_losses = 0
        for bet in reversed([b for b in self.bet_history if b.outcome is not None]):
            if not bet.outcome:
                consecutive_losses += 1
            else:
                break
        return consecutive_losses

    def _calculate_sharpe_ratio(self, bets: List[Bet]) -> float:
        """Calculate Sharpe ratio for the betting strategy"""
        if not bets:
            return 0

        returns = [bet.profit / bet.stake for bet in bets]
        avg_return = np.mean(returns)
        std_return = np.std(returns)

        return avg_return / std_return if std_return > 0 else 0

    def _calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown from peak"""
        if len(self.bankroll_history) < 2:
            return 0

        peak = self.starting_bankroll
        max_drawdown = 0

        for _, bankroll in self.bankroll_history:
            if bankroll > peak:
                peak = bankroll
            drawdown = (peak - bankroll) / peak
            max_drawdown = max(max_drawdown, drawdown)

        return max_drawdown

    def _calculate_profit_factor(self, bets: List[Bet]) -> float:
        """Calculate profit factor (gross profit / gross loss)"""
        gross_profit = sum(bet.profit for bet in bets if bet.profit > 0)
        gross_loss = abs(sum(bet.profit for bet in bets if bet.profit < 0))

        return gross_profit / gross_loss if gross_loss > 0 else float('inf')

    def _analyze_kelly_performance(self, bets: List[Bet]) -> Dict:
        """Analyze how well the betting follows Kelly Criterion"""
        kelly_analysis = []

        for bet in bets:
            if bet.model_probability:
                optimal_kelly = kelly_fraction(bet.model_probability, bet.odds)
                actual_stake_pct = bet.stake / self.starting_bankroll  # Simplified
                kelly_deviation = abs(actual_stake_pct - optimal_kelly)

                kelly_analysis.append({
                    'optimal_kelly': optimal_kelly,
                    'actual_stake_pct': actual_stake_pct,
                    'deviation': kelly_deviation,
                    'outcome': bet.outcome
                })

        if not kelly_analysis:
            return {"error": "No model probabilities available for Kelly analysis"}

        avg_deviation = np.mean([k['deviation'] for k in kelly_analysis])
        over_kelly_count = len([k for k in kelly_analysis if k['actual_stake_pct'] > k['optimal_kelly']])

        return {
            "average_kelly_deviation": round(avg_deviation, 4),
            "over_kelly_percentage": round((over_kelly_count / len(kelly_analysis)) * 100, 2),
            "kelly_discipline_score": max(0, 100 - (avg_deviation * 1000))  # Arbitrary scoring
        }

    def _calculate_streaks(self, bets: List[Bet]) -> Tuple[int, int]:
        """Calculate longest winning and losing streaks"""
        if not bets:
            return 0, 0

        max_win_streak = 0
        max_loss_streak = 0
        current_win_streak = 0
        current_loss_streak = 0

        for bet in bets:
            if bet.outcome:
                current_win_streak += 1
                current_loss_streak = 0
                max_win_streak = max(max_win_streak, current_win_streak)
            else:
                current_loss_streak += 1
                current_win_streak = 0
                max_loss_streak = max(max_loss_streak, current_loss_streak)

        return max_win_streak, max_loss_streak

    def _get_strategy_breakdown(self, bets: List[Bet]) -> Dict:
        """Get performance breakdown by strategy"""
        strategy_stats = {}

        for bet in bets:
            if bet.strategy not in strategy_stats:
                strategy_stats[bet.strategy] = {
                    'bets': [],
                    'total_stake': 0,
                    'total_profit': 0,
                    'wins': 0
                }

            strategy_stats[bet.strategy]['bets'].append(bet)
            strategy_stats[bet.strategy]['total_stake'] += bet.stake
            strategy_stats[bet.strategy]['total_profit'] += bet.profit
            if bet.outcome:
                strategy_stats[bet.strategy]['wins'] += 1

        # Calculate metrics for each strategy
        for strategy, stats in strategy_stats.items():
            total_bets = len(stats['bets'])
            win_rate = stats['wins'] / total_bets if total_bets > 0 else 0
            roi = (stats['total_profit'] / stats['total_stake']) * 100 if stats['total_stake'] > 0 else 0

            strategy_stats[strategy] = {
                'total_bets': total_bets,
                'win_rate': round(win_rate * 100, 2),
                'roi_percent': round(roi, 2),
                'total_profit': round(stats['total_profit'], 2)
            }

        return strategy_stats

    def _get_monthly_breakdown(self, bets: List[Bet]) -> Dict:
        """Get performance breakdown by month"""
        monthly_stats = {}

        for bet in bets:
            month_key = bet.timestamp.strftime('%Y-%m')

            if month_key not in monthly_stats:
                monthly_stats[month_key] = {
                    'bets': 0,
                    'stake': 0,
                    'profit': 0,
                    'wins': 0
                }

            monthly_stats[month_key]['bets'] += 1
            monthly_stats[month_key]['stake'] += bet.stake
            monthly_stats[month_key]['profit'] += bet.profit
            if bet.outcome:
                monthly_stats[month_key]['wins'] += 1

        # Calculate metrics
        for month, stats in monthly_stats.items():
            win_rate = stats['wins'] / stats['bets'] if stats['bets'] > 0 else 0
            roi = (stats['profit'] / stats['stake']) * 100 if stats['stake'] > 0 else 0

            monthly_stats[month] = {
                'total_bets': stats['bets'],
                'win_rate': round(win_rate * 100, 2),
                'roi_percent': round(roi, 2),
                'profit': round(stats['profit'], 2)
            }

        return monthly_stats