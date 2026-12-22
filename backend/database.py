import os
import sqlite3

DATABASE_PATH = os.getenv(
    "DATABASE_PATH",
    "/data/roomspace.db"
)


def get_db_connection():
    database_dir = os.path.dirname(DATABASE_PATH)

    if database_dir:
        os.makedirs(database_dir, exist_ok=True)

    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():
    conn = get_db_connection()

    try:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                room_type TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                location TEXT NOT NULL,
                facilities TEXT,
                description TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                purpose TEXT NOT NULL,
                reservation_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (room_id)
                REFERENCES rooms(id)
                ON DELETE RESTRICT
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM rooms"
        ).fetchone()[0]

        if count == 0:
            sample_rooms = [
                (
                    "Meeting Room A",
                    "Meeting Room",
                    10,
                    "Lantai 1",
                    "Projector, WiFi, Whiteboard",
                    "Ruang rapat untuk diskusi kelompok."
                ),
                (
                    "Meeting Room B",
                    "Meeting Room",
                    20,
                    "Lantai 2",
                    "Projector, WiFi, AC",
                    "Ruang rapat berkapasitas besar."
                ),
                (
                    "Studio Creative",
                    "Studio",
                    15,
                    "Lantai 3",
                    "Camera, Lighting, Microphone",
                    "Studio untuk produksi konten."
                )
            ]

            conn.executemany("""
                INSERT INTO rooms (
                    name,
                    room_type,
                    capacity,
                    location,
                    facilities,
                    description
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, sample_rooms)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Database RoomSpace berhasil diinisialisasi.")
