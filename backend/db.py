import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'toys.db')

DEFAULT_DEVICE_ID = os.environ.get('XIAOZHI_DEVICE_ID', 'xiaozhi-cube-default')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def query_one(sql, params=()):
    conn = get_db()
    try:
        return conn.execute(sql, params).fetchone()
    finally:
        conn.close()


def query_all(sql, params=()):
    conn = get_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    conn = get_db()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def default_child_id():
    row = query_one(
        'SELECT child_id FROM device_child_map WHERE device_id = ?',
        (DEFAULT_DEVICE_ID,))
    if row:
        return row['child_id']
    row = query_one('SELECT id FROM children ORDER BY id LIMIT 1')
    return row['id'] if row else None