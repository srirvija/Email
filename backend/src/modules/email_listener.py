import os
import logging
import asyncio
import ssl
import email
import uuid
from typing import Dict, Any, Optional, List
from aiosmtpd.controller import Controller
from aiosmtpd.handler import Handler
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import ipaddress
import re

# SQLAlchemy Base for ORM
Base = declarative_base()

class EmailRecord(Base):
    """
    Database model for storing captured emails
    """
    __tablename__ = 'email_records'

    id = Column(Integer, primary_key=True)
    unique_id = Column(String, unique=True, index=True)
    sender = Column(String)
    recipients = Column(Text)
    subject = Column(String)
    body = Column(Text)
    raw_email = Column(Text)
    received_at = Column(DateTime, default=datetime.utcnow)
    is_blocked = Column(Boolean, default=False)
    ip_address = Column(String)
    attachments = Column(Text)  # Comma-separated list of attachment filenames

class SMTPSinkhole(Handler):
    """
    Advanced SMTP Sinkhole with comprehensive email capturing and filtering
    """
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the SMTP Sinkhole
        
        :param config: Configuration dictionary
        """
        # Logging setup
        self.logger = logging.getLogger('smtp_sinkhole')
        self.logger.setLevel(logging.INFO)
        log_dir = '/var/log/smtp-checker'
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(log_dir, 'sinkhole.log'))
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        self.logger.addHandler(file_handler)

        # Database setup
        db_path = config.get('SINKHOLE_DB_PATH', '/var/smtp-checker/sinkhole.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

        # Configuration
        self.max_retention_days = int(config.get('MAX_EMAIL_RETENTION_DAYS', 30))
        self.max_attachment_size = int(config.get('MAX_ATTACHMENT_SIZE_MB', 50)) * 1024 * 1024
        self.allowed_file_types = config.get('ALLOWED_FILE_TYPES', '.pdf,.docx,.txt,.jpg,.png').split(',')
        
        # Filtering rules
        self.blocked_senders = config.get('BLOCKED_SENDERS', [])
        self.blocked_domains = config.get('BLOCKED_DOMAINS', [])
        self.blocked_ips = config.get('BLOCKED_IPS', [])

    def _validate_email(self, sender: str, recipients: List[str], client_ip: str) -> bool:
        """
        Validate email against blocking rules
        
        :param sender: Sender email address
        :param recipients: List of recipient email addresses
        :param client_ip: IP address of the sending client
        :return: Boolean indicating if email should be accepted
        """
        # Check sender against blocked list
        if any(blocked in sender for blocked in self.blocked_senders):
            self.logger.warning(f"Blocked sender: {sender}")
            return False

        # Check sender domain
        sender_domain = sender.split('@')[-1]
        if any(blocked_domain in sender_domain for blocked_domain in self.blocked_domains):
            self.logger.warning(f"Blocked domain: {sender_domain}")
            return False

        # Check IP address
        try:
            ip = ipaddress.ip_address(client_ip)
            if any(ipaddress.ip_address(blocked_ip) == ip for blocked_ip in self.blocked_ips):
                self.logger.warning(f"Blocked IP: {client_ip}")
                return False
        except ValueError:
            self.logger.error(f"Invalid IP address: {client_ip}")
            return False

        return True

    def _save_email(self, message: email.message.Message, client_ip: str) -> None:
        """
        Save email to database
        
        :param message: Email message object
        :param client_ip: IP address of the sending client
        """
        session = self.SessionLocal()
        try:
            # Extract email details
            sender = message.get('From', 'Unknown')
            recipients = message.get_all('To', []) + message.get_all('Cc', []) + message.get_all('Bcc', [])
            subject = message.get('Subject', 'No Subject')

            # Process attachments
            attachments = []
            attachment_storage_path = os.path.join('/var/smtp-checker/attachments', str(uuid.uuid4()))
            os.makedirs(attachment_storage_path, exist_ok=True)

            for part in message.walk():
                if part.get_content_maintype() == 'multipart':
                    continue
                if part.get('Content-Disposition') is None:
                    continue

                filename = part.get_filename()
                if filename:
                    # Validate attachment
                    file_ext = os.path.splitext(filename)[1]
                    if file_ext not in self.allowed_file_types:
                        self.logger.warning(f"Blocked file type: {file_ext}")
                        continue

                    filepath = os.path.join(attachment_storage_path, filename)
                    with open(filepath, 'wb') as f:
                        f.write(part.get_payload(decode=True))
                    attachments.append(filename)

            # Create email record
            email_record = EmailRecord(
                unique_id=str(uuid.uuid4()),
                sender=sender,
                recipients=', '.join(recipients),
                subject=subject,
                body=self._extract_body(message),
                raw_email=message.as_string(),
                ip_address=client_ip,
                attachments=', '.join(attachments) if attachments else None,
                is_blocked=False
            )

            session.add(email_record)
            session.commit()
            self.logger.info(f"Email saved: {email_record.unique_id}")
        except Exception as e:
            session.rollback()
            self.logger.error(f"Failed to save email: {str(e)}")
        finally:
            session.close()

    def _extract_body(self, message: email.message.Message) -> str:
        """
        Extract email body
        
        :param message: Email message object
        :return: Extracted body text
        """
        body = ""
        if message.is_multipart():
            for part in message.walk():
                content_type = part.get_content_type()
                if content_type == 'text/plain' or content_type == 'text/html':
                    body += part.get_payload(decode=True).decode('utf-8', errors='ignore')
        else:
            body = message.get_payload(decode=True).decode('utf-8', errors='ignore')
        return body

    def _cleanup_old_emails(self) -> None:
        """
        Remove emails older than retention period
        """
        session = self.SessionLocal()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=self.max_retention_days)
            session.query(EmailRecord).filter(EmailRecord.received_at < cutoff_date).delete()
            session.commit()
            self.logger.info(f"Cleaned up emails older than {cutoff_date}")
        except Exception as e:
            session.rollback()
            self.logger.error(f"Failed to clean up old emails: {str(e)}")
        finally:
            session.close()

    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        """
        Handle recipient processing
        """
        envelope.rcpt_tos.append(address)
        return '250 OK'

    async def handle_DATA(self, server, session, envelope):
        """
        Handle incoming email data
        """
        try:
            # Parse email message
            message = email.message_from_bytes(envelope.content)
            
            # Validate email
            if not self._validate_email(envelope.mail_from, envelope.rcpt_tos, session.peer[0]):
                self.logger.warning(f"Blocked email from {envelope.mail_from}")
                return '550 Email blocked'

            # Save email
            self._save_email(message, session.peer[0])

            # Periodic cleanup
            if datetime.utcnow().hour == 0:  # Run daily at midnight
                self._cleanup_old_emails()

            return '250 Message accepted for delivery'
        except Exception as e:
            self.logger.error(f"Error processing email: {str(e)}")
            return '554 Transaction failed'

def create_smtp_sinkhole(config: Dict[str, Any]) -> Controller:
    """
    Create and configure SMTP Sinkhole Controller
    
    :param config: Configuration dictionary
    :return: SMTP Controller instance
    """
    handler = SMTPSinkhole(config)
    
    # TLS Configuration
    ssl_context = None
    if config.get('USE_TLS', False):
        ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        ssl_context.load_cert_chain(
            certfile=config.get('TLS_CERT_PATH'),
            keyfile=config.get('TLS_KEY_PATH')
        )
    
    controller = Controller(
        handler, 
        hostname=config.get('LISTEN_HOST', 'localhost'), 
        port=config.get('LISTEN_PORT', 25),
        ssl_context=ssl_context
    )
    
    return controller

def load_sinkhole_config() -> Dict[str, Any]:
    """
    Load sinkhole configuration from environment variables
    """
    return {
        'SINKHOLE_DB_PATH': os.getenv('SINKHOLE_DB_PATH', '/var/smtp-checker/sinkhole.db'),
        'MAX_EMAIL_RETENTION_DAYS': int(os.getenv('MAX_EMAIL_RETENTION_DAYS', 30)),
        'MAX_ATTACHMENT_SIZE_MB': int(os.getenv('MAX_ATTACHMENT_SIZE_MB', 50)),
        'ALLOWED_FILE_TYPES': os.getenv('ALLOWED_FILE_TYPES', '.pdf,.docx,.txt,.jpg,.png').split(','),
        'BLOCKED_SENDERS': os.getenv('BLOCKED_SENDERS', '').split(','),
        'BLOCKED_DOMAINS': os.getenv('BLOCKED_DOMAINS', '').split(','),
        'BLOCKED_IPS': os.getenv('BLOCKED_IPS', '').split(','),
        'USE_TLS': os.getenv('SINKHOLE_USE_TLS', 'false').lower() == 'true',
        'TLS_CERT_PATH': os.getenv('SINKHOLE_TLS_CERT_PATH'),
        'TLS_KEY_PATH': os.getenv('SINKHOLE_TLS_KEY_PATH'),
        'LISTEN_HOST': os.getenv('SINKHOLE_LISTEN_HOST', 'localhost'),
        'LISTEN_PORT': int(os.getenv('SINKHOLE_LISTEN_PORT', 25))
    }
