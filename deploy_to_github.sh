#!/bin/bash

# GitHub Deployment Script for SMTP Checker Project

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project Configuration
PROJECT_NAME="SMTP Checker"
GITHUB_REPO="https://github.com/srirvija/Email.git"
LOCAL_DIR="/Users/srirvija/Shared/smtp"

# Logging function
log() {
    echo -e "${BLUE}[DEPLOYMENT]${NC} $1"
}

# Error handling function
error() {
    echo -e "${YELLOW}[ERROR]${NC} $1" >&2
    exit 1
}

# Validate prerequisites
validate_prerequisites() {
    log "Validating system prerequisites..."
    
    # Check git installation
    if ! command -v git &> /dev/null; then
        error "Git is not installed. Please install git."
    fi
    
    # Check GitHub CLI
    if ! command -v gh &> /dev/null; then
        log "GitHub CLI not found. Installing..."
        brew install gh
    fi
}

# Authenticate with GitHub
authenticate_github() {
    log "Authenticating with GitHub..."
    
    # Check if already authenticated
    if gh auth status &> /dev/null; then
        log "Already authenticated with GitHub"
        return
    fi
    
    # Initiate GitHub authentication
    gh auth login --web
}

# Prepare repository
prepare_repository() {
    log "Preparing repository for deployment..."
    
    cd "$LOCAL_DIR" || error "Cannot change to project directory"
    
    # Initialize git if not already initialized
    if [ ! -d .git ]; then
        git init
    fi
    
    # Configure git user
    git config user.name "Srirvija"
    git config user.email "srirvija@gmail.com"
    
    # Add remote repository
    git remote remove origin 2>/dev/null
    git remote add origin "$GITHUB_REPO"
}

# Stage changes
stage_changes() {
    log "Staging all changes..."
    
    # Stage all new and modified files
    git add .
    
    # Check if there are changes to commit
    if [[ -z $(git status -s) ]]; then
        log "No changes to commit"
        exit 0
    fi
}

# Commit changes
commit_changes() {
    log "Committing changes..."
    
    # Prompt for commit message
    read -p "Enter commit message: " commit_message
    
    # Use default message if none provided
    if [[ -z "$commit_message" ]]; then
        commit_message="Automated deployment: $(date '+%Y-%m-%d %H:%M:%S')"
    fi
    
    git commit -m "$commit_message"
}

# Push to GitHub
push_to_github() {
    log "Pushing to GitHub repository..."
    
    # Ensure main branch exists
    git branch -M main
    
    # Push changes
    git push -u origin main
}

# Main deployment workflow
main() {
    clear
    echo -e "${GREEN}🚀 GitHub Deployment for $PROJECT_NAME 🚀${NC}"
    
    validate_prerequisites
    authenticate_github
    prepare_repository
    stage_changes
    commit_changes
    push_to_github
    
    log "${GREEN}Deployment completed successfully!${NC}"
}

# Execute main function
main
