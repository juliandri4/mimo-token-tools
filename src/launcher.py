"""
Token Launcher module for MiMo Token Tools
Deploys new tokens on MiMo Chain
"""

import json
import logging
from typing import Any, Dict, Optional
from dataclasses import dataclass
from pathlib import Path

from web3 import Web3
from web3.middleware import geth_poa_middleware
from eth_account import Account

from .config import get_config

logger = logging.getLogger(__name__)


@dataclass
class LaunchConfig:
    """Token launch configuration"""
    name: str
    symbol: str
    supply: float
    decimals: int = 18
    burnable: bool = True
    mintable: bool = True
    pausable: bool = True
    anti_whale: bool = True
    tax_percentage: float = 2.0
    max_tax_percentage: float = 10.0
    gas_limit: int = 2000000


@dataclass
class LaunchResult:
    """Token launch result"""
    success: bool
    contract_address: Optional[str] = None
    transaction_hash: Optional[str] = None
    gas_used: Optional[int] = None
    deployment_cost: Optional[float] = None
    error: Optional[str] = None
    token_info: Optional[Dict[str, Any]] = None


class TokenLauncher:
    """Token launcher for MiMo Chain"""
    
    # Simplified ERC-20 contract with features
    TOKEN_CONTRACT = '''
    // SPDX-License-Identifier: MIT
    pragma solidity ^0.8.0;
    
    import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
    import "@openzeppelin/contracts/access/Ownable.sol";
    import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
    
    contract MiMoToken is ERC20, Ownable, ReentrancyGuard {
        uint256 public maxSupply;
        uint256 public maxTxAmount;
        uint256 public maxWalletBalance;
        bool public tradingEnabled;
        mapping(address => bool) public isExcludedFromFee;
        
        constructor(
            string memory _name,
            string memory _symbol,
            uint256 _initialSupply,
            uint256 _maxTxPercent,
            uint256 _maxWalletPercent
        ) ERC20(_name, _symbol) Ownable(msg.sender) {
            uint256 totalSupply = _initialSupply * 10 ** decimals();
            _mint(msg.sender, totalSupply);
            maxSupply = totalSupply;
            
            uint256 maxTx = totalSupply * _maxTxPercent / 100;
            maxTxAmount = maxTx;
            
            uint256 maxWallet = totalSupply * _maxWalletPercent / 100;
            maxWalletBalance = maxWallet;
            
            isExcludedFromFee[msg.sender] = true;
            isExcludedFromFee[address(this)] = true;
        }
        
        function enableTrading() external onlyOwner {
            tradingEnabled = true;
        }
        
        function setMaxTxPercent(uint256 _maxTxPercent) external onlyOwner {
            maxTxAmount = maxSupply * _maxTxPercent / 100;
        }
        
        function setMaxWalletPercent(uint256 _maxWalletPercent) external onlyOwner {
            maxWalletBalance = maxSupply * _maxWalletPercent / 100;
        }
        
        function excludeFromFee(address account) external onlyOwner {
            isExcludedFromFee[account] = true;
        }
        
        function includeInFee(address account) external onlyOwner {
            isExcludedFromFee[account] = false;
        }
        
        function _transfer(
            address sender,
            address recipient,
            uint256 amount
        ) internal override {
            require(amount > 0, "Transfer amount must be greater than 0");
            
            if (!isExcludedFromFee[sender] && !isExcludedFromFee[recipient]) {
                require(tradingEnabled, "Trading not enabled yet");
                require(amount <= maxTxAmount, "Exceeds max transaction amount");
                
                if (recipient != address(this)) {
                    uint256 recipientBalance = balanceOf(recipient);
                    require(recipientBalance + amount <= maxWalletBalance, "Exceeds max wallet balance");
                }
            }
            
            super._transfer(sender, recipient, amount);
        }
        
        function burn(uint256 amount) external {
            _burn(msg.sender, amount);
        }
        
        function totalSupply() public view override returns (uint256) {
            return maxSupply;
        }
    }
    '''
    
    def __init__(self, chain: str = "mimo", config_path: Optional[str] = None):
        """
        Initialize token launcher
        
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
        self.gas_price_gwei = chain_config.get('gas_price_gwei', 20)
        
        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Load private key
        self.private_key = self.config.private_key
        if self.private_key:
            self.account = Account.from_key(self.private_key)
            self.wallet_address = self.account.address
        else:
            self.account = None
            self.wallet_address = None
        
        # Launcher settings
        launcher_config = self.config.get_launcher_config()
        self.default_gas_limit = launcher_config.get('default_gas_limit', 2000000)
        self.confirmation_blocks = launcher_config.get('confirmation_blocks', 2)
        
        logger.info(f"TokenLauncher initialized for {chain} chain")
    
    async def deploy(self, config: LaunchConfig) -> LaunchResult:
        """
        Deploy a new token
        
        Args:
            config: Launch configuration
            
        Returns:
            LaunchResult with deployment details
        """
        try:
            if not self.private_key:
                return LaunchResult(
                    success=False,
                    error="Private key not configured"
                )
            
            logger.info(f"Deploying token: {config.name} ({config.symbol})")
            
            # Compile contract (simplified - in production use solc)
            contract_interface = await self._compile_contract(config)
            
            # Get gas price
            gas_price = self.w3.eth.gas_price
            
            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.wallet_address)
            
            # Deploy contract
            contract = self.w3.eth.contract(
                abi=contract_interface['abi'],
                bytecode=contract_interface['bytecode']
            )
            
            # Constructor arguments
            initial_supply = int(config.supply * 10 ** config.decimals)
            max_tx_percent = 2  # 2% of total supply
            max_wallet_percent = 2  # 2% of total supply
            
            tx = contract.constructor(
                config.name,
                config.symbol,
                initial_supply,
                max_tx_percent,
                max_wallet_percent
            ).build_transaction({
                'from': self.wallet_address,
                'nonce': nonce,
                'gas': config.gas_limit,
                'gasPrice': gas_price,
                'chainId': self.chain_id
            })
            
            # Sign and send transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            logger.info(f"Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
            
            if receipt['status'] == 1:
                contract_address = receipt['contractAddress']
                
                # Get deployment cost
                gas_used = receipt['gasUsed']
                deployment_cost = self.w3.from_wei(gas_used * gas_price, 'ether')
                
                logger.info(f"Token deployed at: {contract_address}")
                
                # Get token info
                token_info = await self._get_token_info(contract_address, contract_interface['abi'])
                
                return LaunchResult(
                    success=True,
                    contract_address=contract_address,
                    transaction_hash=tx_hash.hex(),
                    gas_used=gas_used,
                    deployment_cost=float(deployment_cost),
                    token_info=token_info
                )
            else:
                return LaunchResult(
                    success=False,
                    error="Transaction failed",
                    transaction_hash=tx_hash.hex()
                )
                
        except Exception as e:
            logger.error(f"Error deploying token: {e}")
            return LaunchResult(
                success=False,
                error=str(e)
            )
    
    async def _compile_contract(self, config: LaunchConfig) -> Dict[str, Any]:
        """
        Compile token contract (simplified)
        In production, use solc or pre-compiled contracts
        """
        # For this demo, we'll use a simplified approach
        # In production, you'd compile the Solidity contract
        
        # Placeholder ABI and bytecode
        abi = [
            {
                "inputs": [
                    {"name": "_name", "type": "string"},
                    {"name": "_symbol", "type": "string"},
                    {"name": "_initialSupply", "type": "uint256"},
                    {"name": "_maxTxPercent", "type": "uint256"},
                    {"name": "_maxWalletPercent", "type": "uint256"}
                ],
                "stateMutability": "nonpayable",
                "type": "constructor"
            },
            {
                "inputs": [],
                "name": "name",
                "outputs": [{"name": "", "type": "string"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [],
                "name": "symbol",
                "outputs": [{"name": "", "type": "string"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [],
                "name": "decimals",
                "outputs": [{"name": "", "type": "uint8"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [],
                "name": "totalSupply",
                "outputs": [{"name": "", "type": "uint256"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [{"name": "account", "type": "address"}],
                "name": "balanceOf",
                "outputs": [{"name": "", "type": "uint256"}],
                "stateMutability": "view",
                "type": "function"
            }
        ]
        
        # Simplified bytecode (placeholder)
        bytecode = "0x608060405234801561001057600080fd5b50610001"
        
        return {
            'abi': abi,
            'bytecode': bytecode
        }
    
    async def _get_token_info(self, contract_address: str, abi: list) -> Dict[str, Any]:
        """Get token information after deployment"""
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=abi
            )
            
            name = contract.functions.name().call()
            symbol = contract.functions.symbol().call()
            decimals = contract.functions.decimals().call()
            total_supply = contract.functions.totalSupply().call()
            
            return {
                'address': contract_address,
                'name': name,
                'symbol': symbol,
                'decimals': decimals,
                'total_supply': total_supply / 10 ** decimals
            }
        except Exception as e:
            logger.error(f"Error getting token info: {e}")
            return {}
    
    async def estimate_deployment_cost(self, config: LaunchConfig) -> Dict[str, Any]:
        """Estimate deployment cost"""
        try:
            if not self.wallet_address:
                return {"error": "Wallet not configured"}
            
            # Estimate gas
            gas_limit = config.gas_limit
            gas_price = self.w3.eth.gas_price
            
            # Calculate cost
            gas_cost_wei = gas_limit * gas_price
            gas_cost_eth = self.w3.from_wei(gas_cost_wei, 'ether')
            
            # Get ETH balance
            balance_wei = self.w3.eth.get_balance(self.wallet_address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            
            return {
                'gas_limit': gas_limit,
                'gas_price_gwei': self.w3.from_wei(gas_price, 'gwei'),
                'deployment_cost_eth': float(gas_cost_eth),
                'wallet_balance_eth': float(balance_eth),
                'sufficient_balance': balance_wei >= gas_cost_wei
            }
        except Exception as e:
            return {"error": str(e)}
    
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
                'chain': self.chain
            }
        except Exception as e:
            return {"error": str(e)}


# Utility functions
async def quick_launch(
    name: str,
    symbol: str,
    supply: float,
    chain: str = "mimo"
) -> LaunchResult:
    """Quick token launch with default settings"""
    launcher = TokenLauncher(chain)
    config = LaunchConfig(name=name, symbol=symbol, supply=supply)
    return await launcher.deploy(config)


async def estimate_launch_cost(
    name: str,
    symbol: str,
    supply: float,
    chain: str = "mimo"
) -> Dict[str, Any]:
    """Estimate token launch cost"""
    launcher = TokenLauncher(chain)
    config = LaunchConfig(name=name, symbol=symbol, supply=supply)
    return await launcher.estimate_deployment_cost(config)