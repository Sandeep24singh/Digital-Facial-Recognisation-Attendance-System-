import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'attendance.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT UNIQUE NOT NULL,
            email TEXT,
            role TEXT DEFAULT 'student',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            face_registered INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT DEFAULT 'present',
            confidence REAL DEFAULT 0.0,
            method TEXT DEFAULT 'face',
            FOREIGN KEY (user_id) REFERENCES users(id),
            UNIQUE(user_id, date)
        );

        CREATE TABLE IF NOT EXISTS face_embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            embedding BLOB NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            subject TEXT,
            created_by INTEGER,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Seed admin user
    c.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    if c.fetchone()[0] == 0:
        c.execute("""
            INSERT INTO users (name, roll_number, email, role, face_registered)
            VALUES ('Admin', 'ADMIN001', 'admin@attendance.com', 'admin', 0)
        """)

    # Seed sample students
    students = [
        ('Sandeep Singh',    'CS2001', 'sandeep@hbtu.ac.in'),
        ('Rahul Sharma',     'CS2002', 'rahul@hbtu.ac.in'),
        ('Priya Patel',      'CS2003', 'priya@hbtu.ac.in'),
        ('Amit Kumar',       'CS2004', 'amit@hbtu.ac.in'),
        ('Neha Gupta',       'CS2005', 'neha@hbtu.ac.in'),
        ('Rohan Verma',      'CS2006', 'rohan@hbtu.ac.in'),
        ('Anjali Singh',     'CS2007', 'anjali@hbtu.ac.in'),
        ('Vikram Yadav',     'CS2008', 'vikram@hbtu.ac.in'),
        ('Sneha Mishra',     'CS2009', 'sneha@hbtu.ac.in'),
        ('Arjun Tiwari',     'CS2010', 'arjun@hbtu.ac.in'),
    ]
    for name, roll, email in students:
        try:
            c.execute("INSERT INTO users (name, roll_number, email) VALUES (?,?,?)", (name, roll, email))
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()
    print("[DB] Initialized successfully.")
