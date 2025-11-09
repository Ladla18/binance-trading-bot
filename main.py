"""
Main Entry Point for Binance Trading Bot
Supports backtesting, paper trading, and live trading modes
"""

import argparse
import os
import sys
import yaml
from dotenv import load_dotenv
import logging

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from binance_client import BinanceClient
from data_handler import DataHandler
from backtester import Backtester
from paper_trader import PaperTrader
from risk_manager import RiskManager
from logger import setup_logging

logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> dict:
    """
    Load configuration from YAML file
    
    Args:
        config_path: Path to config file
        
    Returns:
        Configuration dictionary
    """
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        raise


def run_backtest(config: dict):
    """Run backtesting mode"""
    logger.info("Starting backtest mode...")
    
    # Load environment variables
    load_dotenv()
    
    # Initialize components
    binance_client = BinanceClient()
    data_handler = DataHandler(binance_client)
    
    # Get strategy parameters
    strategy_params = config.get('strategy', {})
    trading_config = config.get('trading', {})
    backtest_config = config.get('backtesting', {})
    
    # Initialize backtester
    backtester = Backtester(
        data_handler=data_handler,
        initial_cash=trading_config.get('initial_cash', 10000.0),
        commission=trading_config.get('commission', 0.001)
    )
    
    # Prepare strategy parameters for Backtrader
    bt_strategy_params = {
        'rsi_period': strategy_params.get('rsi_period', 14),
        'rsi_oversold': strategy_params.get('rsi_oversold', 30),
        'rsi_overbought': strategy_params.get('rsi_overbought', 70),
        'fast_ma_period': strategy_params.get('fast_ma_period', 50),
        'slow_ma_period': strategy_params.get('slow_ma_period', 200),
        'stop_loss_pct': strategy_params.get('stop_loss_pct', 2.0),
        'take_profit_pct': strategy_params.get('take_profit_pct', 5.0),
        'printlog': True
    }
    
    # Run backtest
    results = backtester.run_backtest(
        symbol=trading_config.get('symbol', 'BTCUSDT'),
        interval=backtest_config.get('timeframe', '1d'),
        start_date=backtest_config.get('start_date', '2023-01-01'),
        end_date=backtest_config.get('end_date', '2024-01-01'),
        strategy_params=bt_strategy_params
    )
    
    # Print results
    backtester.print_results(results)
    
    logger.info("Backtest completed")


def run_paper_trading(config: dict):
    """Run paper trading mode"""
    logger.info("Starting paper trading mode...")
    
    # Load environment variables
    load_dotenv()
    
    # Check if using Binance Testnet (virtual orders through Binance API)
    use_testnet = os.getenv('USE_BINANCE_TESTNET', 'false').lower() == 'true'
    
    # Initialize components
    # For testnet, you need testnet API keys from https://testnet.binance.vision/
    binance_client = BinanceClient(testnet=use_testnet)
    data_handler = DataHandler(binance_client)
    
    # Get configuration
    strategy_params = config.get('strategy', {})
    trading_config = config.get('trading', {})
    paper_config = config.get('paper_trading', {})
    
    # Initialize risk manager
    risk_manager = RiskManager(
        max_risk_per_trade=strategy_params.get('max_risk_per_trade', 2.0),
        max_position_size=trading_config.get('max_position_size', 0.95)
    )
    
    # Initialize paper trader
    paper_trader = PaperTrader(
        binance_client=binance_client,
        data_handler=data_handler,
        risk_manager=risk_manager,
        initial_cash=trading_config.get('initial_cash', 10000.0),
        symbol=trading_config.get('symbol', 'BTCUSDT'),
        update_interval=paper_config.get('update_interval', 60)
    )
    
    # Run paper trading
    paper_trader.run(
        strategy_params=strategy_params,
        stop_loss_pct=strategy_params.get('stop_loss_pct', 2.0),
        take_profit_pct=strategy_params.get('take_profit_pct', 5.0)
    )


def run_live_trading(config: dict):
    """Run live trading mode (NOT IMPLEMENTED - use paper trading first)"""
    logger.warning("Live trading mode is not implemented for safety.")
    logger.warning("Please use paper trading mode to test your strategy first.")
    logger.warning("Live trading requires additional safety checks and is not recommended for beginners.")
    
    # This would require:
    # - Additional safety checks
    # - Confirmation prompts
    # - Emergency stop mechanisms
    # - Real-time monitoring
    # - Proper error handling for network issues
    
    raise NotImplementedError("Live trading not implemented. Use paper trading mode.")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Binance Trading Bot')
    parser.add_argument(
        '--mode',
        choices=['backtest', 'paper', 'live'],
        default='backtest',
        help='Trading mode (default: backtest)'
    )
    parser.add_argument(
        '--config',
        default='config/config.yaml',
        help='Path to config file (default: config/config.yaml)'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    
    # Setup logging
    log_config = config.get('logging', {})
    setup_logging(
        log_level=log_config.get('level', 'INFO'),
        log_file=log_config.get('file')
    )
    
    logger.info(f"Starting in {args.mode} mode")
    
    # Check for dry run mode
    load_dotenv()
    dry_run = os.getenv('DRY_RUN', 'true').lower() == 'true'
    if not dry_run and args.mode == 'live':
        logger.warning("DRY_RUN is false. Live trading is enabled.")
        response = input("Are you sure you want to trade with real money? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Live trading cancelled by user")
            return
    
    # Run selected mode
    try:
        if args.mode == 'backtest':
            run_backtest(config)
        elif args.mode == 'paper':
            run_paper_trading(config)
        elif args.mode == 'live':
            run_live_trading(config)
    except KeyboardInterrupt:
        logger.info("Trading stopped by user")
    except Exception as e:
        logger.error(f"Error in {args.mode} mode: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()

