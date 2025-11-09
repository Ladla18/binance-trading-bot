"""
View Orders Script
Display orders from Binance Testnet or simulated paper trading
"""

import os
import sys
from dotenv import load_dotenv
import yaml

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from binance_client import BinanceClient
from logger import setup_logging

def view_orders(symbol: str = "BTCUSDT", use_testnet: bool = True):
    """
    View orders from Binance
    
    Args:
        symbol: Trading pair to view orders for
        use_testnet: Whether to use Binance Testnet
    """
    load_dotenv()
    
    # Setup logging
    setup_logging(log_level="INFO")
    
    # Initialize client
    binance_client = BinanceClient(testnet=use_testnet)
    
    if not binance_client.client:
        print("❌ Binance client not initialized. Please provide API credentials in .env file")
        print("\nFor Testnet:")
        print("1. Get API keys from: https://testnet.binance.vision/")
        print("2. Add to config/.env:")
        print("   BINANCE_API_KEY=your_testnet_key")
        print("   BINANCE_API_SECRET=your_testnet_secret")
        return
    
    print(f"\n{'='*70}")
    print(f"VIEWING ORDERS FOR {symbol}")
    print(f"{'='*70}\n")
    
    try:
        # Get open orders
        print("📋 OPEN ORDERS:")
        print("-" * 70)
        open_orders = binance_client.get_open_orders(symbol=symbol)
        
        if not open_orders:
            print("   No open orders found")
        else:
            for order in open_orders:
                print(f"   Order ID: {order.get('orderId')}")
                print(f"   Side: {order.get('side')}")
                print(f"   Type: {order.get('type')}")
                print(f"   Quantity: {order.get('origQty')}")
                print(f"   Price: {order.get('price', 'MARKET')}")
                print(f"   Status: {order.get('status')}")
                print(f"   Time: {order.get('time')}")
                print()
        
        # Get recent order history
        print("\n📜 RECENT ORDER HISTORY (Last 10 orders):")
        print("-" * 70)
        all_orders = binance_client.get_all_orders(symbol=symbol, limit=10)
        
        if not all_orders:
            print("   No order history found")
        else:
            for order in all_orders[:10]:  # Show last 10
                print(f"   Order ID: {order.get('orderId')}")
                print(f"   Side: {order.get('side')}")
                print(f"   Type: {order.get('type')}")
                print(f"   Quantity: {order.get('origQty')} (Executed: {order.get('executedQty')})")
                print(f"   Price: {order.get('price', 'MARKET')}")
                print(f"   Status: {order.get('status')}")
                print(f"   Time: {order.get('time')}")
                if order.get('fills'):
                    print(f"   Fills: {len(order.get('fills', []))} fills")
                print()
        
        print(f"{'='*70}\n")
        
        # Show where to view online
        if use_testnet:
            print("🌐 View orders online at:")
            print("   https://testnet.binance.vision/")
            print("   (Login with your testnet account)\n")
        else:
            print("🌐 View orders online at:")
            print("   https://www.binance.com/en/my/wallet/order")
            print("   (Login with your Binance account)\n")
            
    except Exception as e:
        print(f"❌ Error viewing orders: {e}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='View Binance Orders')
    parser.add_argument('--symbol', default='BTCUSDT', help='Trading pair (default: BTCUSDT)')
    parser.add_argument('--testnet', action='store_true', help='Use Binance Testnet')
    parser.add_argument('--mainnet', action='store_true', help='Use Binance Mainnet')
    
    args = parser.parse_args()
    
    use_testnet = args.testnet or (not args.mainnet)  # Default to testnet
    
    view_orders(symbol=args.symbol, use_testnet=use_testnet)

