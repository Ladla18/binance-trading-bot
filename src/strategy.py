"""
Backtrader Strategy: RSI + Moving Average Crossover
"""

import backtrader as bt
import logging

logger = logging.getLogger(__name__)


class RSI_MA_Strategy(bt.Strategy):
    """
    Trading strategy using RSI and Moving Average crossover
    
    Entry Conditions:
    - RSI < oversold threshold (default 30)
    - Fast MA crosses above Slow MA (Golden Cross)
    
    Exit Conditions:
    - RSI > overbought threshold (default 70)
    - Stop loss triggered
    - Take profit triggered
    """
    
    params = (
        ('rsi_period', 14),
        ('rsi_oversold', 30),
        ('rsi_overbought', 70),
        ('fast_ma_period', 50),
        ('slow_ma_period', 200),
        ('stop_loss_pct', 2.0),  # 2% stop loss
        ('take_profit_pct', 5.0),  # 5% take profit
        ('printlog', False),
    )

    def __init__(self):
        """Initialize indicators and trading variables"""
        # Price data
        self.dataclose = self.datas[0].close
        self.datahigh = self.datas[0].high
        self.datalow = self.datas[0].low
        
        # RSI indicator
        self.rsi = bt.indicators.RSI(
            self.datas[0],
            period=self.params.rsi_period
        )
        
        # Moving averages
        self.fast_ma = bt.indicators.SMA(
            self.datas[0],
            period=self.params.fast_ma_period
        )
        self.slow_ma = bt.indicators.SMA(
            self.datas[0],
            period=self.params.slow_ma_period
        )
        
        # MA crossover indicator
        self.crossover = bt.indicators.CrossOver(self.fast_ma, self.slow_ma)
        
        # Trading variables
        self.order = None
        self.buyprice = None
        self.buycomm = None
        self.stop_loss_order = None
        self.take_profit_order = None
        
        # Performance tracking
        self.trade_count = 0
        self.win_count = 0
        self.loss_count = 0

    def log(self, txt, dt=None):
        """Logging function"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'{dt.isoformat()}, {txt}')

    def notify_order(self, order):
        """Called when order status changes"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    f'BUY EXECUTED, Price: {order.executed.price:.2f}, '
                    f'Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}'
                )
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(
                    f'SELL EXECUTED, Price: {order.executed.price:.2f}, '
                    f'Cost: {order.executed.value:.2f}, Comm: {order.executed.comm:.2f}'
                )
                
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('Order Canceled/Margin/Rejected')
        
        self.order = None

    def notify_trade(self, trade):
        """Called when a trade closes"""
        if not trade.isclosed:
            return
        
        self.trade_count += 1
        pnl = trade.pnl
        pnlcomm = trade.pnlcomm
        
        if pnlcomm > 0:
            self.win_count += 1
            self.log(f'TRADE PROFIT, GROSS: {pnl:.2f}, NET: {pnlcomm:.2f}')
        else:
            self.loss_count += 1
            self.log(f'TRADE LOSS, GROSS: {pnl:.2f}, NET: {pnlcomm:.2f}')

    def next(self):
        """Called on each bar"""
        # Log current values
        self.log(
            f'Close: {self.dataclose[0]:.2f}, RSI: {self.rsi[0]:.2f}, '
            f'Fast MA: {self.fast_ma[0]:.2f}, Slow MA: {self.slow_ma[0]:.2f}',
            dt=self.datas[0].datetime.date(0)
        )
        
        # Check if we have an order pending
        if self.order:
            return
        
        # Check if we are in the market
        if not self.position:
            # Not in market - look for entry signal
            entry_signal = (
                self.rsi[0] < self.params.rsi_oversold and  # RSI oversold
                self.crossover[0] > 0  # Fast MA crosses above Slow MA
            )
            
            if entry_signal:
                self.log(f'BUY CREATE, Price: {self.dataclose[0]:.2f}')
                self.order = self.buy()
                
        else:
            # In market - look for exit signal
            exit_signal = (
                self.rsi[0] > self.params.rsi_overbought  # RSI overbought
            )
            
            if exit_signal:
                self.log(f'SELL CREATE, Price: {self.dataclose[0]:.2f}')
                self.order = self.sell()
                
            # Check stop loss and take profit
            elif self.buyprice:
                # Calculate stop loss price
                stop_loss_price = self.buyprice * (1 - self.params.stop_loss_pct / 100)
                
                # Calculate take profit price
                take_profit_price = self.buyprice * (1 + self.params.take_profit_pct / 100)
                
                # Check if stop loss triggered
                if self.datalow[0] <= stop_loss_price:
                    self.log(f'STOP LOSS TRIGGERED, Price: {self.dataclose[0]:.2f}')
                    self.order = self.sell()
                
                # Check if take profit triggered
                elif self.datahigh[0] >= take_profit_price:
                    self.log(f'TAKE PROFIT TRIGGERED, Price: {self.dataclose[0]:.2f}')
                    self.order = self.sell()

    def stop(self):
        """Called when strategy stops"""
        win_rate = (self.win_count / self.trade_count * 100) if self.trade_count > 0 else 0
        self.log(
            f'RSI Period: {self.params.rsi_period}, '
            f'Fast MA: {self.params.fast_ma_period}, '
            f'Slow MA: {self.params.slow_ma_period}, '
            f'Total Trades: {self.trade_count}, '
            f'Wins: {self.win_count}, Losses: {self.loss_count}, '
            f'Win Rate: {win_rate:.2f}%',
            dt=self.datas[0].datetime.date(0)
        )

