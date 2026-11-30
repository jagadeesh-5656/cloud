from backend.database import (
    get_all_files,
    save_file_metadata,
    get_dashboard_stats,
    get_file_metadata
)

from io import BytesIO
from flask import send_file, Blueprint, request, jsonify

from backend.services.download_service import download_file
from backend.services.file_service import store_file
from backend.services.blockchain_service import store_hash, get_hash

from backend.utils.hash_utils import calculate_sha256
from backend.utils.auth_middleware import token_required

file_routes = Blueprint("file_routes", __name__)


# =========================
# UPLOAD FILE
# =========================
@file_routes.route("/upload", methods=["POST"])
@token_required
def upload_file():

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    uploaded_file = request.files["file"]

    if uploaded_file.filename == "":
        return jsonify({"error": "No filename provided"}), 400

    file_data = uploaded_file.read()

    file_info = store_file(
        file_data,
        uploaded_file.filename
    )

    file_id = save_file_metadata(
        file_info["original_filename"],
        file_info["stored_filename"],
        file_info["file_size"],
        file_info["sha256_hash"],
        request.user_id
    )

    try:
        blockchain_receipt = store_hash(
            file_id,
            file_info["sha256_hash"]
        )

        blockchain_status = "verified"
        blockchain_transaction = blockchain_receipt

    except Exception as error:
        print("Blockchain registration failed:", error)

        blockchain_status = "failed"
        blockchain_transaction = None

    return jsonify({
        "message": "File uploaded successfully",
        "file_id": file_id,
        "original_filename": file_info["original_filename"],
        "stored_filename": file_info["stored_filename"],
        "file_size": file_info["file_size"],
        "sha256_hash": file_info["sha256_hash"],
        "blockchain_status": blockchain_status,
        "blockchain_transaction": blockchain_transaction
    }), 201


# =========================
# DOWNLOAD FILE
# =========================
@file_routes.route("/download/<int:file_id>", methods=["GET"])
@token_required
def download_file_route(file_id):

    result, error = download_file(file_id, request.user_id)

    if error:
        return jsonify({"error": error}), 404

    return send_file(
        BytesIO(result["file_data"]),
        as_attachment=True,
        download_name=result["filename"],
        mimetype="application/octet-stream"
    )


# =========================
# VERIFY FILE INTEGRITY
# =========================
@file_routes.route("/verify/<int:file_id>", methods=["POST"])
@token_required
def verify_file_integrity_route(file_id):

    # Check whether the file exists and belongs to the user
    metadata = get_file_metadata(file_id)

    if metadata is None:
        return jsonify({
            "error": "File not found"
        }), 404

    if metadata["uploaded_by"] != request.user_id:
        return jsonify({
            "error": "Unauthorized access"
        }), 403

    # Check whether a file was provided
    if "file" not in request.files:
        return jsonify({
            "error": "No file provided"
        }), 400

    uploaded_file = request.files["file"]

    if uploaded_file.filename == "":
        return jsonify({
            "error": "No filename provided"
        }), 400

    # Read the selected local file
    file_data = uploaded_file.read()

    # Calculate the SHA-256 hash of the selected file
    uploaded_hash = calculate_sha256(file_data)

    # Retrieve the original hash from the blockchain
    try:
        blockchain_hash = get_hash(file_id)

    except Exception as error:
        print("Blockchain verification error:", error)

        return jsonify({
            "error": "Unable to retrieve original hash from blockchain"
        }), 500

    # Compare hashes
    is_verified = (
        uploaded_hash.lower() == blockchain_hash.lower()
    )

    if is_verified:

        return jsonify({
            "status": "verified",
            "integrity": True,
            "message": "File integrity verified. File has not been modified.",
            "file_id": file_id,
            "filename": uploaded_file.filename,
            "uploaded_hash": uploaded_hash,
            "blockchain_hash": blockchain_hash
        }), 200

    else:

        return jsonify({
            "status": "tampered",
            "integrity": False,
            "message": "INTEGRITY VERIFICATION FAILED! File has been modified.",
            "file_id": file_id,
            "filename": uploaded_file.filename,
            "uploaded_hash": uploaded_hash,
            "blockchain_hash": blockchain_hash
        }), 200


# =========================
# LIST USER FILES
# =========================
@file_routes.route("/", methods=["GET"])
@token_required
def list_files():

    files = get_all_files(request.user_id)

    return jsonify({
        "files": files
    }), 200


# =========================
# DASHBOARD STATISTICS
# =========================
@file_routes.route("/dashboard", methods=["GET"])
@token_required
def dashboard():

    stats = get_dashboard_stats(request.user_id)

    return jsonify(stats), 200
