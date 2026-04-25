# Phase 1 Scope

Phase 1 turns the original single-file research script into a modular paper
backtesting platform. It intentionally avoids broker integrations, live order
routing, parameter optimization claims, or profitability claims.

Implemented modules:

- `data`: CSV and Yahoo loaders with OHLCV normalization.
- `features`: VWAP, EMA, volume, realized volatility, time-of-day, and rolling return features.
- `strategies`: `Strategy` base class and `MomentumScalpStrategy`.
- `contract_selection`: simple ATM 0DTE selector interface.
- `backtesting`: paper simulation and summary statistics.
- `risk`: daily loss, trade count, cooldown, consecutive loss, and size gates.
- `reports`: trade frames and quantstats-compatible returns.

Next phases should focus on robust options-chain data, bid/ask and fill
modeling, volatility surface features, and hypothesis-driven mispricing tests.
