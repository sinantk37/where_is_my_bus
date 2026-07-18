from flask import Blueprint, request
from config import get_db, release_db

driver_bp = Blueprint('driver', __name__)


@driver_bp.route('/get_routes', methods=['GET'])
def get_routes():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, source, destination FROM routes ORDER BY id")
    rows = cur.fetchall()
    cur.close()
    release_db(conn)
    return {"routes": [
        {"id": r[0], "source": r[1], "destination": r[2]} for r in rows
    ]}


@driver_bp.route('/my_bus/<int:driver_id>', methods=['GET'])
def my_bus(driver_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT b.id, b.bus_number, b.status, r.source, r.destination
        FROM bus b
        LEFT JOIN routes r ON b.route_id = r.id
        WHERE b.driver_id = %s
    """, (driver_id,))
    bus = cur.fetchone()
    cur.close()
    release_db(conn)

    if bus:
        return {
            "bus_id": bus[0],
            "bus_number": bus[1],
            "status": bus[2],
            "route_source": bus[3],
            "route_destination": bus[4],
        }
    return {"message": "No bus assigned"}, 404


@driver_bp.route('/start_trip', methods=['POST'])
def start_trip():
    data = request.json
    bus_id = data['bus_id']

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO trip_log (bus_id, started_at)
        VALUES (%s, NOW())
    """, (bus_id,))

    cur.execute("UPDATE bus SET status='active' WHERE id=%s", (bus_id,))

    conn.commit()
    cur.close()
    release_db(conn)
    return {"message": "Trip started"}


@driver_bp.route('/stop_trip', methods=['POST'])
def stop_trip():
    data = request.json
    bus_id = data['bus_id']

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        UPDATE trip_log
        SET ended_at = NOW()
        WHERE bus_id = %s AND ended_at IS NULL
    """, (bus_id,))

    cur.execute("UPDATE bus SET status='inactive' WHERE id=%s", (bus_id,))

    cur.execute("""
        DELETE FROM location
        WHERE bus_id = %s
        AND id NOT IN (
            SELECT id FROM location
            WHERE bus_id = %s
            ORDER BY timestamp DESC
            LIMIT 500
        )
    """, (bus_id, bus_id))

    conn.commit()
    cur.close()
    release_db(conn)
    return {"message": "Trip stopped"}


@driver_bp.route('/trip_history/<int:driver_id>', methods=['GET'])
def trip_history(driver_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT
            t.id,
            b.bus_number,
            r.source,
            r.destination,
            t.started_at,
            t.ended_at,
            EXTRACT(EPOCH FROM (COALESCE(t.ended_at, NOW()) - t.started_at)) / 60 AS duration_minutes
        FROM trip_log t
        JOIN bus b ON t.bus_id = b.id
        LEFT JOIN routes r ON b.route_id = r.id
        WHERE b.driver_id = %s
        ORDER BY t.started_at DESC
        LIMIT 20
    """, (driver_id,))
    rows = cur.fetchall()
    cur.close()
    release_db(conn)

    def fmt(ts):
        if ts is None:
            return None
        # isoformat gives e.g. "2026-03-11T18:30:00+05:30"
        # Flutter DateTime.parse handles this correctly
        return ts.isoformat()

    return {"trips": [
        {
            "trip_id": r[0],
            "bus_number": r[1],
            "route_source": r[2],
            "route_destination": r[3],
            "started_at": fmt(r[4]),
            "ended_at": fmt(r[5]),
            "duration_minutes": round(float(r[6])) if r[6] else None,
            "ongoing": r[5] is None,
        }
        for r in rows
    ]}


@driver_bp.route('/add_bus', methods=['POST'])
def add_bus():
    data = request.json
    bus_number = data['bus_number']
    route_id = data['route_id']
    driver_id = data['driver_id']

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bus (bus_number, route_id, driver_id)
        VALUES (%s, %s, %s)
    """, (bus_number, route_id, driver_id))
    conn.commit()
    cur.close()
    release_db(conn)
    return {"message": "Bus added"}


@driver_bp.route('/update_location', methods=['POST'])
def update_location():
    data = request.json
    driver_id = data['driver_id']
    latitude = data['latitude']
    longitude = data['longitude']

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id FROM bus WHERE driver_id=%s", (driver_id,))
    bus = cur.fetchone()
    if not bus:
        cur.close()
        release_db(conn)
        return {"error": "No bus assigned"}, 400

    bus_id = bus[0]

    cur.execute("""
        INSERT INTO location (bus_id, latitude, longitude)
        VALUES (%s, %s, %s)
    """, (bus_id, latitude, longitude))

    cur.execute("""
        UPDATE bus SET current_lat=%s, current_lng=%s WHERE id=%s
    """, (latitude, longitude, bus_id))

    conn.commit()
    cur.close()
    release_db(conn)
    return {"message": "Location updated"}