# MiMo Token Tools - Usage Guide

## 🚀 Quick Start

### 1. Installation
```bash
# Clone repository
git clone https://github.com/juliandri4/mimo-token-tools.git
cd mimo-token-tools

# Run setup script
chmod +x setup.sh
./setup.sh

# Or manual installation
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### 2. Configuration
```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env

# Set these values:
# MIMO_RPC_URL=https://rpc.mimo.com
# WALLET_PRIVATE_KEY=your_private_key_here
# WALLET_ADDRESS=your_wallet_address
```

## 📜 CLI Usage

### Token Scanner
```bash
# Basic scan
python scripts/scan_tokens.py --chain mimo --limit 10

# Continuous scanning
python scripts/scan_tokens.py --chain mimo --continuous --interval 60

# Analyze specific token
python scripts/scan_tokens.py --contract 0x1234...abcd

# Export results
python scripts/scan_tokens.py --export json --output tokens.json
```

### Token Launcher
```bash
# Estimate deployment cost
python scripts/launch_token.py --name "TestToken" --symbol "TEST" --supply 1000000 --estimate

# Deploy token
python scripts/launch_token.py --name "MyToken" --symbol "MTK" --supply 1000000

# Deploy with custom features
python scripts/launch_token.py   --name "GameFi Token"   --symbol "GAME"   --supply 10000000   --burnable   --mintable   --pausable
```

### Airdrop Hunter
```bash
# Find airdrop opportunities
python scripts/hunt_airdrops.py --chain mimo --limit 20

# Check eligibility
python scripts/hunt_airdrops.py --check airdrop_123

# Claim airdrop
python scripts/hunt_airdrops.py --claim airdrop_123

# Monitor continuously
python scripts/hunt_airdrops.py --monitor
```

## 💻 Python API Usage

### Token Scanner API
```python
import asyncio
from src.scanner import TokenScanner

async def scan_tokens():
    scanner = TokenScanner(chain="mimo")
    
    # Scan new tokens
    tokens = await scanner.scan_new_tokens(limit=10)
    
    for token in tokens:
        print(f"Token: {token.symbol} - {token.name}")
        print(f"Quality Score: {token.quality_score}/100")
        print(f"Tags: {', '.join(token.tags)}")
        print()

asyncio.run(scan_tokens())
```

### Token Launcher API
```python
import asyncio
from src.launcher import TokenLauncher, LaunchConfig

async def deploy_token():
    launcher = TokenLauncher(chain="mimo")
    
    # Configure token
    config = LaunchConfig(
        name="My Token",
        symbol="MTK",
        supply=1000000,
        decimals=18,
        burnable=True,
        mintable=True
    )
    
    # Estimate cost first
    estimate = await launcher.estimate_deployment_cost(config)
    print(f"Estimated cost: {estimate['deployment_cost_eth']} ETH")
    
    # Deploy
    result = await launcher.deploy(config)
    
    if result.success:
        print(f"Token deployed at: {result.contract_address}")
    else:
        print(f"Deployment failed: {result.error}")

asyncio.run(deploy_token())
```

### Airdrop Hunter API
```python
import asyncio
from src.hunter import AirdropHunter

async def hunt_airdrops():
    hunter = AirdropHunter(chain="mimo")
    
    # Find opportunities
    opportunities = await hunter.find_opportunities(limit=20)
    
    for airdrop in opportunities:
        print(f"Airdrop: {airdrop.name}")
        print(f"Token: {airdrop.token_symbol}")
        print(f"Quality Score: {airdrop.quality_score}/100")
        
        # Check eligibility
        eligibility = await hunter.check_eligibility(airdrop.id)
        if eligibility['eligible']:
            print("✅ Eligible for this airdrop!")
        else:
            print("❌ Not eligible")
        print()

asyncio.run(hunt_airdrops())
```

### Portfolio Tracker API
```python
import asyncio
from src.portfolio import PortfolioTracker

async def track_portfolio():
    tracker = PortfolioTracker(chain="mimo")
    
    # Get portfolio
    portfolio = await tracker.get_portfolio(include_history=True)
    
    print(f"Total Value: ${portfolio['total_value_usd']:.2f}")
    print(f"Total Tokens: {portfolio['total_tokens']}")
    
    # Get specific token balance
    token_balance = await tracker.get_token_balance("0x1234...abcd")
    print(f"Token Balance: {token_balance['balance']}")

asyncio.run(track_portfolio())
```

## 🔧 Configuration Options

### config.yaml Structure
```yaml
chains:
  mimo:
    rpc_url: "https://rpc.mimo.com"
    chain_id: 1001
    explorer: "https://scan.mimo.com"
    
scanner:
  interval_seconds: 60
  filters:
    min_liquidity_usd: 1000
    
launcher:
  default_gas_limit: 2000000
  
airdrop_hunter:
  enabled: true
  auto_claim: false
```

### Environment Variables
```env
# Chain Configuration
MIMO_RPC_URL=https://rpc.mimo.com
MIMO_CHAIN_ID=1001

# Wallet (USE BURNER WALLET!)
WALLET_PRIVATE_KEY=your_private_key
WALLET_ADDRESS=your_address

# API Keys (optional)
ETHERSCAN_API_KEY=your_key

# Feature Flags
ENABLE_SCAM_DETECTION=true
```

## 🧪 Testing
```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_scanner.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run performance tests
pytest tests/ -v -m performance
```

## 🐛 Troubleshooting

### Common Issues

**1. Connection Error**
```bash
# Check RPC URL
curl -X POST https://rpc.mimo.com -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

**2. Private Key Error**
```bash
# Verify wallet address
python -c "from eth_account import Account; print(Account.from_key('your_key').address)"
```

**3. Gas Estimation Failed**
```bash
# Check gas price
python -c "from web3 import Web3; w3=Web3(Web3.HTTPProvider('https://rpc.mimo.com')); print(w3.eth.gas_price)"
```

## 📚 API Reference

### Scanner API
- `scan_new_tokens(limit)` - Scan for new tokens
- `analyze_token(address)` - Analyze specific token
- `export_tokens(tokens, format)` - Export to file

### Launcher API
- `deploy(config)` - Deploy new token
- `estimate_deployment_cost(config)` - Estimate cost
- `get_wallet_info()` - Get wallet details

### Hunter API
- `find_opportunities(limit)` - Find airdrops
- `check_eligibility(id)` - Check eligibility
- `claim(id)` - Claim airdrop
- `monitor_airdrops(callback)` - Continuous monitoring

### Portfolio API
- `get_portfolio()` - Get portfolio snapshot
- `get_token_balance(address)` - Get token balance
- `export_portfolio(format)` - Export to file

---
*Generated for Xiaomi MiMo 100T Token Creator Incentive Program*
