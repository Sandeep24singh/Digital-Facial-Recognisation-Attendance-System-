#!/usr/bin/env python3
"""
Smart Facial Attendance System - Startup Script
Run:  python3 run.py
Then open:  http://localhost:5000
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from models.database import init_db
from app import app

if __name__ == '__main__':
    print("=" * 55)
    print("  Smart Facial Attendance System")
    print("  HBTU CSE — Flask + OpenCV + Random Forest")
    print("=" * 55)
    init_db()
    print("  ✅  Database ready")
    print("  🌐  Starting server on http://0.0.0.0:5000")
    print("  Pages:")
    print("       Dashboard  →  http://localhost:5000")
    print("       Register   →  http://localhost:5000/register")
    print("       Admin      →  http://localhost:5000/admin")
    print("=" * 55)
    app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)
