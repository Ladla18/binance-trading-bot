"""
Backtrader Backtesting Engine
Sets up and runs backtests using Backtrader framework
"""

import backtrader as bt
import logging
from typing import Dict, Optional

try:
    from .strategy import RSI_MA_Strategy
    from .data_handler import DataHandler
except ImportError:
    from strategy import RSI_MA_Strategy
    from data_handler import DataHandler

logger = logging.getLogger(__name__)


class Backtester:
    """Backtesting engine using Backtrader"""
    
    def __init__(self, data_handler: DataHandler, initial_cash: float = 10000.0, 
                 commission: float = 0.001):
        """
        Initialize backtester
        
        Args:
            data_handler: DataHandler instance
            initial_cash: Starting capital
            commission: Commission rate (0.001 = 0.1%)
        """
        self.data_handler = data_handler
        self.initial_cash = initial_cash
        self.commission = commission
        self.cerebro = None
        logger.info(f"Backtester initialized with initial_cash={initial_cash}, commission={commission}")

    def setup_cerebro(self, strategy_params: Dict) -> bt.Cerebro:
        """
        Setup Backtrader Cerebro engine
        
        Args:
            strategy_params: Dictionary of strategy parameters
            
        Returns:
            Configured Cerebro instance
        """
        # Create Cerebro engine
        cerebro = bt.Cerebro()
        
        # Set initial cash
        cerebro.broker.setcash(self.initial_cash)
        
        # Set commission
        cerebro.broker.setcommission(commission=self.commission)
        
        # Add strategy with parameters
        cerebro.addstrategy(RSI_MA_Strategy, **strategy_params)
        
        # Set position sizing (use 95% of available cash)
        cerebro.addsizer(bt.sizers.PercentSizer, percents=95)
        
        # Add analyzers for performance metrics
        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
        cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        
        self.cerebro = cerebro
        logger.info("Cerebro engine configured")
        return cerebro

    def run_backtest(self, symbol: str, interval: str, start_date: str, end_date: str,
                    strategy_params: Dict) -> Dict:
        """
        Run backtest
        
        Args:
            symbol: Trading pair
            interval: Kline interval
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            strategy_params: Strategy parameters
            
        Returns:
            Dictionary with backtest results
        """
        try:
            logger.info(f"Starting backtest for {symbol} from {start_date} to {end_date}")
            
            # Fetch historical data
            df = self.data_handler.fetch_historical_data(symbol, interval, start_date, end_date)
            
            # Validate data
            self.data_handler.validate_data(df)
            
            # Create Backtrader data feed
            data_feed = self.data_handler.create_backtrader_feed(df)
            
            # Setup Cerebro
            cerebro = self.setup_cerebro(strategy_params)
            
            # Add data feed
            cerebro.adddata(data_feed)
            
            # Run backtest
            logger.info("Running backtest...")
            strategies = cerebro.run()
            strategy = strategies[0]
            
            # Get final portfolio value
            final_value = cerebro.broker.getvalue()
            
            # Get analyzers
            sharpe = strategy.analyzers.sharpe.get_analysis()
            drawdown = strategy.analyzers.drawdown.get_analysis()
            returns = strategy.analyzers.returns.get_analysis()
            trades = strategy.analyzers.trades.get_analysis()
            
            # Compile results
            sharpe_value = sharpe.get('sharperatio')
            if sharpe_value is None:
                sharpe_value = 0.0
            
            max_dd = drawdown.get('max', {})
            max_drawdown_value = max_dd.get('drawdown', 0) or 0
            max_drawdown_pct_value = max_dd.get('drawdown', 0) or 0
            
            avg_win = trades.get('won', {}).get('pnl', {}).get('average')
            avg_loss = trades.get('lost', {}).get('pnl', {}).get('average')
            
            results = {
                'initial_cash': self.initial_cash,
                'final_value': final_value,
                'total_return': final_value - self.initial_cash,
                'total_return_pct': ((final_value - self.initial_cash) / self.initial_cash) * 100,
                'sharpe_ratio': sharpe_value,
                'max_drawdown': max_drawdown_value,
                'max_drawdown_pct': max_drawdown_pct_value,
                'total_trades': trades.get('total', {}).get('total', 0),
                'won': trades.get('won', {}).get('total', 0),
                'lost': trades.get('lost', {}).get('total', 0),
                'win_rate': (trades.get('won', {}).get('total', 0) / 
                           trades.get('total', {}).get('total', 1)) * 100 if trades.get('total', {}).get('total', 0) > 0 else 0,
                'average_win': avg_win if avg_win is not None else 0.0,
                'average_loss': avg_loss if avg_loss is not None else 0.0,
            }
            
            logger.info(f"Backtest completed. Final value: {final_value:.2f}, "
                       f"Return: {results['total_return_pct']:.2f}%")
            
            return results
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            raise

    def plot_results(self, save_path: Optional[str] = None):
        """
        Plot backtest results
        
        Args:
            save_path: Optional path to save plot
        """
        if not self.cerebro:
            raise ValueError("No backtest has been run yet")
        
        try:
            logger.info("Generating backtest plot...")
            self.cerebro.plot(style='candlestick', barup='green', bardown='red')
            
            if save_path:
                # Note: Backtrader's plot() doesn't directly support saving
                # You may need to use matplotlib to save the figure
                logger.info(f"Plot would be saved to {save_path} (manual save required)")
                
        except Exception as e:
            logger.error(f"Error plotting results: {e}")
            raise

    def print_results(self, results: Dict):
        """
        Print backtest results in a readable format
        
        Args:
            results: Results dictionary from run_backtest
        """
        def safe_format(value, format_str=".2f", default="N/A"):
            """Safely format a value, handling None"""
            if value is None:
                return default
            try:
                return f"{value:{format_str}}"
            except (TypeError, ValueError):
                return str(value) if value is not None else default
        
        print("\n" + "="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        print(f"Initial Cash:        ${results['initial_cash']:,.2f}")
        print(f"Final Value:         ${results['final_value']:,.2f}")
        print(f"Total Return:        ${results['total_return']:,.2f} ({results['total_return_pct']:.2f}%)")
        print(f"\nPerformance Metrics:")
        print(f"Sharpe Ratio:        {safe_format(results['sharpe_ratio'])}")
        print(f"Max Drawdown:        {safe_format(results['max_drawdown'])} ({safe_format(results['max_drawdown_pct'])}%)")
        print(f"\nTrading Statistics:")
        print(f"Total Trades:        {results['total_trades']}")
        print(f"Winning Trades:      {results['won']}")
        print(f"Losing Trades:       {results['lost']}")
        print(f"Win Rate:            {safe_format(results['win_rate'], '.2f', '0.00')}%")
        print(f"Average Win:         ${safe_format(results['average_win'])}")
        print(f"Average Loss:        ${safe_format(results['average_loss'])}")
        print("="*60 + "\n")

