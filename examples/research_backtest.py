from __future__ import annotations

from options_alpha import CONFIG, run_backtest
from options_alpha.reports.performance import quantstats_returns, trades_to_frame
from options_alpha.utils.synthetic import make_synthetic_minute_data


def main() -> None:
    df = make_synthetic_minute_data(n_minutes=390)
    result = run_backtest(df, CONFIG)
    print(result.stats)
    print(trades_to_frame(result.trades).head())
    print(quantstats_returns(result.trades, CONFIG))


if __name__ == "__main__":
    main()
