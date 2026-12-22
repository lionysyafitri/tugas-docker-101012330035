from flask import Flask, request, jsonify
from database import get_db_connection, init_db
from datetime import datetime
import socket
import re

app = Flask(__name__)

# Initialize database
init_db()


# Validate date format
def valid_date(value):
    if not isinstance(value, str):
        return False

    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# Validate time format
def valid_time(value):
    if not isinstance(value, str):
        return False

    try:
        datetime.strptime(value, "%H:%M")
        return bool(re.fullmatch(r"\d{2}:\d{2}", value))
    except ValueError:
        return False


# Check reservation schedule conflict
def has_conflict(conn, room_id, date, start, end, exclude_id=None):
    query = """
        SELECT id
        FROM reservations
        WHERE room_id = ?
        AND reservation_date = ?
        AND start_time < ?
        AND end_time > ?
    """

    params = [room_id, date, end, start]

    if exclude_id is not None:
        query += " AND id != ?"
        params.append(exclude_id)

    return conn.execute(query, params).fetchone() is not None


# Health check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "roomspace-backend",
        "container_id": socket.gethostname()
    }), 200


# Get all rooms
@app.route("/rooms", methods=["GET"])
def get_rooms():
    conn = get_db_connection()

    try:
        rooms = conn.execute(
            "SELECT * FROM rooms ORDER BY id"
        ).fetchall()

        return jsonify([dict(room) for room in rooms]), 200
    finally:
        conn.close()


# Get room by ID
@app.route("/rooms/<int:room_id>", methods=["GET"])
def get_room(room_id):
    conn = get_db_connection()

    try:
        room = conn.execute(
            "SELECT * FROM rooms WHERE id = ?",
            (room_id,)
        ).fetchone()

        if room is None:
            return jsonify({"error": "Room not found"}), 404

        return jsonify(dict(room)), 200
    finally:
        conn.close()


# Get all reservations
@app.route("/reservations", methods=["GET"])
def get_reservations():
    conn = get_db_connection()

    try:
        reservations = conn.execute("""
            SELECT reservations.*,
                   rooms.name AS room_name
            FROM reservations
            JOIN rooms ON reservations.room_id = rooms.id
            ORDER BY reservation_date, start_time
        """).fetchall()

        return jsonify([
            dict(reservation) for reservation in reservations
        ]), 200
    finally:
        conn.close()


# Get reservation by ID
@app.route("/reservations/<int:reservation_id>", methods=["GET"])
def get_reservation(reservation_id):
    conn = get_db_connection()

    try:
        reservation = conn.execute("""
            SELECT reservations.*,
                   rooms.name AS room_name
            FROM reservations
            JOIN rooms ON reservations.room_id = rooms.id
            WHERE reservations.id = ?
        """, (reservation_id,)).fetchone()

        if reservation is None:
            return jsonify({"error": "Reservation not found"}), 404

        return jsonify(dict(reservation)), 200
    finally:
        conn.close()


# Create reservation
@app.route("/reservations", methods=["POST"])
def create_reservation():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body is required"}), 400

    required = [
        "room_id", "user_name", "purpose",
        "reservation_date", "start_time", "end_time"
    ]

    if any(field not in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        room_id = int(data["room_id"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid room_id"}), 400

    user_name = data["user_name"]
    purpose = data["purpose"]
    date = data["reservation_date"]
    start = data["start_time"]
    end = data["end_time"]

    if not all(
        isinstance(v, str) and v.strip()
        for v in [user_name, purpose]
    ):
        return jsonify({"error": "Name and purpose are required"}), 400

    if not valid_date(date):
        return jsonify({"error": "Invalid date format"}), 400

    if not valid_time(start) or not valid_time(end):
        return jsonify({"error": "Invalid time format"}), 400

    if start >= end:
        return jsonify({
            "error": "End time must be after start time"
        }), 400

    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        room = conn.execute(
            "SELECT id FROM rooms WHERE id = ?",
            (room_id,)
        ).fetchone()

        if room is None:
            conn.rollback()
            return jsonify({"error": "Room not found"}), 404

        if has_conflict(conn, room_id, date, start, end):
            conn.rollback()
            return jsonify({
                "error": "Room is already reserved at this time"
            }), 409

        cursor = conn.execute("""
            INSERT INTO reservations (
                room_id, user_name, purpose,
                reservation_date, start_time, end_time
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            room_id, user_name.strip(), purpose.strip(),
            date, start, end
        ))

        reservation_id = cursor.lastrowid
        conn.commit()

        return jsonify({
            "message": "Reservation created successfully",
            "reservation_id": reservation_id
        }), 201

    except Exception:
        conn.rollback()
        app.logger.exception("Failed to create reservation")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        conn.close()


# Update reservation
@app.route("/reservations/<int:reservation_id>", methods=["PUT"])
def update_reservation(reservation_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON body is required"}), 400

    required = [
        "room_id", "user_name", "purpose",
        "reservation_date", "start_time", "end_time"
    ]

    if any(field not in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        room_id = int(data["room_id"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid room_id"}), 400

    user_name = data["user_name"]
    purpose = data["purpose"]
    date = data["reservation_date"]
    start = data["start_time"]
    end = data["end_time"]

    if not all(
        isinstance(v, str) and v.strip()
        for v in [user_name, purpose]
    ):
        return jsonify({"error": "Name and purpose are required"}), 400

    if not valid_date(date):
        return jsonify({"error": "Invalid date format"}), 400

    if not valid_time(start) or not valid_time(end):
        return jsonify({"error": "Invalid time format"}), 400

    if start >= end:
        return jsonify({"error": "Invalid time range"}), 400

    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT id FROM reservations WHERE id = ?",
            (reservation_id,)
        ).fetchone()

        if existing is None:
            conn.rollback()
            return jsonify({"error": "Reservation not found"}), 404

        room = conn.execute(
            "SELECT id FROM rooms WHERE id = ?",
            (room_id,)
        ).fetchone()

        if room is None:
            conn.rollback()
            return jsonify({"error": "Room not found"}), 404

        if has_conflict(
            conn, room_id, date, start, end, reservation_id
        ):
            conn.rollback()
            return jsonify({
                "error": "Reservation time conflict"
            }), 409

        conn.execute("""
            UPDATE reservations
            SET room_id = ?,
                user_name = ?,
                purpose = ?,
                reservation_date = ?,
                start_time = ?,
                end_time = ?
            WHERE id = ?
        """, (
            room_id, user_name.strip(), purpose.strip(),
            date, start, end, reservation_id
        ))

        conn.commit()

        return jsonify({
            "message": "Reservation updated successfully"
        }), 200

    except Exception:
        conn.rollback()
        app.logger.exception("Failed to update reservation")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        conn.close()


# Delete reservation
@app.route("/reservations/<int:reservation_id>", methods=["DELETE"])
def delete_reservation(reservation_id):
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            "DELETE FROM reservations WHERE id = ?",
            (reservation_id,)
        )

        if cursor.rowcount == 0:
            conn.rollback()
            return jsonify({"error": "Reservation not found"}), 404

        conn.commit()

        return jsonify({
            "message": "Reservation deleted successfully"
        }), 200

    except Exception:
        conn.rollback()
        app.logger.exception("Failed to delete reservation")
        return jsonify({"error": "Internal server error"}), 500

    finally:
        conn.close()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8000
    )
