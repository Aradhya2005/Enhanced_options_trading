#!/usr/bin/env python3
"""
Dashboard Launcher for Options Trading System

This script helps you start the dashboard with better error handling.
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed."""
    required_packages = ['dash', 'plotly', 'pandas', 'numpy']
    missing = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing required packages: {', '.join(missing)}")
        print("🔧 Install them with: pip install " + " ".join(missing))
        return False
    
    return True

def start_dashboard(dashboard_type="simple"):
    """Start the specified dashboard."""
    if not check_dependencies():
        return False
    
    dashboard_files = {
        "simple": "simple_dashboard.py",
        "full": "interactive_dashboard.py"
    }
    
    dashboard_ports = {
        "simple": 8051,
        "full": 8050
    }
    
    if dashboard_type not in dashboard_files:
        print(f"❌ Unknown dashboard type: {dashboard_type}")
        return False
    
    dashboard_file = dashboard_files[dashboard_type]
    port = dashboard_ports[dashboard_type]
    
    # Check if file exists
    if not Path(dashboard_file).exists():
        print(f"❌ Dashboard file not found: {dashboard_file}")
        return False
    
    print(f"🚀 Starting {dashboard_type.title()} Dashboard...")
    print(f"📊 Port: {port}")
    print(f"📁 File: {dashboard_file}")
    
    try:
        # Start the dashboard
        process = subprocess.Popen([sys.executable, dashboard_file])
        
        # Wait a moment for it to start
        print("⏳ Waiting for dashboard to start...")
        time.sleep(3)
        
        # Check if process is still running
        if process.poll() is None:
            url = f"http://127.0.0.1:{port}"
            print(f"✅ Dashboard started successfully!")
            print(f"🌐 URL: {url}")
            print(f"🆔 Process ID: {process.pid}")
            
            # Try to open browser
            try:
                print("🌐 Opening browser...")
                webbrowser.open(url)
            except Exception as e:
                print(f"⚠️  Could not open browser automatically: {e}")
                print(f"💡 Please open {url} manually in your browser")
            
            print("\n💡 Dashboard Features:")
            print("   - Real-time market data")
            print("   - Interactive backtesting")
            print("   - Options Greeks analysis")
            print("   - Performance visualization")
            
            print(f"\n🛑 To stop the dashboard:")
            print(f"   - Press Ctrl+C in this terminal")
            print(f"   - Or run: kill {process.pid}")
            
            # Wait for process to complete
            try:
                process.wait()
            except KeyboardInterrupt:
                print("\n🛑 Stopping dashboard...")
                process.terminate()
                print("✅ Dashboard stopped")
        else:
            print("❌ Dashboard failed to start")
            return False
            
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")
        return False
    
    return True

def main():
    """Main function with command line options."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Start Options Trading Dashboard')
    parser.add_argument('--type', choices=['simple', 'full'], default='simple',
                        help='Dashboard type (default: simple)')
    parser.add_argument('--test', action='store_true',
                        help='Test dependencies only')
    
    args = parser.parse_args()
    
    print("🎛️ OPTIONS TRADING DASHBOARD LAUNCHER")
    print("=" * 50)
    
    if args.test:
        print("🧪 Testing dependencies...")
        if check_dependencies():
            print("✅ All dependencies are installed")
        return
    
    dashboard_descriptions = {
        "simple": "Simplified Dashboard (Recommended)",
        "full": "Full-Featured Dashboard (Advanced)"
    }
    
    print(f"📊 Starting: {dashboard_descriptions.get(args.type, args.type)}")
    print()
    
    success = start_dashboard(args.type)
    
    if not success:
        print("\n❌ Failed to start dashboard")
        print("\n🔧 Troubleshooting:")
        print("   1. Check if required packages are installed")
        print("   2. Make sure the port is not already in use")
        print("   3. Try the simple dashboard: python start_dashboard.py --type simple")
        sys.exit(1)

if __name__ == "__main__":
    main()
