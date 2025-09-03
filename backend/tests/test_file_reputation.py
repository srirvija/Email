import os
import pytest
import tempfile
import hashlib
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.modules.file_reputation import FileReputationChecker, FileReputationRecord, Base

@pytest.fixture
def reputation_config():
    """
    Fixture to provide test reputation configuration
    """
    return {
        'REPUTATION_DB_PATH': ':memory:',
        'VIRUSTOTAL_API_KEY': 'test_virustotal_key',
        'CISCO_TALOS_API_KEY': 'test_cisco_talos_key',
        'METADEFENDER_API_KEY': 'test_metadefender_key',
        'KASPERSKY_TIP_API_KEY': 'test_kaspersky_tip_key',
        'REPUTATION_CACHE_DAYS': 7
    }

@pytest.fixture
def file_reputation_checker(reputation_config):
    """
    Fixture to create a FileReputationChecker instance
    """
    # Create in-memory database
    engine = create_engine(f'sqlite:///{reputation_config["REPUTATION_DB_PATH"]}')
    Base.metadata.create_all(engine)
    
    # Create checker with test configuration
    checker = FileReputationChecker(reputation_config)
    
    # Replace engine with test in-memory engine
    checker.engine = engine
    checker.SessionLocal = sessionmaker(bind=engine)
    
    return checker

def test_file_hash_calculation(file_reputation_checker):
    """
    Test file hash calculation
    """
    # Create a temporary file
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content')
        temp_file_path = temp_file.name

    try:
        # Calculate hashes
        hashes = file_reputation_checker._calculate_file_hashes(temp_file_path)

        # Verify hash calculation
        assert 'md5' in hashes
        assert 'sha1' in hashes
        assert 'sha256' in hashes

        # Verify hash values
        with open(temp_file_path, 'rb') as f:
            content = f.read()
            assert hashes['md5'] == hashlib.md5(content).hexdigest()
            assert hashes['sha1'] == hashlib.sha1(content).hexdigest()
            assert hashes['sha256'] == hashlib.sha256(content).hexdigest()
    finally:
        # Clean up temporary file
        os.unlink(temp_file_path)

def test_file_size_validation(file_reputation_checker):
    """
    Test file size validation for reputation check
    """
    # Create a temporary file larger than max size
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        # Create a large file (101MB)
        temp_file.write(b'0' * (101 * 1024 * 1024))
        temp_file_path = temp_file.name

    try:
        # Set max file size to 100MB
        os.environ['MAX_REPUTATION_CHECK_SIZE_MB'] = '100'

        # Check file reputation
        result = file_reputation_checker.check_file_reputation(temp_file_path)

        # Verify error for large file
        assert 'error' in result
        assert result['error'] == 'File too large for reputation check'
    finally:
        # Clean up temporary file
        os.unlink(temp_file_path)
        # Reset environment variable
        del os.environ['MAX_REPUTATION_CHECK_SIZE_MB']

def test_reputation_caching(file_reputation_checker, monkeypatch):
    """
    Test file reputation caching mechanism
    """
    # Create a temporary file
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content for caching')
        temp_file_path = temp_file.name

    try:
        # Mock API calls to return consistent results
        def mock_virustotal_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked VirusTotal result'}
        
        def mock_cisco_talos_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked Cisco Talos result'}
        
        def mock_metadefender_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked MetaDefender result'}
        
        def mock_kaspersky_tip_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked Kaspersky TIP result'}

        # Patch API methods
        monkeypatch.setattr(file_reputation_checker, '_virustotal_check', mock_virustotal_check)
        monkeypatch.setattr(file_reputation_checker, '_cisco_talos_check', mock_cisco_talos_check)
        monkeypatch.setattr(file_reputation_checker, '_metadefender_check', mock_metadefender_check)
        monkeypatch.setattr(file_reputation_checker, '_kaspersky_tip_check', mock_kaspersky_tip_check)

        # First reputation check (should call APIs)
        first_result = file_reputation_checker.check_file_reputation(temp_file_path)

        # Second reputation check (should use cache)
        second_result = file_reputation_checker.check_file_reputation(temp_file_path)

        # Verify results are the same
        assert first_result == second_result

        # Verify database record
        session = file_reputation_checker.SessionLocal()
        records = session.query(FileReputationRecord).all()
        
        assert len(records) == 1
        assert records[0].overall_verdict == 'clean'
        session.close()
    finally:
        # Clean up temporary file
        os.unlink(temp_file_path)

def test_overall_verdict_calculation(file_reputation_checker, monkeypatch):
    """
    Test overall verdict calculation
    """
    # Create a temporary file
    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
        temp_file.write(b'Test file content for verdict')
        temp_file_path = temp_file.name

    try:
        # Mock API calls with different verdicts
        def mock_virustotal_check(self, file_hash):
            return {'verdict': 'malicious', 'details': 'Mocked VirusTotal result'}
        
        def mock_cisco_talos_check(self, file_hash):
            return {'verdict': 'suspicious', 'details': 'Mocked Cisco Talos result'}
        
        def mock_metadefender_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked MetaDefender result'}
        
        def mock_kaspersky_tip_check(self, file_hash):
            return {'verdict': 'clean', 'details': 'Mocked Kaspersky TIP result'}

        # Patch API methods
        monkeypatch.setattr(file_reputation_checker, '_virustotal_check', mock_virustotal_check)
        monkeypatch.setattr(file_reputation_checker, '_cisco_talos_check', mock_cisco_talos_check)
        monkeypatch.setattr(file_reputation_checker, '_metadefender_check', mock_metadefender_check)
        monkeypatch.setattr(file_reputation_checker, '_kaspersky_tip_check', mock_kaspersky_tip_check)

        # Perform reputation check
        result = file_reputation_checker.check_file_reputation(temp_file_path)

        # Verify overall verdict
        session = file_reputation_checker.SessionLocal()
        records = session.query(FileReputationRecord).all()
        
        assert len(records) == 1
        assert records[0].overall_verdict == 'malicious'
        session.close()
    finally:
        # Clean up temporary file
        os.unlink(temp_file_path)
