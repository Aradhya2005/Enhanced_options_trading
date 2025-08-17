"""
SPY/QQQ Option Scalping – MVP Algo (Python)

Goal: Minimal, testable strategy focused on 1‑minute scalps using the underlying (SPY/QQQ) for entries/exits
and a simple delta-based approximation to translate underlying P&L to 0DTE options.

This file is self‑contained:
- Strategy logic (VWAP + 9/20 EMA trend filter + 3‑bar break trigger + volume spike)
- Backtester on 1‑minute OHLCV bars (no live data code; you can load your own CSVs)
- Option P&L approximation (delta‑linear) with slippage, fees, time stop, daily loss stop
- Synthetic data generator demo so it runs out-of-the-box

USAGE
-----
1) Replace the synthetic data with your own 1‑minute data (pandas DataFrame) for SPY/QQQ with columns:
   ['open','high','low','close','volume'] and a timezone-aware DateTimeIndex in Eastern Time preferred.
2) Tune CONFIG as desired and run main(). Results print to console.
3) Extend order routing or add a broker adapter later – this is a **research/backtest MVP** only.

DISCLAIMER: This is not financial advice. Trading options is risky. Backtests are not guarantees of future results.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
from greeks_calculator import BlackScholesGreeks, GreeksResult, get_time_to_expiration, estimate_volatility_from_prices
from data_loader import load_live_yahoo_data, get_current_market_data, is_market_open, get_option_chain_data

# =============================
# -------- CONFIG -------------
# =============================
@dataclass
class Config:
    symbol: str = "SPY"            # or "QQQ"
    tz: str = "US/Eastern"
    bar_seconds: int = 60           # 1-minute bars

    # Indicators
    ema_fast: int = 9
    ema_slow: int = 20
    vwap_reset: str = "D"          # daily VWAP reset

    # Entry logic
    trigger_lookback: int = 3       # 3-bar high/low break
    vol_spike_window: int = 5       # spike vs last 5 bars
    vol_spike_mult: float = 1.5     # must be >= 1.5x recent avg

    # Risk / trade management on underlying
    stop_pct: float = 0.30 / 100    # 0.30% stop on underlying
    tp_pct: float = 0.20 / 100      # 0.20% take-profit on underlying
    trail_pct: float = 0.10 / 100   # activate trailing after moving in favor by trail_activate_pct
    trail_activate_pct: float = 0.10 / 100
    time_stop_min: int = 3          # close trade after N minutes if neither TP nor SL hit

    # Session and throttles
    session_start: str = "09:30"
    session_end: str = "16:00"
    max_open_trades: int = 1
    cooloff_min: int = 1            # wait N minutes after a close before next entry

    # Daily risk controls
    max_daily_loss: float = -300.0  # absolute $ across option approximation
    max_trades_per_day: int = 6

    # Option approximation (ODTE focus)
    option_delta: float = 0.35      # target delta for entry (0DTE)
    option_premium: float = 1.50    # assumed entry premium ($/contract)
    option_stop_pct: float = 0.10   # **per-trade option stop = 10% of premium**
    multiplier: int = 100           # options multiplier
    contracts: int = 1              # contracts per trade (fixed size MVP)
    fees_per_contract: float = 0.65 # per‑contract commission/fee # per‑contract commission/fee
    slippage_cents_per_share: float = 0.01 # applied on underlying translation

    # Backtest
    starting_cash: float = 10_000.0

CONFIG = Config()

# =============================
# ----- INDICATORS/UTILS ------
# =============================

def compute_ema(s: pd.Series, window: int) -> pd.Series:
    return s.ewm(span=window, adjust=False).mean()


def compute_vwap(df: pd.DataFrame, by: str = "D") -> pd.Series:
    # VWAP reset by day (or custom)
    gp = df.groupby(pd.Grouper(freq=by))
    
    def calc_vwap(group):
        pv = (group["close"] * group["volume"]).cumsum()
        vv = group["volume"].cumsum()
        return pv / vv
    
    vwap_list = []
    for name, group in gp:
        vwap_group = calc_vwap(group)
        vwap_list.append(vwap_group)
    
    vwap = pd.concat(vwap_list)
    return vwap.sort_index()


def add_indicators(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    out = df.copy()
    out["ema_fast"] = compute_ema(out["close"], cfg.ema_fast)
    out["ema_slow"] = compute_ema(out["close"], cfg.ema_slow)
    out["vwap"] = compute_vwap(out, by=cfg.vwap_reset)
    out["above_trend"] = (out["close"] > out[["ema_slow", "vwap"]].max(axis=1)).astype(int)
    out["below_trend"] = (out["close"] < out[["ema_slow", "vwap"]].min(axis=1)).astype(int)

    out["roll_vol_avg"] = out["volume"].rolling(cfg.vol_spike_window).mean()
    out["vol_spike"] = (out["volume"] > cfg.vol_spike_mult * out["roll_vol_avg"]).astype(int)

    out["hi_N"] = out["high"].rolling(cfg.trigger_lookback).max()
    out["lo_N"] = out["low"].rolling(cfg.trigger_lookback).min()

    # Session filter
    times = out.index.tz_convert(cfg.tz).time if out.index.tz is not None else out.index.time
    out["in_session"] = (
        (times >= pd.to_datetime(cfg.session_start).time()) &
        (times <= pd.to_datetime(cfg.session_end).time())
    ).astype(int)

    return out

# =============================
# -------- STRATEGY -----------
# =============================
@dataclass
class Signal:
    ts: pd.Timestamp
    side: str  # 'long' or 'short'
    trigger_price: float


def generate_signals(df: pd.DataFrame, cfg: Config) -> List[Signal]:
    signals: List[Signal] = []
    prev_close = df["close"].shift(1)

    # Long trigger: trend up + vol spike + break last N-bar high
    long_mask = (
        (df["above_trend"] == 1) & (df["vol_spike"] == 1) & (df["close"] > df["hi_N"].shift(1))
    )
    # Short trigger: trend down + vol spike + break last N-bar low
    short_mask = (
        (df["below_trend"] == 1) & (df["vol_spike"] == 1) & (df["close"] < df["lo_N"].shift(1))
    )

    for ts, is_long, is_short, px in zip(df.index, long_mask, short_mask, df["close"]):
        if not df.at[ts, "in_session"]:
            continue
        if bool(is_long):
            signals.append(Signal(ts=ts, side="long", trigger_price=float(px)))
        elif bool(is_short):
            signals.append(Signal(ts=ts, side="short", trigger_price=float(px)))
    return signals

# =============================
# -------- EXECUTION ----------
# =============================
@dataclass
class Trade:
    entry_ts: pd.Timestamp
    exit_ts: pd.Timestamp
    side: str
    entry_price: float
    exit_price: float
    reason: str
    underlying_ret: float
    option_pnl: float
    # Enhanced with Greeks
    entry_greeks: Optional[GreeksResult] = None
    exit_greeks: Optional[GreeksResult] = None
    actual_delta: Optional[float] = None
    option_type: str = 'call'  # 'call' or 'put'
    strike_price: Optional[float] = None
    expiration_date: Optional[str] = None
    volatility: Optional[float] = None


def simulate_trades(df: pd.DataFrame, signals: List[Signal], cfg: Config) -> List[Trade]:
    trades: List[Trade] = []
    last_exit_ts: Optional[pd.Timestamp] = None

    daily_loss = 0.0
    trades_today = 0
    current_day: Optional[pd.Timestamp] = None
    
    # Initialize Greeks calculator
    bs_calculator = BlackScholesGreeks(risk_free_rate=0.05)  # 5% risk-free rate
    
    # Estimate volatility from price data
    volatility = estimate_volatility_from_prices(df['close'])

    for sig in signals:
        day = sig.ts.tz_convert(cfg.tz).date() if sig.ts.tz is not None else sig.ts.date()
        if current_day != day:
            # reset dailies
            daily_loss = 0.0
            trades_today = 0
            current_day = day

        if trades_today >= cfg.max_trades_per_day:
            continue
        if daily_loss <= cfg.max_daily_loss:
            # already breached; skip further trades
            continue

        if last_exit_ts is not None:
            if (sig.ts - last_exit_ts).total_seconds() < cfg.cooloff_min * 60:
                continue

        # enforce single position at a time
        entry_ts = sig.ts
        entry_px = float(df.at[entry_ts, "close"])  # use close of signal bar as entry

        # Determine option type and strike price
        option_type = 'call' if sig.side == 'long' else 'put'
        strike_price = entry_px  # ATM option
        
        # For 0DTE options, time to expiration is small
        time_to_exp = 1/365  # 1 day default for 0DTE
        
        # Calculate entry Greeks
        entry_greeks = bs_calculator.calculate_all_greeks(
            S=entry_px,
            K=strike_price,
            T=time_to_exp,
            sigma=volatility,
            option_type=option_type
        )
        
        # Use calculated delta or fallback to config delta
        actual_delta = entry_greeks.delta if entry_greeks else cfg.option_delta

        # establish stops/targets (translate 10% option stop to underlying % using actual delta)
        # underlying_stop % ≈ (0.10 * premium) / (delta * underlying_price)
        opt_stop_underlying = (cfg.option_stop_pct * cfg.option_premium) / (abs(actual_delta) * entry_px)
        stop_pct_eff = max(opt_stop_underlying, 0.0001)  # guard against zero/too small
        stop_px = entry_px * (1 - stop_pct_eff) if sig.side == "long" else entry_px * (1 + stop_pct_eff)
        tp_px = entry_px * (1 + cfg.tp_pct) if sig.side == "long" else entry_px * (1 - cfg.tp_pct)

        # walk forward minute by minute
        bars = df.loc[entry_ts:]
        reason = "time"
        exit_ts = entry_ts
        exit_px = entry_px
        highwater = entry_px
        lowwater = entry_px
        activated_trail = False

        for i, (ts, row) in enumerate(bars.iterrows()):
            if i == 0:
                continue  # entry bar already used
            cur_high = float(row["high"]) ; cur_low = float(row["low"]) ; cur_close = float(row["close"])  

            # Activate trailing when move in favor >= trail_activate_pct
            if sig.side == "long":
                move = (cur_high - entry_px) / entry_px
                if (not activated_trail) and (move >= cfg.trail_activate_pct):
                    activated_trail = True
                if activated_trail:
                    highwater = max(highwater, cur_high)
                    trail_stop = highwater * (1 - cfg.trail_pct)
            else:
                move = (entry_px - cur_low) / entry_px
                if (not activated_trail) and (move >= cfg.trail_activate_pct):
                    activated_trail = True
                if activated_trail:
                    lowwater = min(lowwater, cur_low)
                    trail_stop = lowwater * (1 + cfg.trail_pct)

            # Check TP / SL / Trail
            if sig.side == "long":
                if cur_low <= stop_px:
                    exit_ts, exit_px, reason = ts, stop_px, "stop"
                    break
                if cur_high >= tp_px:
                    exit_ts, exit_px, reason = ts, tp_px, "tp"
                    break
                if activated_trail and cur_low <= trail_stop:
                    exit_ts, exit_px, reason = ts, trail_stop, "trail"
                    break
            else:  # short
                if cur_high >= stop_px:
                    exit_ts, exit_px, reason = ts, stop_px, "stop"
                    break
                if cur_low <= tp_px:
                    exit_ts, exit_px, reason = ts, tp_px, "tp"
                    break
                if activated_trail and cur_high >= trail_stop:
                    exit_ts, exit_px, reason = ts, trail_stop, "trail"
                    break

            # Time stop
            if (ts - entry_ts).total_seconds() >= cfg.time_stop_min * 60:
                exit_ts, exit_px, reason = ts, cur_close, "time"
                break

        # If loop ends without break, close at last bar close
        if exit_ts == entry_ts:
            # immediate next bar close
            try:
                next_ts = bars.index[1]
                exit_ts = next_ts
                exit_px = float(df.at[next_ts, "close"])
            except Exception:
                exit_px = entry_px

        # Calculate exit Greeks
        exit_time_to_exp = max(0, time_to_exp - (exit_ts - entry_ts).total_seconds() / (365.25 * 24 * 3600))
        exit_greeks = bs_calculator.calculate_all_greeks(
            S=exit_px,
            K=strike_price,
            T=exit_time_to_exp,
            sigma=volatility,
            option_type=option_type
        ) if exit_time_to_exp > 0 else None

        # Calculate underlying return
        underlying_ret = (exit_px - entry_px) / entry_px if sig.side == "long" else (entry_px - exit_px) / entry_px

        # Enhanced Option P&L calculation using actual Greeks
        # Entry/exit slippage translated from cents/share into $/contract-equivalent
        slippage = cfg.slippage_cents_per_share * cfg.multiplier * cfg.contracts * 2
        fees = cfg.fees_per_contract * cfg.contracts * 2
        
        # More accurate P&L using entry and exit option prices from Greeks
        if entry_greeks and exit_greeks:
            entry_option_price = entry_greeks.theoretical_price
            exit_option_price = exit_greeks.theoretical_price
            gross_change = (exit_option_price - entry_option_price) * cfg.multiplier * cfg.contracts
        else:
            # Fallback to delta-linear approximation
            gross_change = underlying_ret * actual_delta * df.at[entry_ts, "close"] * cfg.multiplier * cfg.contracts
        
        option_pnl = gross_change - slippage - fees

        trades.append(Trade(
            entry_ts=entry_ts, exit_ts=exit_ts, side=sig.side,
            entry_price=entry_px, exit_price=exit_px, reason=reason,
            underlying_ret=float(underlying_ret), option_pnl=float(option_pnl),
            entry_greeks=entry_greeks, exit_greeks=exit_greeks,
            actual_delta=actual_delta, option_type=option_type,
            strike_price=strike_price, volatility=volatility
        ))

        last_exit_ts = exit_ts
        trades_today += 1
        daily_loss += option_pnl

    return trades

# =============================
# ------- EVALUATION ----------
# =============================
@dataclass
class Stats:
    n_trades: int
    win_rate: float
    avg_pnl: float
    total_pnl: float
    median_pnl: float
    avg_underlying_ret_bp: float
    max_drawdown: float


def summarize(trades: List[Trade]) -> Stats:
    if not trades:
        return Stats(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    pnl = np.array([t.option_pnl for t in trades])
    wr = float(np.mean(pnl > 0))
    cum = pnl.cumsum()
    peak = np.maximum.accumulate(cum)
    dd = np.max(peak - cum) if len(cum) > 0 else 0.0
    avg_bp = float(np.mean([t.underlying_ret for t in trades]) * 10_000)
    return Stats(
        n_trades=len(trades),
        win_rate=wr,
        avg_pnl=float(np.mean(pnl)),
        total_pnl=float(np.sum(pnl)),
        median_pnl=float(np.median(pnl)),
        avg_underlying_ret_bp=avg_bp,
        max_drawdown=float(dd),
    )


def print_report(trades: List[Trade], stats: Stats):
    print("\n=== Trade Summary ===")
    print(f"Trades: {stats.n_trades} | Win%: {stats.win_rate:.1%} | Avg PnL: ${stats.avg_pnl:.2f} | Median: ${stats.median_pnl:.2f}")
    print(f"Total PnL: ${stats.total_pnl:.2f} | Max DD: ${stats.max_drawdown:.2f} | Avg Underlying Ret: {stats.avg_underlying_ret_bp:.1f} bp")
    
    if trades:
        # Calculate Greeks statistics
        deltas = [t.actual_delta for t in trades if t.actual_delta is not None]
        entry_vols = [t.volatility for t in trades if t.volatility is not None]
        
        if deltas:
            print(f"\n=== Greeks Summary ===")
            print(f"Avg Delta: {np.mean(deltas):.3f} | Delta Range: {np.min(deltas):.3f} to {np.max(deltas):.3f}")
        
        if entry_vols:
            print(f"Avg Volatility: {np.mean(entry_vols)*100:.1f}% | Vol Range: {np.min(entry_vols)*100:.1f}% to {np.max(entry_vols)*100:.1f}%")
        
        print("\nFirst 5 trades:")
        for t in trades[:5]:
            delta_str = f" δ={t.actual_delta:.3f}" if t.actual_delta else ""
            vol_str = f" σ={t.volatility*100:.1f}%" if t.volatility else ""
            print(f"{t.entry_ts} {t.side:5s} -> {t.exit_ts} [{t.reason}] ret={t.underlying_ret*100:.3f}% pnl=${t.option_pnl:.2f}{delta_str}{vol_str}")
        
        if len(trades) > 5:
            print(f"\n... and {len(trades) - 5} more trades")
            
        # Show Greeks details for profitable vs losing trades
        profitable_trades = [t for t in trades if t.option_pnl > 0]
        losing_trades = [t for t in trades if t.option_pnl <= 0]
        
        if profitable_trades and losing_trades:
            profit_deltas = [t.actual_delta for t in profitable_trades if t.actual_delta is not None]
            loss_deltas = [t.actual_delta for t in losing_trades if t.actual_delta is not None]
            
            if profit_deltas and loss_deltas:
                print(f"\n=== Greeks Analysis ===")
                print(f"Profitable trades avg delta: {np.mean(profit_deltas):.3f}")
                print(f"Losing trades avg delta:     {np.mean(loss_deltas):.3f}")
                print(f"Delta difference:            {np.mean(profit_deltas) - np.mean(loss_deltas):+.3f}")

# =============================
# ---- SYNTHETIC DATA DEMO ----
# =============================

def make_synthetic_minute_data(n_minutes: int = 300, start_price: float = 500.0, seed: int = 42) -> pd.DataFrame:
    """Create a simple 1‑minute OHLCV series with intraday drift and noise for demo purposes."""
    rng = np.random.default_rng(seed)
    dt_index = pd.date_range("2025-01-02 09:30", periods=n_minutes, freq="1min", tz=CONFIG.tz)
    # intraday drift up then down
    drift = np.linspace(0.0002, -0.0002, n_minutes)
    noise = rng.normal(0, 0.0006, n_minutes)
    ret = drift + noise
    close = [start_price]
    for r in ret:
        close.append(close[-1] * (1 + r))
    close = np.array(close[1:])
    high = close * (1 + rng.normal(0.0003, 0.0002, n_minutes).clip(min=-0.0005))
    low = close * (1 - rng.normal(0.0003, 0.0002, n_minutes).clip(min=-0.0005))
    open_ = np.concatenate([[start_price], close[:-1]])
    vol = rng.integers(200_000, 1_000_000, n_minutes)
    df = pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": vol}, index=dt_index)
    return df

# =============================
# ----------- MAIN ------------
# =============================

def run_backtest(df: pd.DataFrame, cfg: Config = CONFIG) -> Tuple[List[Trade], Stats]:
    df = df.copy()
    if df.index.tz is None:
        df.index = df.index.tz_localize(cfg.tz)
    df = add_indicators(df, cfg)
    signals = generate_signals(df, cfg)
    trades = simulate_trades(df, signals, cfg)
    stats = summarize(trades)
    return trades, stats


def run_live_trading(symbol: str = "SPY", config: Config = CONFIG) -> None:
    """
    Run live trading with real-time data.
    
    Args:
        symbol: Symbol to trade (SPY/QQQ)
        config: Trading configuration
    """
    print(f"=== Live Trading Mode: {symbol} ===")
    
    # Check if market is open
    if not is_market_open():
        print("⚠️  Market is currently CLOSED. Live trading disabled.")
        print("📊 Showing current market data instead...")
        
        market_data = get_current_market_data(symbol)
        if market_data:
            print(f"\n{symbol} Current Data:")
            print(f"Price: ${market_data.get('current_price', 'N/A'):.2f}")
            print(f"Change: {market_data.get('change_percent', 0):+.2f}%")
            print(f"Volume: {market_data.get('volume', 'N/A'):,}")
            
        # Get option chain data
        print(f"\n📋 Option Chain Data for {symbol}:")
        option_data = get_option_chain_data(symbol)
        if option_data:
            for exp_date, chains in list(option_data.items())[:2]:  # Show first 2 expirations
                calls = chains['calls']
                puts = chains['puts']
                print(f"  {exp_date}: {len(calls)} calls, {len(puts)} puts")
                
                # Show ATM options
                current_price = market_data.get('current_price', 0)
                if current_price > 0 and calls:
                    atm_calls = [c for c in calls if abs(c.get('strike', 0) - current_price) < 5]
                    if atm_calls:
                        atm_call = atm_calls[0]
                        print(f"    ATM Call ${atm_call.get('strike')}: ${atm_call.get('lastPrice', 'N/A')} (IV: {atm_call.get('impliedVolatility', 'N/A')})")
        
        return
    
    print("🟢 Market is OPEN - Starting live monitoring...")
    
    # Load recent data for indicators
    try:
        df = load_live_yahoo_data(symbol, bars=200)  # Get 200 recent bars
        print(f"📈 Loaded {len(df)} recent bars for {symbol}")
        print(f"   Latest price: ${df['close'].iloc[-1]:.2f}")
        print(f"   Data range: {df.index[0]} to {df.index[-1]}")
        
        # Add indicators
        df = df.copy()
        if df.index.tz is None:
            df.index = df.index.tz_localize(config.tz)
        df = add_indicators(df, config)
        
        # Show current market conditions
        latest = df.iloc[-1]
        print(f"\n📊 Current Market Conditions:")
        print(f"   Price: ${latest['close']:.2f}")
        print(f"   EMA 9: ${latest['ema_fast']:.2f}")
        print(f"   EMA 20: ${latest['ema_slow']:.2f}")
        print(f"   VWAP: ${latest['vwap']:.2f}")
        print(f"   Volume: {latest['volume']:,}")
        print(f"   Trend: {'🔼 BULLISH' if latest['above_trend'] else '🔽 BEARISH'}")
        print(f"   Volume Spike: {'⚡ YES' if latest['vol_spike'] else '📉 NO'}")
        
        # Check for immediate signals
        signals = generate_signals(df.tail(5), config)  # Check last 5 bars
        if signals:
            print(f"\n🚨 RECENT SIGNALS ({len(signals)}):")
            for sig in signals[-3:]:  # Show last 3 signals
                print(f"   {sig.ts}: {sig.side.upper()} at ${sig.trigger_price:.2f}")
        else:
            print("\n📊 No recent signals detected")
        
        # Calculate Greeks for hypothetical ATM options
        bs_calculator = BlackScholesGreeks(risk_free_rate=0.05)
        current_price = latest['close']
        volatility = estimate_volatility_from_prices(df['close'])
        
        print(f"\n🔬 Option Greeks Analysis (ATM, 0DTE):")
        print(f"   Estimated IV: {volatility*100:.1f}%")
        
        for option_type in ['call', 'put']:
            greeks = bs_calculator.calculate_all_greeks(
                S=current_price,
                K=current_price,  # ATM
                T=1/365,  # 0DTE
                sigma=volatility,
                option_type=option_type
            )
            print(f"   {option_type.upper()}: Price=${greeks.theoretical_price:.2f}, "
                  f"Delta={greeks.delta:.3f}, Gamma={greeks.gamma:.4f}, "
                  f"Theta=${greeks.theta:.2f}/day")
        
        print(f"\n⚠️  PAPER TRADING MODE ONLY")
        print(f"   To implement actual trading, integrate with your broker's API")
        print(f"   Current config: {config.contracts} contracts, ${config.starting_cash:,.0f} capital")
        
    except Exception as e:
        print(f"❌ Error in live trading setup: {e}")
        print("📊 Falling back to synthetic data demo...")
        main()

def main():
    """Main function with mode selection."""
    import sys
    
    # Check command line arguments for live mode
    if len(sys.argv) > 1 and sys.argv[1].lower() == 'live':
        symbol = sys.argv[2] if len(sys.argv) > 2 else "SPY"
        run_live_trading(symbol.upper(), CONFIG)
    else:
        # Demo with synthetic data (replace with real 1-min SPY/QQQ data for meaningful results)
        print("=== Backtest Mode (Synthetic Data) ===")
        print("💡 To run live mode: python trading_options.py live SPY")
        df = make_synthetic_minute_data()
        trades, stats = run_backtest(df, CONFIG)
        print_report(trades, stats)

if __name__ == "__main__":
    main()
