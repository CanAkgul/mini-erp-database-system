"""Database connection helpers for MySQL (relational) and MongoDB (NoSQL)."""
import os
from datetime import datetime

import mysql.connector
from pymongo import MongoClient

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "mini_erp_db"),
}

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB", "mini_erp_nosql")

_mongo_client = None


# ----------------------------------------------------------------- MySQL
def mysql_conn():
    """Open a new MySQL connection (closed by the caller)."""
    return mysql.connector.connect(**MYSQL_CONFIG)


def query(sql, params=None, one=False):
    """Run a SELECT and return rows as dicts."""
    conn = mysql_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()


def execute(sql, params=None):
    """Run an INSERT / UPDATE / DELETE and commit. Returns affected row count."""
    conn = mysql_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


# ----------------------------------------------------------------- MongoDB
def mongo_db():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    return _mongo_client[MONGO_DB_NAME]


def log_activity(action, entity, entity_id, details=""):
    """Write an activity log document to MongoDB (never breaks the request)."""
    try:
        mongo_db().activity_logs.insert_one({
            "action": action,            # CREATE / UPDATE / DELETE
            "entity": entity,            # e.g. "Work Order"
            "entity_id": str(entity_id),
            "details": details,
            "timestamp": datetime.now(),
        })
    except Exception:
        pass
