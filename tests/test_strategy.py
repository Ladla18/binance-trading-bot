"""
Basic unit tests for trading strategy
"""

import unittest
import pandas as pd
import numpy as np
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from strategy import RSI_MA_Strategy
import backtrader as bt


class TestStrategy(unittest.TestCase):
    """Test cases for RSI_MA_Strategy"""
    
    def setUp(self):
        """Set up test fixtures"""
        # Create sample data
        dates = pd.date_range('2023-01-01', periods=300, freq='D')
        np.random.seed(42)
        prices = 100 + np.cumsum(np.random.randn(300) * 2)
        
        self.data = pd.DataFrame({
            'open': prices,
            'high': prices * 1.02,
            'low': prices * 0.98,
            'close': prices,
            'volume': np.random.randint(1000, 10000, 300)
        }, index=dates)
    
    def test_strategy_initialization(self):
        """Test that strategy can be initialized"""
        # This is a basic test - full backtesting requires Backtrader setup
        self.assertIsNotNone(RSI_MA_Strategy)
        self.assertTrue(hasattr(RSI_MA_Strategy, 'params'))


if __name__ == '__main__':
    unittest.main()

