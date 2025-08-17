#!/usr/bin/env python3
"""
Test script to verify dashboard functionality
"""

import requests
import time

def test_dashboard(port, name):
    """Test if a dashboard is responding."""
    try:
        response = requests.get(f"http://127.0.0.1:{port}", timeout=5)
        if response.status_code == 200:
            print(f"✅ {name} is working on port {port}")
            print(f"   URL: http://127.0.0.1:{port}")
            return True
        else:
            print(f"❌ {name} responded with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ {name} is not responding on port {port}")
        return False
    except Exception as e:
        print(f"❌ Error testing {name}: {e}")
        return False

def main():
    print("🧪 Testing Options Trading Dashboards")
    print("=" * 50)
    
    dashboards = [
        (8050, "Original Interactive Dashboard"),
        (8051, "Simplified Dashboard")
    ]
    
    working_dashboards = []
    
    for port, name in dashboards:
        if test_dashboard(port, name):
            working_dashboards.append((port, name))
        print()
    
    print("=" * 50)
    print("📊 DASHBOARD STATUS SUMMARY")
    print("=" * 50)
    
    if working_dashboards:
        print("✅ Working dashboards:")
        for port, name in working_dashboards:
            print(f"   - {name}: http://127.0.0.1:{port}")
        
        print("\n💡 Usage Tips:")
        print("   1. Open the URL in your web browser")
        print("   2. Configure strategy parameters")
        print("   3. Click 'Run Backtest' to see results")
        print("   4. Explore different tabs for various analyses")
        
    else:
        print("❌ No dashboards are currently running")
        print("\n🚀 To start a dashboard:")
        print("   python3 simple_dashboard.py")
        print("   or")
        print("   python3 interactive_dashboard.py")
    
    print("\n⚠️  Note: Dashboards are for educational purposes only")

if __name__ == "__main__":
    main()
