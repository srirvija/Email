import os
import sys
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.exc import IntegrityError

# Import modules
from modules.email_sender import EmailSender, load_email_config
from modules.email_listener import SMTPSinkhole, load_sinkhole_config
from modules.file_reputation import FileReputationChecker, load_reputation_config
from modules.security import (
    AuthenticationManager, 
    load_security_config, 
    CredentialEncryptor, 
    User
)
from modules.security import Base  # Import the Base for creating tables

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/smtp-checker.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('smtp_checker_app')

# Create Flask app
app = Flask(__name__)
CORS(app)

# Database setup
db_path = os.getenv('DATABASE_URL', 'sqlite:////tmp/smtp_checker.db')
engine = create_engine(db_path)
Base.metadata.create_all(engine)
SessionLocal = scoped_session(sessionmaker(bind=engine))

# Load configurations
email_config = load_email_config()
sinkhole_config = load_sinkhole_config()
reputation_config = load_reputation_config()
security_config = load_security_config()

# Initialize services
email_sender = EmailSender(email_config)
sinkhole = SMTPSinkhole(sinkhole_config)
file_reputation_checker = FileReputationChecker(reputation_config)
credential_encryptor = CredentialEncryptor(security_config)
auth_manager = AuthenticationManager(security_config)

def create_default_admin_user():
    """
    Create a default admin user if no admin exists
    """
    session = SessionLocal()
    try:
        # Check if admin user already exists
        existing_admin = session.query(User).filter_by(username='admin').first()
        if not existing_admin:
            # Create default admin user
            result = auth_manager.create_user(
                username='admin', 
                email='admin@smtp-checker.local', 
                password='AdminPass123!', 
                role='admin'
            )
            
            if 'error' in result:
                logger.error(f"Failed to create default admin: {result['error']}")
            else:
                logger.info("Default admin user created successfully")
        
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Error creating default admin: {str(e)}")
    finally:
        session.close()

# Authentication Routes
@app.route('/api/auth/login', methods=['POST'])
def login():
    """
    User login endpoint
    """
    data = request.json
    result = auth_manager.authenticate_user(
        data.get('username'), 
        data.get('password')
    )
    
    if 'error' in result:
        return jsonify(result), 401
    
    return jsonify(result)

@app.route('/api/auth/register', methods=['POST'])
def register():
    """
    User registration endpoint
    """
    data = request.json
    result = auth_manager.create_user(
        username=data.get('username'),
        email=data.get('email'),
        password=data.get('password'),
        role=data.get('role', 'viewer')
    )
    
    if 'error' in result:
        return jsonify(result), 400
    
    return jsonify(result), 201

# Email Sending Routes
@app.route('/api/email/send', methods=['POST'])
def send_email():
    """
    Send email endpoint
    """
    data = request.form.to_dict()
    files = request.files.getlist('attachments')
    
    # Prepare attachments
    attachment_paths = []
    for file in files:
        # Save file temporarily
        filepath = os.path.join('/tmp', file.filename)
        file.save(filepath)
        attachment_paths.append(filepath)
    
    try:
        result = email_sender.send_email(
            sender=data.get('sender'),
            recipients=data.getlist('recipients'),
            subject=data.get('subject'),
            body=data.get('body'),
            html_body=data.get('html_body'),
            attachments=attachment_paths,
            cc=data.getlist('cc'),
            bcc=data.getlist('bcc')
        )
        
        return jsonify(result)
    except Exception as e:
        logger.error(f"Email send error: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        # Clean up temporary files
        for filepath in attachment_paths:
            try:
                os.unlink(filepath)
            except Exception:
                pass

# Email Listener Routes
@app.route('/api/email/inbox', methods=['GET'])
def get_emails():
    """
    Retrieve emails from sinkhole
    """
    # Implement email retrieval logic
    return jsonify([])

@app.route('/api/email/sinkhole/config', methods=['POST'])
def configure_sinkhole():
    """
    Configure email sinkhole
    """
    config = request.json
    # Implement sinkhole configuration logic
    return jsonify({'status': 'success'})

# File Reputation Routes
@app.route('/api/file-reputation/check', methods=['POST'])
def check_file_reputation():
    """
    Check file reputation
    """
    files = request.files.getlist('files')
    results = []
    
    for file in files:
        # Save file temporarily
        filepath = os.path.join('/tmp', file.filename)
        file.save(filepath)
        
        try:
            result = file_reputation_checker.check_file_reputation(filepath)
            results.append(result)
        except Exception as e:
            logger.error(f"File reputation check error: {str(e)}")
            results.append({'error': str(e)})
        finally:
            # Clean up temporary file
            try:
                os.unlink(filepath)
            except Exception:
                pass
    
    return jsonify(results)

# System Configuration Routes
@app.route('/api/system/config', methods=['GET'])
def get_system_config():
    """
    Retrieve system configuration
    """
    return jsonify({
        'email_config': email_config,
        'sinkhole_config': sinkhole_config,
        'reputation_config': reputation_config
    })

@app.route('/api/security/tls-config', methods=['GET'])
def get_tls_config():
    """
    Retrieve TLS configuration
    """
    return jsonify({
        'tls_version': '1.2',
        'enabled_protocols': ['TLSv1.2', 'TLSv1.3']
    })

# Error Handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500

def main():
    """
    Main entry point for the application
    """
    # Create default admin user
    create_default_admin_user()
    
    # Ensure log directory exists
    os.makedirs('/tmp/smtp-checker', exist_ok=True)
    
    # Run the application
    return app

if __name__ == '__main__':
    # If run directly, start the server
    from gunicorn.app.base import BaseApplication

    class FlaskApplication(BaseApplication):
        def __init__(self, app, options=None):
            self.application = app
            self.options = options or {}
            super().__init__()

        def load_config(self):
            config = {key: value for key, value in self.options.items()
                      if key in self.cfg.settings and value is not None}
            for key, value in config.items():
                self.cfg.set(key.lower(), value)

        def load(self):
            return self.application

    options = {
        'bind': '0.0.0.0:5000',
        'workers': 4,
        'worker_class': 'sync',
        'timeout': 120,
        'loglevel': 'info'
    }

    FlaskApplication(main(), options).run()
