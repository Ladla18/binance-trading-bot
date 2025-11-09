# Binance Trading Bot Framework

A beginner-friendly Python algorithmic trading system for Binance spot trading, featuring backtesting with Backtrader, paper trading, and a simple RSI + Moving Average crossover strategy.

## Features

- **Backtesting**: Test strategies on historical data using Backtrader framework
- **Paper Trading**: Simulate live trading without real money
- **Risk Management**: Built-in position sizing, stop-loss, and take-profit
- **Technical Indicators**: RSI and Moving Average crossover strategy
- **Safety First**: Dry-run mode by default, comprehensive logging

## Architecture

- **Backtrader**: Industry-standard backtesting framework
- **Python-Binance**: Binance API integration
- **Modular Design**: Separate modules for strategy, risk management, data handling

## Installation

### Prerequisites

- Python 3.9 or higher
- Binance account (optional, for live trading)

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your settings:
   - Copy `config/.env.example` to `config/.env` (optional, only needed for live trading)
   - Edit `config/config.yaml` to adjust strategy parameters

## Configuration

### Strategy Parameters (`config/config.yaml`)

```yaml
strategy:
  rsi_period: 14              # RSI calculation period
  rsi_oversold: 30            # RSI buy threshold
  rsi_overbought: 70          # RSI sell threshold
  fast_ma_period: 50          # Fast moving average period
  slow_ma_period: 200         # Slow moving average period
  stop_loss_pct: 2.0          # Stop loss percentage
  take_profit_pct: 5.0        # Take profit percentage
  max_risk_per_trade: 2.0     # Maximum risk per trade (%)

trading:
  symbol: "BTCUSDT"           # Trading pair
  initial_cash: 10000.0        # Starting capital
  commission: 0.001           # Trading commission (0.1%)
  max_position_size: 0.95     # Maximum position size (95%)

backtesting:
  start_date: "2023-01-01"    # Backtest start date
  end_date: "2024-01-01"      # Backtest end date
  timeframe: "1d"              # Candle interval (1m, 5m, 1h, 1d, etc.)
```

### Environment Variables (Optional)

Create `config/.env` file:
```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
TRADING_MODE=paper
DRY_RUN=true
```

**Important**: Never commit your `.env` file to version control!

## Usage

### Backtesting

Test your strategy on historical data:

```bash
python main.py --mode backtest
```

This will:
- Fetch historical data from Binance
- Run the strategy through the data
- Display performance metrics (Sharpe ratio, drawdown, win rate, etc.)

### Paper Trading

Simulate live trading with real-time market data:

```bash
python main.py --mode paper
```

This will:
- Connect to Binance for real-time prices
- Execute simulated trades based on strategy signals
- Track virtual portfolio and P&L
- Run until stopped (Ctrl+C)

### View Orders

**For Binance Testnet Orders:**
- View online: https://testnet.binance.vision/ (login with testnet account)
- View via script: `python view_orders.py --symbol BTCUSDT --testnet`

**For Simulated Orders:**
- Check logs: `logs/trading.log`
- Orders are logged in real-time during paper trading

**View orders programmatically:**
```bash
# View testnet orders
python view_orders.py --symbol BTCUSDT --testnet

# View mainnet orders (if configured)
python view_orders.py --symbol BTCUSDT --mainnet
```

### Live Trading

**⚠️ WARNING: Live trading is not implemented for safety. Use paper trading to test your strategy first.**

## Strategy Overview

### RSI + Moving Average Crossover Strategy

**Entry Conditions:**
- RSI < 30 (oversold)
- Fast MA (50) crosses above Slow MA (200) - Golden Cross

**Exit Conditions:**
- RSI > 70 (overbought)
- Stop loss triggered (2% default)
- Take profit triggered (5% default)

### Risk Management

- **Position Sizing**: Maximum 2% risk per trade
- **Stop Loss**: 2% default (configurable)
- **Take Profit**: 5% default (configurable)
- **Maximum Position**: 95% of portfolio

## Project Structure

```
cryptoalgo/
├── config/
│   ├── config.yaml          # Strategy configuration
│   └── .env.example         # Environment variables template
├── src/
│   ├── binance_client.py    # Binance API wrapper
│   ├── data_handler.py      # Data fetching and conversion
│   ├── strategy.py          # Backtrader strategy class
│   ├── backtester.py        # Backtesting engine
│   ├── paper_trader.py      # Paper trading simulator
│   ├── risk_manager.py       # Risk management
│   └── logger.py            # Logging configuration
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Understanding the Results

### Backtest Metrics

- **Total Return**: Profit/loss in dollars and percentage
- **Sharpe Ratio**: Risk-adjusted return (higher is better, >1 is good)
- **Max Drawdown**: Largest peak-to-trough decline
- **Win Rate**: Percentage of winning trades
- **Average Win/Loss**: Average profit per winning/losing trade

### Interpreting Results

- **Positive Total Return**: Strategy is profitable (on historical data)
- **Sharpe Ratio > 1**: Good risk-adjusted returns
- **Win Rate > 50%**: More winning trades than losing
- **Low Max Drawdown**: Strategy has controlled losses

**Remember**: Past performance doesn't guarantee future results. Always test in paper trading before live trading.

## Customization

### Adjusting Strategy Parameters

Edit `config/config.yaml` to change:
- RSI periods and thresholds
- Moving average periods
- Stop loss and take profit levels
- Risk per trade

### Creating Your Own Strategy

1. Create a new strategy class in `src/strategy.py` (or new file)
2. Inherit from `backtrader.Strategy`
3. Implement `__init__()` for indicators
4. Implement `next()` for entry/exit logic
5. Update `backtester.py` to use your strategy

## Troubleshooting

### "Binance client not initialized"

- For backtesting: Not needed, historical data is public
- For paper trading: Optional, but recommended for real-time prices
- Create `config/.env` with API keys if needed

### "No data retrieved"

- Check your internet connection
- Verify the symbol exists on Binance (e.g., "BTCUSDT")
- Check date range is valid

### Import Errors

- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Use Python 3.9 or higher

## Safety Guidelines

1. **Always backtest first**: Test on historical data before paper trading
2. **Paper trade extensively**: Test in real-time without real money
3. **Start small**: If live trading, start with minimal amounts
4. **Monitor actively**: Don't leave trading bots unattended
5. **Use stop losses**: Always set stop losses to limit losses
6. **Never risk more than you can afford to lose**

## Limitations

- **Not financial advice**: This is educational software, not investment advice
- **No guarantee of profits**: Trading involves risk of loss
- **Market conditions change**: Strategies that worked in the past may not work in the future
- **API limitations**: Binance has rate limits and may restrict API access

## Next Steps

1. **Backtest different parameters**: Try different RSI/MA periods
2. **Test on different symbols**: Try ETHUSDT, BNBUSDT, etc.
3. **Add more indicators**: MACD, Bollinger Bands, etc.
4. **Improve risk management**: Add trailing stops, position scaling
5. **Paper trade for weeks**: Test in various market conditions

## Resources

- [Backtrader Documentation](https://www.backtrader.com/docu/)
- [Binance API Documentation](https://binance-docs.github.io/apidocs/spot/en/)
- [Technical Analysis Basics](https://www.investopedia.com/technical-analysis-4689657)

## License

This project is for educational purposes only. Use at your own risk.

## Disclaimer

**This software is provided "as is" without warranty of any kind. Trading cryptocurrencies involves substantial risk of loss. Past performance does not guarantee future results. Always do your own research and never invest more than you can afford to lose.**

