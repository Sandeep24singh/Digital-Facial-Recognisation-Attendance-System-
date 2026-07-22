<div align="center">

# 🎯 Smart Facial Attendance System

### A Real-Time AI-Powered Attendance Management System using Face Recognition

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Flask-Web_Framework-black?style=for-the-badge&logo=flask)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-green?style=for-the-badge&logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Facial_Landmarks-orange?style=for-the-badge)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-Machine_Learning-yellow?style=for-the-badge&logo=scikitlearn)
![SQLite](https://img.shields.io/badge/SQLite-Database-blue?style=for-the-badge&logo=sqlite)

An intelligent facial recognition-based attendance management system that automates attendance recording using Computer Vision and Machine Learning.

</div>

---

# 📖 Overview

Traditional attendance systems are slow, manual, and susceptible to human errors such as proxy attendance and incorrect record keeping.

**Smart Facial Attendance System** eliminates these problems by automatically identifying registered individuals using facial recognition and recording their attendance in real time.

The system uses **OpenCV** and **MediaPipe** to detect facial landmarks, extracts facial features, and recognizes users using a trained **Random Forest Machine Learning model**. Once identified, attendance is instantly recorded in the database without any manual intervention.

---

# 🚀 Features

✅ Real-time Face Detection

✅ Face Registration

✅ Facial Feature Extraction

✅ Machine Learning-based Face Recognition

✅ Automatic Attendance Recording

✅ Secure Student Database

✅ Fast Recognition Process

✅ Simple Web Interface

✅ Fully Automated Workflow

---

# 🎥 System Workflow

```
                Webcam
                   │
                   ▼
        Face Detection (OpenCV)
                   │
                   ▼
      Facial Landmark Detection
            (MediaPipe)
                   │
                   ▼
       Feature Extraction
                   │
                   ▼
    Random Forest ML Classifier
                   │
                   ▼
      Identity Prediction
                   │
                   ▼
    Attendance Stored in SQLite
```

---

# ⚙️ How It Works

## 1️⃣ User Registration

The administrator registers a student by capturing facial images using a webcam.

During registration:

- Facial landmarks are detected
- Face embeddings are generated
- Student information is stored
- Training data is prepared

---

## 2️⃣ Model Training

After registration:

- Face embeddings are extracted
- Features are processed
- A Random Forest Classifier is trained
- The trained model is saved for future recognition

---

## 3️⃣ Face Recognition

When attendance starts:

- Webcam captures live video
- Face is detected
- Facial landmarks are extracted
- Stored ML model predicts the identity

---

## 4️⃣ Attendance Marking

Once the identity is verified:

- Student name is recognized
- Current date is recorded
- Current time is recorded
- Attendance is automatically stored inside the SQLite database

No manual interaction is required throughout the entire process.

---

# 🛠️ Technology Stack

| Technology | Purpose |
|------------|----------|
| Python | Core Programming Language |
| Flask | Backend Web Framework |
| OpenCV | Image Processing & Face Detection |
| MediaPipe | Facial Landmark Extraction |
| Scikit-Learn | Machine Learning Model |
| SQLite | Attendance Database |
| HTML5 | Frontend |
| CSS3 | Styling |
| JavaScript | Client-side Logic |

---

# 📂 Project Structure

```
Smart-Attendance/
│
├── app.py
├── run.py
├── requirements.txt
├── README.md
│
├── data/
│   ├── attendance.db
│   ├── known_faces/
│   └── face_model.pkl
│
├── models/
│   ├── __init__.py
│   └── database.py
│
├── static/
│   ├── css/
│   ├── images/
│   └── js/
│
├── templates/
│   ├── index.html
│   ├── register.html
│   └── admin.html
│
└── utils/
    └── face_engine.py
```

---

# 💻 Installation

## Clone Repository

```bash
git clone https://github.com/Sandeep24singh/Digital-Facial-Recognisation-Attendance-System-.git
```

Move into the project

```bash
cd Digital-Facial-Recognisation-Attendance-System-
```

---

## Create Virtual Environment

Windows

```bash
python -m venv venv
```

Activate

```bash
venv\Scripts\activate
```

Linux / Mac

```bash
source venv/bin/activate
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Run the Application

```bash
python run.py
```

or

```bash
python app.py
```

The application will start on

```
http://127.0.0.1:5000
```

---

# 📸 Screens

The project contains

- Home Page
- Student Registration
- Live Face Recognition
- Attendance Dashboard
- Attendance Database

*(Add screenshots here for a professional GitHub repository.)*

---

# 🧠 Machine Learning Pipeline

```
Face Image
      │
      ▼
OpenCV Detection
      │
      ▼
MediaPipe Landmarks
      │
      ▼
Feature Vector
      │
      ▼
Random Forest Classifier
      │
      ▼
Identity Prediction
      │
      ▼
Attendance Database
```

---

# 📊 Database

The project uses **SQLite** to store:

- Student Information
- Attendance Records
- Date
- Time
- Registration Details

---

# 🎯 Advantages

✔ Eliminates Manual Attendance

✔ Prevents Proxy Attendance

✔ Fast Recognition

✔ Easy to Use

✔ Low Cost

✔ Lightweight Database

✔ Real-Time Processing

✔ Easy Deployment

---

# 🔒 Future Improvements

- Face Anti-Spoofing
- Deep Learning Models (FaceNet / ArcFace)
- Multi-Camera Support
- Cloud Database
- Mobile Application
- Email Attendance Reports
- QR + Face Hybrid Authentication
- Role-Based Authentication
- Attendance Analytics Dashboard

---

# 🤝 Contributing

Contributions are welcome!

1. Fork the repository

2. Create your feature branch

```bash
git checkout -b feature-name
```

3. Commit changes

```bash
git commit -m "Add new feature"
```

4. Push changes

```bash
git push origin feature-name
```

5. Open a Pull Request

---

# 📝 License

This project is developed for educational and research purposes.

You may modify and use it under the terms of the MIT License.

---

# 👨‍💻 Author

## **Sandeep Singh**

**B.Tech - Computer Science & Engineering**

📧 Email: **sandeep242004singh@gmail.com**

GitHub: **https://github.com/Sandeep24singh**

---

<div align="center">

### ⭐ If you found this project useful, please consider giving it a Star.

Made with ❤️ using Python, Flask, OpenCV & Machine Learning.

</div>