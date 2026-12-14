"""
Database Initializer Script for SynaptoPulse
Run this file directly to recreate/reset the database schema and populate seed data.
"""
from db import init_db

if __name__ == '__main__':
    print("[SynaptoPulse] Starting database initialization and seeding...")
    init_db()
    print("[SynaptoPulse] Complete! Database is ready to use.")
