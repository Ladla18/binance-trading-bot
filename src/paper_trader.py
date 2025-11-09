"""
Paper Trading Simulator
Simulates live trading without using real money
"""

import time
import logging
from datetime import datetime
from typing import Dict, Optional
import pandas as pd
import numpy as np

try:
    from .binance_client import BinanceClient
    from .data_handler import DataHandler
    from .risk_manager import RiskManager
except ImportError:
    from binance_client import BinanceClient
    from data_handler import DataHandler
    from risk_manager import RiskManager

logger = logging.getLogger(__name__)


class PaperTrader:
    """Paper trading simulator for testing strategies in real-time"""
    
    def __init__(self, binance_client: BinanceClient, data_handler: DataHandler,
                 risk_manager: RiskManager, initial_cash: float = 10000.0,
                 symbol: str = "BTCUSDT", update_interval: int = 60):
        """
        Initialize paper trader
        
        Args:
            binance_client: BinanceClient instance
            data_handler: DataHandler instance
            risk_manager: RiskManager instance
            initial_cash: Starting capital
            symbol: Trading pair
            update_interval: Seconds between signal checks
        """
        self.client = binance_client
        self.data_handler = data_handler
        self.risk_manager = risk_manager
        self.initial_cash = initial_cash
        self.symbol = symbol
        self.update_interval = update_interval
        
        # Portfolio state
        self.cash = initial_cash
        self.position = 0.0  # Quantity held
        self.entry_price = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        
        # Strategy state (simplified RSI + MA tracking)
        self.price_history = []
        self.rsi_values = []
        self.fast_ma_values = []
        self.slow_ma_values = []
        
        logger.info(f"Paper trader initialized: {symbol}, cash=${initial_cash:.2f}")

    def get_portfolio_value(self, current_price: float) -> float:
        """
        Calculate total portfolio value
        
        Args:
            current_price: Current market price
            
        Returns:
            Total portfolio value
        """
        position_value = self.position * current_price
        return self.cash + position_value

    def calculate_rsi(self, prices: list, period: int = 14) -> float:
        """
        Calculate RSI indicator
        
        Args:
            prices: List of prices
            period: RSI period
            
        Returns:
            RSI value
        """
        if len(prices) < period + 1:
            return 50.0  # Neutral RSI if not enough data
        
        prices_array = np.array(prices[-period-1:])
        deltas = np.diff(prices_array)
        
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi

    def calculate_ma(self, prices: list, period: int) -> float:
        """
        Calculate Simple Moving Average
        
        Args:
            prices: List of prices
            period: MA period
            
        Returns:
            MA value
        """
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        
        return np.mean(prices[-period:])

    def update_indicators(self, current_price: float, rsi_period: int = 14,
                         fast_ma_period: int = 50, slow_ma_period: int = 200):
        """
        Update technical indicators
        
        Args:
            current_price: Current market price
            rsi_period: RSI period
            fast_ma_period: Fast MA period
            slow_ma_period: Slow MA period
        """
        self.price_history.append(current_price)
        
        # Keep only necessary history
        max_history = max(slow_ma_period + 50, rsi_period + 50)
        if len(self.price_history) > max_history:
            self.price_history = self.price_history[-max_history:]
        
        # Calculate indicators
        rsi = self.calculate_rsi(self.price_history, rsi_period)
        fast_ma = self.calculate_ma(self.price_history, fast_ma_period)
        slow_ma = self.calculate_ma(self.price_history, slow_ma_period)
        
        self.rsi_values.append(rsi)
        self.fast_ma_values.append(fast_ma)
        self.slow_ma_values.append(slow_ma)
        
        # Keep indicator history manageable
        if len(self.rsi_values) > 100:
            self.rsi_values = self.rsi_values[-100:]
            self.fast_ma_values = self.fast_ma_values[-100:]
            self.slow_ma_values = self.slow_ma_values[-100:]

    def check_entry_signal(self, rsi_oversold: float = 30.0) -> bool:
        """
        Check for entry signal
        
        Args:
            rsi_oversold: RSI oversold threshold
            
        Returns:
            True if entry signal detected
        """
        if len(self.rsi_values) < 2 or len(self.fast_ma_values) < 2:
            return False
        
        current_rsi = self.rsi_values[-1]
        prev_rsi = self.rsi_values[-2]
        
        current_fast_ma = self.fast_ma_values[-1]
        current_slow_ma = self.slow_ma_values[-1]
        prev_fast_ma = self.fast_ma_values[-2]
        prev_slow_ma = self.slow_ma_values[-2]
        
        # Check RSI oversold
        rsi_oversold_signal = current_rsi < rsi_oversold
        
        # Check MA crossover (fast MA crosses above slow MA)
        ma_crossover = (prev_fast_ma <= prev_slow_ma) and (current_fast_ma > current_slow_ma)
        
        return rsi_oversold_signal and ma_crossover

    def check_exit_signal(self, rsi_overbought: float = 70.0) -> bool:
        """
        Check for exit signal
        
        Args:
            rsi_overbought: RSI overbought threshold
            
        Returns:
            True if exit signal detected
        """
        if len(self.rsi_values) < 1:
            return False
        
        current_rsi = self.rsi_values[-1]
        return current_rsi > rsi_overbought

    def execute_buy(self, price: float, quantity: float) -> bool:
        """
        Execute buy order
        
        Args:
            price: Buy price
            quantity: Quantity to buy
            
        Returns:
            True if successful
        """
        cost = price * quantity
        
        if cost > self.cash:
            logger.warning(f"Insufficient cash for buy order. Need ${cost:.2f}, have ${self.cash:.2f}")
            return False
        
        self.cash -= cost
        self.position += quantity
        self.entry_price = price
        self.total_trades += 1
        
        logger.info(f"BUY EXECUTED: {quantity:.6f} {self.symbol} @ ${price:.2f}, Cost: ${cost:.2f}")
        return True

    def execute_sell(self, price: float, quantity: Optional[float] = None) -> bool:
        """
        Execute sell order
        
        Args:
            price: Sell price
            quantity: Quantity to sell (None = sell all)
            
        Returns:
            True if successful
        """
        if quantity is None:
            quantity = self.position
        
        if quantity > self.position:
            logger.warning(f"Insufficient position for sell order. Need {quantity:.6f}, have {self.position:.6f}")
            return False
        
        proceeds = price * quantity
        
        # Calculate P&L
        pnl = (price - self.entry_price) * quantity
        pnl_pct = ((price - self.entry_price) / self.entry_price) * 100 if self.entry_price > 0 else 0
        
        self.cash += proceeds
        self.position -= quantity
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        logger.info(
            f"SELL EXECUTED: {quantity:.6f} {self.symbol} @ ${price:.2f}, "
            f"Proceeds: ${proceeds:.2f}, P&L: ${pnl:.2f} ({pnl_pct:.2f}%)"
        )
        
        if self.position == 0:
            self.entry_price = 0.0
        
        return True

    def execute_buy_via_api(self, price: float, quantity: float) -> bool:
        """
        Execute buy order via Binance Testnet API (virtual orders)
        
        Args:
            price: Buy price (for LIMIT orders) or None for MARKET
            quantity: Quantity to buy
            
        Returns:
            True if successful
        """
        try:
            # Use MARKET order for immediate execution
            order = self.client.create_order(
                symbol=self.symbol,
                side='BUY',
                order_type='MARKET',
                quantity=quantity
            )
            
            # Update portfolio state based on order execution
            executed_qty = float(order.get('executedQty', quantity))
            executed_price = float(order.get('fills', [{}])[0].get('price', price)) if order.get('fills') else price
            
            cost = executed_price * executed_qty
            
            self.cash -= cost
            self.position += executed_qty
            self.entry_price = executed_price
            self.total_trades += 1
            
            logger.info(
                f"BUY ORDER PLACED (Testnet): {executed_qty:.6f} {self.symbol} @ ${executed_price:.2f}, "
                f"Cost: ${cost:.2f}, Order ID: {order.get('orderId')}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Error placing buy order via API: {e}")
            return False

    def execute_sell_via_api(self, price: float, quantity: Optional[float] = None) -> bool:
        """
        Execute sell order via Binance Testnet API (virtual orders)
        
        Args:
            price: Sell price (for LIMIT orders) or None for MARKET
            quantity: Quantity to sell (None = sell all)
            
        Returns:
            True if successful
        """
        try:
            if quantity is None:
                quantity = self.position
            
            if quantity > self.position:
                logger.warning(f"Insufficient position for sell order. Need {quantity:.6f}, have {self.position:.6f}")
                return False
            
            # Use MARKET order for immediate execution
            order = self.client.create_order(
                symbol=self.symbol,
                side='SELL',
                order_type='MARKET',
                quantity=quantity
            )
            
            # Update portfolio state based on order execution
            executed_qty = float(order.get('executedQty', quantity))
            executed_price = float(order.get('fills', [{}])[0].get('price', price)) if order.get('fills') else price
            
            proceeds = executed_price * executed_qty
            pnl = (executed_price - self.entry_price) * executed_qty
            pnl_pct = ((executed_price - self.entry_price) / self.entry_price) * 100 if self.entry_price > 0 else 0
            
            self.cash += proceeds
            self.position -= executed_qty
            
            if pnl > 0:
                self.winning_trades += 1
            else:
                self.losing_trades += 1
            
            logger.info(
                f"SELL ORDER PLACED (Testnet): {executed_qty:.6f} {self.symbol} @ ${executed_price:.2f}, "
                f"Proceeds: ${proceeds:.2f}, P&L: ${pnl:.2f} ({pnl_pct:.2f}%), Order ID: {order.get('orderId')}"
            )
            
            if self.position == 0:
                self.entry_price = 0.0
            
            return True
            
        except Exception as e:
            logger.error(f"Error placing sell order via API: {e}")
            return False

    def run(self, strategy_params: Dict, stop_loss_pct: float = 2.0, 
            take_profit_pct: float = 5.0):
        """
        Run paper trading loop
        
        Args:
            strategy_params: Strategy parameters
            stop_loss_pct: Stop loss percentage
            take_profit_pct: Take profit percentage
        """
        logger.info("Starting paper trading...")
        
        try:
            while True:
                # Get current price
                current_price = self.data_handler.get_latest_price(self.symbol)
                
                # Update indicators
                self.update_indicators(
                    current_price,
                    rsi_period=strategy_params.get('rsi_period', 14),
                    fast_ma_period=strategy_params.get('fast_ma_period', 50),
                    slow_ma_period=strategy_params.get('slow_ma_period', 200)
                )
                
                portfolio_value = self.get_portfolio_value(current_price)
                
                # Log status
                logger.info(
                    f"Price: ${current_price:.2f}, "
                    f"RSI: {self.rsi_values[-1]:.2f}, "
                    f"Portfolio: ${portfolio_value:.2f} "
                    f"(Cash: ${self.cash:.2f}, Position: {self.position:.6f})"
                )
                
                # Check for entry signal
                if self.position == 0:
                    if self.check_entry_signal(strategy_params.get('rsi_oversold', 30)):
                        # Calculate position size
                        stop_loss_price = self.risk_manager.calculate_stop_loss_price(
                            current_price, stop_loss_pct
                        )
                        quantity = self.risk_manager.calculate_position_size(
                            portfolio_value, current_price, stop_loss_price
                        )
                        
                        # Validate trade
                        is_valid, error = self.risk_manager.validate_trade(
                            portfolio_value, quantity, current_price
                        )
                        
                        if is_valid and quantity > 0:
                            # Check if using Binance Testnet for real API orders
                            if self.client.client and self.client.testnet:
                                # Place order through Binance Testnet API
                                self.execute_buy_via_api(current_price, quantity)
                            else:
                                # Simulated order (current implementation)
                                self.execute_buy(current_price, quantity)
                
                # Check for exit signal
                elif self.position > 0:
                    exit_signal = False
                    exit_reason = ""
                    
                    # Check RSI exit
                    if self.check_exit_signal(strategy_params.get('rsi_overbought', 70)):
                        exit_signal = True
                        exit_reason = "RSI overbought"
                    
                    # Check stop loss
                    elif current_price <= self.entry_price * (1 - stop_loss_pct / 100):
                        exit_signal = True
                        exit_reason = "Stop loss"
                    
                    # Check take profit
                    elif current_price >= self.entry_price * (1 + take_profit_pct / 100):
                        exit_signal = True
                        exit_reason = "Take profit"
                    
                    if exit_signal:
                        logger.info(f"Exit signal detected: {exit_reason}")
                        # Check if using Binance Testnet for real API orders
                        if self.client.client and self.client.testnet:
                            # Place order through Binance Testnet API
                            self.execute_sell_via_api(current_price)
                        else:
                            # Simulated order (current implementation)
                            self.execute_sell(current_price)
                
                # Wait before next update
                time.sleep(self.update_interval)
                
        except KeyboardInterrupt:
            logger.info("Paper trading stopped by user")
            self.print_summary()
        except Exception as e:
            logger.error(f"Error in paper trading loop: {e}")
            raise

    def print_summary(self):
        """Print trading summary"""
        current_price = self.data_handler.get_latest_price(self.symbol)
        portfolio_value = self.get_portfolio_value(current_price)
        total_return = portfolio_value - self.initial_cash
        total_return_pct = (total_return / self.initial_cash) * 100
        
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        print("\n" + "="*60)
        print("PAPER TRADING SUMMARY")
        print("="*60)
        print(f"Initial Cash:        ${self.initial_cash:,.2f}")
        print(f"Final Portfolio:     ${portfolio_value:,.2f}")
        print(f"Total Return:        ${total_return:,.2f} ({total_return_pct:.2f}%)")
        print(f"\nTrading Statistics:")
        print(f"Total Trades:        {self.total_trades}")
        print(f"Winning Trades:      {self.winning_trades}")
        print(f"Losing Trades:       {self.losing_trades}")
        print(f"Win Rate:            {win_rate:.2f}%")
        print(f"\nCurrent Position:")
        print(f"Cash:                ${self.cash:,.2f}")
        print(f"Position:            {self.position:.6f} {self.symbol}")
        print("="*60 + "\n")

