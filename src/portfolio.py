"""
Portfolio Tracker module for MiMo Token Tools
Tracks token holdings and portfolio performance
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

from web3 import Web3
from web3.middleware import geth_poa_middleware
import pandas as pd

from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class TokenHolding:
    """Token holding information"""
    token_address: str
    token_symbol: str
    token_name: str
    balance: float
    balance_usd: float
    price_usd: float
    price_change_24h: float
    percentage_of_portfolio: float
    last_updated: datetime
    decimals: int = 18
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['last_updated'] = self.last_updated.isoformat()
        return data


@dataclass
class PortfolioSnapshot:
    """Portfolio snapshot"""
    timestamp: datetime
    total_value_usd: float
    total_tokens: int
    holdings: List[TokenHolding]
    performance_24h: float = 0.0
    performance_7d: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['holdings'] = [h.to_dict() for h in self.holdings]
        return data


class PortfolioTracker:
    """Portfolio tracker for MiMo Chain"""
    
    def __init__(self, chain: str = "mimo", config_path: Optional[str] = None):
        """
        Initialize portfolio tracker
        
        Args:
            chain: Chain name (mimo, ethereum, bsc)
            config_path: Path to config file
        """
        self.config = get_config(config_path)
        self.chain = chain
        
        # Get chain config
        chain_config = self.config.get_chain_config(chain)
        self.rpc_url = chain_config.get('rpc_url', 'https://rpc.mimo.com')
        self.chain_id = chain_config.get('chain_id', 1001)
        self.explorer_url = chain_config.get('explorer', 'https://scan.mimo.com')
        self.native_symbol = chain_config.get('symbol', 'MIMO')
        
        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Load wallet address
        self.private_key = self.config.private_key
        if self.private_key:
            self.wallet_address = Web3.to_checksum_address(
                Web3.eth.account.from_key(self.private_key).address
            )
        else:
            self.wallet_address = None
        
        # Tracker settings
        portfolio_config = self.config.get('portfolio', {})
        self.update_interval = portfolio_config.get('update_interval', 60)
        self.track_tokens = portfolio_config.get('track_tokens', True)
        
        # Alert thresholds
        self.alerts = portfolio_config.get('alerts', {})
        
        # Cache
        self.current_holdings = []
        self.historical_snapshots = []
        self.last_update = None
        
        logger.info(f"PortfolioTracker initialized for {chain} chain")
    
    async def get_portfolio(self, include_history: bool = False) -> Dict[str, Any]:
        """
        Get current portfolio
        
        Args:
            include_history: Include historical data
            
        Returns:
            Portfolio information
        """
        if not self.wallet_address:
            return {"error": "Wallet not configured"}
        
        try:
            # Get native balance
            native_balance = await self._get_native_balance()
            
            # Get token holdings
            token_holdings = await self._get_token_holdings()
            
            # Calculate totals
            total_value_usd = native_balance['balance_usd']
            for holding in token_holdings:
                total_value_usd += holding.balance_usd
            
            # Calculate percentages
            native_percentage = (native_balance['balance_usd'] / total_value_usd * 100) if total_value_usd > 0 else 0
            for holding in token_holdings:
                holding.percentage_of_portfolio = (holding.balance_usd / total_value_usd * 100) if total_value_usd > 0 else 0
            
            # Create snapshot
            snapshot = PortfolioSnapshot(
                timestamp=datetime.now(),
                total_value_usd=total_value_usd,
                total_tokens=len(token_holdings) + 1,  # +1 for native token
                holdings=[native_balance] + token_holdings
            )
            
            # Calculate performance
            if include_history and self.historical_snapshots:
                snapshot.performance_24h = await self._calculate_performance(24)
                snapshot.performance_7d = await self._calculate_performance(168)
            
            # Store snapshot
            self.historical_snapshots.append(snapshot)
            self.current_holdings = snapshot.holdings
            self.last_update = datetime.now()
            
            # Keep only last 1000 snapshots
            if len(self.historical_snapshots) > 1000:
                self.historical_snapshots = self.historical_snapshots[-1000:]
            
            result = snapshot.to_dict()
            result['native_balance'] = native_balance
            result['native_percentage'] = native_percentage
            result['wallet_address'] = self.wallet_address
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting portfolio: {e}")
            return {"error": str(e)}
    
    async def _get_native_balance(self) -> TokenHolding:
        """Get native token balance"""
        try:
            balance_wei = self.w3.eth.get_balance(self.wallet_address)
            balance = self.w3.from_wei(balance_wei, 'ether')
            
            # Get price (simplified - in production use price API)
            price_usd = await self._get_native_price()
            balance_usd = balance * price_usd
            
            return TokenHolding(
                token_address="native",
                token_symbol=self.native_symbol,
                token_name=f"{self.native_symbol} Native",
                balance=float(balance),
                balance_usd=balance_usd,
                price_usd=price_usd,
                price_change_24h=0.0,
                percentage_of_portfolio=0.0,
                last_updated=datetime.now(),
                decimals=18,
                tags=["native", "gas"]
            )
        except Exception as e:
            logger.error(f"Error getting native balance: {e}")
            return TokenHolding(
                token_address="native",
                token_symbol=self.native_symbol,
                token_name=f"{self.native_symbol} Native",
                balance=0.0,
                balance_usd=0.0,
                price_usd=0.0,
                price_change_24h=0.0,
                percentage_of_portfolio=0.0,
                last_updated=datetime.now(),
                decimals=18,
                tags=["native", "gas"]
            )
    
    async def _get_token_holdings(self) -> List[TokenHolding]:
        """Get ERC-20 token holdings"""
        holdings = []
        
        # This would query token balances
        # For now, return empty list
        # In production, you'd:
        # 1. Get list of tracked tokens from database
        # 2. Query balance for each token
        # 3. Get price for each token
        # 4. Calculate USD values
        
        return holdings
    
    async def _get_native_price(self) -> float:
        """Get native token price in USD"""
        # Simplified price fetch
        # In production, use CoinGecko, CoinMarketCap, or DEX prices
        try:
            # Placeholder: return $1.00 for MiMo
            return 1.0
        except:
            return 0.0
    
    async def _calculate_performance(self, hours: int) -> float:
        """Calculate portfolio performance over time period"""
        if len(self.historical_snapshots) < 2:
            return 0.0
        
        try:
            # Find snapshot from specified hours ago
            target_time = datetime.now() - timedelta(hours=hours)
            
            closest_snapshot = None
            min_diff = float('inf')
            
            for snapshot in self.historical_snapshots:
                diff = abs((snapshot.timestamp - target_time).total_seconds())
                if diff < min_diff:
                    min_diff = diff
                    closest_snapshot = snapshot
            
            if closest_snapshot:
                current_value = self.historical_snapshots[-1].total_value_usd
                old_value = closest_snapshot.total_value_usd
                
                if old_value > 0:
                    return ((current_value - old_value) / old_value) * 100
            
            return 0.0
        except Exception as e:
            logger.error(f"Error calculating performance: {e}")
            return 0.0
    
    async def track_token(self, token_address: str) -> bool:
        """
        Start tracking a token
        
        Args:
            token_address: Token contract address
            
        Returns:
            Success status
        """
        try:
            # Get token info
            token_info = await self._get_token_info(token_address)
            
            if not token_info:
                return False
            
            # Add to tracked tokens (in production, save to database)
            logger.info(f"Now tracking token: {token_info['symbol']} ({token_address})")
            return True
            
        except Exception as e:
            logger.error(f"Error tracking token: {e}")
            return False
    
    async def _get_token_info(self, token_address: str) -> Optional[Dict[str, Any]]:
        """Get token information"""
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_address),
                abi=[{
                    "inputs": [],
                    "name": "name",
                    "outputs": [{"name": "", "type": "string"}],
                    "stateMutability": "view",
                    "type": "function"
                }, {
                    "inputs": [],
                    "name": "symbol",
                    "outputs": [{"name": "", "type": "string"}],
                    "stateMutability": "view",
                    "type": "function"
                }, {
                    "inputs": [],
                    "name": "decimals",
                    "outputs": [{"name": "", "type": "uint8"}],
                    "stateMutability": "view",
                    "type": "function"
                }]
            )
            
            name = contract.functions.name().call()
            symbol = contract.functions.symbol().call()
            decimals = contract.functions.decimals().call()
            
            return {
                'address': token_address,
                'name': name,
                'symbol': symbol,
                'decimals': decimals
            }
        except Exception as e:
            logger.error(f"Error getting token info: {e}")
            return None
    
    async def get_token_balance(self, token_address: str) -> Dict[str, Any]:
        """Get balance for a specific token"""
        if not self.wallet_address:
            return {"error": "Wallet not configured"}
        
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_address),
                abi=[{
                    "inputs": [{"name": "account", "type": "address"}],
                    "name": "balanceOf",
                    "outputs": [{"name": "", "type": "uint256"}],
                    "stateMutability": "view",
                    "type": "function"
                }, {
                    "inputs": [],
                    "name": "decimals",
                    "outputs": [{"name": "", "type": "uint8"}],
                    "stateMutability": "view",
                    "type": "function"
                }]
            )
            
            balance_raw = contract.functions.balanceOf(self.wallet_address).call()
            decimals = contract.functions.decimals().call()
            balance = balance_raw / (10 ** decimals)
            
            # Get price
            price_usd = await self._get_token_price(token_address)
            balance_usd = balance * price_usd
            
            return {
                'token_address': token_address,
                'balance': balance,
                'balance_raw': balance_raw,
                'decimals': decimals,
                'price_usd': price_usd,
                'balance_usd': balance_usd
            }
        except Exception as e:
            logger.error(f"Error getting token balance: {e}")
            return {"error": str(e)}
    
    async def _get_token_price(self, token_address: str) -> float:
        """Get token price in USD"""
        # Simplified price fetch
        # In production, use DEX price feeds or external APIs
        try:
            # Placeholder: return $0.01 for demo
            return 0.01
        except:
            return 0.0
    
    async def get_transaction_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent transaction history"""
        if not self.wallet_address:
            return []
        
        try:
            # This would query transaction history
            # For now, return empty list
            # In production, use:
            # 1. Explorer API
            # 2. Node eth_getLogs
            # 3. External services like Moralis, Alchemy
            
            return []
        except Exception as e:
            logger.error(f"Error getting transaction history: {e}")
            return []
    
    async def export_portfolio(self, format: str = "json") -> str:
        """
        Export portfolio to file
        
        Args:
            format: Export format (json, csv, excel)
            
        Returns:
            Path to exported file
        """
        try:
            # Get current portfolio
            portfolio = await self.get_portfolio(include_history=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if format == "json":
                filename = f"exports/portfolio_{timestamp}.json"
                Path(filename).parent.mkdir(parents=True, exist_ok=True)
                
                with open(filename, 'w') as f:
                    json.dump(portfolio, f, indent=2)
                
                return filename
            
            elif format == "csv":
                filename = f"exports/portfolio_{timestamp}.csv"
                Path(filename).parent.mkdir(parents=True, exist_ok=True)
                
                # Convert holdings to DataFrame
                holdings_data = portfolio.get('holdings', [])
                if holdings_data:
                    df = pd.DataFrame(holdings_data)
                    df.to_csv(filename, index=False)
                
                return filename
            
            elif format == "excel":
                filename = f"exports/portfolio_{timestamp}.xlsx"
                Path(filename).parent.mkdir(parents=True, exist_ok=True)
                
                # Create Excel writer
                with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                    # Holdings sheet
                    holdings_data = portfolio.get('holdings', [])
                    if holdings_data:
                        df_holdings = pd.DataFrame(holdings_data)
                        df_holdings.to_excel(writer, sheet_name='Holdings', index=False)
                    
                    # Summary sheet
                    summary_data = {
                        'Metric': ['Total Value USD', 'Total Tokens', 'Last Updated'],
                        'Value': [
                            portfolio.get('total_value_usd', 0),
                            portfolio.get('total_tokens', 0),
                            portfolio.get('timestamp', '')
                        ]
                    }
                    df_summary = pd.DataFrame(summary_data)
                    df_summary.to_excel(writer, sheet_name='Summary', index=False)
                
                return filename
            
            else:
                raise ValueError(f"Unsupported format: {format}")
                
        except Exception as e:
            logger.error(f"Error exporting portfolio: {e}")
            return ""
    
    def is_connected(self) -> bool:
        """Check if connected to chain"""
        try:
            return self.w3.is_connected()
        except:
            return False
    
    def get_wallet_info(self) -> Dict[str, Any]:
        """Get wallet information"""
        if not self.wallet_address:
            return {"error": "Wallet not configured"}
        
        try:
            balance_wei = self.w3.eth.get_balance(self.wallet_address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            nonce = self.w3.eth.get_transaction_count(self.wallet_address)
            
            return {
                'address': self.wallet_address,
                'balance_eth': float(balance_eth),
                'balance_wei': balance_wei,
                'nonce': nonce,
                'chain': self.chain,
                'explorer_url': f"{self.explorer_url}/address/{self.wallet_address}"
            }
        except Exception as e:
            return {"error": str(e)}


# Utility functions
async def quick_portfolio(chain: str = "mimo") -> Dict[str, Any]:
    """Quick portfolio check"""
    tracker = PortfolioTracker(chain)
    return await tracker.get_portfolio()


async def check_token_balance(token_address: str, chain: str = "mimo") -> Dict[str, Any]:
    """Check balance for a specific token"""
    tracker = PortfolioTracker(chain)
    return await tracker.get_token_balance(token_address)