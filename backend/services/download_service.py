import os

from backend.config import UPLOAD_FOLDER
from backend.database import get_file_metadata, record_download
from backend.utils.encryption import load_or_create_key, decrypt_file
from backend.utils.hash_utils import calculate_sha256, verify_file_integrity
from backend.services.blockchain_service import verify_hash


def download_file(file_id, user_id):
    """Retrieve, decrypt, and verify a file owned by the authenticated user."""

    # Get file information from database
    file_info = get_file_metadata(file_id)

    if file_info is None:
        return None, "File not found"

    # Check file ownership
    if file_info["uploaded_by"] != user_id:
        return None, "You are not authorized to access this file"

    # Locate encrypted file on HDD
    file_path = os.path.join(
        UPLOAD_FOLDER,
        file_info["stored_filename"]
    )

    if not os.path.exists(file_path):
        return None, "Stored file is missing"

    # Read encrypted file
    with open(file_path, "rb") as file:
        encrypted_data = file.read()

    # Load encryption key
    key = load_or_create_key()

    # Decrypt file
    try:
        original_data = decrypt_file(encrypted_data, key)
    except Exception:
        return None, "Decryption failed"

    # Calculate hash of downloaded/decrypted content
    actual_hash = calculate_sha256(original_data)

    # Verify against SQLite database
    is_valid_database = verify_file_integrity(
        original_data,
        file_info["sha256_hash"]
    )

    if not is_valid_database:
        return None, "SQLite integrity verification failed"

    # Verify against blockchain
    try:
        is_valid_blockchain = verify_hash(
            file_id,
            actual_hash
        )

    except Exception as error:
        print("Blockchain verification error:", error)
        return None, "Blockchain verification unavailable"

    if not is_valid_blockchain:
        return None, "Blockchain integrity verification failed"

    # Both integrity checks passed
    # Record successful verified download
    try:
        record_download(file_id, user_id)
    except Exception as error:
        print("Download logging failed:", error)

    # Both integrity checks passed
    return {
        "file_data": original_data,
        "filename": file_info["original_filename"],
        "file_size": file_info["file_size"],
        "sha256_hash": actual_hash,
        "database_verified": True,
        "blockchain_verified": True
    }, None
