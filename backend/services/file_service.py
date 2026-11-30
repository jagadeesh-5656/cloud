import os
import uuid

from werkzeug.utils import secure_filename

from backend.config import UPLOAD_FOLDER
from backend.utils.encryption import load_or_create_key, encrypt_file
from backend.utils.hash_utils import calculate_sha256


def store_file(file_data, original_filename):
    """Hash, encrypt, and store a file on the external HDD."""

    # Make sure upload directory exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Sanitize the original filename
    safe_filename = secure_filename(original_filename)

    # Calculate SHA-256 of original file
    file_hash = calculate_sha256(file_data)

    # Get encryption key
    key = load_or_create_key()

    # Encrypt file contents
    encrypted_data = encrypt_file(file_data, key)

    # Generate unique stored filename
    stored_filename = f"{uuid.uuid4().hex}.enc"

    # Save encrypted file to HDD
    file_path = os.path.join(UPLOAD_FOLDER, stored_filename)

    with open(file_path, "wb") as file:
        file.write(encrypted_data)

    return {
        "original_filename": safe_filename,
        "stored_filename": stored_filename,
        "file_size": len(file_data),
        "sha256_hash": file_hash,
        "file_path": file_path
    }
