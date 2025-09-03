import os
import json
import base64
import getpass
import argparse
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class SecretsManager:
    """
    A secure secrets management class that encrypts and decrypts sensitive information
    """
    def __init__(self, master_password=None, secrets_path='secrets.json'):
        """
        Initialize the SecretsManager

        :param master_password: Master password for encryption/decryption
        :param secrets_path: Path to the secrets file
        """
        self.secrets_path = secrets_path
        self.master_password = master_password or self._get_master_password()
        self.key = self._generate_key()

    def _get_master_password(self):
        """
        Prompt user for master password securely
        """
        while True:
            password = getpass.getpass("Enter master password (min 12 characters): ")
            if len(password) < 12:
                print("Password must be at least 12 characters long.")
                continue
            confirm = getpass.getpass("Confirm master password: ")
            if password == confirm:
                return password
            print("Passwords do not match. Try again.")

    def _generate_key(self):
        """
        Generate an encryption key from the master password
        """
        salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_password.encode()))
        return Fernet(key)

    def add_secret(self, name, value):
        """
        Add a new secret to the secrets file
        """
        secrets = self.load_secrets()
        secrets[name] = self.encrypt_value(value)
        self.save_secrets(secrets)
        print(f"Secret '{name}' added successfully.")

    def get_secret(self, name):
        """
        Retrieves a decrypted secret
        """
        secrets = self.load_secrets()
        if name not in secrets:
            raise KeyError(f"Secret '{name}' not found.")
        return self.decrypt_value(secrets[name])

    def encrypt_value(self, value):
        """
        Encrypt a value
        """
        return self.key.encrypt(value.encode()).decode()

    def decrypt_value(self, encrypted_value):
        """
        Decrypt a value
        """
        return self.key.decrypt(encrypted_value.encode()).decode()

    def load_secrets(self):
        """
        Load secrets from the file, creating it if it doesn't exist
        """
        if not os.path.exists(self.secrets_path):
            return {}
        
        with open(self.secrets_path, 'r') as f:
            return json.load(f)

    def save_secrets(self, secrets):
        """
        Save secrets to the file
        """
        with open(self.secrets_path, 'w') as f:
            json.dump(secrets, f, indent=2)

def main():
    """
    Command-line interface for secrets management
    """
    parser = argparse.ArgumentParser(description="SMTP Checker Secrets Manager")
    parser.add_argument('action', choices=['add', 'get', 'list'], 
                        help="Action to perform on secrets")
    parser.add_argument('name', nargs='?', help="Name of the secret")
    parser.add_argument('value', nargs='?', help="Value of the secret (for 'add' action)")

    args = parser.parse_args()

    try:
        secrets_manager = SecretsManager()

        if args.action == 'add':
            if not args.name or not args.value:
                print("Please provide both name and value for the secret.")
                return
            secrets_manager.add_secret(args.name, args.value)

        elif args.action == 'get':
            if not args.name:
                print("Please provide the name of the secret to get.")
                return
            print(secrets_manager.get_secret(args.name))

        elif args.action == 'list':
            secrets = secrets_manager.load_secrets()
            print("Stored Secrets:")
            for name in secrets.keys():
                print(f"- {name}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
