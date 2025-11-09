"""
Risk Management Module
Handles position sizing, stop-loss, take-profit calculations
"""

import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class RiskManager:
    """Manages risk for trading positions"""
    
    def __init__(self, max_risk_per_trade: float = 2.0, max_position_size: float = 0.95):
        """
        Initialize risk manager
        
        Args:
            max_risk_per_trade: Maximum risk per trade as percentage of portfolio (default 2%)
            max_position_size: Maximum position size as percentage of portfolio (default 95%)
        """
        self.max_risk_per_trade = max_risk_per_trade
        self.max_position_size = max_position_size
        logger.info(f"Risk Manager initialized: max_risk={max_risk_per_trade}%, max_position={max_position_size*100}%")

    def calculate_position_size(self, portfolio_value: float, entry_price: float, 
                               stop_loss_price: float) -> float:
        """
        Calculate position size based on risk management rules
        
        Args:
            portfolio_value: Total portfolio value
            entry_price: Entry price for the trade
            stop_loss_price: Stop loss price
            
        Returns:
            Position size (quantity to buy)
        """
        try:
            # Calculate risk per share
            risk_per_share = abs(entry_price - stop_loss_price)
            
            if risk_per_share <= 0:
                logger.warning("Invalid stop loss price. Risk per share is zero or negative.")
                return 0.0
            
            # Calculate maximum risk amount (2% of portfolio)
            max_risk_amount = portfolio_value * (self.max_risk_per_trade / 100)
            
            # Calculate position size based on risk
            position_size_by_risk = max_risk_amount / risk_per_share
            
            # Calculate maximum position size (95% of portfolio)
            max_position_value = portfolio_value * self.max_position_size
            position_size_by_capital = max_position_value / entry_price
            
            # Use the smaller of the two (risk-based or capital-based)
            position_size = min(position_size_by_risk, position_size_by_capital)
            
            logger.debug(
                f"Position size calculated: {position_size:.6f} "
                f"(risk-based: {position_size_by_risk:.6f}, "
                f"capital-based: {position_size_by_capital:.6f})"
            )
            
            return max(0.0, position_size)
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0

    def calculate_stop_loss_price(self, entry_price: float, stop_loss_pct: float, 
                                  is_long: bool = True) -> float:
        """
        Calculate stop loss price
        
        Args:
            entry_price: Entry price
            stop_loss_pct: Stop loss percentage
            is_long: True for long position, False for short
            
        Returns:
            Stop loss price
        """
        if is_long:
            stop_loss_price = entry_price * (1 - stop_loss_pct / 100)
        else:
            stop_loss_price = entry_price * (1 + stop_loss_pct / 100)
        
        logger.debug(f"Stop loss calculated: {stop_loss_price:.2f} for entry {entry_price:.2f}")
        return stop_loss_price

    def calculate_take_profit_price(self, entry_price: float, take_profit_pct: float, 
                                    is_long: bool = True) -> float:
        """
        Calculate take profit price
        
        Args:
            entry_price: Entry price
            take_profit_pct: Take profit percentage
            is_long: True for long position, False for short
            
        Returns:
            Take profit price
        """
        if is_long:
            take_profit_price = entry_price * (1 + take_profit_pct / 100)
        else:
            take_profit_price = entry_price * (1 - take_profit_pct / 100)
        
        logger.debug(f"Take profit calculated: {take_profit_price:.2f} for entry {entry_price:.2f}")
        return take_profit_price

    def validate_trade(self, portfolio_value: float, position_size: float, 
                      entry_price: float) -> Tuple[bool, Optional[str]]:
        """
        Validate if a trade meets risk management criteria
        
        Args:
            portfolio_value: Total portfolio value
            position_size: Proposed position size
            entry_price: Entry price
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check position size is positive
            if position_size <= 0:
                return False, "Position size must be positive"
            
            # Check position value doesn't exceed maximum
            position_value = position_size * entry_price
            max_position_value = portfolio_value * self.max_position_size
            
            if position_value > max_position_value:
                return False, f"Position value {position_value:.2f} exceeds maximum {max_position_value:.2f}"
            
            # Check we have enough capital
            if position_value > portfolio_value:
                return False, f"Insufficient capital. Need {position_value:.2f}, have {portfolio_value:.2f}"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error validating trade: {e}")
            return False, str(e)

    def calculate_risk_reward_ratio(self, entry_price: float, stop_loss_price: float, 
                                    take_profit_price: float) -> float:
        """
        Calculate risk-reward ratio
        
        Args:
            entry_price: Entry price
            stop_loss_price: Stop loss price
            take_profit_price: Take profit price
            
        Returns:
            Risk-reward ratio
        """
        try:
            risk = abs(entry_price - stop_loss_price)
            reward = abs(take_profit_price - entry_price)
            
            if risk <= 0:
                return 0.0
            
            ratio = reward / risk
            logger.debug(f"Risk-reward ratio: {ratio:.2f}")
            return ratio
            
        except Exception as e:
            logger.error(f"Error calculating risk-reward ratio: {e}")
            return 0.0

