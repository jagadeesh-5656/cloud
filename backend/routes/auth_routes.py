from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

import jwt
import re
import secrets
import sqlite3

from datetime import datetime, timedelta, timezone

from backend.database import get_connection, get_user_by_username
from backend.config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRATION_HOURS
from backend.services.otp_service import generate_otp, send_otp_email

auth_routes = Blueprint("auth_routes", __name__)


# =========================
# REGISTER
# =========================
@auth_routes.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    if not data:
        return jsonify({"error": "JSON data required"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")
    email = data.get("email", "").strip().lower()

    if not username or not password or not email:
        return jsonify({
            "error": "Username, password and email are required"
        }), 400

    if len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Invalid email address"}), 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        )

        if cursor.fetchone():
            return jsonify({"error": "Username already exists"}), 409

        cursor.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({"error": "Email already registered"}), 409

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users (username, password_hash, email)
            VALUES (?, ?, ?)
        """, (username, password_hash, email))

        connection.commit()

        user_id = cursor.lastrowid

        return jsonify({
            "message": "User registered successfully",
            "user_id": user_id,
            "username": username
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Username or email already exists"}), 409

    finally:
        connection.close()


# =========================
# LOGIN - STEP 1
# PASSWORD VERIFICATION + OTP
# =========================
@auth_routes.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    if not data:
        return jsonify({"error": "JSON data required"}), 400

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({
            "error": "Username and password are required"
        }), 400

    user = get_user_by_username(username)

    if user is None:
        return jsonify({"error": "Invalid username or password"}), 401

    if not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    email = user.get("email")

    if not email:
        return jsonify({
            "error": "Your account has no registered email. Contact the administrator to add your email before logging in."
        }), 403

    # Generate OTP
    otp = generate_otp()

    otp_hash = generate_password_hash(otp)

    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=5)
    ).isoformat()

    connection = get_connection()
    cursor = connection.cursor()

    # Replace any previous OTP
    cursor.execute("""
        INSERT OR REPLACE INTO login_otps
        (user_id, otp_hash, expires_at, attempts)
        VALUES (?, ?, ?, 0)
    """, (user["id"], otp_hash, expires_at))

    connection.commit()
    connection.close()

    # Send OTP email
    email_sent = send_otp_email(email, otp)

    if not email_sent:

        connection = get_connection()
        connection.execute(
            "DELETE FROM login_otps WHERE user_id = ?",
            (user["id"],)
        )
        connection.commit()
        connection.close()

        return jsonify({
            "error": "Unable to send OTP. Please try again."
        }), 500

    return jsonify({
        "message": "OTP sent to your registered email",
        "otp_required": True,
        "username": username
    }), 200


# =========================
# LOGIN - STEP 2
# OTP VERIFICATION + JWT
# =========================
@auth_routes.route("/verify-otp", methods=["POST"])
def verify_otp():

    data = request.get_json()

    if not data:
        return jsonify({"error": "JSON data required"}), 400

    username = data.get("username", "").strip()
    otp = data.get("otp", "").strip()

    if not username or not otp:
        return jsonify({
            "error": "Username and OTP are required"
        }), 400

    user = get_user_by_username(username)

    if user is None:
        return jsonify({"error": "Invalid verification request"}), 401

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM login_otps
        WHERE user_id = ?
    """, (user["id"],))

    otp_record = cursor.fetchone()

    if otp_record is None:
        connection.close()

        return jsonify({
            "error": "OTP not found. Please login again."
        }), 401

    # Maximum 5 incorrect attempts
    if otp_record["attempts"] >= 5:
        cursor.execute(
            "DELETE FROM login_otps WHERE user_id = ?",
            (user["id"],)
        )
        connection.commit()
        connection.close()

        return jsonify({
            "error": "Maximum OTP attempts exceeded. Please login again."
        }), 429

    # Check expiry
    expires_at = datetime.fromisoformat(otp_record["expires_at"])

    if datetime.now(timezone.utc) > expires_at:

        cursor.execute(
            "DELETE FROM login_otps WHERE user_id = ?",
            (user["id"],)
        )

        connection.commit()
        connection.close()

        return jsonify({
            "error": "OTP expired. Please login again."
        }), 401

    # Check OTP
    if not check_password_hash(otp_record["otp_hash"], otp):

        cursor.execute("""
            UPDATE login_otps
            SET attempts = attempts + 1
            WHERE user_id = ?
        """, (user["id"],))

        connection.commit()
        connection.close()

        return jsonify({
            "error": "Incorrect OTP"
        }), 401

    # OTP correct - remove OTP record
    cursor.execute(
        "DELETE FROM login_otps WHERE user_id = ?",
        (user["id"],)
    )

    connection.commit()
    connection.close()

    # Create JWT only after OTP verification
    expiration = datetime.now(timezone.utc) + timedelta(
        hours=JWT_EXPIRATION_HOURS
    )

    token = jwt.encode(
        {
            "user_id": user["id"],
            "username": user["username"],
            "exp": expiration
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )

    return jsonify({
        "message": "Login successful",
        "user_id": user["id"],
        "username": user["username"],
        "token": token
    }), 200
