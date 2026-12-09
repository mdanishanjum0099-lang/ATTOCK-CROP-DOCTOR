
import sqlite3
from pathlib import Path

# Project database location
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "database" / "attock_crop_doctor.db"


def get_connection():
    """Create and return a database connection."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Create all required database tables."""

    connection = get_connection()

    try:
        # AI detection history
        connection.execute("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop TEXT NOT NULL,
                disease TEXT NOT NULL,
                confidence REAL NOT NULL,
                status TEXT NOT NULL,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Farmer case reports
        connection.execute("""
            CREATE TABLE IF NOT EXISTS farmer_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_name TEXT,
                crop TEXT NOT NULL,
                tehsil TEXT NOT NULL,
                disease TEXT,
                image_filename TEXT,
                description TEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL DEFAULT 'Pending'
            )
        """)

        # Add status column to an existing database if missing
        columns = connection.execute(
            "PRAGMA table_info(farmer_reports)"
        ).fetchall()

        column_names = [column["name"] for column in columns]

        if "status" not in column_names:
            connection.execute("""
                ALTER TABLE farmer_reports
                ADD COLUMN status TEXT NOT NULL DEFAULT 'Pending'
            """)

        connection.commit()

    finally:
        connection.close()


def save_detection(crop, disease, confidence, status):
    """Save an AI detection result."""

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO detections
            (crop, disease, confidence, status)
            VALUES (?, ?, ?, ?)
            """,
            (crop, disease, confidence, status)
        )

        connection.commit()
        return True

    finally:
        connection.close()


def get_dashboard_data():
    """Get real detection statistics for the dashboard."""

    connection = get_connection()

    try:
        total = connection.execute(
            "SELECT COUNT(*) FROM detections"
        ).fetchone()[0]

        healthy = connection.execute(
            "SELECT COUNT(*) FROM detections WHERE status = 'Healthy'"
        ).fetchone()[0]

        disease_detected = connection.execute(
            "SELECT COUNT(*) FROM detections WHERE status = 'Disease Detected'"
        ).fetchone()[0]

        monthly = connection.execute("""
            SELECT COUNT(*) FROM detections
            WHERE strftime('%Y-%m', detected_at) =
                  strftime('%Y-%m', 'now', 'localtime')
        """).fetchone()[0]

        crop_stats = connection.execute("""
            SELECT crop, COUNT(*) AS total
            FROM detections
            GROUP BY crop
            ORDER BY total DESC
        """).fetchall()

        recent = connection.execute("""
            SELECT id, crop, disease, confidence, status, detected_at
            FROM detections
            ORDER BY id DESC
            LIMIT 10
        """).fetchall()

        return {
            "total": total,
            "healthy": healthy,
            "disease_detected": disease_detected,
            "monthly": monthly,
            "crop_stats": [dict(row) for row in crop_stats],
            "recent": [dict(row) for row in recent]
        }

    finally:
        connection.close()


def save_farmer_report(
    farmer_name,
    crop,
    tehsil,
    disease,
    image_filename,
    description
):
    """Save a farmer's field observation report."""

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO farmer_reports
            (farmer_name, crop, tehsil, disease, image_filename, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                farmer_name,
                crop,
                tehsil,
                disease,
                image_filename,
                description
            )
        )

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_farmer_reports():
    """Retrieve farmer reports, newest first."""

    connection = get_connection()

    try:
        reports = connection.execute("""
            SELECT *
            FROM farmer_reports
            ORDER BY id DESC
        """).fetchall()

        return [dict(report) for report in reports]

    finally:
        connection.close()


def update_farmer_report_status(report_id, status):
    """Update the status of a farmer report."""

    allowed_statuses = [
        "Pending",
        "Under Review",
        "Resolved"
    ]

    if status not in allowed_statuses:
        return False

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE farmer_reports
            SET status = ?
            WHERE id = ?
            """,
            (status, report_id)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()

    print("Database initialized successfully!")
    print("Database location:", DATABASE_PATH)
