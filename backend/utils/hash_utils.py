import hashlib


def calculate_sha256(file_data):
    """Calculate SHA-256 hash of file data."""

    sha256_hash = hashlib.sha256(file_data)

    return sha256_hash.hexdigest()


def verify_file_integrity(file_data, expected_hash):
    """Verify whether file data matches its original hash."""

    actual_hash = calculate_sha256(file_data)

    return actual_hash == expected_hash
