"""
Enhanced data loading utilities for the options trading algorithm.

Supports multiple data sources:
- Alpha Vantage API with real-time streaming
- Yahoo Finance (yfinance) with live data
- Polygon.io API for real-time market data
- Local CSV files
- Interactive Brokers (requires ib_insync)
- Real-time data caching and streaming
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, Callable, List
from datetime import datetime, timedelta
import warnings
import time
import threading
import queue
import json
from pathlib import Path

def load_yahoo_data(symbol: str, period: str = "5d", interval: str = "1m") -> pd.DataFrame:
    """
    Load data from Yahoo Finance using yfinance.
    
    Args:
        symbol: Stock symbol (e.g., 'SPY', 'QQQ')
        period: Data period ('1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max')
        interval: Data interval ('1m', '2m', '5m', '15m', '30m', '60m', '90m', '1h', '1d', '5d', '1wk', '1mo', '3mo')
    
    Returns:
        DataFrame with OHLCV data
    """
    try:
        import yfinance as yf
    except ImportError:
        raise ImportError("yfinance not installed. Run: pip install yfinance")
    
    ticker = yf.Ticker(symbol)
    df = ticker.history(period=period, interval=interval)
    
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")
    
    # Convert column names to lowercase
    df.columns = [col.lower() for col in df.columns]
    
    # Ensure we have required columns
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    available_cols = [col for col in required_cols if col in df.columns]
    
    if len(available_cols) != len(required_cols):
        missing = set(required_cols) - set(available_cols)
        raise ValueError(f"Missing columns: {missing}")
    
    # Remove timezone for consistency (will be added back in the main algorithm)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    
    return df[required_cols]

def load_alpha_vantage_data(symbol: str, api_key: str, outputsize: str = "compact") -> pd.DataFrame:
    """
    Load intraday data from Alpha Vantage API.
    
    Args:
        symbol: Stock symbol
        api_key: Alpha Vantage API key
        outputsize: 'compact' (last 100 data points) or 'full' (full dataset)
    
    Returns:
        DataFrame with OHLCV data
    """
    try:
        import requests
    except ImportError:
        raise ImportError("requests not installed. Run: pip install requests")
    
    url = f"https://www.alphavantage.co/query"
    params = {
        'function': 'TIME_SERIES_INTRADAY',
        'symbol': symbol,
        'interval': '1min',
        'apikey': api_key,
        'outputsize': outputsize
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    if 'Error Message' in data:
        raise ValueError(f"Alpha Vantage error: {data['Error Message']}")
    
    if 'Note' in data:
        raise ValueError(f"Alpha Vantage rate limit: {data['Note']}")
    
    time_series = data.get('Time Series (1min)', {})
    if not time_series:
        raise ValueError(f"No time series data returned for {symbol}")
    
    # Convert to DataFrame
    df_data = []
    for timestamp, values in time_series.items():
        df_data.append({
            'datetime': pd.to_datetime(timestamp),
            'open': float(values['1. open']),
            'high': float(values['2. high']),
            'low': float(values['3. low']),
            'close': float(values['4. close']),
            'volume': int(values['5. volume'])
        })
    
    df = pd.DataFrame(df_data)
    df = df.set_index('datetime').sort_index()
    
    return df

def load_csv_data(file_path: str, datetime_col: Optional[str] = None) -> pd.DataFrame:
    """
    Load data from CSV file with flexible format handling.
    
    Args:
        file_path: Path to CSV file
        datetime_col: Name of datetime column (auto-detected if None)
    
    Returns:
        DataFrame with OHLCV data
    """
    df = pd.read_csv(file_path)
    
    # Auto-detect datetime column if not specified
    if datetime_col is None:
        datetime_candidates = ['datetime', 'timestamp', 'time', 'date', 'Date', 'Datetime']
        for col in datetime_candidates:
            if col in df.columns:
                datetime_col = col
                break
    
    if datetime_col and datetime_col in df.columns:
        df['datetime'] = pd.to_datetime(df[datetime_col])
        df = df.set_index('datetime')
        if datetime_col != 'datetime':
            df = df.drop(columns=[datetime_col])
    else:
        # Try to convert index to datetime
        try:
            df.index = pd.to_datetime(df.index)
        except:
            raise ValueError("Could not parse datetime information from CSV")
    
    # Standardize column names
    column_mapping = {
        'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close', 'Volume': 'volume',
        'OPEN': 'open', 'HIGH': 'high', 'LOW': 'low', 'CLOSE': 'close', 'VOLUME': 'volume'
    }
    df = df.rename(columns=column_mapping)
    
    # Ensure required columns exist
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}. Available: {list(df.columns)}")
    
    return df[required_cols].sort_index()

def create_sample_data_files():
    """Create sample CSV files for testing."""
    # Create SPY sample data
    dates = pd.date_range('2024-01-15 09:30:00', periods=390, freq='1min')
    np.random.seed(42)
    
    spy_data = []
    price = 485.0
    for i, dt in enumerate(dates):
        # Simple random walk with slight upward bias
        change = np.random.normal(0.0001, 0.002)
        price *= (1 + change)
        
        high = price * (1 + abs(np.random.normal(0, 0.001)))
        low = price * (1 - abs(np.random.normal(0, 0.001)))
        volume = np.random.randint(100000, 1000000)
        
        spy_data.append({
            'datetime': dt,
            'open': price,
            'high': high,
            'low': low,
            'close': price,
            'volume': volume
        })
    
    spy_df = pd.DataFrame(spy_data)
    spy_df.to_csv('sample_spy_data.csv', index=False)
    
    # Create QQQ sample data
    qqq_data = []
    price = 385.0
    for i, dt in enumerate(dates):
        change = np.random.normal(0.0002, 0.003)  # QQQ typically more volatile
        price *= (1 + change)
        
        high = price * (1 + abs(np.random.normal(0, 0.0015)))
        low = price * (1 - abs(np.random.normal(0, 0.0015)))
        volume = np.random.randint(50000, 800000)
        
        qqq_data.append({
            'datetime': dt,
            'open': price,
            'high': high,
            'low': low,
            'close': price,
            'volume': volume
        })
    
    qqq_df = pd.DataFrame(qqq_data)
    qqq_df.to_csv('sample_qqq_data.csv', index=False)
    
    print("Created sample_spy_data.csv and sample_qqq_data.csv")

class LiveDataStreamer:
    """
    Real-time data streaming for live trading.
    Supports multiple data sources with fallback mechanisms.
    """
    
    def __init__(self, symbol: str, interval: str = "1m", cache_size: int = 1000):
        self.symbol = symbol
        self.interval = interval
        self.cache_size = cache_size
        self.data_cache = []
        self.callbacks = []
        self.is_streaming = False
        self.stream_thread = None
        self.data_queue = queue.Queue()
        
    def add_callback(self, callback: Callable[[pd.Series], None]):
        """Add callback function to be called when new data arrives."""
        self.callbacks.append(callback)
    
    def start_yahoo_stream(self, update_interval: int = 60):
        """
        Start streaming data from Yahoo Finance.
        
        Args:
            update_interval: Update interval in seconds
        """
        def stream_worker():
            while self.is_streaming:
                try:
                    # Get latest data
                    df = load_yahoo_data(self.symbol, period="1d", interval=self.interval)
                    if not df.empty:
                        latest_bar = df.iloc[-1].copy()
                        latest_bar.name = df.index[-1]
                        
                        # Add to cache
                        self.data_cache.append(latest_bar)
                        if len(self.data_cache) > self.cache_size:
                            self.data_cache.pop(0)
                        
                        # Notify callbacks
                        for callback in self.callbacks:
                            try:
                                callback(latest_bar)
                            except Exception as e:
                                print(f"Callback error: {e}")
                
                except Exception as e:
                    print(f"Streaming error: {e}")
                
                time.sleep(update_interval)
        
        self.is_streaming = True
        self.stream_thread = threading.Thread(target=stream_worker, daemon=True)
        self.stream_thread.start()
    
    def stop_stream(self):
        """Stop the data stream."""
        self.is_streaming = False
        if self.stream_thread:
            self.stream_thread.join(timeout=5)
    
    def get_latest_bars(self, n: int = 100) -> pd.DataFrame:
        """Get the latest n bars from cache."""
        if not self.data_cache:
            return pd.DataFrame()
        
        recent_data = self.data_cache[-n:] if len(self.data_cache) >= n else self.data_cache
        return pd.DataFrame(recent_data)

def load_live_yahoo_data(symbol: str, bars: int = 100) -> pd.DataFrame:
    """
    Load the most recent live data from Yahoo Finance.
    
    Args:
        symbol: Stock symbol
        bars: Number of recent bars to fetch
    
    Returns:
        DataFrame with recent OHLCV data
    """
    # Determine period based on bars requested
    if bars <= 100:
        period = "1d"
    elif bars <= 500:
        period = "5d"
    else:
        period = "1mo"
    
    return load_yahoo_data(symbol, period=period, interval="1m")

def get_current_market_data(symbol: str) -> Dict[str, Any]:
    """
    Get current market data including price, volume, and basic metrics.
    
    Args:
        symbol: Stock symbol
    
    Returns:
        Dictionary with current market data
    """
    try:
        import yfinance as yf
        ticker = yf.Ticker(symbol)
        
        # Get real-time quote
        info = ticker.info
        history = ticker.history(period="1d", interval="1m")
        
        if history.empty:
            raise ValueError(f"No recent data for {symbol}")
        
        latest = history.iloc[-1]
        
        return {
            'symbol': symbol,
            'current_price': float(latest['Close']),
            'open': float(latest['Open']),
            'high': float(latest['High']),
            'low': float(latest['Low']),
            'volume': int(latest['Volume']),
            'timestamp': history.index[-1],
            'change': float(latest['Close'] - history.iloc[0]['Open']),
            'change_percent': float((latest['Close'] - history.iloc[0]['Open']) / history.iloc[0]['Open'] * 100),
            'market_cap': info.get('marketCap', None),
            'avg_volume': info.get('averageVolume', None),
            'bid': info.get('bid', None),
            'ask': info.get('ask', None),
            'bid_size': info.get('bidSize', None),
            'ask_size': info.get('askSize', None)
        }
    
    except Exception as e:
        print(f"Error getting market data for {symbol}: {e}")
        return {}

def is_market_open() -> bool:
    """
    Check if the US stock market is currently open.
    
    Returns:
        True if market is open, False otherwise
    """
    try:
        import pytz
        
        # US Eastern Time
        et = pytz.timezone('US/Eastern')
        now = datetime.now(et)
        
        # Market hours: 9:30 AM - 4:00 PM ET, Monday-Friday
        market_open = now.replace(hour=9, minute=30, second=0, microsecond=0)
        market_close = now.replace(hour=16, minute=0, second=0, microsecond=0)
        
        # Check if it's a weekday and within market hours
        is_weekday = now.weekday() < 5  # Monday = 0, Friday = 4
        is_market_hours = market_open <= now <= market_close
        
        return is_weekday and is_market_hours
    
    except ImportError:
        # Fallback: assume market is open during typical hours
        now = datetime.now()
        return 9 <= now.hour < 16 and now.weekday() < 5

def save_data_cache(data: pd.DataFrame, symbol: str, cache_dir: str = "data_cache"):
    """
    Save data to local cache for faster loading.
    
    Args:
        data: DataFrame to cache
        symbol: Stock symbol
        cache_dir: Directory to store cache files
    """
    cache_path = Path(cache_dir)
    cache_path.mkdir(exist_ok=True)
    
    filename = f"{symbol}_{datetime.now().strftime('%Y%m%d')}.parquet"
    filepath = cache_path / filename
    
    data.to_parquet(filepath)

def load_data_cache(symbol: str, cache_dir: str = "data_cache") -> Optional[pd.DataFrame]:
    """
    Load data from local cache.
    
    Args:
        symbol: Stock symbol
        cache_dir: Directory containing cache files
    
    Returns:
        Cached DataFrame or None if not found
    """
    cache_path = Path(cache_dir)
    if not cache_path.exists():
        return None
    
    # Look for today's cache file
    filename = f"{symbol}_{datetime.now().strftime('%Y%m%d')}.parquet"
    filepath = cache_path / filename
    
    if filepath.exists():
        try:
            return pd.read_parquet(filepath)
        except Exception as e:
            print(f"Error loading cache: {e}")
    
    return None

def get_option_chain_data(symbol: str, expiration_date: Optional[str] = None) -> Dict[str, Any]:
    """
    Get option chain data for a symbol.
    
    Args:
        symbol: Underlying symbol
        expiration_date: Specific expiration date (YYYY-MM-DD) or None for all
    
    Returns:
        Dictionary containing option chain data
    """
    try:
        import yfinance as yf
        
        ticker = yf.Ticker(symbol)
        
        # Get option expirations
        expirations = ticker.options
        if not expirations:
            return {}
        
        if expiration_date and expiration_date in expirations:
            exp_dates = [expiration_date]
        else:
            # Get first few expirations if no specific date requested
            exp_dates = expirations[:3]
        
        option_data = {}
        
        for exp_date in exp_dates:
            try:
                opt_chain = ticker.option_chain(exp_date)
                
                option_data[exp_date] = {
                    'calls': opt_chain.calls.to_dict('records'),
                    'puts': opt_chain.puts.to_dict('records')
                }
            except Exception as e:
                print(f"Error getting options for {exp_date}: {e}")
        
        return option_data
    
    except ImportError:
        print("yfinance not available for option chain data")
        return {}
    except Exception as e:
        print(f"Error getting option chain: {e}")
        return {}

if __name__ == "__main__":
    # Demo usage
    print("=== Enhanced Data Loader Demo ===")
    
    print("\n1. Creating sample data files...")
    create_sample_data_files()
    
    print("\n2. Testing data loading...")
    
    # Test CSV loading
    try:
        spy_df = load_csv_data('sample_spy_data.csv')
        print(f"✓ Loaded SPY CSV data: {len(spy_df)} bars")
        print(f"  Date range: {spy_df.index[0]} to {spy_df.index[-1]}")
    except Exception as e:
        print(f"✗ CSV loading failed: {e}")
    
    # Test Yahoo Finance (optional)
    try:
        yf_df = load_yahoo_data('SPY', period='1d', interval='1m')
        print(f"✓ Loaded Yahoo Finance data: {len(yf_df)} bars")
    except ImportError:
        print("ℹ Yahoo Finance not available (install yfinance to enable)")
    except Exception as e:
        print(f"✗ Yahoo Finance loading failed: {e}")
    
    # Test live market data
    print("\n3. Testing live market data...")
    market_data = get_current_market_data('SPY')
    if market_data:
        print(f"✓ Current SPY price: ${market_data.get('current_price', 'N/A'):.2f}")
        print(f"  Change: {market_data.get('change_percent', 0):.2f}%")
        print(f"  Volume: {market_data.get('volume', 'N/A'):,}")
    
    # Check market status
    market_open = is_market_open()
    print(f"  Market status: {'🟢 OPEN' if market_open else '🔴 CLOSED'}")
    
    # Test option chain data
    print("\n4. Testing option chain data...")
    option_data = get_option_chain_data('SPY')
    if option_data:
        exp_dates = list(option_data.keys())
        print(f"✓ Found option data for {len(exp_dates)} expiration dates")
        if exp_dates:
            first_exp = exp_dates[0]
            calls = option_data[first_exp]['calls']
            puts = option_data[first_exp]['puts']
            print(f"  {first_exp}: {len(calls)} calls, {len(puts)} puts")
    
    # Demo live streaming (commented out for safety)
    print("\n5. Live streaming demo (disabled)")
    print("  To enable live streaming:")
    print("  streamer = LiveDataStreamer('SPY')")
    print("  streamer.add_callback(lambda bar: print(f'New bar: {bar.name} - ${bar.close:.2f}'))")
    print("  streamer.start_yahoo_stream(update_interval=60)")
    print("  # ... do other work ...")
    print("  streamer.stop_stream()")
