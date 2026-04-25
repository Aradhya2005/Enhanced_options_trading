# Options Alpha

Options Alpha is a research and paper-backtesting platform for SPY/QQQ short-dated options. Phase 1 preserves the original VWAP/EMA/volume-spike scalping behavior, but moves it into a modular architecture that can support more serious options research over time.

This project is not a live trading system. It does not submit orders, does not recommend trades, and does not claim profitability.

## Project Vision

The long-term goal is an institutional-style options research engine:

- Clean intraday underlying and options-chain data ingestion.
- Feature pipelines for volatility, trend, flow, time-of-day, and market microstructure.
- Strategy abstractions that make hypotheses testable and comparable.
- Risk controls that are explicit, testable, and separate from signal logic.
- Reporting outputs that integrate with tools such as quantstats.
- A future options mispricing engine built on volatility surfaces, realized/implied volatility spreads, liquidity filters, and transaction-cost-aware simulation.

## Architecture

```text
src/options_alpha/
  data/                 OHLCV loaders and normalization
  features/             indicators and FeatureEngine
  greeks/               Black-Scholes pricing and Greeks
  strategies/           Strategy base class and MomentumScalpStrategy
  contract_selection/   ContractSelector interface and simple ATM selector
  backtesting/          paper simulation and summary stats
  risk/                 daily loss, cooldown, size, and trade-count controls
  reports/              trade frames and quantstats-compatible returns
  dashboard/            placeholder for future research UI
  utils/                synthetic data and shared utilities

tests/                  pytest coverage for Phase 1 behavior
examples/               small runnable research examples
docs/                   design notes and roadmap
```

Legacy scripts such as `trading_options.py` and `run_backtest.py` remain available. `trading_options.py` is now a compatibility layer over the package implementation.

## Phase 1 Strategy

`MomentumScalpStrategy` preserves the original signal model:

- Trend filter: price above/below EMA slow and VWAP.
- Volume confirmation: current volume exceeds a rolling average by a configured multiplier.
- Breakout trigger: close breaks the prior N-bar high or low.
- Session filter: only signals during regular trading hours.

The backtester remains paper-only and uses a simplified short-dated option approximation with Black-Scholes theoretical prices where possible, plus slippage and contract fees.

## Feature Engine

The Phase 1 `FeatureEngine` adds:

- Realized volatility.
- VWAP distance.
- EMA trend strength.
- Volume spike ratio.
- Time-of-day features.
- Rolling return features.

## Risk Controls

`RiskManager` includes:

- Maximum daily loss.
- Maximum trades per day.
- Cooldown after an exit.
- Consecutive loss limit.
- Position size limit.

## Installation

```bash
python -m pip install -e ".[dev]"
```

Core dependencies are declared in `pyproject.toml`: pandas, numpy, scipy, yfinance, py-vollib, scikit-learn, plotly, dash, quantstats, pytest, ruff, and black.

## Usage

Run the legacy synthetic-data demo:

```bash
python trading_options.py
```

Run the package example:

```bash
python examples/research_backtest.py
```

Run tests and quality checks:

```bash
pytest
ruff check .
black --check .
```

## Quantstats Output

Use `options_alpha.reports.performance.quantstats_returns` to produce a daily return series compatible with quantstats:

```python
from options_alpha.reports.performance import quantstats_returns

returns = quantstats_returns(result.trades, config)
```

`write_quantstats_report` can produce an HTML report when trades exist and quantstats is installed.

## Current Limitations

- No live trading execution or broker integration.
- Simplified contract selection: ATM 0DTE placeholder only.
- Simplified option P&L model and limited transaction cost modeling.
- No bid/ask spread, queue position, market impact, assignment, exercise, or halt modeling.
- No robust options-chain history or volatility surface data yet.
- Synthetic data examples are for software validation only, not market inference.
- No profitability claims; all outputs are research artifacts.

## Roadmap Toward an Options Mispricing Engine

1. Add historical options-chain ingestion with bid/ask, open interest, volume, Greeks, and implied volatility.
2. Build implied volatility surface and skew features by tenor, delta, and moneyness.
3. Compare implied volatility to realized volatility and intraday realized-vol forecasts.
4. Add liquidity and execution filters before any strategy sees a contract.
5. Expand backtesting to model spreads, fills, bid/ask crossing, slippage, and fees more realistically.
6. Add walk-forward evaluation, purged cross-validation, and regime analysis.
7. Build dashboards for experiment tracking, factor diagnostics, and risk review.

## Disclaimer

This repository is for educational research and paper trading only. It is not financial advice, not investment advice, and not a recommendation to buy or sell securities or derivatives. Options trading involves substantial risk, including the risk of total loss. Backtests and simulations do not guarantee future results.
