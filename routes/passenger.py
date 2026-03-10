from flask import Blueprint
from config import get_db, release_db

passenger_bp = Blueprint('passenger', __name__)


@passenger_bp.route('/get_bus_location/<int:bus_id>', methods=['GET'])
def get_bus_location(bus_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT l.latitude, l.longitude, l.timestamp, b.status
        FROM bus b
        LEFT JOIN LATERAL (
            SELECT latitude, longitude, timestamp
            FROM location
            WHERE bus_id = b.id
            ORDER BY timestamp DESC
            LIMIT 1
        ) l ON true
        WHERE b.id = %s
    """, (bus_id,))
    row = cur.fetchone()
    cur.close()
    release_db(conn)

    if row:
        return {
            "latitude": row[0],
            "longitude": row[1],
            "timestamp": str(row[2]) if row[2] else None,
            "status": row[3],
        }
    else:
        return {"message": "Bus not found"}, 404


@passenger_bp.route('/all_buses', methods=['GET'])
def all_buses():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            b.id, b.bus_number, b.status,
            r.source, r.destination, r.stops,
            l.latitude, l.longitude, l.timestamp
        FROM bus b
        LEFT JOIN routes r ON b.route_id = r.id
        LEFT JOIN LATERAL (
            SELECT latitude, longitude, timestamp
            FROM location
            WHERE bus_id = b.id
            ORDER BY timestamp DESC
            LIMIT 1
        ) l ON true
        ORDER BY b.status DESC, b.id
    """)
    buses = cur.fetchall()
    cur.close()
    release_db(conn)

    result = []
    for b in buses:
        result.append({
            "bus_id": b[0],
            "bus_number": b[1],
            "status": b[2],
            "route_source": b[3],
            "route_destination": b[4],
            "stops": b[5] if b[5] else [],
            "latitude": b[6],
            "longitude": b[7],
            "last_updated": str(b[8]) if b[8] else None,
        })
    return {"buses": result}


@passenger_bp.route('/bus_stops/<int:bus_id>', methods=['GET'])
def bus_stops(bus_id):
    """Returns the route stops list for a given bus."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.source, r.destination, r.stops
        FROM bus b
        JOIN routes r ON b.route_id = r.id
        WHERE b.id = %s
    """, (bus_id,))
    row = cur.fetchone()
    cur.close()
    release_db(conn)

    if row:
        return {
            "source": row[0],
            "destination": row[1],
            "stops": row[2] if row[2] else [],
        }
    else:
        return {"message": "Route not found"}, 404


@passenger_bp.route('/active_buses', methods=['GET'])
def active_buses():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, bus_number, current_lat, current_lng
        FROM bus WHERE status='active'
    """)
    buses = cur.fetchall()
    cur.close()
    release_db(conn)
    return {"buses": [
        {"bus_id": b[0], "bus_number": b[1], "latitude": b[2], "longitude": b[3]}
        for b in buses
    ]}