# MiMo Token Tools 🚀

**Toolkit lengkap untuk membuat, menganalisis, dan berinteraksi dengan token di MiMo Chain**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![MiMo Chain](https://img.shields.io/badge/MiMo%20Chain-Ready-green.svg)](https://mimo.com)

## 🎯 Fitur Utama

### 1. **Token Launcher**
- Deploy token ERC-20 kompatibel di MiMo Chain
- Konfigurasi tokenomics (nama, simbol, supply, decimals)
- Support untuk burning, minting, dan pause mechanisms
- Gas estimation dan optimization

### 2. **Token Scanner**
- Scan token baru di MiMo Chain secara real-time
- Analisis kontrak untuk mendeteksi potensi scam
- Tracking holder distribution dan whale activity
- Historical price dan volume analysis

### 3. **Airdrop Hunter**
- Auto-detect airdrop opportunities di MiMo ecosystem
- Monitoring new token launches dan whitelist events
- Integration dengan WL hunting workflow
- Alert system untuk high-potential airdrops

### 4. **Portfolio Tracker**
- Track semua token holdings di MiMo Chain
- Real-time portfolio valuation
- PnL calculation dan historical performance
- Export ke CSV/Excel untuk tax reporting

## 🛠️ Tech Stack

- **Backend**: Python 3.8+ dengan asyncio
- **Blockchain**: Web3.py untuk MiMo Chain interaction
- **Database**: SQLite untuk local storage
- **API**: FastAPI untuk REST endpoints
- **Frontend**: Streamlit untuk dashboard (optional)
- **Testing**: pytest dengan coverage

## 🚀 Quick Start

### 1. Installation
```bash
git clone https://github.com/razita0/mimo-token-tools.git
cd mimo-token-tools
pip install -r requirements.txt
```

### 2. Configuration
```bash
cp .env.example .env
# Edit .env dengan MiMo RPC endpoint dan wallet private key
```

### 3. Run Token Scanner
```bash
python scripts/scan_tokens.py --chain mimo --interval 60
```

### 4. Launch Token
```bash
python scripts/launch_token.py --name "MyToken" --symbol "MTK" --supply 1000000
```

## 📊 Command Reference

### Token Scanner
```bash
# Scan new tokens setiap 60 detik
python scripts/scan_tokens.py --chain mimo --interval 60

# Scan specific contract
python scripts/scan_tokens.py --contract 0x1234...abcd

# Export results
python scripts/scan_tokens.py --export csv --output tokens.csv
```

### Token Launcher
```bash
# Launch token dengan default settings
python scripts/launch_token.py --name "GameFi Token" --symbol "GAME" --supply 10000000

# Launch dengan custom parameters
python scripts/launch_token.py \
  --name "DeFi Token" \
  --symbol "DEFI" \
  --supply 100000000 \
  --decimals 18 \
  --burn true \
  --mint true
```

### Airdrop Hunter
```bash
# Monitor airdrops di MiMo ecosystem
python scripts/hunt_airdrops.py --chain mimo --monitor

# Check specific airdrop eligibility
python scripts/hunt_airdrops.py --check 0x1234...abcd
```

## 🔧 Configuration

### Environment Variables (`.env`)
```env
# MiMo Chain RPC
MIMO_RPC_URL=https://rpc.mimo.com
MIMO_CHAIN_ID=1001

# Wallet Configuration
WALLET_PRIVATE_KEY=your_private_key_here
WALLET_ADDRESS=your_wallet_address

# API Keys (optional)
ETHERSCAN_API_KEY=your_api_key
COINGECKO_API_KEY=your_api_key

# Database
DATABASE_URL=sqlite:///data/mimo_tools.db

# Scanner Settings
SCAN_INTERVAL=60
MAX_GAS_PRICE=100
```

### Configuration File (`config.yaml`)
```yaml
chains:
  mimo:
    rpc_url: "https://rpc.mimo.com"
    chain_id: 1001
    explorer: "https://scan.mimo.com"
    symbol: "MIMO"
    
scanner:
  interval: 60
  max_tokens: 1000
  filters:
    min_liquidity: 1000
    max_holders: 100
    contract_verification: true

launcher:
  default_gas_limit: 2000000
  default_decimals: 18
  features:
    burnable: true
    mintable: true
    pausable: true
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_scanner.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

## 📈 Metrics & Monitoring

### Health Check
```bash
# Check system health
python scripts/health_check.py

# Monitor API endpoints
python scripts/monitor_api.py --endpoint http://localhost:8000/health
```

### Performance
- Token Scanner: ~2-3 detik per block scan
- Token Launcher: ~30 detik untuk full deployment
- Airdrop Detection: Real-time dengan WebSocket

## 🤝 Integration

### Dengan WL Hunting Workflow
```python
from mimo_tools import TokenScanner, AirdropHunter

# Initialize
scanner = TokenScanner(chain="mimo")
hunter = AirdropHunter(chain="mimo")

# Scan untuk new WL opportunities
opportunities = await scanner.scan_whitelist_events()
for opp in opportunities:
    if opp['quality_score'] > 80:
        await hunter.auto_claim(opp['contract_address'])
```

### REST API
```python
# Start API server
uvicorn src.api:app --host 0.0.0.0 --port 8000

# Endpoints:
# GET /tokens - List all scanned tokens
# GET /tokens/{address} - Get token details
# POST /launch - Launch new token
# GET /airdrops - List active airdrops
# POST /claim/{airdrop_id} - Claim airdrop
```

## 🛡️ Security

- **Private Key Management**: Enkripsi dengan Fernet
- **Rate Limiting**: Anti-spam protection
- **Contract Verification**: Auto-verifikasi kontrak sebelum deploy
- **Input Validation**: Sanitasi semua user input

## 📝 API Reference

### TokenScanner
```python
scanner = TokenScanner(chain="mimo")
tokens = await scanner.get_new_tokens(limit=50)
analysis = await scanner.analyze_token("0x1234...abcd")
```

### TokenLauncher
```python
launcher = TokenLauncher(private_key="0x...")
result = await launcher.deploy(
    name="MyToken",
    symbol="MTK",
    supply=1000000
)
```

### AirdropHunter
```python
hunter = AirdropHunter()
airdrops = await hunter.find_opportunities()
eligible = await hunter.check_eligibility("0x1234...abcd")
```

## 🗺️ Roadmap

### Phase 1 (Q2 2026) ✅
- [x] Basic token scanner
- [x] Token launcher
- [x] Airdrop detection

### Phase 2 (Q3 2026) 🚧
- [ ] Advanced analytics dashboard
- [ ] Multi-chain support (ETH, BSC, Polygon)
- [ ] Mobile app (React Native)

### Phase 3 (Q4 2026) 📅
- [ ] AI-powered scam detection
- [ ] Social sentiment integration
- [ ] Institutional features

## 🐛 Bug Reports & Feature Requests

Silakan buka GitHub Issue untuk:
- 🐛 Bug reports
- 💡 Feature requests
- 📖 Documentation issues

## 📄 License

MIT License - lihat [LICENSE](LICENSE) untuk detail.

## 🙏 Credits

Dibuat oleh [Syahara](https://github.com/razita0) untuk Xiaomi MiMo 100T Token Creator Incentive Program.

---

**🚀 Gas terus hunting WL-nya! MiMo Token Tools siap bantu lu dominasi ecosystem MiMo chain.**