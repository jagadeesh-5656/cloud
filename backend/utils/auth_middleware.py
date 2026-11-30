from functools import wraps
from flask import request, jsonify
import jwt

from backend.config import JWT_SECRET_KEY, JWT_ALGORITHM


def token_required(f):

    @wraps(f)
    def decorated(*args, **kwargs):

        token = None

        # Read token from Authorization header
        auth_header = request.headers.get("Authorization")

        if auth_header:
            parts = auth_header.split()

            if len(parts) == 2 and parts[0] == "Bearer":
                token = parts[1]

        # Token missing
        if not token:
            return jsonify({
                "error": "Authentication token is missing"
            }), 401

        try:
            # Verify and decode token
            decoded_token = jwt.decode(
                token,
                JWT_SECRET_KEY,
                algorithms=[JWT_ALGORITHM]
            )

            # Store authenticated user information
            request.user_id = decoded_token["user_id"]
            request.username = decoded_token["username"]

        except jwt.ExpiredSignatureError:
            return jsonify({
                "error": "Token has expired"
            }), 401

        except jwt.InvalidTokenError:
            return jsonify({
                "error": "Invalid authentication token"
            }), 401

        return f(*args, **kwargs)

    return decorated
