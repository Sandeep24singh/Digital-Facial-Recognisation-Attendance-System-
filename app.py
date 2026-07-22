"""
Flask REST API – Smart Facial Attendance System
Routes: auth, students, attendance, face registration, recognition
"""

from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
import sqlite3, os, base64, json
import numpy as np
import cv2
from datetime import datetime, date

from models.database import get_db, init_db
from utils.face_engine import (
    extract_landmarks, train_model, save_model, load_model,
    recognize_face, liveness_check, detect_faces_in_frame
)

app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)

# Global model cache
_clf, _le = None, None

def get_model():
    global _clf, _le
    if _clf is None:
        _clf, _le = load_model()
    return _clf, _le

def refresh_model():
    global _clf, _le
    _clf, _le = load_model()
    return _clf, _le

# ── Helpers ─────────────────────────────────────

def b64_to_cv2(b64_str):
    if ',' in b64_str:
        b64_str = b64_str.split(',')[1]
    img_bytes = base64.b64decode(b64_str)
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)

def cv2_to_b64(frame):
    _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return 'data:image/jpeg;base64,' + base64.b64encode(buf).decode()

# ── Pages ────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

# ── Students ─────────────────────────────────────

@app.route('/api/students', methods=['GET'])
def list_students():
    db = get_db()
    rows = db.execute(
        "SELECT id, name, roll_number, email, role, face_registered, created_at FROM users ORDER BY roll_number"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/students', methods=['POST'])
def add_student():
    data = request.get_json()
    name = data.get('name', '').strip()
    roll = data.get('roll_number', '').strip()
    email = data.get('email', '').strip()
    if not name or not roll:
        return jsonify({'error': 'name and roll_number required'}), 400
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (name, roll_number, email) VALUES (?,?,?)",
            (name, roll, email)
        )
        db.commit()
        uid = cur.lastrowid
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({'error': 'Roll number already exists'}), 409
    db.close()
    return jsonify({'id': uid, 'message': 'Student added'}), 201

@app.route('/api/students/<int:uid>', methods=['DELETE'])
def delete_student(uid):
    db = get_db()
    db.execute("DELETE FROM face_embeddings WHERE user_id=?", (uid,))
    db.execute("DELETE FROM attendance WHERE user_id=?", (uid,))
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    db.commit()
    db.close()
    return jsonify({'message': 'Deleted'})

# ── Face Registration ─────────────────────────────

@app.route('/api/register_face', methods=['POST'])
def register_face():
    data = request.get_json()
    uid   = data.get('user_id')
    frames = data.get('frames', [])   # list of base64 images

    if not uid or not frames:
        return jsonify({'error': 'user_id and frames required'}), 400

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': 'User not found'}), 404

    saved = 0
    for b64 in frames:
        frame = b64_to_cv2(b64)
        if frame is None:
            continue
        vec = extract_landmarks(frame)
        if vec is None:
            continue
        db.execute(
            "INSERT INTO face_embeddings (user_id, embedding) VALUES (?,?)",
            (uid, vec.tobytes())
        )
        saved += 1

    if saved == 0:
        db.close()
        return jsonify({'error': 'No valid face detected in any frame'}), 422

    db.execute("UPDATE users SET face_registered=1 WHERE id=?", (uid,))
    db.commit()
    db.close()

    # Retrain model
    _retrain()
    return jsonify({'message': f'Registered {saved} samples', 'samples': saved})

def _retrain():
    """Load all embeddings from DB, retrain RF model, save."""
    db = get_db()
    rows = db.execute("""
        SELECT fe.user_id, fe.embedding, u.roll_number
        FROM face_embeddings fe
        JOIN users u ON u.id = fe.user_id
    """).fetchall()
    db.close()

    if not rows:
        return

    samples = {}
    for row in rows:
        label = row['roll_number']
        vec = np.frombuffer(row['embedding'], dtype=np.float32)
        samples.setdefault(label, []).append(vec)

    result = train_model(samples)
    if result:
        clf, le = result
        save_model(clf, le)
        refresh_model()

# ── Recognition / Attendance ──────────────────────

@app.route('/api/recognize', methods=['POST'])
def recognize():
    data   = request.get_json()
    b64    = data.get('image')
    session_id = data.get('session_id')

    if not b64:
        return jsonify({'error': 'image required'}), 400

    frame = b64_to_cv2(b64)
    if frame is None:
        return jsonify({'error': 'Invalid image'}), 422

    clf, le = get_model()
    if clf is None:
        return jsonify({'error': 'No face model trained yet. Register students first.'}), 503

    is_live, liveness_score = liveness_check(frame)
    results = recognize_face(frame, clf, le)

    recognized = []
    today = date.today().isoformat()
    now   = datetime.now().strftime('%H:%M:%S')

    db = get_db()
    for r in results:
        label = r['label']
        conf  = r['confidence']

        if label == 'Unknown' or not is_live:
            recognized.append({
                'label': label,
                'confidence': conf,
                'status': 'proxy_blocked' if not is_live else 'unknown',
                'liveness_score': liveness_score
            })
            continue

        user = db.execute(
            "SELECT id, name FROM users WHERE roll_number=?", (label,)
        ).fetchone()
        if not user:
            continue

        # Mark attendance (ignore duplicate for same day)
        try:
            db.execute("""
                INSERT INTO attendance (user_id, date, time, status, confidence, method)
                VALUES (?,?,?,?,?,?)
            """, (user['id'], today, now, 'present', conf / 100, 'face'))
            db.commit()
            marked = True
        except sqlite3.IntegrityError:
            marked = False  # Already marked today

        recognized.append({
            'label': label,
            'name': user['name'],
            'confidence': conf,
            'status': 'marked' if marked else 'already_marked',
            'liveness_score': liveness_score
        })

    db.close()
    return jsonify({
        'results': recognized,
        'is_live': is_live,
        'liveness_score': liveness_score,
        'face_count': len(results)
    })

# ── Attendance Records ────────────────────────────

@app.route('/api/attendance', methods=['GET'])
def get_attendance():
    date_filter = request.args.get('date', date.today().isoformat())
    db = get_db()
    rows = db.execute("""
        SELECT a.id, u.name, u.roll_number, a.date, a.time, a.status,
               ROUND(a.confidence*100,1) as confidence, a.method
        FROM attendance a
        JOIN users u ON u.id = a.user_id
        WHERE a.date=?
        ORDER BY a.time DESC
    """, (date_filter,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/attendance/all', methods=['GET'])
def all_attendance():
    limit = int(request.args.get('limit', 200))
    db = get_db()
    rows = db.execute("""
        SELECT a.id, u.name, u.roll_number, a.date, a.time, a.status,
               ROUND(a.confidence*100,1) as confidence, a.method
        FROM attendance a
        JOIN users u ON u.id = a.user_id
        ORDER BY a.date DESC, a.time DESC
        LIMIT ?
    """, (limit,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/attendance/stats', methods=['GET'])
def attendance_stats():
    db = get_db()
    total_students = db.execute(
        "SELECT COUNT(*) FROM users WHERE role='student'"
    ).fetchone()[0]
    registered_faces = db.execute(
        "SELECT COUNT(*) FROM users WHERE face_registered=1"
    ).fetchone()[0]
    today = date.today().isoformat()
    today_count = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE date=?", (today,)
    ).fetchone()[0]
    total_records = db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    db.close()
    return jsonify({
        'total_students': total_students,
        'registered_faces': registered_faces,
        'today_present': today_count,
        'total_records': total_records,
        'today': today
    })

@app.route('/api/attendance/<int:uid>/history', methods=['GET'])
def student_history(uid):
    db = get_db()
    rows = db.execute("""
        SELECT date, time, status, ROUND(confidence*100,1) as confidence
        FROM attendance WHERE user_id=? ORDER BY date DESC LIMIT 60
    """, (uid,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/attendance/delete/<int:aid>', methods=['DELETE'])
def delete_attendance(aid):
    db = get_db()
    db.execute("DELETE FROM attendance WHERE id=?", (aid,))
    db.commit()
    db.close()
    return jsonify({'message': 'Deleted'})

# ── Model status ──────────────────────────────────

@app.route('/api/model/status', methods=['GET'])
def model_status():
    clf, le = get_model()
    if clf is None:
        return jsonify({'trained': False, 'classes': []})
    return jsonify({
        'trained': True,
        'classes': list(le.classes_),
        'n_estimators': clf.n_estimators
    })

@app.route('/api/model/retrain', methods=['POST'])
def retrain():
    _retrain()
    clf, le = get_model()
    if clf is None:
        return jsonify({'message': 'Not enough data to train'})
    return jsonify({'message': 'Model retrained', 'classes': list(le.classes_)})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
