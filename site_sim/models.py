"""
Data models for wallhaven mock site.
Uses raw SQLite via Python's sqlite3 module.
"""

import sqlite3
import os
import json

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'wallhaven.db')


def get_db():
    """Get a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize the database schema."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT DEFAULT '',
            avatar_url TEXT DEFAULT '',
            join_date TEXT NOT NULL,
            uploads_count INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS wallpapers (
            id TEXT PRIMARY KEY,
            file_url TEXT NOT NULL,
            thumbnail_url TEXT NOT NULL,
            resolution_width INTEGER NOT NULL,
            resolution_height INTEGER NOT NULL,
            file_size INTEGER NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('general','anime','people')),
            purity TEXT NOT NULL CHECK(purity IN ('sfw','sketchy')),
            views INTEGER DEFAULT 0,
            favorites_count INTEGER DEFAULT 0,
            upload_date TEXT NOT NULL,
            uploader_id INTEGER,
            colors TEXT DEFAULT '[]',
            source TEXT DEFAULT '',
            FOREIGN KEY (uploader_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT DEFAULT 'general',
            wallpaper_count INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS wallpaper_tags (
            wallpaper_id TEXT NOT NULL,
            tag_id INTEGER NOT NULL,
            PRIMARY KEY (wallpaper_id, tag_id),
            FOREIGN KEY (wallpaper_id) REFERENCES wallpapers(id),
            FOREIGN KEY (tag_id) REFERENCES tags(id)
        );

        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL,
            wallpaper_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, wallpaper_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (wallpaper_id) REFERENCES wallpapers(id)
        );

        CREATE TABLE IF NOT EXISTS collections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT DEFAULT '',
            is_public INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS collection_items (
            collection_id INTEGER NOT NULL,
            wallpaper_id TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (collection_id, wallpaper_id),
            FOREIGN KEY (collection_id) REFERENCES collections(id),
            FOREIGN KEY (wallpaper_id) REFERENCES wallpapers(id)
        );

        CREATE INDEX IF NOT EXISTS idx_wallpapers_category ON wallpapers(category);
        CREATE INDEX IF NOT EXISTS idx_wallpapers_purity ON wallpapers(purity);
        CREATE INDEX IF NOT EXISTS idx_wallpapers_upload_date ON wallpapers(upload_date);
        CREATE INDEX IF NOT EXISTS idx_wallpapers_views ON wallpapers(views);
        CREATE INDEX IF NOT EXISTS idx_wallpapers_favorites ON wallpapers(favorites_count);
        CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(name);
        CREATE INDEX IF NOT EXISTS idx_wallpaper_tags_wallpaper ON wallpaper_tags(wallpaper_id);
        CREATE INDEX IF NOT EXISTS idx_wallpaper_tags_tag ON wallpaper_tags(tag_id);
    ''')

    conn.commit()
    conn.close()


def drop_all():
    """Drop all tables."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.executescript('''
        DROP TABLE IF EXISTS collection_items;
        DROP TABLE IF EXISTS collections;
        DROP TABLE IF EXISTS favorites;
        DROP TABLE IF EXISTS wallpaper_tags;
        DROP TABLE IF EXISTS tags;
        DROP TABLE IF EXISTS wallpapers;
        DROP TABLE IF EXISTS users;
    ''')
    conn.commit()
    conn.close()


def dict_from_row(row):
    """Convert a sqlite3.Row to a dict."""
    if row is None:
        return None
    return dict(row)


def rows_to_dicts(rows):
    """Convert a list of sqlite3.Row to list of dicts."""
    return [dict(r) for r in rows]
