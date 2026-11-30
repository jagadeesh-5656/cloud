from dotenv import load_dotenv

load_dotenv("/home/piuser/secure-cloud-storage/.env")
import os

# External HDD storage location
STORAGE_PATH = "/mnt/secure-storage/secure-cloud-storage"

# Uploaded files directory
UPLOAD_FOLDER = os.path.join(STORAGE_PATH, "uploads")

# Maximum upload size: 100 MB
MAX_CONTENT_LENGTH = 100 * 1024 * 1024

# Encryption configuration
ENCRYPTION_KEY_FILE = os.path.join(STORAGE_PATH, "encryption.key")

# Database location
DATABASE_PATH = os.path.join(STORAGE_PATH, "database.db")
# Ensure external HDD is mounted before using storage
if not os.path.ismount("/mnt/secure-storage"):
    raise RuntimeError("External HDD is not mounted!")

# Create upload directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
# JWT Configuration
JWT_SECRET_KEY = "change-this-to-a-random-secret-key"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
# Email OTP Configuration
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
