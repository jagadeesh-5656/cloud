import sqlite3
from backend.config import DATABASE_PATH


def get_connection():
    """Create a connection to the SQLite database."""

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Create database tables if they do not exist."""

    connection = get_connection()
    cursor = connection.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Uploaded files metadata table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            sha256_hash TEXT NOT NULL,
            uploaded_by INTEGER,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (uploaded_by) REFERENCES users(id)
        )
    """)

    connection.commit()
    connection.close()

    print("Database initialized successfully.")


# =========================
# SAVE FILE METADATA
# =========================
def save_file_metadata(
    original_filename,
    stored_filename,
    file_size,
    sha256_hash,
    uploaded_by
):
    """Save file metadata along with the owner's user ID."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO files (
            original_filename,
            stored_filename,
            file_size,
            sha256_hash,
            uploaded_by
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        original_filename,
        stored_filename,
        file_size,
        sha256_hash,
        uploaded_by
    ))

    connection.commit()

    file_id = cursor.lastrowid

    connection.close()

    return file_id


# =========================
# GET FILE METADATA
# =========================
def get_file_metadata(file_id):
    """Retrieve file metadata using its ID."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM files WHERE id = ?",
        (file_id,)
    )

    record = cursor.fetchone()

    connection.close()

    if record is None:
        return None

    return dict(record)


# =========================
# GET FILES FOR A USER
# =========================
def get_all_files(user_id):
    """Retrieve only files belonging to a specific user."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id,
            original_filename,
            file_size,
            sha256_hash,
            uploaded_at
        FROM files
        WHERE uploaded_by = ?
        ORDER BY uploaded_at DESC
    """, (user_id,))

    records = cursor.fetchall()

    connection.close()

    return [dict(record) for record in records]


# =========================
# DELETE FILE METADATA
# =========================
def delete_file_metadata(file_id, user_id=None):
    """Delete file metadata. Optionally restrict deletion to its owner."""

    connection = get_connection()
    cursor = connection.cursor()

    if user_id is not None:
        cursor.execute(
            "DELETE FROM files WHERE id = ? AND uploaded_by = ?",
            (file_id, user_id)
        )
    else:
        cursor.execute(
            "DELETE FROM files WHERE id = ?",
            (file_id,)
        )

    connection.commit()

    deleted = cursor.rowcount > 0

    connection.close()

    return deleted


# =========================
# CREATE USER
# =========================
def create_user(username, password_hash):
    """Create a new user in the database."""

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash)
            VALUES (?, ?)
        """, (username, password_hash))

        connection.commit()

        user_id = cursor.lastrowid

        return user_id

    except sqlite3.IntegrityError:
        return None

    finally:
        connection.close()


# =========================
# GET USER
# =========================
def get_user_by_username(username):
    """Retrieve a user using their username."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    )

    record = cursor.fetchone()

    connection.close()

    if record is None:
        return None

    return dict(record)
# =========================
# RECORD SUCCESSFUL DOWNLOAD
# =========================
def record_download(file_id, user_id):
    """Record a successfully verified file download."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO download_logs (file_id, user_id)
        VALUES (?, ?)
    """, (file_id, user_id))

    connection.commit()
    connection.close()
# =========================
# DASHBOARD STATISTICS
# =========================
def get_dashboard_stats(user_id):
    """Get dashboard statistics for a specific user."""

    connection = get_connection()
    cursor = connection.cursor()

    # Total files and storage
    cursor.execute("""
        SELECT
            COUNT(*) AS total_files,
            COALESCE(SUM(file_size), 0) AS total_storage
        FROM files
        WHERE uploaded_by = ?
    """, (user_id,))

    file_stats = dict(cursor.fetchone())

    # Total successful downloads
    cursor.execute("""
        SELECT COUNT(*) AS total_downloads
        FROM download_logs
        WHERE user_id = ?
    """, (user_id,))

    download_stats = dict(cursor.fetchone())

    # Recent downloads
    cursor.execute("""
        SELECT
            download_logs.id,
            download_logs.file_id,
            files.original_filename,
            download_logs.downloaded_at
        FROM download_logs
        JOIN files ON download_logs.file_id = files.id
        WHERE download_logs.user_id = ?
        ORDER BY download_logs.downloaded_at DESC
        LIMIT 5
    """, (user_id,))

    recent_downloads = [
        dict(row) for row in cursor.fetchall()
    ]

    # Recent uploads
    cursor.execute("""
        SELECT
            id,
            original_filename,
            file_size,
            uploaded_at
        FROM files
        WHERE uploaded_by = ?
        ORDER BY uploaded_at DESC
        LIMIT 5
    """, (user_id,))

    recent_uploads = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return {
        "total_files": file_stats["total_files"],
        "total_storage": file_stats["total_storage"],
        "total_downloads": download_stats["total_downloads"],
        "recent_downloads": recent_downloads,
        "recent_uploads": recent_uploads
    }
