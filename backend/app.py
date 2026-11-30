from flask import Flask
from flask_cors import CORS

from backend.routes.file_routes import file_routes
from backend.routes.auth_routes import auth_routes
app = Flask(__name__)

CORS(app)

# Register upload routes
app.register_blueprint(file_routes, url_prefix="/api/files")
app.register_blueprint(auth_routes, url_prefix="/api/auth")

@app.route("/")
def home():
    return {
        "message": "Secure Cloud Storage API is running!",
        "status": "success"
    }


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
