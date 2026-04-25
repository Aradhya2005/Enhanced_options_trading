"""Black-Scholes pricing and Greeks for research approximations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import norm


@dataclass(frozen=True)
class GreeksResult:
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
    def __init__(self, risk_free_rate: float = 0.05):
        self.risk_free_rate = risk_free_rate

    def _d1_d2(self, s: float, k: float, t: float, r: float, sigma: float, q: float = 0.0) -> Tuple[float, float]:
        sigma = max(float(sigma), 1e-6)
        if t <= 0:
            value = float("inf") if s > k else float("-inf")
            return value, value
        d1 = (np.log(s / k) + (r - q + 0.5 * sigma**2) * t) / (sigma * np.sqrt(t))
        return d1, d1 - sigma * np.sqrt(t)

    def black_scholes_price(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = "call",
        q: float = 0.0,
    ) -> float:
        if T <= 0:
            return max(0.0, S - K) if option_type.lower() == "call" else max(0.0, K - S)
        d1, d2 = self._d1_d2(S, K, T, r, sigma, q)
        if option_type.lower() == "call":
            price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
        else:
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
        return float(max(0.0, price))

    def calculate_all_greeks(
        self,
        S: float,
        K: float,
        T: float,
        sigma: float,
        option_type: str = "call",
        q: float = 0.0,
        market_price: Optional[float] = None,
    ) -> GreeksResult:
        r = self.risk_free_rate
        d1, d2 = self._d1_d2(S, K, T, r, sigma, q)
        price = self.black_scholes_price(S, K, T, r, sigma, option_type, q)
        call = option_type.lower() == "call"

        if T <= 0:
            delta = 1.0 if call and S > K else -1.0 if (not call and S < K) else 0.0
            gamma = theta = vega = rho = 0.0
        else:
            delta = np.exp(-q * T) * norm.cdf(d1) if call else -np.exp(-q * T) * norm.cdf(-d1)
            gamma = np.exp(-q * T) * norm.pdf(d1) / (S * max(sigma, 1e-6) * np.sqrt(T))
            common_theta = -S * np.exp(-q * T) * norm.pdf(d1) * sigma / (2 * np.sqrt(T))
            if call:
                theta = common_theta - r * K * np.exp(-r * T) * norm.cdf(d2) + q * S * np.exp(-q * T) * norm.cdf(d1)
                rho = K * T * np.exp(-r * T) * norm.cdf(d2) / 100
            else:
                theta = common_theta + r * K * np.exp(-r * T) * norm.cdf(-d2) - q * S * np.exp(-q * T) * norm.cdf(-d1)
                rho = -K * T * np.exp(-r * T) * norm.cdf(-d2) / 100
            theta = theta / 365
            vega = S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T) / 100

        intrinsic = max(0.0, S - K) if call else max(0.0, K - S)
        implied = None
        if market_price is not None:
            implied = self.calculate_implied_volatility(S, K, T, r, market_price, option_type, q)
        return GreeksResult(
            float(delta),
            float(gamma),
            float(theta),
            float(vega),
            float(rho),
            price,
            intrinsic,
            max(0.0, price - intrinsic),
            implied,
        )

    def calculate_implied_volatility(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        market_price: float,
        option_type: str = "call",
        q: float = 0.0,
        max_iterations: int = 100,
        tolerance: float = 1e-6,
    ) -> Optional[float]:
        if T <= 0 or market_price <= 0:
            return None
        sigma = 0.2
        for _ in range(max_iterations):
            d1, _ = self._d1_d2(S, K, T, r, sigma, q)
            vega = S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T)
            if vega == 0:
                return None
            diff = self.black_scholes_price(S, K, T, r, sigma, option_type, q) - market_price
            if abs(diff) < tolerance:
                return float(sigma)
            sigma = min(max(sigma - diff / vega, 0.001), 10.0)
        return None


def estimate_volatility_from_prices(prices: pd.Series, window: int = 20) -> float:
    if len(prices) < 2:
        return 0.2
    log_returns = np.log(prices / prices.shift(1)).dropna()
    if log_returns.empty:
        return 0.2
    use_window = min(window, len(log_returns))
    volatility = log_returns.rolling(use_window).std().iloc[-1] * np.sqrt(252 * 390)
    return float(volatility) if not np.isnan(volatility) and volatility > 0 else 0.2
