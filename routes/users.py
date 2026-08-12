from flask import Blueprint, request, jsonify
from database import get_connection
from werkzeug.security import generate_password_hash
import sqlite3

users_bp = Blueprint("users", __name__)


@users_bp.route("/users/register", methods=["POST"])
def register_users():
    conn = get_connection()
    cursor = conn.cursor()

    data = request.get_json(silent=True)

    if not data:
        conn.close()
        return jsonify({"error": "Json Not Found."}), 400 

    if "username" not in data or "password" not in data:
        conn.close()
        return jsonify({"error": "Username and password are required."}), 400

    username = data["username"]

    if not isinstance(username, str):
        conn.close()
        return jsonify({"error": "Username must Be a string"}), 400

    if username.strip() == "":
        conn.close()
        return jsonify({"error": "Username Cannot Be left Empty."}), 400

    password = data["password"]
    
    if not isinstance(password, str):
        conn.close()
        return jsonify({"error": "Password must Be a string"}), 400

    if password.strip() == "":
        conn.close()
        return jsonify({"error": "Password Cannot Be left Empty."}), 400

    hashed_password = generate_password_hash(password)

    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hashed_password)
        )
        conn.commit()

    except sqlite3.IntegrityError:
        
        conn.rollback()
        conn.close()
        return jsonify({"error": "Username already exists."}), 409

    conn.close()
    return jsonify({"message": "User registered successfully."}), 201



@users_bp.route("/users/login", methods=["POST"])
def user_login():

    conn = get_connection()
    cursor = conn.cursor()

    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({"error": "Json Not Found."}), 400 

    if "username" not in data or "password" not in data:
        conn.close()
        return jsonify({"error": "Username and password are required."}), 400

    username = data["username"]

    if not isinstance(username, str):
        conn.close()
        return jsonify({"error": "Username must Be a string"}), 400

    if username.strip() == "":
        conn.close()
        return jsonify({"error": "Username Cannot Be left Empty."}), 400

    
    