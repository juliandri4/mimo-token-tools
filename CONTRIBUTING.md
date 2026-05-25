# Contributing to MiMo Token Tools

Terima kasih telah berkontribusi! Berikut adalah panduan untuk berkontribusi pada project ini.

## 🚀 Quick Start

1. Fork repository ini
2. Clone fork kamu:
   ```bash
   git clone https://github.com/your-username/mimo-token-tools.git
   cd mimo-token-tools
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e ".[dev]"
   ```
4. Buat branch baru untuk fitur/fix:
   ```bash
   git checkout -b feature/nama-fitur
   ```

## 📝 Development Setup

### Environment Setup
1. Copy `.env.example` ke `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` dengan konfigurasi yang diperlukan:
   - `WALLET_PRIVATE_KEY`: Private key untuk deployment (gunakan burner wallet!)
   - `MIMO_RPC_URL`: RPC endpoint untuk MiMo Chain
   - API keys untuk fitur-enhanced (opsional)

### Code Style
- Gunakan Black untuk formatting:
  ```bash
  black src/ tests/ scripts/
  ```
- Gunakan Flake8 untuk linting:
  ```bash
  flake8 src/ tests/ scripts/
  ```

### Testing
- Jalankan semua tests:
  ```bash
  pytest tests/ -v
  ```
- Jalankan tests dengan coverage:
  ```bash
  pytest tests/ --cov=src --cov-report=html
  ```

## 🔧 Development Guidelines

### Adding New Features
1. Buat branch baru dari `main`
2. Implementasikan fitur dengan tests
3. Pastikan semua tests passing
4. Update dokumentasi jika diperlukan
5. Submit Pull Request

### Bug Reports
Sertakan informasi berikut:
- Deskripsi bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment (OS, Python version, etc.)
- Error logs jika ada

### Pull Requests
- Buat PR ke branch `main`
- Berikan deskripsi yang jelas
- Link ke issue jika ada
- Pastikan tests passing
- Update CHANGELOG.md jika diperlukan

## 📋 Code of Conduct

### Our Standards
- Gunakan welcoming dan inclusive language
- Respect differing viewpoints dan experiences
- Accept constructive criticism gracefully
- Focus pada what's best for the community
- Show empathy towards other community members

### Our Standards
Examples of unacceptable behavior:
- Use of sexualized language or imagery
- Trolling, insulting/derogatory comments
- Public or private harassment
- Publishing others' private information
- Other conduct which could be considered inappropriate

## 🏗️ Project Structure

```
mimo-token-tools/
├── src/                    # Source code
│   ├── __init__.py
│   ├── config.py          # Configuration management
│   ├── scanner.py         # Token scanner module
│   ├── launcher.py        # Token launcher module
│   ├── hunter.py          # Airdrop hunter module
│   └── portfolio.py       # Portfolio tracker module
├── scripts/               # CLI scripts
│   ├── scan_tokens.py     # Token scanner CLI
│   ├── launch_token.py    # Token launcher CLI
│   └── hunt_airdrops.py   # Airdrop hunter CLI
├── tests/                 # Test files
├── docs/                  # Documentation
├── examples/              # Example usage
├── config.yaml           # Configuration file
├── requirements.txt      # Dependencies
└── pyproject.toml        # Project metadata
```

## 🧪 Writing Tests

### Test Structure
- Letakkan tests di folder `tests/`
- Gunakan pytest framework
- Nama file test: `test_<module_name>.py`
- Nama fungsi test: `test_<function_name>`

### Contoh Test
```python
# tests/test_scanner.py
import pytest
from src.scanner import TokenScanner

@pytest.mark.asyncio
async def test_token_scanner_initialization():
    scanner = TokenScanner(chain="mimo")
    assert scanner.chain == "mimo"
    assert scanner.is_connected()

@pytest.mark.asyncio
async def test_scan_new_tokens():
    scanner = TokenScanner(chain="mimo")
    tokens = await scanner.scan_new_tokens(limit=5)
    assert isinstance(tokens, list)
    assert len(tokens) <= 5
```

## 📚 Documentation

- Update README.md untuk perubahan utama
- Gunakan docstrings untuk semua functions/classes
- Update CHANGELOG.md untuk setiap release
- Contoh code di `examples/`

## 🚨 Security

### Security Policy
- Jangan commit private keys atau sensitive data
- Gunakan environment variables untuk secrets
- Gunakan burner wallets untuk testing
- Laporkan security vulnerabilities secara private

### Reporting Security Issues
Email: syahara@example.com
Subject: [SECURITY] MiMo Token Tools - <judul>

Jangan buat public issue untuk security vulnerabilities!

## 📄 License

Dengan berkontribusi, kamu setuju bahwa kontribusi kamu akan dilisensikan di bawah MIT License.

## 🙏 Acknowledgments

- Semua contributors yang telah membantu
- MiMo Chain team untuk documentation
- Open source community untuk inspirasi

---

**Terima kasih telah berkontribusi! 🚀**