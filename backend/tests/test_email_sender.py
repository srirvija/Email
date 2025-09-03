import os
import pytest
import tempfile
from src.modules.email_sender import EmailSender, load_email_config

@pytest.fixture
def email_config():
    """
    Fixture to provide test email configuration
    """
    return {
        'SMTP_HOST': 'localhost',
        'SMTP_PORT': 1025,  # Typically used by test SMTP servers like python's smtpd
        'SMTP_USERNAME': None,
        'SMTP_PASSWORD': None,
        'SMTP_USE_TLS': False
    }

@pytest.fixture
def email_sender(email_config):
    """
    Fixture to create an EmailSender instance
    """
    return EmailSender(email_config)

def test_email_validation():
    """
    Test email address validation
    """
    assert EmailSender.validate_email_address('test@example.com') == True
    assert EmailSender.validate_email_address('invalid-email') == False

def test_attachment_validation(email_sender):
    """
    Test attachment validation
    """
    # Create a temporary file for testing
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
        temp_file.write(b'Test content')
        temp_file_path = temp_file.name
    
    try:
        # Set environment variables for testing
        os.environ['MAX_ATTACHMENT_SIZE_MB'] = '1'  # 1MB max
        os.environ['ALLOWED_FILE_TYPES'] = '.txt'
        
        # Test valid attachment
        assert email_sender._validate_attachments([temp_file_path]) == True
        
        # Test invalid file type
        with tempfile.NamedTemporaryFile(suffix='.exe', delete=False) as invalid_file:
            invalid_file_path = invalid_file.name
        
        assert email_sender._validate_attachments([invalid_file_path]) == False
    finally:
        # Clean up
        os.unlink(temp_file_path)
        os.unlink(invalid_file_path)

def test_send_email_validation(email_sender):
    """
    Test email sending validation
    """
    # Test invalid sender
    result = email_sender.send_email(
        sender='invalid-email',
        recipients=['test@example.com'],
        subject='Test',
        body='Test body'
    )
    assert result['status'] == 'error'
    assert 'Invalid sender email' in result['message']

    # Test invalid recipient
    result = email_sender.send_email(
        sender='sender@example.com',
        recipients=['invalid-email'],
        subject='Test',
        body='Test body'
    )
    assert result['status'] == 'error'
    assert 'Invalid recipient emails' in result['message']

def test_email_configuration():
    """
    Test email configuration loading
    """
    # Temporarily set environment variables
    os.environ['SMTP_HOST'] = 'smtp.test.com'
    os.environ['SMTP_PORT'] = '587'
    os.environ['SMTP_USERNAME'] = 'testuser'
    os.environ['SMTP_PASSWORD'] = 'testpass'
    os.environ['SMTP_USE_TLS'] = 'true'
    
    config = load_email_config()
    
    assert config['SMTP_HOST'] == 'smtp.test.com'
    assert config['SMTP_PORT'] == 587
    assert config['SMTP_USERNAME'] == 'testuser'
    assert config['SMTP_PASSWORD'] == 'testpass'
    assert config['SMTP_USE_TLS'] == True
    
    # Clean up environment variables
    del os.environ['SMTP_HOST']
    del os.environ['SMTP_PORT']
    del os.environ['SMTP_USERNAME']
    del os.environ['SMTP_PASSWORD']
    del os.environ['SMTP_USE_TLS']
