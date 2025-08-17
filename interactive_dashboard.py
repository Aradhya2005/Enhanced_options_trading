"""
Interactive Dash Dashboard for Real-time Options Trading Analysis

Features:
- Real-time market data monitoring
- Live Greeks calculation and display
- Interactive backtesting with parameter adjustment
- Performance metrics dashboard
- Trade analysis and visualization
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import threading
import time

# Import our trading modules
from trading_options import (
    run_backtest, CONFIG, Config, make_synthetic_minute_data, 
    add_indicators, generate_signals, print_report
)
from data_loader import (
    load_live_yahoo_data, get_current_market_data, is_market_open,
    get_option_chain_data, LiveDataStreamer
)
from greeks_calculator import BlackScholesGreeks, estimate_volatility_from_prices
from visualization_dashboard import TradingVisualizer, create_trades_table

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Options Trading Dashboard"

# Global variables for live data
live_data_cache = {}
data_streamer = None

def create_header():
    """Create the dashboard header."""
    return dbc.NavbarSimple(
        brand="Options Trading Dashboard",
        brand_href="#",
        color="primary",
        dark=True,
        className="mb-4"
    )

def create_control_panel():
    """Create the control panel for strategy parameters."""
    return dbc.Card([
        dbc.CardHeader("Strategy Configuration"),
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.Label("Symbol"),
                    dcc.Dropdown(
                        id='symbol-dropdown',
                        options=[
                            {'label': 'SPY', 'value': 'SPY'},
                            {'label': 'QQQ', 'value': 'QQQ'}
                        ],
                        value='SPY'
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Contracts"),
                    dbc.Input(
                        id='contracts-input',
                        type='number',
                        value=1,
                        min=1,
                        max=10
                    )
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    html.Label("Option Delta"),
                    dbc.Input(
                        id='delta-input',
                        type='number',
                        value=0.35,
                        min=0.1,
                        max=0.9,
                        step=0.05
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Stop Loss %"),
                    dbc.Input(
                        id='stop-input',
                        type='number',
                        value=0.3,
                        min=0.1,
                        max=2.0,
                        step=0.1
                    )
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    html.Label("Take Profit %"),
                    dbc.Input(
                        id='tp-input',
                        type='number',
                        value=0.2,
                        min=0.1,
                        max=2.0,
                        step=0.1
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Time Stop (min)"),
                    dbc.Input(
                        id='time-stop-input',
                        type='number',
                        value=3,
                        min=1,
                        max=60
                    )
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    dbc.Button(
                        "Run Backtest",
                        id='backtest-button',
                        color="primary",
                        className="w-100"
                    )
                ], width=6),
                dbc.Col([
                    dbc.Button(
                        "Start Live Monitoring",
                        id='live-button',
                        color="success",
                        className="w-100"
                    )
                ], width=6)
            ])
        ])
    ])

def create_live_data_panel():
    """Create the live market data panel."""
    return dbc.Card([
        dbc.CardHeader("Live Market Data"),
        dbc.CardBody([
            html.Div(id='live-data-content'),
            dcc.Interval(
                id='live-data-interval',
                interval=30*1000,  # Update every 30 seconds
                n_intervals=0,
                disabled=True
            )
        ])
    ])

def create_performance_metrics():
    """Create the performance metrics panel."""
    return dbc.Card([
        dbc.CardHeader("Performance Metrics"),
        dbc.CardBody([
            html.Div(id='performance-metrics')
        ])
    ])

def create_greeks_panel():
    """Create the Greeks analysis panel."""
    return dbc.Card([
        dbc.CardHeader("Options Greeks Analysis"),
        dbc.CardBody([
            html.Div(id='greeks-content')
        ])
    ])

# Layout
app.layout = dbc.Container([
    create_header(),
    
    # Main content
    dbc.Row([
        # Left column - Controls and live data
        dbc.Col([
            create_control_panel(),
            html.Br(),
            create_live_data_panel(),
            html.Br(),
            create_performance_metrics()
        ], width=4),
        
        # Right column - Charts and analysis
        dbc.Col([
            dbc.Tabs([
                dbc.Tab(label="Performance Charts", tab_id="performance-tab"),
                dbc.Tab(label="Market Data", tab_id="market-tab"),
                dbc.Tab(label="Greeks Analysis", tab_id="greeks-tab"),
                dbc.Tab(label="Trade Details", tab_id="trades-tab")
            ], id="main-tabs", active_tab="performance-tab"),
            html.Div(id='tab-content', className="mt-3")
        ], width=8)
    ]),
    
    # Hidden div to store data
    html.Div(id='trades-data', style={'display': 'none'}),
    html.Div(id='market-data', style={'display': 'none'})
], fluid=True)

# Callbacks
@app.callback(
    [Output('trades-data', 'children'),
     Output('performance-metrics', 'children')],
    [Input('backtest-button', 'n_clicks')],
    [State('symbol-dropdown', 'value'),
     State('contracts-input', 'value'),
     State('delta-input', 'value'),
     State('stop-input', 'value'),
     State('tp-input', 'value'),
     State('time-stop-input', 'value')]
)
def run_backtest_callback(n_clicks, symbol, contracts, delta, stop_pct, tp_pct, time_stop):
    """Run backtest with current parameters."""
    if not n_clicks:
        return "", ""
    
    # Create custom config
    config = Config()
    config.symbol = symbol
    config.contracts = contracts
    config.option_delta = delta
    config.stop_pct = stop_pct / 100  # Convert percentage
    config.tp_pct = tp_pct / 100
    config.time_stop_min = time_stop
    
    # Generate synthetic data for demo
    df = make_synthetic_minute_data(n_minutes=300)
    trades, stats = run_backtest(df, config)
    
    # Store trades data
    trades_json = []
    for trade in trades:
        trade_dict = {
            'entry_ts': trade.entry_ts.isoformat(),
            'exit_ts': trade.exit_ts.isoformat(),
            'side': trade.side,
            'entry_price': trade.entry_price,
            'exit_price': trade.exit_price,
            'reason': trade.reason,
            'underlying_ret': trade.underlying_ret,
            'option_pnl': trade.option_pnl,
            'actual_delta': trade.actual_delta,
            'volatility': trade.volatility
        }
        trades_json.append(trade_dict)
    
    # Create performance metrics display
    metrics_display = [
        dbc.Row([
            dbc.Col([
                html.H6("Total Trades"),
                html.H4(f"{stats.n_trades}", className="text-primary")
            ], width=6),
            dbc.Col([
                html.H6("Win Rate"),
                html.H4(f"{stats.win_rate:.1%}", className="text-success" if stats.win_rate > 0.5 else "text-danger")
            ], width=6)
        ], className="mb-2"),
        
        dbc.Row([
            dbc.Col([
                html.H6("Total P&L"),
                html.H4(f"${stats.total_pnl:.2f}", className="text-success" if stats.total_pnl > 0 else "text-danger")
            ], width=6),
            dbc.Col([
                html.H6("Avg P&L"),
                html.H4(f"${stats.avg_pnl:.2f}", className="text-success" if stats.avg_pnl > 0 else "text-danger")
            ], width=6)
        ], className="mb-2"),
        
        dbc.Row([
            dbc.Col([
                html.H6("Max Drawdown"),
                html.H4(f"${stats.max_drawdown:.2f}", className="text-warning")
            ], width=6),
            dbc.Col([
                html.H6("Avg Ret (bp)"),
                html.H4(f"{stats.avg_underlying_ret_bp:.1f}", className="text-info")
            ], width=6)
        ])
    ]
    
    return trades_json, metrics_display

@app.callback(
    Output('live-data-content', 'children'),
    [Input('live-data-interval', 'n_intervals')],
    [State('symbol-dropdown', 'value')]
)
def update_live_data(n_intervals, symbol):
    """Update live market data."""
    try:
        market_data = get_current_market_data(symbol)
        if not market_data:
            return "No market data available"
        
        market_status = is_market_open()
        status_color = "success" if market_status else "danger"
        status_text = "OPEN" if market_status else "CLOSED"
        
        # Get Greeks for current price
        bs_calculator = BlackScholesGreeks()
        current_price = market_data.get('current_price', 0)
        
        # Estimate volatility (simplified)
        volatility = 0.15  # Default 15%
        
        call_greeks = bs_calculator.calculate_all_greeks(
            S=current_price,
            K=current_price,  # ATM
            T=1/365,  # 1 day
            sigma=volatility,
            option_type='call'
        )
        
        return [
            dbc.Row([
                dbc.Col([
                    html.H6("Market Status"),
                    dbc.Badge(status_text, color=status_color)
                ], width=6),
                dbc.Col([
                    html.H6("Last Update"),
                    html.Small(datetime.now().strftime('%H:%M:%S'))
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    html.H6("Current Price"),
                    html.H5(f"${current_price:.2f}")
                ], width=6),
                dbc.Col([
                    html.H6("Change"),
                    html.H5(f"{market_data.get('change_percent', 0):+.2f}%",
                            className="text-success" if market_data.get('change_percent', 0) > 0 else "text-danger")
                ], width=6)
            ], className="mb-3"),
            
            dbc.Row([
                dbc.Col([
                    html.H6("Volume"),
                    html.P(f"{market_data.get('volume', 0):,}")
                ], width=6),
                dbc.Col([
                    html.H6("ATM Call Delta"),
                    html.P(f"{call_greeks.delta:.3f}")
                ], width=6)
            ])
        ]
    
    except Exception as e:
        return f"Error loading market data: {str(e)}"

@app.callback(
    Output('tab-content', 'children'),
    [Input('main-tabs', 'active_tab'),
     Input('trades-data', 'children')]
)
def update_tab_content(active_tab, trades_data):
    """Update tab content based on selection."""
    if not trades_data:
        return html.P("Run a backtest to see results")
    
    # Convert trades data back to Trade objects (simplified)
    trades_list = trades_data
    
    visualizer = TradingVisualizer()
    
    if active_tab == "performance-tab":
        if trades_list:
            try:
                # Create mock Trade objects for visualization
                from trading_options import Trade
                mock_trades = []
                for t in trades_list:
                    trade = Trade(
                        entry_ts=pd.to_datetime(t['entry_ts']),
                        exit_ts=pd.to_datetime(t['exit_ts']),
                        side=t['side'],
                        entry_price=t['entry_price'],
                        exit_price=t['exit_price'],
                        reason=t['reason'],
                        underlying_ret=t['underlying_ret'],
                        option_pnl=t['option_pnl']
                    )
                    trade.actual_delta = t.get('actual_delta')
                    trade.volatility = t.get('volatility')
                    mock_trades.append(trade)
                
                fig = visualizer.create_pnl_chart(mock_trades)
                return dcc.Graph(figure=fig, config={'displayModeBar': True})
            except Exception as e:
                return html.P(f"Error creating chart: {str(e)}")
        else:
            return html.P("No trades to display")
    
    elif active_tab == "greeks-tab":
        if trades_list:
            try:
                # Create Greeks analysis
                from trading_options import Trade
                mock_trades = []
                for t in trades_list:
                    trade = Trade(
                        entry_ts=pd.to_datetime(t['entry_ts']),
                        exit_ts=pd.to_datetime(t['exit_ts']),
                        side=t['side'],
                        entry_price=t['entry_price'],
                        exit_price=t['exit_price'],
                        reason=t['reason'],
                        underlying_ret=t['underlying_ret'],
                        option_pnl=t['option_pnl']
                    )
                    trade.actual_delta = t.get('actual_delta')
                    trade.volatility = t.get('volatility')
                    mock_trades.append(trade)
                
                fig = visualizer.create_greeks_analysis(mock_trades)
                return dcc.Graph(figure=fig, config={'displayModeBar': True})
            except Exception as e:
                return html.P(f"Error creating Greeks analysis: {str(e)}")
        else:
            return html.P("No Greeks data to display")
    
    elif active_tab == "trades-tab":
        if trades_list:
            # Create trades table
            table_data = []
            for i, t in enumerate(trades_list, 1):
                row = {
                    'Trade #': i,
                    'Entry Time': pd.to_datetime(t['entry_ts']).strftime('%H:%M:%S'),
                    'Side': t['side'].capitalize(),
                    'Entry Price': f"${t['entry_price']:.2f}",
                    'Exit Price': f"${t['exit_price']:.2f}",
                    'Reason': t['reason'].capitalize(),
                    'P&L': f"${t['option_pnl']:.2f}",
                    'Delta': f"{t.get('actual_delta', 0):.3f}" if t.get('actual_delta') else "N/A"
                }
                table_data.append(row)
            
            return dash_table.DataTable(
                data=table_data,
                columns=[{"name": i, "id": i} for i in table_data[0].keys()],
                style_cell={'textAlign': 'left', 'fontSize': 12},
                style_header={'backgroundColor': 'lightgray', 'fontWeight': 'bold'},
                style_data_conditional=[
                    {
                        'if': {'filter_query': '{P&L} contains -'},
                        'backgroundColor': '#ffebee',
                        'color': 'red',
                    },
                    {
                        'if': {'filter_query': '{P&L} contains $0. || {P&L} contains $1 || {P&L} contains $2 || {P&L} contains $3 || {P&L} contains $4 || {P&L} contains $5'},
                        'backgroundColor': '#e8f5e8',
                        'color': 'green',
                    }
                ],
                page_size=15,
                sort_action="native"
            )
        else:
            return html.P("No trades to display")
    
    elif active_tab == "market-tab":
        # Create market data chart with synthetic data
        df = make_synthetic_minute_data(n_minutes=100)
        df = add_indicators(df, CONFIG)
        fig = visualizer.create_market_data_chart(df)
        return dcc.Graph(figure=fig, config={'displayModeBar': True})
    
    return html.P("Select a tab to view content")

@app.callback(
    Output('live-data-interval', 'disabled'),
    [Input('live-button', 'n_clicks')]
)
def toggle_live_data(n_clicks):
    """Toggle live data updates."""
    if n_clicks and n_clicks % 2 == 1:
        return False  # Enable interval
    return True  # Disable interval

if __name__ == '__main__':
    print("🚀 Starting Interactive Options Trading Dashboard...")
    print("📊 Navigate to http://127.0.0.1:8050 to view the dashboard")
    print("💡 Features:")
    print("   - Real-time market data monitoring")
    print("   - Interactive backtesting with parameter adjustment")
    print("   - Options Greeks analysis")
    print("   - Performance visualization")
    print("   - Trade-by-trade analysis")
    print("\n⚠️  Note: This is for educational/analysis purposes only")
    
    app.run(debug=True, host='127.0.0.1', port=8050)
