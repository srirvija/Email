import os
import sys
import pytest
import requests
import json
import time
import subprocess
import signal
import socket
from typing import Dict, Any

class TestSystemRequirements:
    """
    Comprehensive system requirements test suite to verify PRD compliance
    """
    BASE_URL = os.getenv('SMTP_CHECKER_BASE_URL', 'http://localhost:5000/api')
    AUTH_TOKEN = None
    SERVER_PROCESS = None

    @classmethod
    def setup_class(cls):
        """
        Setup method to start backend server and authenticate
        """
        # Start backend server
        cls.start_backend_server()
        
        # Wait for server to start
        cls.wait_for_server_startup()
        
        # Authenticate with default admin credentials
        cls.authenticate_default_admin()

    @classmethod
    def start_backend_server(cls):
        """
        Start the backend server as a subprocess
        """
        try:
            # Ensure no existing server is running
            cls.kill_existing_server()
            
            # Start the server
            cls.SERVER_PROCESS = subprocess.Popen(
                ['gunicorn', 
                 '-b', '0.0.0.0:5000', 
                 '-w', '4', 
                 '--worker-class', 'gevent', 
                 'backend.app:main()'], 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # Allow killing entire process group
            )
        except Exception as e:
            pytest.fail(f"Failed to start backend server: {str(e)}")

    @classmethod
    def kill_existing_server(cls):
        """
        Kill any existing server processes on the port
        """
        try:
            # Find and kill processes using port 5000
            subprocess.run(['lsof', '-ti', ':5000', '|', 'xargs', 'kill', '-9'], 
                           shell=True, check=False)
        except Exception:
            pass

    @classmethod
    def wait_for_server_startup(cls, timeout=60):
        """
        Wait for server to be ready with exponential backoff
        """
        start_time = time.time()
        retry_delay = 1
        max_retry_delay = 5

        while time.time() - start_time < timeout:
            try:
                response = requests.get(f'{cls.BASE_URL}/system/config', timeout=5)
                if response.status_code == 200:
                    return
            except (requests.ConnectionError, requests.Timeout):
                time.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, max_retry_delay)
        
        # Log server output for debugging
        if cls.SERVER_PROCESS:
            stdout, stderr = cls.SERVER_PROCESS.communicate()
            print("Server STDOUT:", stdout.decode())
            print("Server STDERR:", stderr.decode())
        
        pytest.fail("Backend server did not start within the expected time")

    @classmethod
    def authenticate_default_admin(cls):
        """
        Authenticate with default admin credentials
        """
        try:
            auth_response = requests.post(f'{cls.BASE_URL}/auth/login', json={
                'username': 'admin',
                'password': 'AdminPass123!'
            }, timeout=10)
            
            assert auth_response.status_code == 200, f"Authentication failed: {auth_response.text}"
            cls.AUTH_TOKEN = auth_response.json()['token']
        except Exception as e:
            pytest.fail(f"Authentication setup failed: {str(e)}")

    @classmethod
    def teardown_class(cls):
        """
        Cleanup method to terminate backend server
        """
        if cls.SERVER_PROCESS:
            try:
                os.killpg(os.getpgid(cls.SERVER_PROCESS.pid), signal.SIGTERM)
            except Exception as e:
                print(f"Failed to terminate server: {e}")

    def _authenticated_request(self, method: str, endpoint: str, **kwargs):
        """
        Helper method to make authenticated requests
        """
        headers = kwargs.get('headers', {})
        headers['Authorization'] = f'Bearer {self.AUTH_TOKEN}'
        kwargs['headers'] = headers
        
        try:
            response = requests.request(method, f'{self.BASE_URL}{endpoint}', **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            pytest.fail(f"Request to {endpoint} failed: {str(e)}")

    def test_email_sending_requirements(self):
        """
        Test email sending requirements from PRD
        """
        # Prepare email payload matching PRD specifications
        email_payload = {
            'sender': 'test@example.com',
            'recipients': ['recipient@test.com'],
            'subject': 'PRD Compliance Test Email',
            'body': 'This is a system requirements test email',
            'smtp_config': {
                'host': 'localhost',
                'port': 587,
                'use_tls': True
            },
            'attachments': []
        }

        # Send email
        response = self._authenticated_request(
            'POST', 
            '/email/send', 
            json=email_payload
        )

        # Verify PRD requirements
        result = response.json()
        assert 'message_id' in result, "No message ID returned"
        assert result.get('status') == 'success', "Email send status not successful"

    def test_email_listener_requirements(self):
        """
        Test email listener (sinkhole) requirements
        """
        # Configure sinkhole
        sinkhole_config = {
            'enabled': True,
            'block_unknown_senders': True,
            'max_retention_days': 30
        }

        response = self._authenticated_request(
            'POST', 
            '/email/sinkhole/config', 
            json=sinkhole_config
        )

        # Fetch sinkhole emails
        response = self._authenticated_request('GET', '/email/inbox')
        emails = response.json()
        
        assert isinstance(emails, list), "Inbox should return a list of emails"

    def test_file_reputation_requirements(self):
        """
        Test file reputation checking requirements
        """
        # Prepare test files
        test_files = [
            ('clean_file.txt', b'This is a clean file'),
            ('suspicious_file.txt', b'This might be suspicious content')
        ]

        # Perform file reputation checks
        results = []
        for filename, content in test_files:
            with open(filename, 'wb') as f:
                f.write(content)
            
            with open(filename, 'rb') as f:
                files = {'files': (filename, f)}
                response = self._authenticated_request(
                    'POST', 
                    '/file-reputation/check', 
                    files=files
                )
            
            result = response.json()[0]  # First file result
            
            # Verify result structure
            assert 'filename' in result, f"No filename in result for {filename}"
            assert 'file_hash' in result, f"No file hash in result for {filename}"
            assert 'overall_verdict' in result, f"No overall verdict for {filename}"
            assert result['overall_verdict'] in ['clean', 'suspicious', 'malicious'], "Invalid verdict"
            
            results.append(result)
            os.unlink(filename)  # Clean up test file

        # Verify multiple service results
        for result in results:
            assert 'results' in result, "Missing detailed reputation results"
            services = ['virustotal', 'cisco_talos', 'metadefender', 'kaspersky_tip']
            for service in services:
                assert service in result['results'], f"Missing {service} results"

    def test_security_requirements(self):
        """
        Test security requirements
        """
        # Test authentication
        invalid_login = requests.post(f'{self.BASE_URL}/auth/login', json={
            'username': 'invalid_user',
            'password': 'wrong_password'
        })
        assert invalid_login.status_code == 401, "Invalid login should be rejected"

        # Test role-based access
        response = self._authenticated_request('GET', '/system/config')
        assert response.status_code == 200, "Admin should access system config"

        # Test TLS configuration
        response = self._authenticated_request('GET', '/security/tls-config')
        tls_config = response.json()
        assert 'tls_version' in tls_config, "Missing TLS version information"
        assert tls_config.get('tls_version', '').startswith('1.2'), "TLS version should be 1.2 or higher"

    def test_performance_requirements(self):
        """
        Test performance requirements from PRD
        """
        # Email send performance
        start_time = time.time()
        self.test_email_sending_requirements()
        email_send_time = time.time() - start_time
        assert email_send_time < 3, "Email sending took longer than 3 seconds"

        # File reputation check performance
        start_time = time.time()
        self.test_file_reputation_requirements()
        file_check_time = time.time() - start_time
        assert file_check_time < 30, "File reputation check took longer than 30 seconds"

def pytest_configure(config):
    """
    Pytest configuration to add custom markers
    """
    config.addinivalue_line(
        "markers", "prd_requirement: mark test as verifying a specific PRD requirement"
    )
