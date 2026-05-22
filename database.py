import sqlite3
import os

DATABASE_NAME = 'students.db'

def get_db_connection():
    """Establishes and returns a connection to the SQLite database with Row Factory configured."""
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database, creates the students table, and seeds initial data if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create the students table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            department TEXT NOT NULL,
            gender TEXT NOT NULL,
            gpa REAL NOT NULL,
            dob TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()

    print("Database table created successfully.")
        
    conn.close()

if __name__ == '__main__':
    init_db()
