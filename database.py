import logging
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "data"
DB_PATH = DB_DIR / "kriyora.db"

logging.basicConfig(level=logging.INFO)
LOGGER = logging.getLogger("kriyora")


def get_db_connection():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            skills TEXT NOT NULL,
            state TEXT NOT NULL,
            area TEXT NOT NULL,
            expected_salary REAL NOT NULL,
            language TEXT DEFAULT 'en',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS hirers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            location TEXT NOT NULL,
            language TEXT DEFAULT 'en',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hirer_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            payment REAL NOT NULL,
            location TEXT NOT NULL,
            required_skill TEXT NOT NULL,
            category TEXT,
            status TEXT DEFAULT 'open',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (hirer_id) REFERENCES hirers(id)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            match_score REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(worker_id, job_id),
            FOREIGN KEY (worker_id) REFERENCES workers(id),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            status TEXT DEFAULT 'applied',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(worker_id, job_id),
            FOREIGN KEY (worker_id) REFERENCES workers(id),
            FOREIGN KEY (job_id) REFERENCES jobs(id)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_type TEXT NOT NULL,
            actor_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor.execute(
        "INSERT OR IGNORE INTO admin_users (username, password) VALUES (?, ?)",
        ("admin", generate_password_hash("admin123")),
    )

    connection.commit()
    connection.close()
    LOGGER.info("Database initialized at %s", DB_PATH)


def log_activity(actor_type, actor_id, action, details):
    connection = get_db_connection()
    connection.execute(
        "INSERT INTO activity_logs (actor_type, actor_id, action, details) VALUES (?, ?, ?, ?)",
        (actor_type, actor_id, action, details),
    )
    connection.commit()
    connection.close()
