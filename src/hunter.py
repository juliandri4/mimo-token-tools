"""
Airdrop Hunter module for MiMo Token Tools
Monitors and claims airdrops on MiMo Chain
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
class AirdropInfo:
    """Airdrop information"""
    id: str
    name: str
    description: str
    token_address: str
    token_symbol: str
    token_name: str
    total_amount: float
    claim_amount: float
    start_time: datetime
    end_time: datetime
    eligibility_criteria: List[str]
    contract_address: str
    is_active: bool = True
    quality_score: int = 0
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        data = asdict(self)
        data['start_time'] = self.start_time.isoformat()
        data['end_time'] = self.end_time.isoformat()
        return data


@dataclass
class ClaimResult:
    """Airdrop claim result"""
    success: bool
    airdrop_id: str
    transaction_hash: Optional[str] = None
    amount_claimed: Optional[float] = None
    gas_used: Optional[int] = None
    error: Optional[str] = None


class AirdropHunter:
    """Airdrop hunter for MiMo Chain"""
    
    def __init__(self, chain: str = "mimo", config_path: Optional[str] = None):
        """
        Initialize airdrop hunter
        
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
        
        # Load private key
        self.private_key = self.config.private_key
        if self.private_key:
            self.wallet_address = Web3.to_checksum_address(
                Web3.eth.account.from_key(self.private_key).address
            )
        else:
            self.wallet_address = None
        
        # Airdrop settings
        airdrop_config = self.config.get_airdrop_config()
        self.check_interval = airdrop_config.get('check_interval', 300)
        self.auto_claim_enabled = airdrop_config.get('auto_claim', {}).get('enabled', False)
        self.min_value_usd = airdrop_config.get('auto_claim', {}).get('min_value_usd', 10)
        
        # Eligibility settings
        self.eligibility_config = airdrop_config.get('eligibility', {})
        
        # Cache for known airdrops
        self.known_airdrops = []
        self.last_scan_time = None
        
        logger.info(f"AirdropHunter initialized for {chain} chain")
    
    async def find_opportunities(self, limit: int = 20) -> List[AirdropInfo]:
        """
        Find new airdrop opportunities
        
        Args:
            limit: Maximum number of airdrops to find
            
        Returns:
            List of AirdropInfo objects
        """
        logger.info(f"Searching for airdrop opportunities (limit: {limit})")
        
        try:
            # This would typically query multiple sources:
            # 1. On-chain events (AirdropRegistered events)
            # 2. External APIs (CoinGecko, DeBank, etc.)
            # 3. Social media monitoring (Twitter, Discord)
            # 4. Whitelist detection from scanned tokens
            
            opportunities = []
            
            # Method 1: Scan for airdrop contracts
            contract_airdrops = await self._scan_airdrop_contracts()
            opportunities.extend(contract_airdrops)
            
            # Method 2: Check known airdrop registries
            registry_airdrops = await self._check_airdrop_registries()
            opportunities.extend(registry_airdrops)
            
            # Method 3: Check from token scanner results
            token_airdrops = await self._get_token_airdrops()
            opportunities.extend(token_airdrops)
            
            # Deduplicate
            unique_airdrops = self._deduplicate_airdrops(opportunities)
            
            # Filter active and eligible
            filtered_airdrops = await self._filter_airdrops(unique_airdrops)
            
            # Sort by quality score
            sorted_airdrops = sorted(
                filtered_airdrops,
                key=lambda x: x.quality_score,
                reverse=True
            )
            
            self.known_airdrops = sorted_airdrops[:limit]
            self.last_scan_time = datetime.now()
            
            logger.info(f"Found {len(self.known_airdrops)} airdrop opportunities")
            return self.known_airdrops
            
        except Exception as e:
            logger.error(f"Error finding airdrop opportunities: {e}")
            return []
    
    async def _scan_airdrop_contracts(self) -> List[AirdropInfo]:
        """Scan for airdrop contracts on-chain"""
        # This would scan for specific airdrop contract patterns
        # For now, return empty list
        return []
    
    async def _check_airdrop_registries(self) -> List[AirdropInfo]:
        """Check external airdrop registries"""
        # This would query external APIs
        # For now, return empty list
        return []
    
    async def _get_token_airdrops(self) -> List[AirdropInfo]:
        """Get airdrops from token scanner results"""
        # Load recently scanned tokens with WL tags
        try:
            from .scanner import TokenScanner
            
            scanner = TokenScanner(self.chain)
            tokens = await scanner.scan_new_tokens(limit=50)
            
            airdrops = []
            for token in tokens:
                # Check if token has WL-related tags
                wl_tags = [tag for tag in token.tags if tag.startswith('wl_')]
                
                if wl_tags:
                    # Create airdrop info from token
                    airdrop = AirdropInfo(
                        id=f"token_{token.address}",
                        name=f"{token.name} Airdrop",
                        description=f"Potential airdrop for {token.symbol} token",
                        token_address=token.address,
                        token_symbol=token.symbol,
                        token_name=token.name,
                        total_amount=0,
                        claim_amount=0,
                        start_time=datetime.now(),
                        end_time=datetime.now(),
                        eligibility_criteria=["Holder", "Early supporter"],
                        contract_address=token.address,
                        quality_score=token.quality_score,
                        tags=wl_tags + ["potential", "token_based"]
                    )
                    airdrops.append(airdrop)
            
            return airdrops
        except Exception as e:
            logger.error(f"Error getting token airdrops: {e}")
            return []
    
    def _deduplicate_airdrops(self, airdrops: List[AirdropInfo]) -> List[AirdropInfo]:
        """Remove duplicate airdrops"""
        seen_ids = set()
        unique_airdrops = []
        
        for airdrop in airdrops:
            if airdrop.id not in seen_ids:
                seen_ids.add(airdrop.id)
                unique_airdrops.append(airdrop)
        
        return unique_airdrops
    
    async def _filter_airdrops(self, airdrops: List[AirdropInfo]) -> List[AirdropInfo]:
        """Filter airdrops based on criteria"""
        filtered = []
        
        for airdrop in airdrops:
            # Check if active
            if not airdrop.is_active:
                continue
            
            # Check quality score threshold
            min_quality = self.eligibility_config.get('quality_threshold', 0)
            if airdrop.quality_score < min_quality:
                continue
            
            # Check contract verification
            if self.eligibility_config.get('check_contract_verification', False):
                is_verified = await self._check_contract_verification(airdrop.contract_address)
                if not is_verified:
                    continue
            
            filtered.append(airdrop)
        
        return filtered
    
    async def check_eligibility(self, airdrop_id: str) -> Dict[str, Any]:
        """
        Check eligibility for a specific airdrop
        
        Args:
            airdrop_id: Airdrop ID to check
            
        Returns:
            Eligibility information
        """
        if not self.wallet_address:
            return {"error": "Wallet not configured"}
        
        try:
            # Find airdrop
            airdrop = None
            for a in self.known_airdrops:
                if a.id == airdrop_id:
                    airdrop = a
                    break
            
            if not airdrop:
                return {"error": "Airdrop not found"}
            
            # Check eligibility based on criteria
            eligible = True
            reasons = []
            details = {}
            
            # Check holder status
            if "Holder" in airdrop.eligibility_criteria:
                is_holder = await self._check_holder_status(airdrop.token_address)
                if not is_holder:
                    eligible = False
                    reasons.append("Not a token holder")
                details['is_holder'] = is_holder
            
            # Check whitelist status
            if "Whitelist" in airdrop.eligibility_criteria:
                is_whitelisted = await self._check_whitelist_status(airdrop.contract_address)
                if not is_whitelisted:
                    eligible = False
                    reasons.append("Not whitelisted")
                details['is_whitelisted'] = is_whitelisted
            
            # Check early supporter status
            if "Early supporter" in airdrop.eligibility_criteria:
                is_early = await self._check_early_supporter(airdrop.contract_address)
                details['is_early_supporter'] = is_early
                if is_early:
                    reasons.append("Early supporter detected")
            
            # Check minimum requirements
            if airdrop.claim_amount > 0:
                details['claim_amount'] = airdrop.claim_amount
            
            return {
                'airdrop_id': airdrop_id,
                'eligible': eligible,
                'reasons': reasons,
                'details': details,
                'quality_score': airdrop.quality_score
            }
            
        except Exception as e:
            logger.error(f"Error checking eligibility: {e}")
            return {"error": str(e)}
    
    async def claim(self, airdrop_id: str, auto_gas_limit: bool = True) -> ClaimResult:
        """
        Claim an airdrop
        
        Args:
            airdrop_id: Airdrop ID to claim
            auto_gas_limit: Automatically estimate gas limit
            
        Returns:
            ClaimResult
        """
        if not self.private_key:
            return ClaimResult(
                success=False,
                airdrop_id=airdrop_id,
                error="Private key not configured"
            )
        
        try:
            # Find airdrop
            airdrop = None
            for a in self.known_airdrops:
                if a.id == airdrop_id:
                    airdrop = a
                    break
            
            if not airdrop:
                return ClaimResult(
                    success=False,
                    airdrop_id=airdrop_id,
                    error="Airdrop not found"
                )
            
            logger.info(f"Claiming airdrop: {airdrop.name}")
            
            # Check eligibility first
            eligibility = await self.check_eligibility(airdrop_id)
            if not eligibility.get('eligible', False):
                return ClaimResult(
                    success=False,
                    airdrop_id=airdrop_id,
                    error="Not eligible for this airdrop",
                    amount_claimed=0
                )
            
            # Get claim contract ABI
            claim_abi = await self._get_claim_contract_abi(airdrop.contract_address)
            
            if not claim_abi:
                return ClaimResult(
                    success=False,
                    airdrop_id=airdrop_id,
                    error="Claim contract not found or invalid"
                )
            
            # Build claim transaction
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(airdrop.contract_address),
                abi=claim_abi
            )
            
            # Call claim function
            claim_tx = contract.functions.claim().build_transaction({
                'from': self.wallet_address,
                'nonce': self.w3.eth.get_transaction_count(self.wallet_address),
                'gas': 200000 if auto_gas_limit else 100000,
                'gasPrice': self.w3.eth.gas_price,
                'chainId': self.chain_id
            })
            
            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(claim_tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            logger.info(f"Claim transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            
            if receipt['status'] == 1:
                # Parse claim amount from events
                claim_amount = await self._parse_claim_event(receipt, airdrop)
                
                return ClaimResult(
                    success=True,
                    airdrop_id=airdrop_id,
                    transaction_hash=tx_hash.hex(),
                    amount_claimed=claim_amount,
                    gas_used=receipt['gasUsed']
                )
            else:
                return ClaimResult(
                    success=False,
                    airdrop_id=airdrop_id,
                    transaction_hash=tx_hash.hex(),
                    error="Transaction reverted"
                )
                
        except Exception as e:
            logger.error(f"Error claiming airdrop: {e}")
            return ClaimResult(
                success=False,
                airdrop_id=airdrop_id,
                error=str(e)
            )
    
    async def _check_holder_status(self, token_address: str) -> bool:
        """Check if wallet holds the token"""
        if not self.wallet_address:
            return False
        
        try:
            # Simple ERC-20 balance check
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_address),
                abi=[{
                    "inputs": [{"name": "account", "type": "address"}],
                    "name": "balanceOf",
                    "outputs": [{"name": "", "type": "uint256"}],
                    "stateMutability": "view",
                    "type": "function"
                }]
            )
            
            balance = contract.functions.balanceOf(self.wallet_address).call()
            return balance > 0
        except:
            return False
    
    async def _check_whitelist_status(self, contract_address: str) -> bool:
        """Check if wallet is whitelisted"""
        if not self.wallet_address:
            return False
        
        # This would check specific whitelist mapping
        # For now, return False
        return False
    
    async def _check_early_supporter(self, contract_address: str) -> bool:
        """Check if wallet is an early supporter"""
        if not self.wallet_address:
            return False
        
        # Check transaction history
        try:
            # Get transaction count to contract
            nonce = self.w3.eth.get_transaction_count(self.wallet_address)
            return nonce > 10  # Simple heuristic
        except:
            return False
    
    async def _check_contract_verification(self, contract_address: str) -> bool:
        """Check if contract is verified"""
        try:
            code = self.w3.eth.get_code(Web3.to_checksum_address(contract_address))
            return len(code) > 1000
        except:
            return False
    
    async def _get_claim_contract_abi(self, contract_address: str) -> Optional[list]:
        """Get ABI for claim contract"""
        # This would fetch ABI from explorer or contract
        # For now, return a simple claim function ABI
        return [{
            "inputs": [],
            "name": "claim",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function"
        }, {
            "anonymous": false,
            "inputs": [
                {"indexed": true, "name": "to", "type": "address"},
                {"indexed": false, "name": "amount", "type": "uint256"}
            ],
            "name": "Claimed",
            "type": "event"
        }]
    
    async def _parse_claim_event(self, receipt: Dict[str, Any], airdrop: AirdropInfo) -> float:
        """Parse claim amount from transaction receipt"""
        # This would parse Transfer or Claimed events
        # For now, return the airdrop's claim amount
        return airdrop.claim_amount
    
    async def monitor_airdrops(self, callback=None):
        """
        Monitor airdrops continuously
        
        Args:
            callback: Function to call when new airdrop found
        """
        logger.info(f"Starting airdrop monitor (interval: {self.check_interval}s)")
        
        while True:
            try:
                # Find new opportunities
                opportunities = await self.find_opportunities()
                
                # Call callback if provided
                if callback and opportunities:
                    await callback(opportunities)
                
                # Wait for next scan
                await asyncio.sleep(self.check_interval)
                
            except asyncio.CancelledError:
                logger.info("Airdrop monitor stopped")
                break
            except Exception as e:
                logger.error(f"Error in airdrop monitor: {e}")
                await asyncio.sleep(self.check_interval)
    
    def get_airdrop_summary(self) -> Dict[str, Any]:
        """Get summary of found airdrops"""
        if not self.known_airdrops:
            return {
                'total': 0,
                'active': 0,
                'high_quality': 0,
                'airdrops': []
            }
        
        active = sum(1 for a in self.known_airdrops if a.is_active)
        high_quality = sum(1 for a in self.known_airdrops if a.quality_score >= 70)
        
        return {
            'total': len(self.known_airdrops),
            'active': active,
            'high_quality': high_quality,
            'last_scan': self.last_scan_time.isoformat() if self.last_scan_time else None,
            'airdrops': [
                {
                    'id': a.id,
                    'name': a.name,
                    'symbol': a.token_symbol,
                    'quality_score': a.quality_score,
                    'is_active': a.is_active,
                    'tags': a.tags
                }
                for a in self.known_airdrops
            ]
        }


# Utility functions
async def quick_hunt(chain: str = "mimo", limit: int = 10) -> List[AirdropInfo]:
    """Quick airdrop hunting"""
    hunter = AirdropHunter(chain)
    return await hunter.find_opportunities(limit)


async def check_single_airdrop(airdrop_id: str, chain: str = "mimo") -> Dict[str, Any]:
    """Check eligibility for a single airdrop"""
    hunter = AirdropHunter(chain)
    return await hunter.check_eligibility(airdrop_id)