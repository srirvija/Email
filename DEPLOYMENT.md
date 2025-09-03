# SMTP Checker: Deployment and Setup Guide

## 🖥️ Platform Requirements

### Supported Operating Systems
- macOS 12.0+ (Monterey) or later
- Linux (Ubuntu 20.04 LTS or later, CentOS/RHEL 8+)
- Windows 10/11 with WSL2

### Hardware Requirements
- Minimum: 
  - 4 GB RAM
  - 2 CPU cores
  - 10 GB free disk space
- Recommended:
  - 8 GB RAM
  - 4 CPU cores
  - 20 GB free disk space

### Software Prerequisites
- Python 3.9+ (3.13 recommended)
- pip (Python package manager)
- venv (Python virtual environment)
- Node.js 16+ (for frontend)
- Git

## 📦 Package Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/smtp-checker.git
cd smtp-checker
```

### 2. Backend Setup
```bash
# Create virtual environment
cd backend
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3. Frontend Setup
```bash
# Navigate to frontend directory
cd ../frontend

# Install npm dependencies
npm install
```

## 🔐 Environment Variables and Secrets

### Create Secrets File
Create a `backend/.env` file with the following contents:

```ini
# Flask Configuration
FLASK_ENV=production
FLASK_APP=app.py
SECRET_KEY=your_very_long_random_secret_key_here

# Database Configuration
DATABASE_URL=sqlite:///smtp_checker.db

# Email Configuration
SMTP_DEFAULT_HOST=smtp.example.com
SMTP_DEFAULT_PORT=587
SMTP_DEFAULT_USERNAME=your_username
SMTP_DEFAULT_PASSWORD=your_password

# File Reputation API Keys
VIRUSTOTAL_API_KEY=your_virustotal_api_key
CISCO_TALOS_API_KEY=your_cisco_talos_api_key
METADEFENDER_API_KEY=your_metadefender_api_key
KASPERSKY_TIP_API_KEY=your_kaspersky_tip_api_key

# Security Settings
JWT_SECRET_KEY=another_very_long_random_secret_key
PASSWORD_SALT=your_password_salt_for_hashing

# Logging
LOG_LEVEL=INFO
LOG_FILE_PATH=/var/log/smtp-checker/app.log
```

### Secrets Management
We provide a `secrets_manager.py` to help manage sensitive information:

```bash
# Initialize secrets (follow prompts)
cd backend
python secrets_manager.py init
```

## 🚀 Starting the Application

### Development Mode
```bash
# Start Backend (in backend directory)
flask run

# Start Frontend (in frontend directory)
npm start
```

### Production Deployment

#### Backend (Gunicorn)
```bash
# In backend directory
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### Frontend (Nginx)
1. Install Nginx
2. Configure Nginx to serve frontend build:
```nginx
server {
    listen 80;
    server_name smtp-checker.yourdomain.com;

    location / {
        root /path/to/smtp-checker/frontend/build;
        try_files $uri /index.html;
    }

    location /api {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Systemd Service (Linux)
Create `/etc/systemd/system/smtp-checker.service`:

```ini
[Unit]
Description=SMTP Checker Backend Service
After=network.target

[Service]
User=youruser
WorkingDirectory=/path/to/smtp-checker/backend
ExecStart=/path/to/smtp-checker/backend/venv/bin/gunicorn -w 4 -b 0.0.0.0:5000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Start and enable service
sudo systemctl start smtp-checker
sudo systemctl enable smtp-checker
```

## 🔒 Security Recommendations
- Use strong, unique passwords
- Regularly update dependencies
- Use HTTPS in production
- Implement network-level security
- Regularly backup your database
- Monitor system logs

## 🆘 Troubleshooting
- Check `backend/logs/` for application logs
- Verify all environment variables are set
- Ensure all dependencies are installed
- Check network and port availability

## 📋 Maintenance
```bash
# Upgrade dependencies
pip install --upgrade -r requirements.txt
npm update

# Run tests
pytest backend/tests/
npm test
```

## 📄 License
See LICENSE file in the repository root.

## 🤝 Contributing
See CONTRIBUTING.md for guidelines on contributing to the project.
