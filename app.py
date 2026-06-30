from flask import Flask, render_template, Response, request, redirect, url_for, flash, session, jsonify
import cv2
import face_recognition
import pickle
import sqlite3
import time
import threading
import os
import smtplib
from pyfingerprint.pyfingerprint import PyFingerprint
import RPi.GPIO as GPIO
from werkzeug.utils import secure_filename
from PIL import Image
from email.mime.text import MIMEText
from functools import wraps
from collections import Counter

# Flask App Setup
app = Flask(__name__)
app.secret_key = 'super_secure_key'

# === Email Alert Settings ===
EMAIL_SENDER = "arwm36@gmail.com"
EMAIL_PASSWORD = "Arwm2025g*"
EMAIL_RECEIVER = "abdalrhman122h@gmail.com"

# === GPIO SETUP ===
RELAY_PIN = 18
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup(RELAY_PIN, GPIO.OUT)
GPIO.output(RELAY_PIN, GPIO.LOW)

# === DATABASE ===
DB_PATH = 'access_log.db'
ALERT_FLAG_FILE = 'unauth_alert.flag'

# Initialize Database
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            method TEXT,
            user TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

# === Decorator to Require Admin Login ===
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# === Email Alert Functions ===
def send_alert_email(subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print(f"Failed to send email: {e}")

def trigger_unauthorized_alert(method):
    send_alert_email(f"ALERT: Unauthorized {method} Attempt",
                     f"Unauthorized {method} access attempt detected.")
    with open(ALERT_FLAG_FILE, 'w') as f:
        f.write('1')

def check_alert_flag():
    return os.path.exists(ALERT_FLAG_FILE)

def clear_alert_flag():
    if os.path.exists(ALERT_FLAG_FILE):
        os.remove(ALERT_FLAG_FILE)

# === Admin Login ===
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = '1234'


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash("Logged out.")
    return redirect(url_for('admin_login'))

# === PIN STORAGE ===
PIN_FILE = "pin.txt"
if not os.path.exists(PIN_FILE):
    with open(PIN_FILE, "w") as f:
        f.write("1234")

def get_stored_pin():
    with open(PIN_FILE, "r") as f:
        return f.read().strip()

def set_new_pin(new_pin):
    with open(PIN_FILE, "w") as f:
        f.write(new_pin)

# === Face Encodings ===
def load_encodings():
    with open("encodings.pickle", "rb") as f:
        return pickle.load(f)

# === Fingerprint Sensor Setup ===
try:
    f = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)
    if not f.verifyPassword():
        raise ValueError('Fingerprint sensor password is wrong!')
except Exception as e:
    print("Fingerprint sensor init failed:", str(e))
    f = None

# === Access Logging ===
def log_access(method, user, status):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO logs (method, user, status) VALUES (?, ?, ?)", (method, user, status))
    conn.commit()
    conn.close()

# === Door Control ===
def unlock_door():
    GPIO.output(RELAY_PIN, GPIO.HIGH)
    time.sleep(5)
    GPIO.output(RELAY_PIN, GPIO.LOW)

# === Face Recognition Streaming ===
def gen_frames():
    face_data = load_encodings()
    camera = cv2.VideoCapture(0)
    while True:
        success, frame = camera.read()
        if not success:
            break

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        boxes = face_recognition.face_locations(rgb_frame)
        encodings = face_recognition.face_encodings(rgb_frame, boxes)
        names = []

        for encoding in encodings:
            matches = face_recognition.compare_faces(face_data["encodings"], encoding)
            name = "Unknown"
            if True in matches:
                matchedIdxs = [i for (i, b) in enumerate(matches) if b]
                counts = {}
                for i in matchedIdxs:
                    name = face_data["names"][i]
                    counts[name] = counts.get(name, 0) + 1
                name = max(counts, key=counts.get)
                threading.Thread(target=unlock_door).start()
                log_access("Face", name, "Granted")
            else:
                log_access("Face", "Unknown", "Denied")
                trigger_unauthorized_alert("Face")
            names.append(name)

        for (top, right, bottom, left), name in zip(boxes, names):
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        

# === Live Status API ===

@app.route('/')
@login_required
def index():
    return render_template('index.html', alert=check_alert_flag())
    
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash("Logged in as admin.")
            return redirect(url_for('index'))
        else:
            flash("Invalid credentials.")
    return render_template('admin_login.html')    

@app.route('/video_feed')
@login_required
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/web_pin_auth', methods=['POST'])
@login_required
def web_pin_auth():
    pin_code = request.form['pin_code']
    if pin_code == get_stored_pin():
        log_access("PIN", "User", "Granted")
        threading.Thread(target=unlock_door).start()
        flash("Access granted via PIN.")
    else:
        log_access("PIN", "User", "Denied")
        trigger_unauthorized_alert("PIN")
        flash("Access denied. Wrong PIN.")
    return redirect(url_for('index'))

@app.route('/fingerprint')
@login_required
def fingerprint_auth():
    if f is None:
        return "Fingerprint sensor not available"
    try:
        while not f.readImage():
            pass
        f.convertImage(0x01)
        result = f.searchTemplate()
        positionNumber = result[0]
        if positionNumber == -1:
            log_access("Fingerprint", "Unknown", "Denied")
            trigger_unauthorized_alert("Fingerprint")
            return "No match found"
        else:
            log_access("Fingerprint", f"User {positionNumber}", "Granted")
            threading.Thread(target=unlock_door).start()
            return f"Access granted for user at position {positionNumber}"
    except Exception as e:
        return str(e)

@app.route('/logs')
@login_required
def show_logs():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM logs ORDER BY timestamp DESC")
    logs = cursor.fetchall()
    conn.close()
    return render_template('logs.html', logs=logs)

@app.route('/clear_logs', methods=['POST'])
@login_required
def clear_logs():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM logs")
        conn.commit()
        conn.close()
        flash("Access logs cleared successfully.")
    except Exception as e:
        flash(f"Error clearing logs: {str(e)}")
    return redirect(url_for('show_logs'))

@app.route('/retrain_faces')
@login_required
def retrain_faces():
    os.system("python3 auto_train_faces.py")
    return redirect(url_for('index'))

@app.route('/delete_face', methods=['POST'])
@login_required
def delete_face():
    name = request.form['name']
    file_path = os.path.join("dataset", f"{name}.jpg")
    if os.path.exists(file_path):
        os.remove(file_path)
        os.system("python3 auto_train_faces.py")
        flash(f"Deleted {name}'s face and retrained dataset.")
    else:
        flash("Face not found.")
    return redirect(url_for('index'))

@app.route('/delete_fingerprint', methods=['POST'])
@login_required
def delete_fingerprint():
    try:
        position = int(request.form['position'])
        if f.deleteTemplate(position):
            flash(f"Deleted fingerprint at position {position}")
        else:
            flash("Failed to delete fingerprint.")
    except Exception as e:
        flash(f"Error: {str(e)}")
    return redirect(url_for('index'))

@app.route('/enroll_fingerprint', methods=['POST'])
@login_required
def enroll_fingerprint():
    if f is None:
        flash("Fingerprint sensor not available")
        return redirect(url_for('index'))
    try:
        flash("Place your finger...")
        while not f.readImage():
            pass
        f.convertImage(0x01)
        result = f.searchTemplate()
        if result[0] >= 0:
            flash(f"Fingerprint already exists at {result[0]}")
            return redirect(url_for('index'))
        flash("Remove and place again...")
        time.sleep(2)
        while not f.readImage():
            pass
        f.convertImage(0x02)
        if f.compareCharacteristics() == 0:
            flash("Fingers do not match!")
            return redirect(url_for('index'))
        f.createTemplate()
        pos = f.storeTemplate()
        flash(f"Enrolled fingerprint at {pos}")
    except Exception as e:
        flash(f"Enrollment failed: {str(e)}")
    return redirect(url_for('index'))

@app.route('/upload_face', methods=['GET', 'POST'])
@login_required
def enroll_face():
    if request.method == 'POST':
        name = request.form['name']
        file = request.files['face_image']
        if file and name:
            filename = secure_filename(f"{name}.jpg")
            filepath = os.path.join("dataset", filename)
            file.save(filepath)
            img = Image.open(filepath).convert('RGB')
            img.save(filepath)
            os.system("python3 auto_train_faces.py")
            flash(f"Face for {name} enrolled successfully!")
            return redirect(url_for('index'))
        flash("Invalid submission.")
    return render_template('upload_face.html')

@app.route('/change_pin', methods=['GET', 'POST'])
@login_required
def change_pin():
    if request.method == 'POST':
        old_pin = request.form['old_pin']
        new_pin = request.form['new_pin']
        confirm_pin = request.form['confirm_pin']
        if old_pin != get_stored_pin():
            flash("Old PIN incorrect.")
        elif new_pin != confirm_pin:
            flash("New PINs do not match.")
        else:
            set_new_pin(new_pin)
            flash("PIN changed successfully!")
        return redirect(url_for('change_pin'))
    return render_template('change_pin.html')

@app.route('/clear_alert')
@login_required
def clear_alert():
    clear_alert_flag()
    return redirect(url_for('index'))

@app.route('/status')
@login_required
def system_status():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT user, method, status, timestamp FROM logs ORDER BY timestamp DESC LIMIT 1")
    row = cursor.fetchone()
    cursor.execute("SELECT status, COUNT(*) FROM logs GROUP BY status")
    stats = dict(cursor.fetchall())
    conn.close()
    return jsonify({
        "last_access": {
            "user": row[0] if row else None,
            "method": row[1] if row else None,
            "status": row[2] if row else None,
            "timestamp": row[3] if row else None
        },
        "access_stats": stats
    })

# === Access Logging ===
def log_access(method, user, status):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO logs (method, user, status) VALUES (?, ?, ?)",
                   (method, user, status))
    conn.commit()
    conn.close()

# === Start App ===
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
