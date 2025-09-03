#!/bin/bash

# GitHub Deployment Script for SMTP Checker Project

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project Configuration
PROJECT_NAME="SMTP Checker"
GITHUB_REPO="git@github.com:srirvija/Email.git"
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

# Validate SSH key
validate_ssh_key() {
    log "Validating SSH key for GitHub..."
    
    # Check if SSH key exists
    if [ ! -f ~/.ssh/id_ed25519 ] && [ ! -f ~/.ssh/id_rsa ]; then
        error "No SSH key found. Generate one using: ssh-keygen -t ed25519"
    fi
    
    # Test SSH connection
    ssh -T git@github.com || error "SSH connection to GitHub failed"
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
    
    # Remove existing remote and add SSH remote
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
    
    # Automatic commit message with timestamp
    commit_message="Automated deployment: $(date '+%Y-%m-%d %H:%M:%S')"
    
    git commit -m "$commit_message"
}

# Push to GitHub
push_to_github() {
    log "Pushing to GitHub repository..."
    
    # Ensure main branch exists
    git branch -M main
    
    # Push changes using SSH
    git push -u origin main
}

# Main deployment workflow
main() {
    clear
    echo -e "${GREEN}🚀 GitHub Deployment for $PROJECT_NAME 🚀${NC}"
    
    validate_ssh_key
    prepare_repository
    stage_changes
    commit_changes
    push_to_github
    
    log "${GREEN}Deployment completed successfully!${NC}"
}

# Execute main function
main
