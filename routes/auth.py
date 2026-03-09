from flask import Blueprint, request
from config import get_db
import bcrypt

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    name = data['name']
    email = data['email']
    password = data['password']
    role = data['role']

    # Hash password
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO users (name, email, password, role)
        VALUES (%s, %s, %s, %s)
    """, (name, email, hashed.decode('utf-8'), role))

    conn.commit()
    cur.close()
    conn.close()

    return {"message": "User registered successfully"}




@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data['email']
    password = data['password']

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id, name, password, role FROM users WHERE email=%s",
                (email,))

    user = cur.fetchone()

    cur.close()
    conn.close()

    if user and bcrypt.checkpw(password.encode('utf-8'),
                                user[2].encode('utf-8')):
        return {
            "message": "Login successful",
            "user_id": user[0],
            "name": user[1],
            "role": user[3]
        }
    else:
        return {"message": "Invalid credentials"}, 401