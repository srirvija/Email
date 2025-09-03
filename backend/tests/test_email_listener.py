import os
import pytest
import tempfile
import email
from email.mime.text import MIMEText
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.modules.email_listener import SMTPSinkhole, EmailRecord, Base
import uuid

@pytest.fixture
def sinkhole_config():
    """
    Fixture to provide test sinkhole configuration
    """
    return {
        'SINKHOLE_DB_PATH': ':memory:',
        'MAX_EMAIL_RETENTION_DAYS': 30,
        'MAX_ATTACHMENT_SIZE_MB': 50,
        'ALLOWED_FILE_TYPES': ['.txt', '.pdf'],
        'BLOCKED_SENDERS': ['blocked@example.com'],
        'BLOCKED_DOMAINS': ['spam.com'],
        'BLOCKED_IPS': ['192.168.1.100']
    }

@pytest.fixture
def smtp_sinkhole(sinkhole_config):
    """
    Fixture to create an SMTPSinkhole instance
    """
    # Create in-memory database
    engine = create_engine(f'sqlite:///{sinkhole_config["SINKHOLE_DB_PATH"]}')
    Base.metadata.create_all(engine)
    
    # Create sinkhole with test configuration
    sinkhole = SMTPSinkhole(sinkhole_config)
    
    # Replace engine with test in-memory engine
    sinkhole.engine = engine
    sinkhole.SessionLocal = sessionmaker(bind=engine)
    
    return sinkhole

def test_email_validation(smtp_sinkhole):
    """
    Test email validation rules
    """
    # Test blocked sender
    assert not smtp_sinkhole._validate_email(
        'blocked@example.com', 
        ['recipient@test.com'], 
        '192.168.1.1'
    )

    # Test blocked domain
    assert not smtp_sinkhole._validate_email(
        'user@spam.com', 
        ['recipient@test.com'], 
        '192.168.1.1'
    )

    # Test blocked IP
    assert not smtp_sinkhole._validate_email(
        'user@example.com', 
        ['recipient@test.com'], 
        '192.168.1.100'
    )

    # Test valid email
    assert smtp_sinkhole._validate_email(
        'user@example.com', 
        ['recipient@test.com'], 
        '192.168.1.1'
    )

def test_email_saving(smtp_sinkhole):
    """
    Test email saving functionality
    """
    # Create a test email message
    msg = MIMEText('Test email body')
    msg['From'] = 'sender@example.com'
    msg['To'] = 'recipient@test.com'
    msg['Subject'] = 'Test Subject'

    # Save email
    smtp_sinkhole._save_email(msg, '192.168.1.1')

    # Verify email was saved
    session = smtp_sinkhole.SessionLocal()
    emails = session.query(EmailRecord).all()
    
    assert len(emails) == 1
    email_record = emails[0]
    
    assert email_record.sender == 'sender@example.com'
    assert email_record.recipients == 'recipient@test.com'
    assert email_record.subject == 'Test Subject'
    assert 'Test email body' in email_record.body
    assert email_record.ip_address == '192.168.1.1'
    session.close()

def test_attachment_handling(smtp_sinkhole):
    """
    Test email attachment handling
    """
    # Create a multipart email with attachment
    msg = email.mime.multipart.MIMEMultipart()
    msg['From'] = 'sender@example.com'
    msg['To'] = 'recipient@test.com'
    msg['Subject'] = 'Test Attachment'

    # Create a text attachment
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
        temp_file.write(b'Test attachment content')
        temp_file_path = temp_file.name

    try:
        # Attach the file
        with open(temp_file_path, 'rb') as file:
            part = email.mime.application.MIMEApplication(file.read(), Name=os.path.basename(temp_file_path))
            part['Content-Disposition'] = f'attachment; filename="{os.path.basename(temp_file_path)}"'
            msg.attach(part)

        # Save email
        smtp_sinkhole._save_email(msg, '192.168.1.1')

        # Verify email was saved with attachment
        session = smtp_sinkhole.SessionLocal()
        emails = session.query(EmailRecord).all()
        
        assert len(emails) == 1
        email_record = emails[0]
        
        assert email_record.attachments is not None
        assert os.path.basename(temp_file_path) in email_record.attachments
        session.close()
    finally:
        # Clean up temporary file
        os.unlink(temp_file_path)

def test_email_cleanup(smtp_sinkhole):
    """
    Test email cleanup functionality
    """
    # Modify configuration for immediate cleanup
    smtp_sinkhole.max_retention_days = 0

    # Create a test email
    msg = MIMEText('Test email body')
    msg['From'] = 'sender@example.com'
    msg['To'] = 'recipient@test.com'
    msg['Subject'] = 'Test Subject'

    # Save email
    smtp_sinkhole._save_email(msg, '192.168.1.1')

    # Run cleanup
    smtp_sinkhole._cleanup_old_emails()

    # Verify email was deleted
    session = smtp_sinkhole.SessionLocal()
    emails = session.query(EmailRecord).all()
    
    assert len(emails) == 0
    session.close()
