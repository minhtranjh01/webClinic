"""
database.py
------------------------------------------------------------
Handles all SQLite database logic for the Provincial Healthcare
Information Portal:
  - Creates tables (hospitals, doctors, appointments, news, chat_history)
  - Seeds sample data so the site is populated on first run
  - Provides small helper functions used by app.py / chatbot.py
------------------------------------------------------------
"""

import sqlite3
import os

# Absolute path to the database file so the app works regardless
# of the current working directory it is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FOLDER = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_FOLDER, "healthcare.db")


def get_connection():
    """Return a new SQLite connection with row access by column name."""
    os.makedirs(DB_FOLDER, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they do not already exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS hospitals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        image TEXT,
        rating REAL DEFAULT 4.5,
        description TEXT,
        address TEXT,
        phone TEXT,
        map_url TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        photo TEXT,
        specialty TEXT,
        experience TEXT,
        hospital_id INTEGER,
        available_time TEXT,
        FOREIGN KEY (hospital_id) REFERENCES hospitals (id)
    );

    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        email TEXT,
        hospital TEXT,
        doctor TEXT,
        department TEXT,
        appt_date TEXT,
        appt_time TEXT,
        symptoms TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        image TEXT,
        summary TEXT,
        content TEXT,
        published_date TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        role TEXT,
        message TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()

    # Seed data only if tables are empty (keeps re-runs idempotent)
    if cur.execute("SELECT COUNT(*) FROM hospitals").fetchone()[0] == 0:
        _seed_data(conn)

    conn.close()


def _seed_data(conn):
    """Populate the database with sample provincial healthcare data."""
    cur = conn.cursor()

    hospitals = [
        ("Provincial General Hospital", "hospital1.jpg", 4.8,
         "The main referral hospital for the province, offering 24/7 emergency care and specialist departments.",
         "12 Independence Ave, Central District", "0225-555-1010",
         "https://maps.google.com/?q=Provincial+General+Hospital"),
        ("Riverside Medical Center", "hospital2.jpg", 4.6,
         "A modern medical center specializing in cardiology, maternity, and pediatric care.",
         "45 Riverside Road, East District", "0225-555-1020",
         "https://maps.google.com/?q=Riverside+Medical+Center"),
        ("St. Mary Community Clinic", "hospital3.jpg", 4.4,
         "Community-focused clinic providing general checkups, vaccination, and dental services.",
         "8 Market Street, West District", "0225-555-1030",
         "https://maps.google.com/?q=St+Mary+Community+Clinic"),
        ("Sunrise Children's Hospital", "hospital4.jpg", 4.9,
         "Dedicated pediatric hospital with specialists in child healthcare and vaccination programs.",
         "77 Sunrise Blvd, North District", "0225-555-1040",
         "https://maps.google.com/?q=Sunrise+Childrens+Hospital"),
    ]
    cur.executemany(
        "INSERT INTO hospitals (name, image, rating, description, address, phone, map_url) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", hospitals
    )

    doctors = [
        ("Dr. Nguyen Van An", "doctor1.jpg", "Cardiology", "15 years", 1, "Mon-Fri, 8:00 - 16:00"),
        ("Dr. Tran Thi Bich", "doctor2.jpg", "Pediatrics", "10 years", 4, "Mon-Sat, 7:30 - 15:30"),
        ("Dr. Le Van Cuong", "doctor3.jpg", "General Medicine", "8 years", 3, "Mon-Fri, 9:00 - 17:00"),
        ("Dr. Pham Thi Dung", "doctor4.jpg", "Obstetrics & Gynecology", "12 years", 2, "Tue-Sat, 8:00 - 16:00"),
        ("Dr. Hoang Van Em", "doctor5.jpg", "Dentistry", "6 years", 3, "Mon-Fri, 8:00 - 12:00"),
        ("Dr. Vu Thi Giang", "doctor6.jpg", "Emergency Medicine", "9 years", 1, "24/7 Rotating Shifts"),
    ]
    cur.executemany(
        "INSERT INTO doctors (name, photo, specialty, experience, hospital_id, available_time) "
        "VALUES (?, ?, ?, ?, ?, ?)", doctors
    )

    news = [
        ("Free Vaccination Week Launched Province-Wide", "news1.jpg",
         "The Provincial Health Department launches a free vaccination campaign for children under 5.",
         "The Provincial Health Department has announced a province-wide free vaccination campaign "
         "running for one week at all community clinics. Parents are encouraged to bring children under "
         "5 years old for routine immunizations including measles, polio, and DPT vaccines."),
        ("New Emergency Wing Opens at Provincial General Hospital", "news2.jpg",
         "A new 24/7 emergency wing with expanded trauma capacity has opened.",
         "Provincial General Hospital has opened a new emergency wing featuring 20 additional beds, "
         "a dedicated trauma unit, and upgraded ambulance bay to reduce patient wait times during peak hours."),
        ("Telemedicine Services Now Available Province-Wide", "news3.jpg",
         "Residents can now consult licensed doctors online through the new telemedicine platform.",
         "The province has rolled out a telemedicine initiative allowing residents in remote areas to "
         "consult licensed doctors via video call, reducing the need for long travel to access basic care."),
        ("Dengue Prevention Campaign Begins This Rainy Season", "news4.jpg",
         "Health officials urge residents to eliminate stagnant water to prevent mosquito breeding.",
         "With the rainy season approaching, the health department is running a public awareness campaign "
         "about dengue fever prevention, urging households to eliminate stagnant water sources."),
    ]
    cur.executemany(
        "INSERT INTO news (title, image, summary, content) VALUES (?, ?, ?, ?)", news
    )

    conn.commit()


def dict_from_row(row):
    """Convert a sqlite3.Row into a plain dict (for JSON serialization)."""
    return dict(row) if row is not None else None


def rows_to_list(rows):
    """Convert a list of sqlite3.Row into a list of dicts."""
    return [dict(r) for r in rows]


if __name__ == "__main__":
    # Allow running `python database.py` to (re)initialize the DB manually.
    init_db()
    print(f"Database initialized at: {DB_PATH}")
