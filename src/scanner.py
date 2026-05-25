"""
Token Scanner module for MiMo Token Tools
Scans for new tokens on MiMo Chain and analyzes them
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

import aiohttp
from web3 import Web3
from web3.middleware import geth_poa_middleware

from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class TokenInfo:
    """Token information dataclass"""
    address: str
    name: str
    symbol: str
    decimals: int
    total_supply: float
    holder_count: int
    creation_time: datetime
    creator_address: str
    is_verified: bool
    has_proxy: bool
    liquidity_usd: float = 0.0
    market_cap_usd: float = 0.0
    price_usd: float = 0.0
    volume_24h: float = 0.0
    quality_score: int = 0
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['creation_time'] = self.creation_time.isoformat()
        return data


class TokenScanner:
    """Token scanner for MiMo Chain"""
    
    # ERC-20 ABI for basic token info
    ERC20_ABI = json.loads('''[
        {"constant":true,"inputs":[],"name":"name","outputs":[{"name":"","type":"string"}],"type":"function"},
        {"constant":true,"inputs":[],"name":"symbol","outputs":[{"name":"","type":"string"}],"type":"function"},
        {"constant":true,"inputs":[],"name":"decimals","outputs":[{"name":"","type":"uint8"}],"type":"function"},
        {"constant":true,"inputs":[],"name":"totalSupply","outputs":[{"name":"","type":"uint256"}],"type":"function"},
        {"constant":true,"inputs":[{"name":"","type":"address"}],"name":"balanceOf","outputs":[{"name":"","type":"uint256"}],"type":"function"},
        {"constant":true,"inputs":[],"name":"owner","outputs":[{"name":"","type":"address"}],"type":"function"}
    ]''')
    
    def __init__(self, chain: str = "mimo", config_path: Optional[str] = None):
        """
        Initialize token scanner
        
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
        
        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Scanner settings
        scanner_config = self.config.get_scanner_config()
        self.scan_interval = scanner_config.get('interval_seconds', 60)
        self.max_tokens = scanner_config.get('max_tokens_per_scan', 100)
        self.filters = scanner_config.get('filters', {})
        
        # Whitelist detection settings
        self.wl_config = scanner_config.get('whitelist_detection', {})
        self.wl_keywords = self.wl_config.get('keywords', ['whitelist', 'wl', 'presale'])
        
        # Cache for scanned tokens
        self.scanned_tokens = []
        self.last_scan_block = 0
        
        logger.info(f"TokenScanner initialized for {chain} chain")
    
    async def scan_new_tokens(self, limit: int = None) -> List[TokenInfo]:
        """
        Scan for new tokens on the chain
        
        Args:
            limit: Maximum number of tokens to scan
            
        Returns:
            List of TokenInfo objects
        """
        if limit is None:
            limit = self.max_tokens
        
        logger.info(f"Scanning for new tokens (limit: {limit})")
        
        try:
            # Get latest block
            latest_block = self.w3.eth.block_number
            
            # Scan recent blocks for contract creation
            new_tokens = []
            blocks_to_scan = min(100, latest_block - self.last_scan_block)
            
            for block_offset in range(blocks_to_scan):
                block_num = latest_block - block_offset
                block_tokens = await self._scan_block(block_num)
                new_tokens.extend(block_tokens)
                
                if len(new_tokens) >= limit:
                    break
            
            # Apply filters
            filtered_tokens = self._apply_filters(new_tokens)
            
            # Analyze quality
            analyzed_tokens = []
            for token in filtered_tokens[:limit]:
                token = await self.analyze_token(token.address)
                if token:
                    analyzed_tokens.append(token)
            
            self.last_scan_block = latest_block
            self.scanned_tokens = analyzed_tokens
            
            logger.info(f"Found {len(analyzed_tokens)} new tokens")
            return analyzed_tokens
            
        except Exception as e:
            logger.error(f"Error scanning tokens: {e}")
            return []
    
    async def _scan_block(self, block_number: int) -> List[TokenInfo]:
        """Scan a specific block for new token contracts"""
        tokens = []
        
        try:
            block = self.w3.eth.get_block(block_number, full_transactions=True)
            
            for tx in block.transactions:
                if tx.get('to') is None:  # Contract creation
                    # Get receipt to find contract address
                    receipt = self.w3.eth.get_transaction_receipt(tx['hash'])
                    if receipt and receipt.get('contractAddress'):
                        contract_address = receipt['contractAddress']
                        
                        # Try to get token info
                        token_info = await self._get_token_info(contract_address, tx['from'])
                        if token_info:
                            tokens.append(token_info)
            
        except Exception as e:
            logger.error(f"Error scanning block {block_number}: {e}")
        
        return tokens
    
    async def _get_token_info(self, contract_address: str, creator: str) -> Optional[TokenInfo]:
        """Get token information from contract"""
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=self.ERC20_ABI
            )
            
            # Try to get basic token info
            name = contract.functions.name().call()
            symbol = contract.functions.symbol().call()
            decimals = contract.functions.decimals().call()
            total_supply = contract.functions.totalSupply().call()
            
            # Create TokenInfo object
            token_info = TokenInfo(
                address=contract_address,
                name=name,
                symbol=symbol,
                decimals=decimals,
                total_supply=total_supply / (10 ** decimals),
                holder_count=0,  # Will be updated in analysis
                creation_time=datetime.now(),
                creator_address=creator,
                is_verified=False,
                has_proxy=False
            )
            
            return token_info
            
        except Exception as e:
            # Not an ERC-20 token or error reading contract
            return None
    
    async def analyze_token(self, contract_address: str) -> Optional[TokenInfo]:
        """
        Analyze a token contract in detail
        
        Args:
            contract_address: Token contract address
            
        Returns:
            TokenInfo with analysis data
        """
        try:
            # Get basic token info
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=self.ERC20_ABI
            )
            
            name = contract.functions.name().call()
            symbol = contract.functions.symbol().call()
            decimals = contract.functions.decimals().call()
            total_supply = contract.functions.totalSupply().call()
            
            # Check if contract is verified (simplified check)
            is_verified = await self._check_contract_verification(contract_address)
            
            # Check for proxy contract
            has_proxy = await self._check_proxy_contract(contract_address)
            
            # Get holder count (simplified - would need event logs in production)
            holder_count = await self._estimate_holder_count(contract_address)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score({
                'is_verified': is_verified,
                'has_proxy': has_proxy,
                'holder_count': holder_count,
                'name_length': len(name),
                'symbol_length': len(symbol)
            })
            
            # Create TokenInfo
            token_info = TokenInfo(
                address=contract_address,
                name=name,
                symbol=symbol,
                decimals=decimals,
                total_supply=total_supply / (10 ** decimals),
                holder_count=holder_count,
                creation_time=datetime.now(),
                creator_address="",  # Would need trace for this
                is_verified=is_verified,
                has_proxy=has_proxy,
                quality_score=quality_score
            )
            
            # Add tags for whitelist hunting
            token_info.tags = self._detect_tags(token_info)
            
            return token_info
            
        except Exception as e:
            logger.error(f"Error analyzing token {contract_address}: {e}")
            return None
    
    async def _check_contract_verification(self, contract_address: str) -> bool:
        """Check if contract is verified on explorer"""
        # Simplified check - in production would query explorer API
        try:
            code = self.w3.eth.get_code(Web3.to_checksum_address(contract_address))
            # Basic heuristic: verified contracts usually have more complex code
            return len(code) > 1000
        except:
            return False
    
    async def _check_proxy_contract(self, contract_address: str) -> bool:
        """Check if contract is a proxy"""
        # Simplified check for common proxy patterns
        try:
            code = self.w3.eth.get_code(Web3.to_checksum_address(contract_address))
            code_hex = code.hex()
            
            # Check for common proxy patterns
            proxy_patterns = [
                '363d3d3d3d363d3d3d363d',  # Minimal proxy (EIP-1167)
                '3d602d80600a3d3981f3',    # Another proxy pattern
            ]
            
            for pattern in proxy_patterns:
                if pattern in code_hex:
                    return True
            
            return False
        except:
            return False
    
    async def _estimate_holder_count(self, contract_address: str) -> int:
        """Estimate holder count (simplified)"""
        # In production, this would query Transfer events
        # For now, return a placeholder
        return 1  # At least the creator
    
    def _calculate_quality_score(self, data: Dict[str, Any]) -> int:
        """Calculate token quality score (0-100)"""
        score = 0
        
        # Verified contract
        if data.get('is_verified', False):
            score += 30
        
        # Not a proxy
        if not data.get('has_proxy', True):
            score += 20
        
        # Reasonable holder count
        holder_count = data.get('holder_count', 0)
        if holder_count > 10:
            score += 15
        elif holder_count > 5:
            score += 10
        elif holder_count > 1:
            score += 5
        
        # Name/symbol length (not too short, not too long)
        name_len = data.get('name_length', 0)
        symbol_len = data.get('symbol_length', 0)
        
        if 3 <= name_len <= 30:
            score += 10
        
        if 2 <= symbol_len <= 6:
            score += 10
        
        # Randomness check (simple)
        name = data.get('name', '')
        if any(keyword in name.lower() for keyword in ['test', 'demo', 'fake']):
            score -= 20
        
        return min(max(score, 0), 100)
    
    def _detect_tags(self, token_info: TokenInfo) -> List[str]:
        """Detect tags for whitelist hunting"""
        tags = []
        
        # Check for WL-related keywords
        name_lower = token_info.name.lower()
        symbol_lower = token_info.symbol.lower()
        
        for keyword in self.wl_keywords:
            if keyword in name_lower or keyword in symbol_lower:
                tags.append(f"wl_{keyword}")
        
        # Check quality
        if token_info.quality_score >= 70:
            tags.append("high_quality")
        
        if token_info.is_verified:
            tags.append("verified")
        
        if token_info.holder_count > 100:
            tags.append("popular")
        
        return tags
    
    def _apply_filters(self, tokens: List[TokenInfo]) -> List[TokenInfo]:
        """Apply filters to token list"""
        filtered = []
        
        for token in tokens:
            # Check minimum liquidity
            min_liquidity = self.filters.get('min_liquidity_usd', 0)
            if token.liquidity_usd < min_liquidity:
                continue
            
            # Check verified requirement
            require_verified = self.filters.get('require_verified_contract', False)
            if require_verified and not token.is_verified:
                continue
            
            # Check holder count
            max_holders = self.filters.get('max_holder_count', float('inf'))
            if token.holder_count > max_holders:
                continue
            
            filtered.append(token)
        
        return filtered
    
    async def get_token_details(self, contract_address: str) -> Dict[str, Any]:
        """Get detailed token information"""
        token_info = await self.analyze_token(contract_address)
        
        if not token_info:
            return {}
        
        # Add additional details
        details = token_info.to_dict()
        
        # Add explorer link
        details['explorer_url'] = f"{self.explorer_url}/token/{contract_address}"
        
        # Add contract code size
        try:
            code = self.w3.eth.get_code(Web3.to_checksum_address(contract_address))
            details['code_size'] = len(code)
        except:
            details['code_size'] = 0
        
        return details
    
    async def export_tokens(self, tokens: List[TokenInfo], format: str = "json", output_path: str = None) -> str:
        """
        Export scanned tokens to file
        
        Args:
            tokens: List of TokenInfo objects
            format: Export format (json, csv)
            output_path: Output file path
            
        Returns:
            Path to exported file
        """
        import pandas as pd
        
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"exports/tokens_{timestamp}.{format}"
        
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        if format == "json":
            data = [token.to_dict() for token in tokens]
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
        
        elif format == "csv":
            df = pd.DataFrame([token.to_dict() for token in tokens])
            df.to_csv(output_path, index=False)
        
        logger.info(f"Exported {len(tokens)} tokens to {output_path}")
        return output_path
    
    def is_connected(self) -> bool:
        """Check if connected to chain"""
        try:
            return self.w3.is_connected()
        except:
            return False
    
    def get_chain_info(self) -> Dict[str, Any]:
        """Get chain information"""
        return {
            "chain": self.chain,
            "chain_id": self.chain_id,
            "rpc_url": self.rpc_url,
            "explorer": self.explorer_url,
            "connected": self.is_connected(),
            "latest_block": self.w3.eth.block_number if self.is_connected() else 0
        }


# Utility functions
async def quick_scan(chain: str = "mimo", limit: int = 10) -> List[TokenInfo]:
    """Quick scan for new tokens"""
    scanner = TokenScanner(chain)
    return await scanner.scan_new_tokens(limit)


async def analyze_single_token(contract_address: str, chain: str = "mimo") -> Optional[TokenInfo]:
    """Analyze a single token"""
    scanner = TokenScanner(chain)
    return await scanner.analyze_token(contract_address)