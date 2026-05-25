#!/bin/bash

# MiMo Token Tools Setup Script
# =============================

set -e  # Exit on error

echo "🚀 MiMo Token Tools Setup"
echo "=========================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check Python version
print_status "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || [ "$PYTHON_MINOR" -lt 8 ]; then
    print_error "Python 3.8+ required. Found: $PYTHON_VERSION"
    exit 1
fi

print_success "Python $PYTHON_VERSION ✓"

# Check if in correct directory
if [ ! -f "pyproject.toml" ]; then
    print_error "Please run this script from the mimo-token-tools directory"
    exit 1
fi

# Create virtual environment
print_status "Setting up virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created ✓"
else
    print_warning "Virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate
print_success "Virtual environment activated ✓"

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1
print_success "Pip upgraded ✓"

# Install dependencies
print_status "Installing dependencies..."
pip install -r requirements.txt > /dev/null 2>&1
print_success "Dependencies installed ✓"

# Install package in development mode
print_status "Installing package in development mode..."
pip install -e ".[dev]" > /dev/null 2>&1
print_success "Package installed ✓"

# Create .env file if not exists
print_status "Setting up configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    print_warning "Created .env file from template"
    print_warning "Please edit .env with your configuration"
else
    print_warning ".env file already exists"
fi

# Create necessary directories
print_status "Creating directories..."
mkdir -p data logs exports backups tests
print_success "Directories created ✓"

# Initialize database (if needed)
print_status "Initializing database..."
touch data/mimo_tools.db
print_success "Database initialized ✓"

# Test installation
print_status "Testing installation..."
python -c "import src; print('Import successful')" > /dev/null 2>&1
if [ $? -eq 0 ]; then
    print_success "Installation test passed ✓"
else
    print_error "Installation test failed"
    exit 1
fi

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Edit .env file with your configuration:"
echo "   nano .env"
echo ""
echo "2. Run token scanner:"
echo "   python scripts/scan_tokens.py --chain mimo --limit 5"
echo ""
echo "3. Estimate token deployment cost:"
echo "   python scripts/launch_token.py --name 'MyToken' --symbol 'MTK' --supply 1000000 --estimate"
echo ""
echo "4. Run tests:"
echo "   pytest tests/ -v"
echo ""
echo "5. Push to GitHub:"
echo "   git remote add origin https://github.com/razita0/mimo-token-tools.git"
echo "   git push -u origin main"
echo ""
echo "📚 Documentation: README.md"
echo "🐛 Issues: https://github.com/razita0/mimo-token-tools/issues"
echo ""
print_success "Happy coding! 🚀"