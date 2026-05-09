import sqlite3
import os
from datetime import datetime

DB_PATH = "story_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            theme TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            title TEXT,
            status TEXT DEFAULT 'draft',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_story(theme, slug, title=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO stories (theme, slug, title)
            VALUES (?, ?, ?)
        ''', (theme, slug, title))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Story already exists
    finally:
        conn.close()

def get_history():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT theme FROM stories ORDER BY created_at DESC')
    themes = [row[0] for row in cursor.fetchall()]
    conn.close()
    return themes

def update_story_title(slug, title):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('UPDATE stories SET title = ?, status = "completed" WHERE slug = ?', (title, slug))
    conn.commit()
    conn.close()

# Initialize on import
init_db()
