# ============================================================
# Name         : Swapna D N
# Register No  : 25PG00198
# Project No   : 44
# Project      : Freelance Consultant Project Milestone & Invoice Tracker
# Domain       : Professional Services
# File         : database.py (creates the SQLite database and 3 tables)
# ============================================================

# database.py
# Creates the SQLite database file and the 3 linked tables.

import sqlite3

DB_NAME = "tracker.db"


def get_connection():
    """Open a connection to the database file."""
    conn = sqlite3.connect(DB_NAME)
    # SQLite ignores foreign keys unless we switch this on
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    """Create the clients, projects and milestones tables."""
    conn = get_connection()
    cur = conn.cursor()

    # Table 1: clients
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            client_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name  TEXT NOT NULL,
            company      TEXT,
            email        TEXT,
            currency     TEXT,
            hourly_rate  REAL
        )
    """)

    # Table 2: projects (linked to clients by client_id)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            project_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id    INTEGER NOT NULL,
            project_name TEXT NOT NULL,
            total_budget REAL,
            start_date   TEXT,
            deadline     TEXT,
            status       TEXT,
            FOREIGN KEY (client_id) REFERENCES clients(client_id)
                ON DELETE CASCADE
        )
    """)

    # Table 3: milestones (linked to projects by project_id)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS milestones (
            milestone_id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id   INTEGER NOT NULL,
            title        TEXT NOT NULL,
            amount       REAL,
            due_date     TEXT,
            status       TEXT,
            invoice_paid INTEGER DEFAULT 0,
            FOREIGN KEY (project_id) REFERENCES projects(project_id)
                ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("Database and tables created successfully!")