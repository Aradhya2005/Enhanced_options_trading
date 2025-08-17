"""
Simplified Interactive Dashboard for Options Trading Analysis

This is a more reliable version with better error handling and simpler structure.
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime
import traceback

# Import our trading modules
try:
    from trading_options import run_backtest, CONFIG, Config, make_synthetic_minute_data
    from data_loader import get_current_market_data, is_market_open
    from greeks_calculator import BlackScholesGreeks
    MODULES_LOADED = True
except ImportError as e:
    print(f"Warning: Some modules couldn't be imported: {e}")
    MODULES_LOADED = False

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Options Trading Dashboard"

def create_layout():
    """Create the main layout."""
    return dbc.Container([
        # Header
        dbc.Row([
            dbc.Col([
                html.H1("Options Trading Dashboard", className="text-center mb-4"),
                html.Hr()
            ])
        ]),
        
        # Control Panel
        dbc.Row([
            dbc.Col([
                dbc.Card([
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
                                dbc.Button(
                                    "Run Backtest",
                                    id='backtest-button',
                                    color="primary",
                                    className="w-100",
                                    n_clicks=0
                                )
                            ], width=12)
                        ])
                    ])
                ])
            ], width=4),
            
            # Live Data Panel
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Live Market Data"),
                    dbc.CardBody([
                        html.Div(id='live-data-content', children="Click 'Refresh Data' to load"),
                        dbc.Button("Refresh Data", id='refresh-button', color="info", className="mt-2", n_clicks=0)
                    ])
                ])
            ], width=4),
            
            # Performance Panel
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Performance Metrics"),
                    dbc.CardBody([
                        html.Div(id='performance-metrics', children="Run a backtest to see metrics")
                    ])
                ])
            ], width=4)
        ], className="mb-4"),
        
        # Charts Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Analysis Charts"),
                    dbc.CardBody([
                        dcc.Graph(id='main-chart', figure={})
                    ])
                ])
            ], width=12)
        ], className="mb-4"),
        
        # Results Table
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("Trade Results"),
                    dbc.CardBody([
                        html.Div(id='results-table')
                    ])
                ])
            ], width=12)
        ])
    ], fluid=True)

app.layout = create_layout()

# Callbacks
@app.callback(
    [Output('performance-metrics', 'children'),
     Output('main-chart', 'figure'),
     Output('results-table', 'children')],
    [Input('backtest-button', 'n_clicks')],
    [State('symbol-dropdown', 'value'),
     State('contracts-input', 'value'),
     State('delta-input', 'value'),
     State('stop-input', 'value')]
)
def run_backtest_callback(n_clicks, symbol, contracts, delta, stop_pct):
    """Run backtest and update displays."""
    if n_clicks == 0 or not MODULES_LOADED:
        empty_fig = go.Figure()
        empty_fig.add_annotation(
            text="Click 'Run Backtest' to generate analysis",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16)
        )
        return "No backtest run yet", empty_fig, "No trades to display"
    
    try:
        # Create custom config
        config = Config()
        config.symbol = symbol
        config.contracts = contracts or 1
        config.option_delta = delta or 0.35
        config.stop_pct = (stop_pct or 0.3) / 100
        
        # Generate data and run backtest
        df = make_synthetic_minute_data(n_minutes=200)
        trades, stats = run_backtest(df, config)
        
        # Create performance metrics
        metrics = [
            dbc.Row([
                dbc.Col([
                    html.H6("Total Trades"),
                    html.H4(f"{stats.n_trades}", className="text-primary")
                ], width=6),
                dbc.Col([
                    html.H6("Win Rate"),
                    html.H4(f"{stats.win_rate:.1%}", 
                            className="text-success" if stats.win_rate > 0.5 else "text-danger")
                ], width=6)
            ], className="mb-2"),
            
            dbc.Row([
                dbc.Col([
                    html.H6("Total P&L"),
                    html.H4(f"${stats.total_pnl:.2f}", 
                            className="text-success" if stats.total_pnl > 0 else "text-danger")
                ], width=6),
                dbc.Col([
                    html.H6("Avg P&L"),
                    html.H4(f"${stats.avg_pnl:.2f}", 
                            className="text-success" if stats.avg_pnl > 0 else "text-danger")
                ], width=6)
            ])
        ]
        
        # Create P&L chart
        if trades:
            dates = [t.entry_ts for t in trades]
            pnl_values = [t.option_pnl for t in trades]
            cumulative_pnl = np.cumsum(pnl_values)
            
            fig = go.Figure()
            
            # Add cumulative P&L line
            fig.add_trace(go.Scatter(
                x=dates,
                y=cumulative_pnl,
                mode='lines+markers',
                name='Cumulative P&L',
                line=dict(color='blue', width=2),
                hovertemplate='%{x}<br>P&L: $%{y:.2f}<extra></extra>'
            ))
            
            fig.update_layout(
                title='Cumulative P&L Over Time',
                xaxis_title='Time',
                yaxis_title='Cumulative P&L ($)',
                template='plotly_white',
                height=400
            )
            
            # Add zero line
            fig.add_hline(y=0, line_dash="dash", line_color="gray")
        else:
            fig = go.Figure()
            fig.add_annotation(
                text="No trades generated",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )
        
        # Create results table
        if trades:
            table_data = []
            for i, trade in enumerate(trades, 1):
                row = {
                    'Trade #': i,
                    'Entry Time': trade.entry_ts.strftime('%H:%M:%S'),
                    'Side': trade.side.capitalize(),
                    'Entry Price': f"${trade.entry_price:.2f}",
                    'Exit Price': f"${trade.exit_price:.2f}",
                    'Reason': trade.reason.capitalize(),
                    'P&L': f"${trade.option_pnl:.2f}",
                    'Return %': f"{trade.underlying_ret*100:.3f}%"
                }
                table_data.append(row)
            
            table = dash_table.DataTable(
                data=table_data,
                columns=[{"name": i, "id": i} for i in table_data[0].keys()],
                style_cell={'textAlign': 'left', 'fontSize': 12, 'padding': '10px'},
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
                page_size=10,
                sort_action="native"
            )
        else:
            table = html.P("No trades to display")
        
        return metrics, fig, table
        
    except Exception as e:
        error_msg = f"Error running backtest: {str(e)}"
        print(f"Backtest error: {e}")
        print(traceback.format_exc())
        
        empty_fig = go.Figure()
        empty_fig.add_annotation(
            text=f"Error: {str(e)}",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(color="red")
        )
        
        return error_msg, empty_fig, "Error occurred"

@app.callback(
    Output('live-data-content', 'children'),
    [Input('refresh-button', 'n_clicks')],
    [State('symbol-dropdown', 'value')]
)
def update_live_data(n_clicks, symbol):
    """Update live market data."""
    if n_clicks == 0:
        return "Click 'Refresh Data' to load current market information"
    
    try:
        if not MODULES_LOADED:
            return "Market data modules not available"
        
        market_data = get_current_market_data(symbol)
        if not market_data:
            return "No market data available"
        
        market_status = is_market_open()
        status_color = "success" if market_status else "danger"
        status_text = "OPEN" if market_status else "CLOSED"
        
        # Calculate Greeks for current price
        bs_calculator = BlackScholesGreeks()
        current_price = market_data.get('current_price', 0)
        
        if current_price > 0:
            greeks = bs_calculator.calculate_all_greeks(
                S=current_price,
                K=current_price,  # ATM
                T=1/365,  # 1 day
                sigma=0.15,  # 15% vol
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
                        html.P(f"{greeks.delta:.3f}")
                    ], width=6)
                ])
            ]
        else:
            return "Error: Invalid price data"
            
    except Exception as e:
        return f"Error loading market data: {str(e)}"

if __name__ == '__main__':
    print("🚀 Starting Simplified Options Trading Dashboard...")
    print("📊 Navigate to http://127.0.0.1:8051 to view the dashboard")
    print("💡 This is a simplified, more reliable version")
    print("\n⚠️  Note: This is for educational/analysis purposes only")
    
    try:
        app.run(debug=False, host='127.0.0.1', port=8051)
    except Exception as e:
        print(f"Error starting dashboard: {e}")
        print("Try running on a different port or check if port 8051 is available")
