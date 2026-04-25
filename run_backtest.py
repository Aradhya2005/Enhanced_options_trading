#!/usr/bin/env python3
"""
Enhanced runner script for the SPY/QQQ Options Scalping Algorithm

Usage:
    python3 run_backtest.py --symbol SPY --days 5
    python3 run_backtest.py --symbol QQQ --data-file your_data.csv
    python3 run_backtest.py --help
"""

import argparse
from pathlib import Path

import pandas as pd
from data_loader import get_current_market_data, load_csv_data, load_live_yahoo_data
from trading_options import Config, add_indicators, make_synthetic_minute_data, print_report, run_backtest
from visualization_dashboard import save_charts_to_html


def load_data_from_csv(file_path: str) -> pd.DataFrame:
    """
    Load market data from CSV file.
    Expected columns: datetime, open, high, low, close, volume
    or: open, high, low, close, volume (with datetime as index)
    """
    df = pd.read_csv(file_path)

    # Try to find datetime column
    datetime_cols = ["datetime", "timestamp", "time", "date"]
    datetime_col = None
    for col in datetime_cols:
        if col in df.columns:
            datetime_col = col
            break

    if datetime_col:
        df["datetime"] = pd.to_datetime(df[datetime_col])
        df = df.set_index("datetime")
        if datetime_col != "datetime":
            df = df.drop(columns=[datetime_col])
    else:
        # Assume index is already datetime
        df.index = pd.to_datetime(df.index)

    # Ensure required columns exist
    required_cols = ["open", "high", "low", "close", "volume"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    return df[required_cols]


def create_config(symbol: str, **kwargs) -> Config:
    """Create a configuration object with optional overrides."""
    config = Config()
    config.symbol = symbol.upper()

    # Apply any overrides
    for key, value in kwargs.items():
        if hasattr(config, key) and value is not None:
            setattr(config, key, value)

    return config


def main():
    parser = argparse.ArgumentParser(description="Run SPY/QQQ Options Scalping Backtest")

    # Data source options
    data_group = parser.add_mutually_exclusive_group()
    data_group.add_argument("--data-file", type=str, help="CSV file with OHLCV data")
    data_group.add_argument("--days", type=int, default=1, help="Days of synthetic data to generate (default: 1)")

    # Strategy parameters
    parser.add_argument(
        "--symbol", type=str, choices=["SPY", "QQQ"], default="SPY", help="Symbol to trade (default: SPY)"
    )
    parser.add_argument("--contracts", type=int, help="Number of contracts per trade")
    parser.add_argument("--option-delta", type=float, help="Target option delta (e.g., 0.35)")
    parser.add_argument("--stop-pct", type=float, help="Stop loss percentage (e.g., 0.003 for 0.3 percent)")
    parser.add_argument("--tp-pct", type=float, help="Take profit percentage (e.g., 0.002 for 0.2 percent)")
    parser.add_argument("--max-trades-per-day", type=int, help="Maximum trades per day")
    parser.add_argument("--time-stop-min", type=int, help="Time stop in minutes")

    # Output options
    parser.add_argument("--output", type=str, help="Save results to CSV file")
    parser.add_argument("--verbose", action="store_true", help="Show detailed trade information")
    parser.add_argument("--charts", action="store_true", help="Generate interactive HTML charts")
    parser.add_argument("--live-data", action="store_true", help="Use live data instead of synthetic/file data")

    args = parser.parse_args()

    # Load data
    if args.live_data:
        print(f"Loading live data for {args.symbol}...")
        try:
            bars_needed = args.days * 390 if args.days > 1 else 200
            df = load_live_yahoo_data(args.symbol, bars=bars_needed)
            print(f"Loaded {len(df)} live bars from {df.index[0]} to {df.index[-1]}")

            # Show current market status
            market_data = get_current_market_data(args.symbol)
            if market_data:
                print(f"Current {args.symbol} price: ${market_data.get('current_price', 'N/A'):.2f}")
                print(f"Change: {market_data.get('change_percent', 0):+.2f}%")
        except Exception as e:
            print(f"Error loading live data: {e}")
            print("Falling back to synthetic data...")
            args.live_data = False

    if args.data_file and not args.live_data:
        if not Path(args.data_file).exists():
            print(f"Error: Data file '{args.data_file}' not found")
            return
        print(f"Loading data from {args.data_file}...")
        df = load_csv_data(args.data_file)
        print(f"Loaded {len(df)} bars from {df.index[0]} to {df.index[-1]}")
    elif not args.live_data:
        print(f"Generating {args.days} day(s) of synthetic data for {args.symbol}...")
        minutes_per_day = 390  # 6.5 hours * 60 minutes
        n_minutes = args.days * minutes_per_day
        start_price = 500.0 if args.symbol == "SPY" else 400.0
        df = make_synthetic_minute_data(n_minutes=n_minutes, start_price=start_price)
        print(f"Generated {len(df)} bars from {df.index[0]} to {df.index[-1]}")

    # Create configuration
    config_overrides = {
        "contracts": args.contracts,
        "option_delta": args.option_delta,
        "stop_pct": args.stop_pct,
        "tp_pct": args.tp_pct,
        "max_trades_per_day": args.max_trades_per_day,
        "time_stop_min": args.time_stop_min,
    }
    config = create_config(args.symbol, **config_overrides)

    print(f"\nRunning backtest for {config.symbol}...")
    print(
        f"Config: {config.contracts} contracts, {config.option_delta:.2f} delta, "
        f"{config.stop_pct*100:.2f}% stop, {config.tp_pct*100:.2f}% TP"
    )

    # Run backtest
    trades, stats = run_backtest(df, config)

    # Print results
    print_report(trades, stats)

    if args.verbose and trades:
        print(f"\nAll {len(trades)} trades:")
        for i, t in enumerate(trades, 1):
            print(
                f"{i:2d}. {t.entry_ts} {t.side:5s} -> {t.exit_ts} "
                f"[{t.reason:5s}] ret={t.underlying_ret*100:+6.3f}% pnl=${t.option_pnl:+7.2f}"
            )

    # Save results if requested
    if args.output:
        trades_df = pd.DataFrame(
            [
                {
                    "entry_ts": t.entry_ts,
                    "exit_ts": t.exit_ts,
                    "side": t.side,
                    "entry_price": t.entry_price,
                    "exit_price": t.exit_price,
                    "reason": t.reason,
                    "underlying_ret": t.underlying_ret,
                    "option_pnl": t.option_pnl,
                    "actual_delta": t.actual_delta if hasattr(t, "actual_delta") else None,
                    "volatility": t.volatility if hasattr(t, "volatility") else None,
                    "option_type": t.option_type if hasattr(t, "option_type") else None,
                    "strike_price": t.strike_price if hasattr(t, "strike_price") else None,
                }
                for t in trades
            ]
        )
        trades_df.to_csv(args.output, index=False)
        print(f"\nResults saved to {args.output}")

    # Generate interactive charts if requested
    if args.charts:
        print("\n📊 Generating interactive charts...")
        chart_filename = f"{args.symbol.lower()}_analysis_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.html"

        # Add indicators to data for chart
        df_with_indicators = add_indicators(df.copy(), config)

        save_charts_to_html(trades, df_with_indicators, chart_filename)
        print(f"📈 Interactive charts saved to {chart_filename}")
        print(f"💡 Open {chart_filename} in your web browser to view the analysis")


if __name__ == "__main__":
    main()
