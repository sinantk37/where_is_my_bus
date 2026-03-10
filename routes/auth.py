from flask import Blueprint, request
from config import get_db, release_db
import bcrypt

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    role = data.get('role', '')

    if not all([name, email, password, role]):
        return {"message": "All fields are required."}, 400

    if role not in ('passenger', 'driver'):
        return {"message": "Role must be passenger or driver."}, 400

    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            return {"message": "An account with this email already exists."}, 409

        cur.execute("""
            INSERT INTO users (name, email, password, role)
            VALUES (%s, %s, %s, %s)
        """, (name, email, hashed.decode('utf-8'), role))
        conn.commit()
        return {"message": "User registered successfully"}, 200
    finally:
        cur.close()
        release_db(conn)


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not email or not password:
        return {"message": "Email and password are required."}, 400

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, name, password, role FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
    finally:
        cur.close()
        release_db(conn)

    if user and bcrypt.checkpw(password.encode('utf-8'), user[2].encode('utf-8')):
        return {
            "message": "Login successful",
            "user_id": user[0],
            "name": user[1],
            "role": user[3],
        }, 200
    return {"message": "Invalid email or password."}, 401