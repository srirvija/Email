import os
import logging
import uuid
import hashlib
import jwt
import secrets
from typing import Dict, Any, Optional, List
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import re

# SQLAlchemy Base for ORM
Base = declarative_base()

class User(Base):
    """
    User model for authentication and authorization
    """
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False, index=True)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    salt = Column(String, nullable=False)
    role = Column(String, nullable=False)  # admin, analyst, viewer
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    permissions = Column(JSON)  # Flexible permission system

class CredentialEncryptor:
    """
    Secure credential encryption and management
    """
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize CredentialEncryptor
        
        :param config: Configuration dictionary
        """
        # Logging setup
        self.logger = logging.getLogger('credential_security')
        self.logger.setLevel(logging.INFO)
        log_dir = '/var/log/smtp-checker'
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(log_dir, 'credential_security.log'))
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        self.logger.addHandler(file_handler)

        # Database setup
        db_path = config.get('SECURITY_DB_PATH', '/var/smtp-checker/security.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

        # Encryption key management
        self.encryption_key_path = config.get('ENCRYPTION_KEY_PATH', '/var/smtp-checker/encryption.key')
        self.encryption_key = self._load_or_generate_key()

    def _load_or_generate_key(self) -> bytes:
        """
        Load or generate encryption key
        
        :return: Encryption key
        """
        try:
            # Ensure secure key storage
            os.makedirs(os.path.dirname(self.encryption_key_path), exist_ok=True)
            
            # Set restrictive permissions
            os.chmod(os.path.dirname(self.encryption_key_path), 0o700)

            # Check if key exists
            if os.path.exists(self.encryption_key_path):
                with open(self.encryption_key_path, 'rb') as key_file:
                    key = key_file.read()
            else:
                # Generate new key
                key = Fernet.generate_key()
                
                # Securely save key
                with open(self.encryption_key_path, 'wb') as key_file:
                    key_file.write(key)
                
                # Set restrictive file permissions
                os.chmod(self.encryption_key_path, 0o600)
            
            return key
        except Exception as e:
            self.logger.error(f"Key management error: {str(e)}")
            raise

    def encrypt_credential(self, credential: str) -> str:
        """
        Encrypt a credential
        
        :param credential: Credential to encrypt
        :return: Encrypted credential
        """
        try:
            f = Fernet(self.encryption_key)
            return f.encrypt(credential.encode()).decode()
        except Exception as e:
            self.logger.error(f"Encryption error: {str(e)}")
            raise

    def decrypt_credential(self, encrypted_credential: str) -> str:
        """
        Decrypt a credential
        
        :param encrypted_credential: Encrypted credential to decrypt
        :return: Decrypted credential
        """
        try:
            f = Fernet(self.encryption_key)
            return f.decrypt(encrypted_credential.encode()).decode()
        except Exception as e:
            self.logger.error(f"Decryption error: {str(e)}")
            raise

class AuthenticationManager:
    """
    User authentication and authorization system
    """
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize AuthenticationManager
        
        :param config: Configuration dictionary
        """
        # Logging setup
        self.logger = logging.getLogger('authentication')
        self.logger.setLevel(logging.INFO)
        log_dir = '/var/log/smtp-checker'
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(log_dir, 'authentication.log'))
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        self.logger.addHandler(file_handler)

        # Database setup
        db_path = config.get('SECURITY_DB_PATH', '/var/smtp-checker/security.db')
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)

        # JWT Configuration
        self.jwt_secret = config.get('JWT_SECRET', secrets.token_hex(32))
        self.jwt_algorithm = 'HS256'
        self.jwt_expiration = config.get('JWT_EXPIRATION_HOURS', 24)

    def _generate_salt(self) -> str:
        """
        Generate a secure salt
        
        :return: Salt string
        """
        return secrets.token_hex(16)

    def _hash_password(self, password: str, salt: str) -> str:
        """
        Securely hash password with salt
        
        :param password: Plain text password
        :param salt: Salt string
        :return: Hashed password
        """
        return hashlib.sha256((password + salt).encode()).hexdigest()

    def create_user(self, username: str, email: str, password: str, role: str = 'viewer') -> Dict[str, Any]:
        """
        Create a new user
        
        :param username: Username
        :param email: Email address
        :param password: Plain text password
        :param role: User role
        :return: User creation result
        """
        # Validate inputs
        if not self._validate_username(username):
            return {'error': 'Invalid username'}
        
        if not self._validate_email(email):
            return {'error': 'Invalid email'}
        
        if not self._validate_password(password):
            return {'error': 'Weak password'}

        session = self.SessionLocal()
        try:
            # Check for existing users
            existing_user = session.query(User).filter(
                (User.username == username) | (User.email == email)
            ).first()
            
            if existing_user:
                return {'error': 'Username or email already exists'}

            # Generate salt and hash password
            salt = self._generate_salt()
            password_hash = self._hash_password(password, salt)

            # Define default permissions based on role
            permissions = self._get_role_permissions(role)

            # Create user
            new_user = User(
                username=username,
                email=email,
                password_hash=password_hash,
                salt=salt,
                role=role,
                permissions=permissions
            )

            session.add(new_user)
            session.commit()

            self.logger.info(f"User created: {username}")
            return {
                'status': 'success',
                'user_id': new_user.id,
                'username': new_user.username
            }
        except Exception as e:
            session.rollback()
            self.logger.error(f"User creation error: {str(e)}")
            return {'error': 'User creation failed'}
        finally:
            session.close()

    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """
        Authenticate user and generate JWT token
        
        :param username: Username
        :param password: Plain text password
        :return: Authentication result
        """
        session = self.SessionLocal()
        try:
            # Find user
            user = session.query(User).filter(User.username == username).first()
            
            if not user or not user.is_active:
                return {'error': 'Invalid credentials'}

            # Verify password
            password_hash = self._hash_password(password, user.salt)
            if password_hash != user.password_hash:
                return {'error': 'Invalid credentials'}

            # Generate JWT token
            token_payload = {
                'user_id': user.id,
                'username': user.username,
                'role': user.role,
                'exp': datetime.utcnow() + timedelta(hours=self.jwt_expiration)
            }
            
            token = jwt.encode(token_payload, self.jwt_secret, algorithm=self.jwt_algorithm)

            # Update last login
            user.last_login = datetime.utcnow()
            session.commit()

            self.logger.info(f"User authenticated: {username}")
            return {
                'status': 'success',
                'token': token,
                'user_id': user.id,
                'role': user.role
            }
        except Exception as e:
            self.logger.error(f"Authentication error: {str(e)}")
            return {'error': 'Authentication failed'}
        finally:
            session.close()

    def verify_token(self, token: str) -> Dict[str, Any]:
        """
        Verify JWT token
        
        :param token: JWT token
        :return: Token verification result
        """
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            return {
                'status': 'valid',
                'user_id': payload['user_id'],
                'username': payload['username'],
                'role': payload['role']
            }
        except jwt.ExpiredSignatureError:
            return {'error': 'Token expired'}
        except jwt.InvalidTokenError:
            return {'error': 'Invalid token'}

    def _validate_username(self, username: str) -> bool:
        """
        Validate username format
        
        :param username: Username to validate
        :return: Validation result
        """
        return bool(re.match(r'^[a-zA-Z0-9_]{3,20}$', username))

    def _validate_email(self, email: str) -> bool:
        """
        Validate email format
        
        :param email: Email to validate
        :return: Validation result
        """
        return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email))

    def _validate_password(self, password: str) -> bool:
        """
        Validate password strength
        
        :param password: Password to validate
        :return: Validation result
        """
        # At least 8 characters, one uppercase, one lowercase, one number
        return bool(re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$', password))

    def _get_role_permissions(self, role: str) -> Dict[str, bool]:
        """
        Define permissions based on user role
        
        :param role: User role
        :return: Permissions dictionary
        """
        permissions = {
            'email_send': False,
            'email_receive': False,
            'file_reputation_check': False,
            'user_management': False,
            'system_config': False
        }

        if role == 'admin':
            permissions = {key: True for key in permissions}
        elif role == 'analyst':
            permissions.update({
                'email_send': True,
                'email_receive': True,
                'file_reputation_check': True
            })
        elif role == 'viewer':
            permissions.update({
                'file_reputation_check': True
            })

        return permissions

def load_security_config() -> Dict[str, Any]:
    """
    Load security configuration from environment variables
    """
    return {
        'SECURITY_DB_PATH': os.getenv('SECURITY_DB_PATH', '/var/smtp-checker/security.db'),
        'ENCRYPTION_KEY_PATH': os.getenv('ENCRYPTION_KEY_PATH', '/var/smtp-checker/encryption.key'),
        'JWT_SECRET': os.getenv('JWT_SECRET', secrets.token_hex(32)),
        'JWT_EXPIRATION_HOURS': int(os.getenv('JWT_EXPIRATION_HOURS', 24))
    }
