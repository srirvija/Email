import os
import pytest
import time
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.modules.security import (
    CredentialEncryptor, 
    AuthenticationManager, 
    User, 
    Base
)

@pytest.fixture
def security_config():
    """
    Fixture to provide test security configuration
    """
    return {
        'SECURITY_DB_PATH': ':memory:',
        'ENCRYPTION_KEY_PATH': ':memory:',
        'JWT_SECRET': 'test_secret_key',
        'JWT_EXPIRATION_HOURS': 1
    }

@pytest.fixture
def credential_encryptor(security_config):
    """
    Fixture to create a CredentialEncryptor instance
    """
    # Create in-memory database
    engine = create_engine(f'sqlite:///{security_config["SECURITY_DB_PATH"]}')
    Base.metadata.create_all(engine)
    
    # Create encryptor with test configuration
    encryptor = CredentialEncryptor(security_config)
    
    # Replace engine with test in-memory engine
    encryptor.engine = engine
    encryptor.SessionLocal = sessionmaker(bind=engine)
    
    return encryptor

@pytest.fixture
def auth_manager(security_config):
    """
    Fixture to create an AuthenticationManager instance
    """
    # Create in-memory database
    engine = create_engine(f'sqlite:///{security_config["SECURITY_DB_PATH"]}')
    Base.metadata.create_all(engine)
    
    # Create auth manager with test configuration
    auth_manager = AuthenticationManager(security_config)
    
    # Replace engine with test in-memory engine
    auth_manager.engine = engine
    auth_manager.SessionLocal = sessionmaker(bind=engine)
    
    return auth_manager

def test_credential_encryption(credential_encryptor):
    """
    Test credential encryption and decryption
    """
    # Test credential
    test_credential = "my_super_secret_password"

    # Encrypt credential
    encrypted_credential = credential_encryptor.encrypt_credential(test_credential)

    # Verify encryption
    assert encrypted_credential != test_credential
    assert len(encrypted_credential) > len(test_credential)

    # Decrypt credential
    decrypted_credential = credential_encryptor.decrypt_credential(encrypted_credential)

    # Verify decryption
    assert decrypted_credential == test_credential

def test_user_creation(auth_manager):
    """
    Test user creation with different roles
    """
    # Test valid user creation
    result = auth_manager.create_user(
        username='testuser', 
        email='test@example.com', 
        password='StrongPass123', 
        role='analyst'
    )

    # Verify successful user creation
    assert result['status'] == 'success'
    assert 'user_id' in result
    assert result['username'] == 'testuser'

    # Test duplicate user creation
    duplicate_result = auth_manager.create_user(
        username='testuser', 
        email='another@example.com', 
        password='StrongPass123'
    )
    assert 'error' in duplicate_result

def test_user_authentication(auth_manager):
    """
    Test user authentication and token generation
    """
    # Create a test user
    auth_manager.create_user(
        username='authuser', 
        email='auth@example.com', 
        password='StrongPass123', 
        role='admin'
    )

    # Test successful authentication
    auth_result = auth_manager.authenticate_user(
        username='authuser', 
        password='StrongPass123'
    )

    # Verify authentication result
    assert auth_result['status'] == 'success'
    assert 'token' in auth_result
    assert auth_result['role'] == 'admin'

    # Test invalid authentication
    invalid_auth_result = auth_manager.authenticate_user(
        username='authuser', 
        password='WrongPassword'
    )
    assert 'error' in invalid_auth_result

def test_token_verification(auth_manager):
    """
    Test JWT token verification
    """
    # Create a test user
    auth_manager.create_user(
        username='tokenuser', 
        email='token@example.com', 
        password='StrongPass123'
    )

    # Authenticate and get token
    auth_result = auth_manager.authenticate_user(
        username='tokenuser', 
        password='StrongPass123'
    )
    token = auth_result['token']

    # Verify valid token
    verification_result = auth_manager.verify_token(token)
    assert verification_result['status'] == 'valid'
    assert verification_result['username'] == 'tokenuser'

    # Test token expiration
    # Modify token to be expired
    payload = jwt.decode(token, auth_manager.jwt_secret, algorithms=['HS256'])
    payload['exp'] = int(time.time()) - 3600  # Expired an hour ago
    expired_token = jwt.encode(payload, auth_manager.jwt_secret, algorithm='HS256')

    expired_result = auth_manager.verify_token(expired_token)
    assert 'error' in expired_result
    assert expired_result['error'] == 'Token expired'

def test_input_validation(auth_manager):
    """
    Test input validation for user creation
    """
    # Test invalid username
    invalid_username_result = auth_manager.create_user(
        username='inv@lid', 
        email='test@example.com', 
        password='StrongPass123'
    )
    assert 'error' in invalid_username_result

    # Test invalid email
    invalid_email_result = auth_manager.create_user(
        username='validuser', 
        email='invalid-email', 
        password='StrongPass123'
    )
    assert 'error' in invalid_email_result

    # Test weak password
    weak_password_result = auth_manager.create_user(
        username='weakuser', 
        email='weak@example.com', 
        password='weak'
    )
    assert 'error' in weak_password_result

def test_role_permissions(auth_manager):
    """
    Test role-based permissions
    """
    # Create users with different roles
    admin_result = auth_manager.create_user(
        username='admin_user', 
        email='admin@example.com', 
        password='StrongPass123', 
        role='admin'
    )
    analyst_result = auth_manager.create_user(
        username='analyst_user', 
        email='analyst@example.com', 
        password='StrongPass123', 
        role='analyst'
    )
    viewer_result = auth_manager.create_user(
        username='viewer_user', 
        email='viewer@example.com', 
        password='StrongPass123', 
        role='viewer'
    )

    # Verify authentication to get tokens
    admin_auth = auth_manager.authenticate_user('admin_user', 'StrongPass123')
    analyst_auth = auth_manager.authenticate_user('analyst_user', 'StrongPass123')
    viewer_auth = auth_manager.authenticate_user('viewer_user', 'StrongPass123')

    # Verify token details
    admin_verification = auth_manager.verify_token(admin_auth['token'])
    analyst_verification = auth_manager.verify_token(analyst_auth['token'])
    viewer_verification = auth_manager.verify_token(viewer_auth['token'])

    # Check role-based permissions
    assert admin_verification['role'] == 'admin'
    assert analyst_verification['role'] == 'analyst'
    assert viewer_verification['role'] == 'viewer'
