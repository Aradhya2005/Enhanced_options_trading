# Enhanced Options Trading System 🚀

A comprehensive Python-based algorithmic trading system for SPY/QQQ options with live data integration, Greeks calculation, and advanced visualization capabilities.

## 🌟 Features

### Core Trading System
- **1-minute scalping strategy** using VWAP and EMA indicators  
- **Volume spike detection** for precise entry signals
- **Advanced risk management** with stop-loss, take-profit, trailing stops, and time stops
- **Real-time Greeks calculation** using Black-Scholes model
- **Enhanced option P&L calculation** with theoretical pricing
- **Live market data integration** with Yahoo Finance APIs

### NEW: Advanced Features
- **Interactive HTML charts** with Plotly for comprehensive analysis
- **Real-time dashboard** with Dash for live monitoring  
- **Greeks analysis** with Delta, Gamma, Theta, Vega, and Rho visualization
- **Performance metrics** including Sharpe ratio, drawdown, and risk analysis
- **Trade-by-trade breakdown** with detailed statistics
- **Live data streaming** with real-time market monitoring

## 📋 Quick Start

### 1. Installation

```bash
# Install all dependencies (including new visualization packages)
pip install -r requirements.txt
```

### 2. Basic Backtesting with Charts

```bash
# Run backtest with synthetic data and generate charts
python run_backtest.py --symbol SPY --days 1 --charts

# Use live market data with visualization
python run_backtest.py --symbol SPY --live-data --charts --verbose
```

### 3. Live Trading Mode (Paper Trading)

```bash
# Start live monitoring with Greeks analysis
python trading_options.py live SPY

# For QQQ
python trading_options.py live QQQ
```

### 4. Interactive Dashboard

```bash
# Launch the web-based dashboard
python interactive_dashboard.py

# Navigate to http://127.0.0.1:8050 in your browser
```

## 🛠️ Advanced Usage Examples

### Complete Analysis with Live Data & Charts

```bash
# Full analysis with live data and interactive charts
python run_backtest.py \
  --symbol SPY \
  --live-data \
  --contracts 1 \
  --option-delta 0.35 \
  --charts \
  --output spy_analysis.csv \
  --verbose
```

### Greeks Analysis & Visualization

```bash
# Generate comprehensive Greeks analysis
python run_backtest.py --symbol QQQ --live-data --charts

# View live Greeks for current market
python trading_options.py live SPY
```

### Parameter Optimization

```bash
# Test different delta values
python run_backtest.py --symbol SPY --option-delta 0.3 --charts --output delta_30.csv
python run_backtest.py --symbol SPY --option-delta 0.4 --charts --output delta_40.csv

# Adjust risk parameters
python run_backtest.py --symbol SPY --stop-pct 0.25 --tp-pct 0.15 --time-stop-min 5 --charts
```

### Using CSV Data

```bash
# Load from CSV file
python3 run_backtest.py --data-file your_data.csv --symbol SPY

# Save results to file
python3 run_backtest.py --data-file sample_spy_data.csv --output results.csv --verbose
```

### Parameter Tuning

```bash
# More conservative settings
python3 run_backtest.py --stop-pct 0.002 --tp-pct 0.001 --max-trades-per-day 3

# More aggressive settings  
python3 run_backtest.py --stop-pct 0.005 --tp-pct 0.003 --contracts 5 --time-stop-min 5
```

## 📊 Configuration

Key parameters in `Config` class:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `symbol` | "SPY" | Trading symbol (SPY/QQQ) |
| `contracts` | 1 | Options contracts per trade |
| `option_delta` | 0.35 | Target option delta |
| `stop_pct` | 0.30% | Stop loss percentage |
| `tp_pct` | 0.20% | Take profit percentage |
| `time_stop_min` | 3 | Time stop in minutes |
| `max_trades_per_day` | 6 | Daily trade limit |
| `max_daily_loss` | -$300 | Daily loss limit |

## 📈 Strategy Logic

### Entry Conditions
1. **Trend Filter**: Price above/below EMA(20) and VWAP
2. **Volume Spike**: Current volume > 1.5x recent average
3. **Breakout**: Price breaks 3-bar high/low
4. **Session**: Within trading hours (9:30 AM - 4:00 PM ET)

### Exit Conditions
- **Take Profit**: 0.20% move in favor (configurable)
- **Stop Loss**: 0.30% move against (configurable) 
- **Trailing Stop**: 0.10% trail after 0.10% favorable move
- **Time Stop**: 3 minutes maximum hold time
- **Daily Limits**: Max 6 trades or -$300 loss per day

## 📁 File Structure

```
├── trading_options.py           # Enhanced strategy engine with Greeks
├── run_backtest.py             # Enhanced CLI with visualization
├── data_loader.py              # Live data integration & streaming
├── greeks_calculator.py        # Black-Scholes Greeks calculator
├── visualization_dashboard.py  # Interactive chart generation
├── interactive_dashboard.py    # Real-time web dashboard
├── requirements.txt            # All dependencies
├── README.md                  # This documentation
├── sample_spy_data.csv        # Sample SPY data
├── sample_qqq_data.csv        # Sample QQQ data
└── spy_results.csv            # Example backtest results
```

## 🧮 NEW: Greeks Calculation

The system now includes comprehensive options Greeks analysis:

```python
from greeks_calculator import BlackScholesGreeks

# Initialize calculator
bs = BlackScholesGreeks(risk_free_rate=0.05)

# Calculate all Greeks
greeks = bs.calculate_all_greeks(
    S=485.0,      # Current stock price
    K=485.0,      # Strike price (ATM)
    T=1/365,      # Time to expiration (1 day for 0DTE)
    sigma=0.15,   # Implied volatility (15%)
    option_type='call'  # 'call' or 'put'
)

# Access individual Greeks
print(f"Delta: {greeks.delta:.4f}")        # Price sensitivity
print(f"Gamma: {greeks.gamma:.4f}")        # Delta sensitivity  
print(f"Theta: {greeks.theta:.4f}")        # Time decay (per day)
print(f"Vega: {greeks.vega:.4f}")          # Vol sensitivity (per 1%)
print(f"Rho: {greeks.rho:.4f}")            # Rate sensitivity (per 1%)
print(f"Theoretical Price: ${greeks.theoretical_price:.2f}")
```

## 📊 NEW: Visualization Features

### 1. Interactive HTML Charts
- **Performance Analysis**: Cumulative P&L, drawdown, Sharpe ratio
- **Greeks Visualization**: Delta vs P&L, Gamma distribution, Theta decay
- **Market Data**: Candlestick charts with indicators and trade markers
- **Risk Metrics**: Rolling volatility, drawdown analysis

### 2. Real-time Dashboard
- **Live Market Data**: Current prices, volume, market status
- **Parameter Adjustment**: Interactive strategy configuration
- **Real-time Greeks**: Live calculation and display
- **Performance Tracking**: Live P&L and risk monitoring

## 💾 Data Sources

### CSV Format
Expected columns: `datetime`, `open`, `high`, `low`, `close`, `volume`

```python
# Example CSV loading
from data_loader import load_csv_data
df = load_csv_data('your_data.csv')
```

### Yahoo Finance (Optional)
```python
# Install: pip install yfinance
from data_loader import load_yahoo_data
df = load_yahoo_data('SPY', period='5d', interval='1m')
```

### Alpha Vantage (Optional)
```python
# Install: pip install requests
from data_loader import load_alpha_vantage_data
df = load_alpha_vantage_data('SPY', api_key='your_key')
```

## 📊 Sample Results

```
=== Trade Summary ===
Trades: 6 | Win%: 66.7% | Avg PnL: $28.04 | Median: $42.32
Total PnL: $168.24 | Max DD: $36.60 | Avg Underlying Ret: 10.1 bp

First 5 trades:
2024-01-15 09:57:00 long  -> 09:58:00 [tp] ret=0.200% pnl=$61.62
2024-01-15 10:39:00 short -> 10:40:00 [tp] ret=0.200% pnl=$61.61
2024-01-15 10:55:00 long  -> 10:56:00 [tp] ret=0.200% pnl=$62.33
```

## 🔧 Customization

### Add New Indicators
```python
def add_indicators(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    # Add your custom indicators here
    df["rsi"] = compute_rsi(df["close"], 14)
    df["bollinger_upper"] = compute_bollinger_bands(df["close"])
    return df
```

### Modify Entry Logic
```python
def generate_signals(df: pd.DataFrame, cfg: Config) -> List[Signal]:
    # Customize signal generation
    long_mask = (
        (df["above_trend"] == 1) & 
        (df["vol_spike"] == 1) & 
        (df["rsi"] < 70) &  # Add RSI filter
        (df["close"] > df["hi_N"].shift(1))
    )
```

## ⚠️ Important Notes

### Risk Management
- This is a **research/backtest MVP only**
- Not connected to live trading
- Backtests are not guarantees of future performance
- Options trading involves significant risk

### Limitations
- Uses simplified delta-linear P&L approximation
- No bid/ask spread modeling
- No options chain analysis
- Synthetic data for demo purposes

### Next Steps for Production
1. Connect to live data feed
2. Implement real options pricing
3. Add order management system
4. Include broker integration
5. Add real-time risk monitoring
6. Implement position sizing models

## 🤝 Contributing

Feel free to fork and enhance:
- Add new indicators
- Improve P&L modeling
- Add more data sources
- Enhance risk management
- Add visualization tools

## 📄 License

This project is released under the **MIT License**. See [LICENSE](LICENSE) for details.

### Key Points:
- ✅ **Free to use, modify, and distribute**
- ✅ **Open source and GitHub-friendly**
- ✅ **Commercial use allowed** (with proper attribution)
- ✅ **Educational and research purposes**

## ⚠️ Important Legal Disclaimers

### 💰 Financial Disclaimer
**This software is for educational and research purposes only.**
- **Not financial advice** - Consult qualified professionals
- **High risk** - Options trading involves substantial risk of loss
- **Paper trading only** - No actual trades executed
- **No guarantees** - Past performance ≠ future results
- **User responsibility** - You are solely responsible for trading decisions

### 📊 Data Usage Notice
- **Yahoo Finance**: Used under their terms for educational purposes
- **Rate limits**: Respect API rate limits and terms of service
- **Accuracy**: Data accuracy and availability not guaranteed
- **Compliance**: Users must comply with data provider terms

### 🔒 No Liability
Authors and contributors are **not liable** for any financial losses, damages, or consequences arising from use of this software.

**USE AT YOUR OWN RISK** ⚠️
