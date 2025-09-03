#!/bin/bash

# SMTP Checker Deployment Script
# Supports Linux (Ubuntu/CentOS) and macOS

set -e  # Exit immediately if a command exits with a non-zero status

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[SMTP Checker Deployment]${NC} $1"
}

# Error handling function
error() {
    echo -e "${YELLOW}[ERROR]${NC} $1" >&2
    exit 1
}

# Detect operating system
detect_os() {
    if [[ "$OSTYPE" == "darwin"* ]];then
        OS="macOS"
    elif [[ "$OSTYPE" == "linux-gnu"* ]];then
        if [ -f /etc/redhat-release ];then
            OS="CentOS"
        elif [ -f /etc/lsb-release ];then
            OS="Ubuntu"
        else
            error "Unsupported Linux distribution"
        fi
    else
        error "Unsupported operating system"
    fi
    log "Detected OS: $OS"
}

# Check prerequisites
check_prerequisites() {
    log "Checking system prerequisites..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        error "Python 3.9+ is required but not installed"
    fi
    
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    log "Python version: $PYTHON_VERSION"
    
    # Check pip
    if ! command -v pip3 &> /dev/null; then
        error "pip is required but not installed"
    fi
    
    # Check Node.js
    if ! command -v node &> /dev/null; then
        error "Node.js 16+ is required but not installed"
    fi
    
    NODE_VERSION=$(node --version)
    log "Node.js version: $NODE_VERSION"
}

# Install system dependencies
install_system_deps() {
    log "Installing system dependencies..."
    
    case $OS in
        "Ubuntu")
            sudo apt-get update
            sudo apt-get install -y \
                python3-venv \
                python3-pip \
                nodejs \
                npm \
                build-essential \
                libssl-dev \
                libffi-dev \
                python3-dev
            ;;
        "CentOS")
            sudo yum update -y
            sudo yum install -y \
                python3 \
                python3-pip \
                nodejs \
                npm \
                gcc \
                openssl-devel \
                python3-devel
            ;;
        "macOS")
            if ! command -v brew &> /dev/null; then
                /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
            fi
            brew update
            brew install \
                python@3.9 \
                node \
                openssl
            ;;
    esac
}

# Setup virtual environment
setup_backend_env() {
    log "Setting up backend virtual environment..."
    
    cd backend
    python3 -m venv venv
    source venv/bin/activate
    
    pip install --upgrade pip
    pip install -r requirements.txt
    pip install -r requirements-dev.txt
    
    # Initialize secrets manager
    python secrets_manager.py init
    
    deactivate
    cd ..
}

# Setup frontend dependencies
setup_frontend_deps() {
    log "Setting up frontend dependencies..."
    
    cd frontend
    npm install
    npm run build
    cd ..
}

# Configure systemd service (Linux only)
configure_systemd_service() {
    if [[ "$OS" == "Ubuntu" || "$OS" == "CentOS" ]];then
        log "Configuring systemd service..."
        
        # Create service user
        sudo useradd -r -s /bin/false smtpchecker
        
        # Copy service file
        sudo cp smtp-checker.service /etc/systemd/system/
        
        # Reload systemd
        sudo systemctl daemon-reload
        sudo systemctl enable smtp-checker
        sudo systemctl start smtp-checker
    fi
}

# Main deployment function
main() {
    detect_os
    check_prerequisites
    install_system_deps
    setup_backend_env
    setup_frontend_deps
    configure_systemd_service
    
    log "SMTP Checker deployment completed successfully! 🎉"
}

# Run main function
main
