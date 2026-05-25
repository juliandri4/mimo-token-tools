# MiMo Token Tools - Technical Architecture

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     MiMo Token Tools                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Scanner   │  │   Launcher  │  │   Hunter    │        │
│  │   Module    │  │   Module    │  │   Module    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│           │             │             │                     │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Portfolio Tracker Module                │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                 Configuration Layer                  │   │
│  │              (config.py + YAML + .env)              │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Web3.py + MiMo Chain RPC               │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure
```
mimo-token-tools/
├── src/                    # Core modules
│   ├── __init__.py        # Package initialization
│   ├── config.py          # Configuration management
│   ├── scanner.py         # Token scanner (17KB)
│   ├── launcher.py        # Token launcher (15KB)
│   ├── hunter.py          # Airdrop hunter (20KB)
│   └── portfolio.py       # Portfolio tracker (18KB)
├── scripts/               # CLI tools
│   ├── scan_tokens.py     # Scanner CLI
│   ├── launch_token.py    # Launcher CLI
│   └── hunt_airdrops.py   # Hunter CLI
├── tests/                 # Test suite
├── docs/                  # Documentation
├── examples/              # Usage examples
├── config.yaml           # Main configuration
├── requirements.txt      # Dependencies
├── pyproject.toml        # Project metadata
└── setup.sh              # Installation script
```

## 🔧 Core Modules

### 1. Token Scanner (`scanner.py`)
**Purpose:** Real-time token discovery dan analysis

**Key Classes:**
- `TokenScanner` - Main scanner class
- `TokenInfo` - Token data structure

**Features:**
- Block scanning for new contracts
- ERC-20 token detection
- Quality scoring (0-100)
- Whitelist keyword detection
- Contract verification check
- Export to JSON/CSV

**Usage:**
```python
from src.scanner import TokenScanner
scanner = TokenScanner(chain="mimo")
tokens = await scanner.scan_new_tokens(limit=10)
```

### 2. Token Launcher (`launcher.py`)
**Purpose:** ERC-20 token deployment on MiMo Chain

**Key Classes:**
- `TokenLauncher` - Deployment manager
- `LaunchConfig` - Deployment configuration
- `LaunchResult` - Deployment result

**Features:**
- Custom token parameters
- Feature configuration (burnable, mintable, etc.)
- Gas estimation
- Cost calculation
- Contract verification

**Usage:**
```python
from src.launcher import TokenLauncher, LaunchConfig
launcher = TokenLauncher(chain="mimo")
config = LaunchConfig(name="MyToken", symbol="MTK", supply=1000000)
result = await launcher.deploy(config)
```

### 3. Airdrop Hunter (`hunter.py`)
**Purpose:** Airdrop discovery dan claiming

**Key Classes:**
- `AirdropHunter` - Hunter manager
- `AirdropInfo` - Airdrop information
- `ClaimResult` - Claim result

**Features:**
- Opportunity discovery
- Eligibility checking
- Auto-claim (optional)
- Quality filtering
- Continuous monitoring

**Usage:**
```python
from src.hunter import AirdropHunter
hunter = AirdropHunter(chain="mimo")
opportunities = await hunter.find_opportunities()
```

### 4. Portfolio Tracker (`portfolio.py`)
**Purpose:** Holdings tracking dan analytics

**Key Classes:**
- `PortfolioTracker` - Tracker manager
- `TokenHolding` - Holding information
- `PortfolioSnapshot` - Portfolio state

**Features:**
- Real-time balance tracking
- Performance calculation
- Alert system
- Export functionality
- Historical data

## 🔗 Integration Points

### External APIs
1. **MiMo Chain RPC** - Blockchain interaction
2. **Explorer API** - Contract verification
3. **Price APIs** - Token valuation
4. **Social APIs** - Sentiment analysis

### Security Layers
1. **Private Key Encryption** - Fernet encryption
2. **Rate Limiting** - API protection
3. **Input Validation** - Sanitization
4. **Contract Verification** - Safety checks

## 📊 Performance Metrics
- **Token Scan:** ~2-3 seconds per block
- **Token Deploy:** ~30 seconds
- **Airdrop Detection:** Real-time WebSocket
- **Portfolio Update:** ~1 second

## 🛡️ Security Features
1. **Burner Wallet Support** - Separate keys for testing
2. **Gas Price Limits** - Prevent overpaying
3. **Contract Verification** - Pre-deployment checks
4. **Private Key Never Logged** - Secure handling

## 🚀 Deployment Options
1. **Local** - Development environment
2. **Server** - Production deployment
3. **Docker** - Containerized deployment
4. **Cloud** - AWS/GCP/Azure

---
*Generated for Xiaomi MiMo 100T Token Creator Incentive Program*
