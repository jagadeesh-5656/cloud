import os
from cryptography.fernet import Fernet

from backend.config import ENCRYPTION_KEY_FILE


def load_or_create_key():
    """Load existing encryption key or create one."""

    if os.path.exists(ENCRYPTION_KEY_FILE):
        with open(ENCRYPTION_KEY_FILE, "rb") as key_file:
            return key_file.read()

    key = Fernet.generate_key()

    with open(ENCRYPTION_KEY_FILE, "wb") as key_file:
        key_file.write(key)

    print("Encryption key created successfully.")

    return key


def encrypt_file(file_data, key):
    """Encrypt file data."""

    cipher = Fernet(key)
    return cipher.encrypt(file_data)


def decrypt_file(encrypted_data, key):
    """Decrypt file data."""

    cipher = Fernet(key)
    return cipher.decrypt(encrypted_data)
