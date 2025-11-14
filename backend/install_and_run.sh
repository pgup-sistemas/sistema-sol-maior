#!/bin/bash

# ==============================================
# SolMaior Backend - Installation and Run Script
# ==============================================

set -e  # Exit on any error

echo "🎵 SolMaior Backend Setup Script"
echo "================================="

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

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    print_error "Please run this script from the backend directory"
    exit 1
fi

# Check if Python 3.11+ is available
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.11 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
REQUIRED_VERSION="3.11"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    print_error "Python $PYTHON_VERSION detected. Python $REQUIRED_VERSION or higher is required."
    exit 1
fi

print_status "Python $PYTHON_VERSION detected ✓"

# Check if npm is available
if ! command -v npm &> /dev/null; then
    print_error "npm is not installed. Please install Node.js and npm."
    exit 1
fi

print_status "npm detected ✓"

# Create virtual environment if it doesn't exist
if [ ! -d "../.venv" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv ../.venv
    print_success "Virtual environment created"
else
    print_status "Virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source ../.venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip
print_status "Upgrading pip..."
pip install --upgrade pip
print_success "Pip upgraded"

# Install the package in development mode
print_status "Installing SolMaior backend and dependencies..."
pip install -e .[dev]
print_success "Dependencies installed"


# Install Node.js dependencies
print_status "Installing Node.js dependencies..."
npm install
print_success "Node.js dependencies installed"

# Build frontend assets
print_status "Building frontend assets..."
npm run build
print_success "Frontend assets built"

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    print_status "Creating .env file..."
    cp .env.example .env
    print_success ".env file created"
else
    print_status ".env file already exists"
fi

# Create instance directory
print_status "Creating instance directory..."
mkdir -p instance
print_success "Instance directory created"

# Setup database
print_status "Setting up database..."
python setup_db.py
print_success "Database setup completed"

# Firewall configuration notice
print_warning "Firewall Configuration Required:"
print_status "To allow network access to port 5000, you may need to configure your firewall."
print_status "For UFW (Ubuntu/Debian): sudo ufw allow 5000"
print_status "For firewalld (CentOS/RHEL/Fedora): sudo firewall-cmd --permanent --add-port=5000/tcp && sudo firewall-cmd --reload"
print_status "For iptables: sudo iptables -A INPUT -p tcp --dport 5000 -j ACCEPT"
echo ""

# Run the application
print_success "Starting SolMaior backend server..."
print_status "Server will be available at: http://0.0.0.0:5000 (accessible from network)"
print_status "Admin credentials:"
print_status "  Email: admin@solmaior.com"
print_status "  Password: admin123"
echo ""

# Run with flask CLI (recommended)
exec flask run --host=0.0.0.0 --port=5000 --debug