"""
Comprehensive Visualization Dashboard for Options Trading Analysis

Features:
- Interactive performance charts with Plotly
- Greeks analysis and visualization
- Real-time market data display
- Backtest results analysis
- Trade-by-trade breakdown
- Risk metrics visualization
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import warnings

# Import our trading modules
from trading_options import Trade, Stats, run_backtest, CONFIG, make_synthetic_minute_data
from data_loader import load_live_yahoo_data, get_current_market_data, is_market_open
from greeks_calculator import BlackScholesGreeks, estimate_volatility_from_prices

class TradingVisualizer:
    """
    Comprehensive visualization class for options trading analysis.
    """
    
    def __init__(self):
        self.fig_config = {
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToRemove': ['pan2d', 'lasso2d']
        }
    
    def create_pnl_chart(self, trades: List[Trade]) -> go.Figure:
        """Create P&L progression chart."""
        if not trades:
            return go.Figure()
        
        # Calculate cumulative P&L
        dates = [t.entry_ts for t in trades]
        pnl_values = [t.option_pnl for t in trades]
        cumulative_pnl = np.cumsum(pnl_values)
        
        # Create the main P&L chart
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Cumulative P&L', 'Individual Trade P&L'),
            row_heights=[0.7, 0.3],
            vertical_spacing=0.1
        )
        
        # Cumulative P&L line
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=cumulative_pnl,
                mode='lines',
                name='Cumulative P&L',
                line=dict(color='blue', width=2),
                hovertemplate='<b>%{x}</b><br>P&L: $%{y:.2f}<extra></extra>'
            ),
            row=1, col=1
        )
        
        # Individual trade bars
        colors = ['green' if pnl > 0 else 'red' for pnl in pnl_values]
        fig.add_trace(
            go.Bar(
                x=dates,
                y=pnl_values,
                name='Trade P&L',
                marker_color=colors,
                hovertemplate='<b>%{x}</b><br>Trade P&L: $%{y:.2f}<extra></extra>'
            ),
            row=2, col=1
        )
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=1, col=1)
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)
        
        fig.update_layout(
            title='Trading Performance Analysis',
            height=600,
            showlegend=True,
            template='plotly_white'
        )
        
        fig.update_xaxes(title_text="Date", row=2, col=1)
        fig.update_yaxes(title_text="Cumulative P&L ($)", row=1, col=1)
        fig.update_yaxes(title_text="Trade P&L ($)", row=2, col=1)
        
        return fig
    
    def create_greeks_analysis(self, trades: List[Trade]) -> go.Figure:
        """Create Greeks analysis charts."""
        if not trades:
            return go.Figure()
        
        # Extract Greeks data
        deltas = []
        gammas = []
        thetas = []
        vegas = []
        pnls = []
        dates = []
        
        for trade in trades:
            if trade.entry_greeks:
                deltas.append(trade.entry_greeks.delta)
                gammas.append(trade.entry_greeks.gamma)
                thetas.append(trade.entry_greeks.theta)
                vegas.append(trade.entry_greeks.vega)
                pnls.append(trade.option_pnl)
                dates.append(trade.entry_ts)
        
        if not deltas:
            return go.Figure().add_annotation(
                text="No Greeks data available",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )
        
        # Create subplots for different Greeks
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Delta vs P&L', 'Gamma Distribution', 'Theta Impact', 'Vega Sensitivity'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Delta vs P&L scatter
        colors = ['green' if pnl > 0 else 'red' for pnl in pnls]
        fig.add_trace(
            go.Scatter(
                x=deltas,
                y=pnls,
                mode='markers',
                marker=dict(color=colors, size=8),
                name='Delta vs P&L',
                hovertemplate='Delta: %{x:.3f}<br>P&L: $%{y:.2f}<extra></extra>'
            ),
            row=1, col=1
        )
        
        # Gamma histogram
        fig.add_trace(
            go.Histogram(
                x=gammas,
                name='Gamma Distribution',
                nbinsx=20,
                marker_color='blue',
                opacity=0.7
            ),
            row=1, col=2
        )
        
        # Theta over time
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=thetas,
                mode='lines+markers',
                name='Theta',
                line=dict(color='orange'),
                hovertemplate='%{x}<br>Theta: $%{y:.2f}<extra></extra>'
            ),
            row=2, col=1
        )
        
        # Vega vs P&L
        fig.add_trace(
            go.Scatter(
                x=vegas,
                y=pnls,
                mode='markers',
                marker=dict(color=colors, size=8),
                name='Vega vs P&L',
                hovertemplate='Vega: %{x:.2f}<br>P&L: $%{y:.2f}<extra></extra>'
            ),
            row=2, col=2
        )
        
        fig.update_layout(
            title='Options Greeks Analysis',
            height=700,
            showlegend=False,
            template='plotly_white'
        )
        
        # Update axis labels
        fig.update_xaxes(title_text="Delta", row=1, col=1)
        fig.update_yaxes(title_text="P&L ($)", row=1, col=1)
        fig.update_xaxes(title_text="Gamma", row=1, col=2)
        fig.update_yaxes(title_text="Frequency", row=1, col=2)
        fig.update_xaxes(title_text="Date", row=2, col=1)
        fig.update_yaxes(title_text="Theta ($)", row=2, col=1)
        fig.update_xaxes(title_text="Vega", row=2, col=2)
        fig.update_yaxes(title_text="P&L ($)", row=2, col=2)
        
        return fig
    
    def create_risk_metrics_chart(self, trades: List[Trade]) -> go.Figure:
        """Create risk metrics visualization."""
        if not trades:
            return go.Figure()
        
        # Calculate rolling metrics
        pnl_values = [t.option_pnl for t in trades]
        dates = [t.entry_ts for t in trades]
        
        # Rolling statistics
        window = min(20, len(pnl_values))
        rolling_mean = pd.Series(pnl_values).rolling(window=window).mean()
        rolling_std = pd.Series(pnl_values).rolling(window=window).std()
        rolling_sharpe = rolling_mean / rolling_std * np.sqrt(252)  # Annualized
        
        # Drawdown calculation
        cumulative_pnl = np.cumsum(pnl_values)
        peak = np.maximum.accumulate(cumulative_pnl)
        drawdown = (peak - cumulative_pnl) / np.maximum(peak, 1) * 100
        
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=('Rolling Sharpe Ratio', 'Drawdown (%)', 'Rolling Volatility ($)'),
            vertical_spacing=0.1
        )
        
        # Rolling Sharpe Ratio
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=rolling_sharpe,
                mode='lines',
                name='Rolling Sharpe',
                line=dict(color='blue'),
                hovertemplate='%{x}<br>Sharpe: %{y:.2f}<extra></extra>'
            ),
            row=1, col=1
        )
        
        # Drawdown
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=drawdown,
                mode='lines',
                fill='tozeroy',
                name='Drawdown',
                line=dict(color='red'),
                fillcolor='rgba(255,0,0,0.3)',
                hovertemplate='%{x}<br>Drawdown: %{y:.1f}%<extra></extra>'
            ),
            row=2, col=1
        )
        
        # Rolling Volatility
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=rolling_std,
                mode='lines',
                name='Rolling Vol',
                line=dict(color='green'),
                hovertemplate='%{x}<br>Volatility: $%{y:.2f}<extra></extra>'
            ),
            row=3, col=1
        )
        
        fig.update_layout(
            title='Risk Metrics Dashboard',
            height=600,
            showlegend=False,
            template='plotly_white'
        )
        
        fig.update_yaxes(title_text="Sharpe Ratio", row=1, col=1)
        fig.update_yaxes(title_text="Drawdown (%)", row=2, col=1)
        fig.update_yaxes(title_text="Volatility ($)", row=3, col=1)
        fig.update_xaxes(title_text="Date", row=3, col=1)
        
        return fig
    
    def create_trade_distribution_chart(self, trades: List[Trade]) -> go.Figure:
        """Create trade distribution analysis."""
        if not trades:
            return go.Figure()
        
        pnl_values = [t.option_pnl for t in trades]
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=('P&L Distribution', 'Win/Loss Analysis'),
            specs=[[{"secondary_y": False}, {"type": "domain"}]]
        )
        
        # P&L Histogram
        fig.add_trace(
            go.Histogram(
                x=pnl_values,
                nbinsx=30,
                name='P&L Distribution',
                marker_color='lightblue',
                opacity=0.7
            ),
            row=1, col=1
        )
        
        # Win/Loss Pie Chart
        wins = sum(1 for pnl in pnl_values if pnl > 0)
        losses = len(pnl_values) - wins
        
        fig.add_trace(
            go.Pie(
                labels=['Wins', 'Losses'],
                values=[wins, losses],
                marker_colors=['green', 'red'],
                name='Win/Loss'
            ),
            row=1, col=2
        )
        
        fig.update_layout(
            title='Trade Distribution Analysis',
            height=400,
            template='plotly_white'
        )
        
        fig.update_xaxes(title_text="P&L ($)", row=1, col=1)
        fig.update_yaxes(title_text="Frequency", row=1, col=1)
        
        return fig
    
    def create_market_data_chart(self, df: pd.DataFrame, trades: List[Trade] = None) -> go.Figure:
        """Create market data chart with trade markers."""
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Price & Indicators', 'Volume'),
            row_heights=[0.7, 0.3],
            vertical_spacing=0.1
        )
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='Price',
                increasing_line_color='green',
                decreasing_line_color='red'
            ),
            row=1, col=1
        )
        
        # Add indicators
        if 'ema_fast' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['ema_fast'],
                    mode='lines',
                    name='EMA 9',
                    line=dict(color='blue', width=1)
                ),
                row=1, col=1
            )
        
        if 'ema_slow' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['ema_slow'],
                    mode='lines',
                    name='EMA 20',
                    line=dict(color='orange', width=1)
                ),
                row=1, col=1
            )
        
        if 'vwap' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['vwap'],
                    mode='lines',
                    name='VWAP',
                    line=dict(color='purple', width=1, dash='dash')
                ),
                row=1, col=1
            )
        
        # Add trade markers
        if trades:
            for trade in trades:
                color = 'green' if trade.option_pnl > 0 else 'red'
                symbol = 'triangle-up' if trade.side == 'long' else 'triangle-down'
                
                fig.add_trace(
                    go.Scatter(
                        x=[trade.entry_ts],
                        y=[trade.entry_price],
                        mode='markers',
                        marker=dict(
                            symbol=symbol,
                            size=10,
                            color=color,
                            line=dict(width=2, color='white')
                        ),
                        name=f'{trade.side.capitalize()} Entry',
                        showlegend=False,
                        hovertemplate=f'<b>{trade.side.capitalize()} Entry</b><br>' +
                                      f'Time: %{{x}}<br>' +
                                      f'Price: $%{{y:.2f}}<br>' +
                                      f'P&L: ${trade.option_pnl:.2f}<extra></extra>'
                    ),
                    row=1, col=1
                )
        
        # Volume chart
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df['volume'],
                name='Volume',
                marker_color='lightblue',
                opacity=0.7
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title='Market Data & Trading Signals',
            height=600,
            template='plotly_white',
            xaxis_rangeslider_visible=False
        )
        
        fig.update_yaxes(title_text="Price ($)", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)
        fig.update_xaxes(title_text="Date", row=2, col=1)
        
        return fig

def create_trades_table(trades: List[Trade]) -> dash_table.DataTable:
    """Create a detailed trades table."""
    if not trades:
        return dash_table.DataTable(data=[])
    
    # Prepare data for table
    table_data = []
    for i, trade in enumerate(trades, 1):
        row = {
            'Trade #': i,
            'Entry Time': trade.entry_ts.strftime('%Y-%m-%d %H:%M'),
            'Exit Time': trade.exit_ts.strftime('%Y-%m-%d %H:%M'),
            'Side': trade.side.capitalize(),
            'Entry Price': f"${trade.entry_price:.2f}",
            'Exit Price': f"${trade.exit_price:.2f}",
            'Reason': trade.reason.capitalize(),
            'Underlying Ret %': f"{trade.underlying_ret*100:.3f}%",
            'Option P&L': f"${trade.option_pnl:.2f}",
            'Delta': f"{trade.actual_delta:.3f}" if trade.actual_delta else "N/A",
            'Volatility': f"{trade.volatility*100:.1f}%" if trade.volatility else "N/A"
        }
        table_data.append(row)
    
    return dash_table.DataTable(
        data=table_data,
        columns=[{"name": i, "id": i} for i in table_data[0].keys()],
        style_cell={'textAlign': 'left', 'fontSize': 12},
        style_header={'backgroundColor': 'lightgray', 'fontWeight': 'bold'},
        style_data_conditional=[
            {
                'if': {'filter_query': '{Option P&L} contains $-'},
                'backgroundColor': '#ffebee',
                'color': 'red',
            },
            {
                'if': {'filter_query': '{Option P&L} contains $0. || {Option P&L} contains $1 || {Option P&L} contains $2 || {Option P&L} contains $3 || {Option P&L} contains $4 || {Option P&L} contains $5 || {Option P&L} contains $6 || {Option P&L} contains $7 || {Option P&L} contains $8 || {Option P&L} contains $9'},
                'backgroundColor': '#e8f5e8',
                'color': 'green',
            }
        ],
        page_size=20,
        sort_action="native",
        filter_action="native"
    )

def save_charts_to_html(trades: List[Trade], df: pd.DataFrame = None, filename: str = "trading_analysis.html"):
    """Save all charts to a single HTML file."""
    visualizer = TradingVisualizer()
    
    # Create all charts
    charts = []
    
    if trades:
        charts.append(visualizer.create_pnl_chart(trades))
        charts.append(visualizer.create_greeks_analysis(trades))
        charts.append(visualizer.create_risk_metrics_chart(trades))
        charts.append(visualizer.create_trade_distribution_chart(trades))
    
    if df is not None:
        charts.append(visualizer.create_market_data_chart(df, trades))
    
    # Create HTML content
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Options Trading Analysis Dashboard</title>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .chart-container {{ margin-bottom: 30px; }}
            h1 {{ color: #333; text-align: center; }}
            h2 {{ color: #666; margin-top: 30px; }}
        </style>
    </head>
    <body>
        <h1>Options Trading Analysis Dashboard</h1>
        <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    """
    
    for i, chart in enumerate(charts):
        html_content += f'<div class="chart-container" id="chart{i}"></div>\n'
    
    html_content += """
        <script>
    """
    
    for i, chart in enumerate(charts):
        chart_json = chart.to_json()
        html_content += f"""
        var chart{i} = {chart_json};
        Plotly.newPlot('chart{i}', chart{i}.data, chart{i}.layout, {{displayModeBar: true}});
        """
    
    html_content += """
        </script>
    </body>
    </html>
    """
    
    with open(filename, 'w') as f:
        f.write(html_content)
    
    print(f"📊 Charts saved to {filename}")

# Example usage
if __name__ == "__main__":
    print("=== Trading Visualization Demo ===")
    
    # Generate sample data and trades
    df = make_synthetic_minute_data(n_minutes=200)
    from trading_options import add_indicators, generate_signals, simulate_trades
    
    df = add_indicators(df, CONFIG)
    signals = generate_signals(df, CONFIG)
    trades, stats = run_backtest(df, CONFIG)
    
    print(f"Generated {len(trades)} trades for visualization demo")
    
    # Create visualizer
    visualizer = TradingVisualizer()
    
    # Save charts to HTML
    save_charts_to_html(trades, df, "demo_trading_analysis.html")
    
    print("📈 Demo charts created and saved to demo_trading_analysis.html")
    print("💡 Open the HTML file in your browser to view the interactive charts")
