# 🚀 GitHub Deployment Script

## Overview

This script automates the process of deploying your project to GitHub, handling authentication, staging, committing, and pushing changes.

## Prerequisites

- Git installed
- GitHub CLI (`gh`)
- Homebrew (for GitHub CLI installation)

## Features

- 🔐 GitHub Authentication
- 📝 Automatic Change Staging
- 💬 Interactive Commit Messaging
- 🌐 Repository Synchronization

## Installation

1. Place `deploy_to_github.sh` in your project root
2. Make executable:
   ```bash
   chmod +x deploy_to_github.sh
   ```

## Configuration

Modify these variables in the script:
- `PROJECT_NAME`: Your project name
- `GITHUB_REPO`: Your GitHub repository URL
- `LOCAL_DIR`: Your local project directory

## Workflow

1. Validates system prerequisites
2. Authenticates with GitHub
3. Prepares local repository
4. Stages all changes
5. Prompts for commit message
6. Pushes to GitHub

## Running the Script

```bash
./deploy_to_github.sh
```

## Security Notes

- Requires GitHub CLI authentication
- Configures git user name/email
- Provides interactive deployment

## Troubleshooting

- Ensure GitHub CLI is installed
- Check internet connectivity
- Verify GitHub credentials

## License

MIT License
