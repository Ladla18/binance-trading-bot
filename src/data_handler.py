"""
Data Handler for Binance Market Data
Fetches historical data and converts to Backtrader format
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple
import logging
import backtrader as bt

try:
    from .binance_client import BinanceClient
except ImportError:
    from binance_client import BinanceClient

logger = logging.getLogger(__name__)


class DataHandler:
    """Handles data fetching and conversion for Backtrader"""

    def __init__(self, binance_client: BinanceClient):
        """
        Initialize data handler
        
        Args:
            binance_client: BinanceClient instance
        """
        self.client = binance_client

    def fetch_historical_data(self, symbol: str, interval: str, 
                            start_date: str, end_date: str) -> pd.DataFrame:
        """
        Fetch historical candlestick data from Binance
        
        Args:
            symbol: Trading pair (e.g., 'BTCUSDT')
            interval: Kline interval (1m, 5m, 1h, 1d, etc.)
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            logger.info(f"Fetching historical data for {symbol} from {start_date} to {end_date}")
            klines = self.client.get_klines(symbol, interval, start_date, end_date)
            
            if not klines:
                raise ValueError(f"No data retrieved for {symbol}")
            
            # Convert to DataFrame
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])
            
            # Convert data types
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['open'] = df['open'].astype(float)
            df['high'] = df['high'].astype(float)
            df['low'] = df['low'].astype(float)
            df['close'] = df['close'].astype(float)
            df['volume'] = df['volume'].astype(float)
            
            # Set timestamp as index
            df.set_index('timestamp', inplace=True)
            
            # Select only OHLCV columns
            df = df[['open', 'high', 'low', 'close', 'volume']]
            
            logger.info(f"Retrieved {len(df)} candles for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching historical data: {e}")
            raise

    def create_backtrader_feed(self, df: pd.DataFrame) -> bt.feeds.PandasData:
        """
        Convert pandas DataFrame to Backtrader data feed
        
        Args:
            df: DataFrame with OHLCV data (index must be datetime)
            
        Returns:
            Backtrader PandasData feed
        """
        try:
            # Ensure index is datetime
            if not isinstance(df.index, pd.DatetimeIndex):
                raise ValueError("DataFrame index must be DatetimeIndex")
            
            # Create Backtrader data feed
            data_feed = bt.feeds.PandasData(
                dataname=df,
                datetime=None,  # Use index as datetime
                open=0,
                high=1,
                low=2,
                close=3,
                volume=4,
                openinterest=-1  # No open interest for spot
            )
            
            logger.debug(f"Created Backtrader feed with {len(df)} bars")
            return data_feed
            
        except Exception as e:
            logger.error(f"Error creating Backtrader feed: {e}")
            raise

    def get_latest_price(self, symbol: str) -> float:
        """
        Get latest price for a symbol
        
        Args:
            symbol: Trading pair
            
        Returns:
            Current price
        """
        try:
            ticker = self.client.get_symbol_ticker(symbol)
            price = float(ticker['price'])
            logger.debug(f"Latest price for {symbol}: {price}")
            return price
        except Exception as e:
            logger.error(f"Error getting latest price: {e}")
            raise

    def validate_data(self, df: pd.DataFrame) -> bool:
        """
        Validate data quality
        
        Args:
            df: DataFrame to validate
            
        Returns:
            True if valid, raises exception if invalid
        """
        if df.empty:
            raise ValueError("DataFrame is empty")
        
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        # Check for NaN values
        if df[required_columns].isna().any().any():
            logger.warning("DataFrame contains NaN values")
            df[required_columns] = df[required_columns].fillna(method='ffill')
        
        # Check for negative values
        if (df[['open', 'high', 'low', 'close', 'volume']] < 0).any().any():
            raise ValueError("DataFrame contains negative values")
        
        # Check high >= low
        if (df['high'] < df['low']).any():
            raise ValueError("High prices are less than low prices")
        
        logger.debug("Data validation passed")
        return True

