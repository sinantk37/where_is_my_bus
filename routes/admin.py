from flask import Blueprint, request
from config import get_db
import json

admin_bp = Blueprint('admin', __name__)



@admin_bp.route('/add_route', methods=['POST'])
def add_route():
    data = request.json
    source = data['source']
    destination = data['destination']
    stops = json.dumps(data['stops'])   # 🔥 Convert to JSON string

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO routes (source, destination, stops)
        VALUES (%s, %s, %s)
    """, (source, destination, stops))

    conn.commit()
    cur.close()
    conn.close()

    return {"message": "Route added successfully"}


@admin_bp.route('/add_bus', methods=['POST'])
def add_bus():
    data = request.json
    bus_number = data['bus_number']
    route_id = data['route_id']

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO bus (bus_number, route_id)
        VALUES (%s, %s)
    """, (bus_number, route_id))

    conn.commit()
    cur.close()
    conn.close()

    return {"message": "Bus added successfully"}

