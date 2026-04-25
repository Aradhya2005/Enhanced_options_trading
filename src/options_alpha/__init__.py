"""Options Alpha research platform package."""

from options_alpha.backtesting.engine import BacktestResult, run_backtest
from options_alpha.config import CONFIG, Config
from options_alpha.strategies.momentum_scalp import MomentumScalpStrategy

__all__ = ["CONFIG", "BacktestResult", "Config", "MomentumScalpStrategy", "run_backtest"]
