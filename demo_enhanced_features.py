#!/usr/bin/env python3
"""
Demo script to showcase the enhanced options trading system features.

This script demonstrates:
- Greeks calculation
- Live data integration
- Enhanced backtesting with visualization
- Interactive chart generation
"""

import pandas as pd
import numpy as np
from datetime import datetime

def demo_greeks_calculation():
    """Demonstrate the Greeks calculation capabilities."""
    print("🧮 GREEKS CALCULATION DEMO")
    print("=" * 50)
    
    from greeks_calculator import BlackScholesGreeks, estimate_volatility_from_prices
    
    # Initialize calculator
    bs = BlackScholesGreeks(risk_free_rate=0.05)
    
    # Example: SPY at $485 with 1 day to expiration
    S = 485.0  # Current stock price
    K = 485.0  # Strike price (ATM)
    T = 1/365  # 1 day to expiration (0DTE)
    sigma = 0.15  # 15% implied volatility
    
    print(f"Stock Price: ${S:.2f}")
    print(f"Strike Price: ${K:.2f}")
    print(f"Time to Expiration: {T*365:.1f} days")
    print(f"Implied Volatility: {sigma*100:.1f}%")
    print(f"Risk-free Rate: {bs.risk_free_rate*100:.1f}%")
    print()
    
    # Calculate Greeks for both calls and puts
    for option_type in ['call', 'put']:
        print(f"{option_type.upper()} OPTION:")
        print("-" * 20)
        
        greeks = bs.calculate_all_greeks(S, K, T, sigma, option_type)
        
        print(f"Theoretical Price: ${greeks.theoretical_price:.4f}")
        print(f"Intrinsic Value:   ${greeks.intrinsic_value:.4f}")
        print(f"Time Value:        ${greeks.time_value:.4f}")
        print(f"Delta:             {greeks.delta:.4f}")
        print(f"Gamma:             {greeks.gamma:.6f}")
        print(f"Theta:             ${greeks.theta:.4f} per day")
        print(f"Vega:              ${greeks.vega:.4f} per 1% vol")
        print(f"Rho:               ${greeks.rho:.4f} per 1% rate")
        print()
    
    # Test implied volatility calculation
    market_price = 2.50
    implied_vol = bs.calculate_implied_volatility(S, K, T, bs.risk_free_rate, market_price, 'call')
    if implied_vol:
        print(f"IMPLIED VOLATILITY:")
        print(f"Market Price: ${market_price:.2f}")
        print(f"Implied Vol:  {implied_vol*100:.1f}%")
    print()

def demo_live_data():
    """Demonstrate live data capabilities."""
    print("📡 LIVE DATA DEMO")
    print("=" * 50)
    
    from data_loader import get_current_market_data, is_market_open, load_live_yahoo_data
    
    # Check market status
    market_open = is_market_open()
    print(f"Market Status: {'🟢 OPEN' if market_open else '🔴 CLOSED'}")
    print()
    
    # Get current market data for SPY
    symbols = ['SPY', 'QQQ']
    for symbol in symbols:
        try:
            print(f"{symbol} Current Data:")
            market_data = get_current_market_data(symbol)
            
            if market_data:
                print(f"  Price: ${market_data.get('current_price', 'N/A'):.2f}")
                print(f"  Change: {market_data.get('change_percent', 0):+.2f}%")
                print(f"  Volume: {market_data.get('volume', 'N/A'):,}")
                print(f"  High: ${market_data.get('high', 'N/A'):.2f}")
                print(f"  Low: ${market_data.get('low', 'N/A'):.2f}")
            else:
                print("  No data available")
            print()
        except Exception as e:
            print(f"  Error: {e}")
            print()
    
    # Load recent minute data
    try:
        print("Loading recent minute data for SPY...")
        df = load_live_yahoo_data('SPY', bars=50)
        print(f"✓ Loaded {len(df)} bars")
        print(f"  Latest price: ${df['close'].iloc[-1]:.2f}")
        print(f"  Price range: ${df['low'].min():.2f} - ${df['high'].max():.2f}")
        print(f"  Avg volume: {df['volume'].mean():,.0f}")
        print()
    except Exception as e:
        print(f"✗ Error loading data: {e}")
        print()

def demo_enhanced_backtesting():
    """Demonstrate enhanced backtesting with Greeks and visualization."""
    print("📈 ENHANCED BACKTESTING DEMO")
    print("=" * 50)
    
    from trading_options import run_backtest, CONFIG, make_synthetic_minute_data
    from visualization_dashboard import save_charts_to_html
    
    # Generate synthetic data
    print("Generating synthetic market data...")
    df = make_synthetic_minute_data(n_minutes=200, start_price=485.0)
    print(f"✓ Generated {len(df)} minute bars")
    print()
    
    # Run backtest with enhanced features
    print("Running enhanced backtest...")
    trades, stats = run_backtest(df, CONFIG)
    
    print(f"✓ Completed backtest with {len(trades)} trades")
    print()
    
    # Show enhanced trade information with Greeks
    if trades:
        print("Sample trades with Greeks:")
        for i, trade in enumerate(trades[:3], 1):
            print(f"Trade {i}:")
            print(f"  Entry: {trade.entry_ts.strftime('%H:%M:%S')} at ${trade.entry_price:.2f}")
            print(f"  Exit:  {trade.exit_ts.strftime('%H:%M:%S')} at ${trade.exit_price:.2f}")
            print(f"  Side:  {trade.side.upper()}")
            print(f"  P&L:   ${trade.option_pnl:.2f}")
            
            if hasattr(trade, 'actual_delta') and trade.actual_delta:
                print(f"  Delta: {trade.actual_delta:.3f}")
            if hasattr(trade, 'volatility') and trade.volatility:
                print(f"  Vol:   {trade.volatility*100:.1f}%")
            
            if hasattr(trade, 'entry_greeks') and trade.entry_greeks:
                greeks = trade.entry_greeks
                print(f"  Entry Greeks: δ={greeks.delta:.3f}, γ={greeks.gamma:.4f}, θ=${greeks.theta:.2f}")
            print()
    
    # Generate visualization
    print("Generating interactive charts...")
    try:
        save_charts_to_html(trades, df, "demo_analysis.html")
        print("✓ Charts saved to demo_analysis.html")
        print("💡 Open demo_analysis.html in your browser to view the interactive analysis")
    except Exception as e:
        print(f"✗ Chart generation failed: {e}")
    print()

def demo_interactive_features():
    """Show how to use interactive features."""
    print("🎛️ INTERACTIVE FEATURES")
    print("=" * 50)
    
    print("Available interactive tools:")
    print()
    
    print("1. LIVE TRADING MODE:")
    print("   python trading_options.py live SPY")
    print("   - Real-time market data")
    print("   - Live Greeks calculation")
    print("   - Market status monitoring")
    print()
    
    print("2. INTERACTIVE DASHBOARD:")
    print("   python interactive_dashboard.py")
    print("   - Web-based interface at http://127.0.0.1:8050")
    print("   - Parameter adjustment")
    print("   - Real-time charts")
    print()
    
    print("3. ENHANCED COMMAND LINE:")
    print("   python run_backtest.py --symbol SPY --live-data --charts")
    print("   - Live data integration")
    print("   - Automatic chart generation")
    print("   - Comprehensive analysis")
    print()
    
    print("4. CUSTOM ANALYSIS:")
    print("   python run_backtest.py --symbol QQQ --option-delta 0.4 --charts --verbose")
    print("   - Parameter customization")
    print("   - Detailed output")
    print("   - Interactive visualizations")
    print()

def main():
    """Run all demos."""
    print("🚀 ENHANCED OPTIONS TRADING SYSTEM DEMO")
    print("=" * 60)
    print(f"Demo started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run all demo sections
    demo_greeks_calculation()
    demo_live_data()
    demo_enhanced_backtesting()
    demo_interactive_features()
    
    print("=" * 60)
    print("✅ Demo completed!")
    print()
    print("Next steps:")
    print("1. Try the live trading mode: python trading_options.py live SPY")
    print("2. Launch the dashboard: python interactive_dashboard.py")
    print("3. Generate charts: python run_backtest.py --symbol SPY --charts")
    print()
    print("⚠️  Remember: This is for educational purposes only!")

if __name__ == "__main__":
    main()
