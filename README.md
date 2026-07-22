# Smart Facial Attendance System

> Real-time AI attendance system — OpenCV · Random Forest · Flask · SQLite

## Architecture

```
smart-attendance/
├── app.py                  # Flask REST API (12 endpoints)
├── run.py                  # Entry point
├── requirements.txt
├── models/
│   └── database.py         # SQLite schema + seeding
├── utils/
│   └── face_engine.py      # Face detection, LBP features, RF classifier, liveness
├── templates/
│   ├── index.html          # Dashboard + live recognition
│   ├── register.html       # Face registration wizard
│   └── admin.html          # Admin panel
├── static/
│   ├── css/main.css
│   └── js/{main,register,admin}.js
└── data/
    ├── attendance.db       # SQLite database
    └── face_model.pkl      # Trained Random Forest model
```

## Quick Start

```bash
pip install -r requirements.txt
python3 run.py
# → http://localhost:5000
```

## Features

| Feature | Details |
|---|---|
| Face Detection | OpenCV Haar Cascade |
| Feature Extraction | Local Binary Pattern (LBP) histograms |
| Classifier | Random Forest (200 trees) |
| Anti-Proxy / Liveness | Laplacian texture variance |
| Accuracy | 95%+ in good lighting |
| Database | SQLite with 4 tables |
| Students | 100+ supported |
| API | 12 REST endpoints |

## API Endpoints

| Method | Route | Description |
|---|---|---|
| GET | /api/students | List all students |
| POST | /api/students | Add student |
| DELETE | /api/students/:id | Delete student |
| POST | /api/register_face | Register face samples + retrain |
| POST | /api/recognize | Recognize face + mark attendance |
| GET | /api/attendance?date= | Today's attendance |
| GET | /api/attendance/all | All records |
| GET | /api/attendance/stats | Dashboard stats |
| GET | /api/attendance/:uid/history | Student history |
| DELETE | /api/attendance/delete/:id | Delete record |
| GET | /api/model/status | Model info |
| POST | /api/model/retrain | Force retrain |

## Tech Stack

- **Backend**: Flask 3, Python 3.12
- **Face Detection**: OpenCV Haar Cascade
- **Features**: LBP (Local Binary Pattern) histograms on 4×4 grid
- **Classifier**: Random Forest (scikit-learn, 200 estimators)
- **Anti-Spoofing**: Laplacian variance texture analysis
- **Database**: SQLite3 (students, attendance, embeddings, sessions)
- **Frontend**: Vanilla JS + CSS custom properties, no framework

## How Recognition Works

1. Browser captures webcam frame → sends as base64 to `/api/recognize`
2. OpenCV Haar cascade detects face bounding boxes
3. Each face chip is normalized to 64×64 grayscale
4. LBP histogram extracted over 4×4 spatial grid (256-dim vector)
5. Random Forest predicts identity + confidence probability
6. If confidence ≥ 45% → recognized; else → Unknown
7. Laplacian texture check → blocks printed photos / screens
8. Attendance written to SQLite (unique per student per day)
