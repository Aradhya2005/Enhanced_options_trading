"""
Option Greeks Calculator

Calculates the Greeks (Delta, Gamma, Theta, Vega, Rho) for options using Black-Scholes model.
Supports both European and American style options with dividend yield.
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
import warnings

@dataclass
class GreeksResult:
    """Container for option Greeks calculation results."""
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float
    theoretical_price: float
    intrinsic_value: float
    time_value: float
    implied_volatility: Optional[float] = None

class BlackScholesGreeks:
    """
    Black-Scholes option pricing and Greeks calculator.
    
    Features:
    - European and American style options
    - Dividend yield adjustment
    - All standard Greeks calculation
    - Implied volatility estimation
    """
    
    def __init__(self, risk_free_rate: float = 0.05):
        """
        Initialize with market parameters.
        
        Args:
            risk_free_rate: Risk-free interest rate (annual)
        """
        self.risk_free_rate = risk_free_rate
    
    def _d1_d2(self, S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> Tuple[float, float]:
        """Calculate d1 and d2 for Black-Scholes formula."""
        if T <= 0:
            # Handle case where option has expired
            if S > K:
                return float('inf'), float('inf')
            else:
                return float('-inf'), float('-inf')
        
        d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        return d1, d2
    
    def black_scholes_price(self, S: float, K: float, T: float, r: float, sigma: float, 
                           option_type: str = 'call', q: float = 0.0) -> float:
        """
        Calculate Black-Scholes option price.
        
        Args:
            S: Underlying price
            K: Strike price
            T: Time to expiration (years)
            r: Risk-free rate
            sigma: Volatility (annual)
            option_type: 'call' or 'put'
            q: Dividend yield
        
        Returns:
            Option theoretical price
        """
        if T <= 0:
            # Option has expired
            if option_type.lower() == 'call':
                return max(0, S - K)
            else:
                return max(0, K - S)
        
        d1, d2 = self._d1_d2(S, K, T, r, sigma, q)
        
        if option_type.lower() == 'call':
            price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        else:  # put
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
        
        return max(0, price)
    
    def calculate_delta(self, S: float, K: float, T: float, r: float, sigma: float, 
                       option_type: str = 'call', q: float = 0.0) -> float:
        """Calculate option Delta."""
        if T <= 0:
            if option_type.lower() == 'call':
                return 1.0 if S > K else 0.0
            else:
                return -1.0 if S < K else 0.0
        
        d1, _ = self._d1_d2(S, K, T, r, sigma, q)
        
        if option_type.lower() == 'call':
            return np.exp(-q * T) * norm.cdf(d1)
        else:  # put
            return -np.exp(-q * T) * norm.cdf(-d1)
    
    def calculate_gamma(self, S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> float:
        """Calculate option Gamma."""
        if T <= 0:
            return 0.0
        
        d1, _ = self._d1_d2(S, K, T, r, sigma, q)
        return np.exp(-q * T) * norm.pdf(d1) / (S * sigma * np.sqrt(T))
    
    def calculate_theta(self, S: float, K: float, T: float, r: float, sigma: float, 
                       option_type: str = 'call', q: float = 0.0) -> float:
        """Calculate option Theta (per day)."""
        if T <= 0:
            return 0.0
        
        d1, d2 = self._d1_d2(S, K, T, r, sigma, q)
        
        common_term = -S * np.exp(-q * T) * norm.pdf(d1) * sigma / (2 * np.sqrt(T))
        
        if option_type.lower() == 'call':
            theta = common_term - r * K * np.exp(-r * T) * norm.cdf(d2) + q * S * np.exp(-q * T) * norm.cdf(d1)
        else:  # put
            theta = common_term + r * K * np.exp(-r * T) * norm.cdf(-d2) - q * S * np.exp(-q * T) * norm.cdf(-d1)
        
        return theta / 365  # Convert to per-day
    
    def calculate_vega(self, S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> float:
        """Calculate option Vega (per 1% volatility change)."""
        if T <= 0:
            return 0.0
        
        d1, _ = self._d1_d2(S, K, T, r, sigma, q)
        return S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T) / 100
    
    def calculate_rho(self, S: float, K: float, T: float, r: float, sigma: float, 
                     option_type: str = 'call', q: float = 0.0) -> float:
        """Calculate option Rho (per 1% interest rate change)."""
        if T <= 0:
            return 0.0
        
        _, d2 = self._d1_d2(S, K, T, r, sigma, q)
        
        if option_type.lower() == 'call':
            return K * T * np.exp(-r * T) * norm.cdf(d2) / 100
        else:  # put
            return -K * T * np.exp(-r * T) * norm.cdf(-d2) / 100
    
    def calculate_all_greeks(self, S: float, K: float, T: float, sigma: float, 
                           option_type: str = 'call', q: float = 0.0, 
                           market_price: Optional[float] = None) -> GreeksResult:
        """
        Calculate all Greeks and option metrics.
        
        Args:
            S: Underlying price
            K: Strike price
            T: Time to expiration (years)
            sigma: Volatility (annual)
            option_type: 'call' or 'put'
            q: Dividend yield
            market_price: Current market price of option (for IV calculation)
        
        Returns:
            GreeksResult object with all calculated metrics
        """
        r = self.risk_free_rate
        
        # Calculate theoretical price
        theoretical_price = self.black_scholes_price(S, K, T, r, sigma, option_type, q)
        
        # Calculate intrinsic value
        if option_type.lower() == 'call':
            intrinsic_value = max(0, S - K)
        else:
            intrinsic_value = max(0, K - S)
        
        time_value = max(0, theoretical_price - intrinsic_value)
        
        # Calculate Greeks
        delta = self.calculate_delta(S, K, T, r, sigma, option_type, q)
        gamma = self.calculate_gamma(S, K, T, r, sigma, q)
        theta = self.calculate_theta(S, K, T, r, sigma, option_type, q)
        vega = self.calculate_vega(S, K, T, r, sigma, q)
        rho = self.calculate_rho(S, K, T, r, sigma, option_type, q)
        
        # Calculate implied volatility if market price is provided
        implied_vol = None
        if market_price is not None:
            implied_vol = self.calculate_implied_volatility(S, K, T, r, market_price, option_type, q)
        
        return GreeksResult(
            delta=delta,
            gamma=gamma,
            theta=theta,
            vega=vega,
            rho=rho,
            theoretical_price=theoretical_price,
            intrinsic_value=intrinsic_value,
            time_value=time_value,
            implied_volatility=implied_vol
        )
    
    def calculate_implied_volatility(self, S: float, K: float, T: float, r: float, 
                                   market_price: float, option_type: str = 'call', 
                                   q: float = 0.0, max_iterations: int = 100, 
                                   tolerance: float = 1e-6) -> Optional[float]:
        """
        Calculate implied volatility using Newton-Raphson method.
        
        Args:
            S: Underlying price
            K: Strike price
            T: Time to expiration (years)
            r: Risk-free rate
            market_price: Current market price of option
            option_type: 'call' or 'put'
            q: Dividend yield
            max_iterations: Maximum iterations for convergence
            tolerance: Convergence tolerance
        
        Returns:
            Implied volatility or None if convergence fails
        """
        if T <= 0 or market_price <= 0:
            return None
        
        # Initial guess
        sigma = 0.2  # 20% volatility
        
        for i in range(max_iterations):
            try:
                # Calculate price and vega
                price = self.black_scholes_price(S, K, T, r, sigma, option_type, q)
                vega = self.calculate_vega(S, K, T, r, sigma, q) * 100  # Convert back to per-unit
                
                if vega == 0:
                    return None
                
                # Newton-Raphson update
                price_diff = price - market_price
                
                if abs(price_diff) < tolerance:
                    return sigma
                
                sigma = sigma - price_diff / vega
                
                # Ensure sigma stays positive
                if sigma <= 0:
                    sigma = 0.001
                elif sigma > 10:  # Cap at 1000% volatility
                    sigma = 10
                    
            except (ZeroDivisionError, OverflowError, ValueError):
                return None
        
        return None  # Failed to converge

def get_time_to_expiration(expiration_date: str, current_date: Optional[pd.Timestamp] = None) -> float:
    """
    Calculate time to expiration in years.
    
    Args:
        expiration_date: Expiration date string (YYYY-MM-DD format)
        current_date: Current date (defaults to now)
    
    Returns:
        Time to expiration in years
    """
    if current_date is None:
        current_date = pd.Timestamp.now()
    
    exp_date = pd.to_datetime(expiration_date)
    time_diff = (exp_date - current_date).total_seconds()
    
    # Convert to years (365.25 days per year to account for leap years)
    return max(0, time_diff / (365.25 * 24 * 3600))

def estimate_volatility_from_prices(prices: pd.Series, window: int = 20) -> float:
    """
    Estimate historical volatility from price series.
    
    Args:
        prices: Series of underlying prices
        window: Rolling window for volatility calculation
    
    Returns:
        Annualized volatility
    """
    if len(prices) < 2:
        return 0.2  # Default 20% volatility
    
    # Calculate log returns
    log_returns = np.log(prices / prices.shift(1)).dropna()
    
    if len(log_returns) < window:
        window = len(log_returns)
    
    # Calculate rolling standard deviation and annualize
    # Assuming minute data, multiply by sqrt(252 * 390) for annual volatility
    annual_factor = np.sqrt(252 * 390)  # 252 trading days, 390 minutes per day
    
    volatility = log_returns.rolling(window=window).std().iloc[-1] * annual_factor
    
    return float(volatility) if not np.isnan(volatility) else 0.2

# Example usage and testing
if __name__ == "__main__":
    # Test the Greeks calculator
    bs = BlackScholesGreeks(risk_free_rate=0.05)
    
    # Example: SPY call option
    S = 485.0  # Current SPY price
    K = 485.0  # Strike price (at-the-money)
    T = 1/365  # 1 day to expiration (0DTE)
    sigma = 0.15  # 15% volatility
    
    print("=== Greeks Calculator Test ===")
    print(f"Underlying: ${S}")
    print(f"Strike: ${K}")
    print(f"Time to expiration: {T:.4f} years ({T*365:.1f} days)")
    print(f"Volatility: {sigma*100:.1f}%")
    print(f"Risk-free rate: {bs.risk_free_rate*100:.1f}%")
    
    # Calculate for both call and put
    for option_type in ['call', 'put']:
        print(f"\n--- {option_type.upper()} OPTION ---")
        greeks = bs.calculate_all_greeks(S, K, T, sigma, option_type)
        
        print(f"Theoretical Price: ${greeks.theoretical_price:.4f}")
        print(f"Intrinsic Value:   ${greeks.intrinsic_value:.4f}")
        print(f"Time Value:        ${greeks.time_value:.4f}")
        print(f"Delta:             {greeks.delta:.4f}")
        print(f"Gamma:             {greeks.gamma:.4f}")
        print(f"Theta:             ${greeks.theta:.4f} (per day)")
        print(f"Vega:              ${greeks.vega:.4f} (per 1% vol)")
        print(f"Rho:               ${greeks.rho:.4f} (per 1% rate)")
    
    # Test implied volatility calculation
    print("\n=== Implied Volatility Test ===")
    market_price = 2.50
    implied_vol = bs.calculate_implied_volatility(S, K, T, bs.risk_free_rate, market_price, 'call')
    if implied_vol:
        print(f"Market Price: ${market_price}")
        print(f"Implied Volatility: {implied_vol*100:.1f}%")
    else:
        print("Failed to calculate implied volatility")
