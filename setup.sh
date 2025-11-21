#!/bin/bash
# FitBot Quick Setup Script

echo "🏋️ FitBot - Quick Setup"
echo "========================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 nie je nainštalovaný!"
    echo "   Nainštaluj Python 3.10+ a skús znova."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✓ Python $PYTHON_VERSION nájdený"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo ""
    echo "Vytváram virtuálne prostredie..."
    python3 -m venv venv
    echo "✓ Virtuálne prostredie vytvorené"
fi

# Activate virtual environment
echo ""
echo "Aktivujem virtuálne prostredie..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Inštalujem závislosti (môže trvať minútu)..."
pip install -q -r requirements.txt
echo "✓ Závislosti nainštalované"

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo ""
    echo "Vytváram .env súbor..."
    cp .env.example .env
    echo "✓ .env vytvorený (pre produkciu doplň API kľúče)"
fi

# Create data directories
mkdir -p data/programs data/personality data/database logs
echo "✓ Priečinky vytvorené"

# Done
echo ""
echo "========================================"
echo "✅ Setup dokončený!"
echo ""
echo "Teraz môžeš spustiť demo:"
echo ""
echo "   source venv/bin/activate"
echo "   python demo.py"
echo ""
echo "========================================"
