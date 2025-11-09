"""
Binance API Client Wrapper
Handles authentication, rate limiting, and API interactions
"""

import os
import time
from typing import Optional, Dict, List
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
import logging

logger = logging.getLogger(__name__)


class BinanceClient:
    """Wrapper for Binance API with error handling and rate limiting"""

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None, testnet: bool = False):
        """
        Initialize Binance client
        
        Args:
            api_key: Binance API key (from environment if None)
            api_secret: Binance API secret (from environment if None)
            testnet: Use Binance testnet
        """
        self.api_key = api_key or os.getenv('BINANCE_API_KEY')
        self.api_secret = api_secret or os.getenv('BINANCE_API_SECRET')
        self.testnet = testnet
        
        if not self.api_key or not self.api_secret:
            logger.warning("Binance API credentials not provided. Some functions will be limited.")
            self.client = None
        else:
            try:
                self.client = Client(
                    api_key=self.api_key,
                    api_secret=self.api_secret,
                    testnet=testnet
                )
                logger.info("Binance client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Binance client: {e}")
                self.client = None
        
        self.last_request_time = 0
        self.min_request_interval = 0.1  # 100ms between requests

    def _rate_limit(self):
        """Enforce rate limiting"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            time.sleep(self.min_request_interval - elapsed)
        self.last_request_time = time.time()

    def get_klines(self, symbol: str, interval: str, start_str: Optional[str] = None, 
                   end_str: Optional[str] = None, limit: int = 500) -> List[List]:
        """
        Get candlestick data (public endpoint - no API keys required)
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            interval: Kline interval (1m, 5m, 1h, 1d, etc.)
            start_str: Start date string (YYYY-MM-DD)
            end_str: End date string (YYYY-MM-DD)
            limit: Number of klines to retrieve
            
        Returns:
            List of kline data
        """
        # Use public client if no credentials (historical data is public)
        client_to_use = self.client
        if not client_to_use:
            from binance.client import Client as PublicClient
            client_to_use = PublicClient()
            logger.info("Using public Binance API (no credentials required for historical data)")
        
        self._rate_limit()
        
        try:
            if start_str and end_str:
                # get_historical_klines(symbol, interval, start_str, end_str)
                klines = client_to_use.get_historical_klines(
                    symbol, interval, start_str, end_str
                )
            else:
                klines = client_to_use.get_klines(symbol=symbol, interval=interval, limit=limit)
            
            logger.debug(f"Retrieved {len(klines)} klines for {symbol}")
            return klines
            
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting klines: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting klines: {e}")
            raise

    def get_symbol_ticker(self, symbol: str) -> Dict:
        """
        Get 24h ticker price statistics
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            
        Returns:
            Ticker data dictionary
        """
        if not self.client:
            # Use public endpoint if no credentials
            from binance.client import Client as PublicClient
            public_client = PublicClient()
            self._rate_limit()
            return public_client.get_symbol_ticker(symbol=symbol)
        
        self._rate_limit()
        
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return ticker
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting ticker: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting ticker: {e}")
            raise

    def get_account_balance(self) -> Dict:
        """
        Get account balance
        
        Returns:
            Account balance dictionary
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            account = self.client.get_account()
            return account
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting account: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting account: {e}")
            raise

    def create_order(self, symbol: str, side: str, order_type: str, 
                    quantity: Optional[float] = None, price: Optional[float] = None,
                    time_in_force: str = 'GTC') -> Dict:
        """
        Create an order
        
        Args:
            symbol: Trading pair
            side: 'BUY' or 'SELL'
            order_type: 'MARKET', 'LIMIT', etc.
            quantity: Order quantity
            price: Order price (required for LIMIT orders)
            time_in_force: Time in force (GTC, IOC, FOK)
            
        Returns:
            Order response dictionary
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            if order_type == 'MARKET':
                order = self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type=order_type,
                    quantity=quantity
                )
            elif order_type == 'LIMIT':
                if not price:
                    raise ValueError("Price required for LIMIT orders")
                order = self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type=order_type,
                    timeInForce=time_in_force,
                    quantity=quantity,
                    price=price
                )
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            logger.info(f"Order created: {side} {quantity} {symbol} @ {price if price else 'MARKET'}")
            return order
            
        except BinanceOrderException as e:
            logger.error(f"Binance order error: {e}")
            raise
        except BinanceAPIException as e:
            logger.error(f"Binance API error creating order: {e}")
            raise
        except Exception as e:
            logger.error(f"Error creating order: {e}")
            raise

    def cancel_order(self, symbol: str, order_id: int) -> Dict:
        """
        Cancel an order
        
        Args:
            symbol: Trading pair
            order_id: Order ID to cancel
            
        Returns:
            Cancellation response
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            result = self.client.cancel_order(symbol=symbol, orderId=order_id)
            logger.info(f"Order {order_id} cancelled for {symbol}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Binance API error cancelling order: {e}")
            raise
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            raise

    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """
        Get open orders
        
        Args:
            symbol: Optional trading pair filter
            
        Returns:
            List of open orders
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            if symbol:
                orders = self.client.get_open_orders(symbol=symbol)
            else:
                orders = self.client.get_open_orders()
            return orders
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting open orders: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting open orders: {e}")
            raise

    def get_all_orders(self, symbol: str, limit: int = 500) -> List[Dict]:
        """
        Get all orders (filled, cancelled, etc.) for a symbol
        
        Args:
            symbol: Trading pair
            limit: Maximum number of orders to retrieve
            
        Returns:
            List of all orders
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            orders = self.client.get_all_orders(symbol=symbol, limit=limit)
            return orders
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting all orders: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting all orders: {e}")
            raise

    def get_order(self, symbol: str, order_id: int) -> Dict:
        """
        Get order status by order ID
        
        Args:
            symbol: Trading pair
            order_id: Order ID
            
        Returns:
            Order details
        """
        if not self.client:
            raise ValueError("Binance client not initialized. Provide API credentials.")
        
        self._rate_limit()
        
        try:
            order = self.client.get_order(symbol=symbol, orderId=order_id)
            return order
        except BinanceAPIException as e:
            logger.error(f"Binance API error getting order: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting order: {e}")
            raise

