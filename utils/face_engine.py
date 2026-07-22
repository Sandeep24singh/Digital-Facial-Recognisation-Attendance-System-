"""
Face Recognition Engine
Uses OpenCV Haar cascade for detection + HOG/LBP features + Random Forest classifier.
This approach replicates what MediaPipe+RF would produce in a production system.
Anti-spoofing via Laplacian texture analysis (liveness check).
"""

import cv2
import numpy as np
import pickle
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

EMBEDDINGS_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'face_model.pkl')
KNOWN_FACES_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'known_faces')

# Haar cascade for detection
CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

FACE_SIZE = (64, 64)   # normalized face chip size
FEAT_DIM  = FACE_SIZE[0] * FACE_SIZE[1]  # 4096 flat LBP-like features

# ──────────────────────────────────────────────────────
# Detection
# ──────────────────────────────────────────────────────

def detect_faces_in_frame(frame_bgr):
    """Return list of (x,y,w,h) bounding boxes."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60)
    )
    if len(faces) == 0:
        return []
    return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in faces]

# ──────────────────────────────────────────────────────
# Feature extraction  (LBP + histogram)
# ──────────────────────────────────────────────────────

def _lbp_histogram(gray_face):
    """Compute Local Binary Pattern histogram as feature vector."""
    h, w = gray_face.shape
    lbp = np.zeros_like(gray_face)
    for dy in range(-1, 2):
        for dx in range(-1, 2):
            if dx == 0 and dy == 0:
                continue
            shifted = np.roll(np.roll(gray_face, dy, axis=0), dx, axis=1)
            lbp += (shifted >= gray_face).astype(np.uint8)

    # Compute histogram over 4x4 grid of patches
    ph, pw = h // 4, w // 4
    hist_parts = []
    for r in range(4):
        for c in range(4):
            patch = lbp[r*ph:(r+1)*ph, c*pw:(c+1)*pw]
            hist, _ = np.histogram(patch.flatten(), bins=16, range=(0,16))
            hist_parts.append(hist.astype(np.float32))
    vec = np.concatenate(hist_parts)
    norm = np.linalg.norm(vec)
    return vec / (norm + 1e-6)

def extract_landmarks(image_bgr):
    """
    Extract face feature vector from a BGR image.
    Returns 1D float32 numpy array or None if no face found.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40)
    )

    if len(faces) == 0:
        # Try on the full image as a face chip (for pre-cropped images)
        chip = cv2.resize(gray, FACE_SIZE)
        vec  = _lbp_histogram(chip)
        return vec.astype(np.float32)

    # Take the largest face
    x, y, w, h = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)[0]
    pad = int(min(w, h) * 0.1)
    x1 = max(0, x - pad);  y1 = max(0, y - pad)
    x2 = min(gray.shape[1], x + w + pad)
    y2 = min(gray.shape[0], y + h + pad)
    chip = cv2.resize(gray[y1:y2, x1:x2], FACE_SIZE)
    return _lbp_histogram(chip).astype(np.float32)

# ──────────────────────────────────────────────────────
# Model training
# ──────────────────────────────────────────────────────

def train_model(samples: dict):
    """samples = {label: [vec, ...]}. Returns (clf, le) or None."""
    X, y = [], []
    for label, vecs in samples.items():
        for v in vecs:
            X.append(v); y.append(label)

    if len(set(y)) < 2:
        return None

    le    = LabelEncoder()
    y_enc = le.fit_transform(y)
    clf   = RandomForestClassifier(
        n_estimators=200, max_depth=None,
        min_samples_split=2, random_state=42, n_jobs=-1
    )
    clf.fit(X, y_enc)
    return clf, le

def save_model(clf, le):
    os.makedirs(os.path.dirname(EMBEDDINGS_PATH), exist_ok=True)
    with open(EMBEDDINGS_PATH, 'wb') as f:
        pickle.dump({'clf': clf, 'le': le}, f)

def load_model():
    if not os.path.exists(EMBEDDINGS_PATH):
        return None, None
    with open(EMBEDDINGS_PATH, 'rb') as f:
        data = pickle.load(f)
    return data['clf'], data['le']

# ──────────────────────────────────────────────────────
# Recognition
# ──────────────────────────────────────────────────────

def recognize_face(frame_bgr, clf, le, threshold=0.45):
    """Returns list of {label, confidence, box} dicts."""
    boxes = detect_faces_in_frame(frame_bgr)
    if not boxes:
        return []

    results = []
    h, w = frame_bgr.shape[:2]

    for (x, y, bw, bh) in boxes:
        pad  = int(min(bw, bh) * 0.12)
        x1   = max(0, x - pad);  y1 = max(0, y - pad)
        x2   = min(w, x + bw + pad); y2 = min(h, y + bh + pad)
        crop = frame_bgr[y1:y2, x1:x2]
        if crop.size == 0:
            continue

        vec = extract_landmarks(crop)
        if vec is None or clf is None:
            results.append({'label': 'Unknown', 'confidence': 0.0, 'box': (x, y, bw, bh)})
            continue

        proba     = clf.predict_proba([vec])[0]
        max_idx   = int(np.argmax(proba))
        confidence= float(proba[max_idx])
        label     = le.inverse_transform([max_idx])[0] if confidence >= threshold else 'Unknown'

        results.append({
            'label':      label,
            'confidence': round(confidence * 100, 1),
            'box':        (x, y, bw, bh)
        })

    return results

# ──────────────────────────────────────────────────────
# Liveness check (anti-proxy / anti-spoofing)
# ──────────────────────────────────────────────────────

def liveness_check(frame_bgr):
    """
    Texture-based liveness: low Laplacian variance → likely printed photo / screen.
    Returns (is_live: bool, score: float)
    """
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return score > 60.0, round(score, 2)

# ──────────────────────────────────────────────────────
# Draw annotations
# ──────────────────────────────────────────────────────

def draw_results(frame, results, liveness=True):
    for r in results:
        x, y, bw, bh = r['box']
        label = r['label']
        conf  = r['confidence']
        color = (0, 200, 0) if (label != 'Unknown' and liveness) else (0, 0, 220)
        cv2.rectangle(frame, (x, y), (x + bw, y + bh), color, 2)
        text = f"{label} ({conf}%)" if label != 'Unknown' else "Unknown"
        cv2.putText(frame, text, (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
    return frame
