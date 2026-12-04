
import os
import sqlite3
import uuid
import numpy as np
import librosa
import tensorflow as tf
import joblib

from pathlib import Path
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "emotion_model.keras"
ENCODER_PATH = BASE_DIR / "label_encoder.pkl"

UPLOAD_FOLDER = BASE_DIR / "uploads"
DATABASE_PATH = BASE_DIR / "predictions.db"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

# --------------------------------------------------
# AUDIO CONFIGURATION
# --------------------------------------------------

SAMPLE_RATE = 22050
N_MFCC = 40
MAX_PAD_LEN = 174

ALLOWED_EXTENSIONS = {".wav", ".mp3"}

# --------------------------------------------------
# LOAD TRAINED MODEL AND ENCODER
# --------------------------------------------------

model = tf.keras.models.load_model(MODEL_PATH)
encoder = joblib.load(ENCODER_PATH)

print("Emotion Recognition Model Loaded Successfully!")


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS audio_files (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            format TEXT NOT NULL,
            status TEXT NOT NULL,
            upload_date TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id TEXT,
            filename TEXT NOT NULL,
            emotion TEXT NOT NULL,
            confidence REAL NOT NULL,
            date TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()

    print("Database Initialized Successfully!")


init_db()


# --------------------------------------------------
# FEATURE EXTRACTION
# --------------------------------------------------

def extract_features(file_path):

    audio, sr = librosa.load(
        str(file_path),
        sr=SAMPLE_RATE,
        duration=3.5,
        offset=0.0
    )

    mfcc = librosa.feature.mfcc(
        y=audio,
        sr=sr,
        n_mfcc=N_MFCC
    )

    if mfcc.shape[1] < MAX_PAD_LEN:
        pad_width = MAX_PAD_LEN - mfcc.shape[1]

        mfcc = np.pad(
            mfcc,
            pad_width=((0, 0), (0, pad_width)),
            mode="constant"
        )
    else:
        mfcc = mfcc[:, :MAX_PAD_LEN]

    return mfcc


# --------------------------------------------------
# PREDICTION FUNCTION
# --------------------------------------------------

def predict_audio(file_path):

    features = extract_features(file_path)

    features = features[np.newaxis, ..., np.newaxis]

    predictions = model.predict(features, verbose=0)

    predicted_index = np.argmax(predictions[0])

    emotion = encoder.inverse_transform(
        [predicted_index]
    )[0]

    confidence = float(
        predictions[0][predicted_index] * 100
    )

    return emotion, round(confidence, 2)


# --------------------------------------------------
# HOME AND HEALTH ROUTES
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Speech Emotion Recognition API is running!",
        "status": "success"
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "project": "Speech Emotion Recognition"
    })


# --------------------------------------------------
# UPLOAD MULTIPLE AUDIO FILES
# --------------------------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_files():

    audio_files = request.files.getlist("audio")

    if not audio_files:
        return jsonify({
            "message": "No audio files selected"
        }), 400

    uploaded_count = 0
    errors = []

    connection = get_db_connection()

    try:
        for audio_file in audio_files:

            if not audio_file.filename:
                continue

            original_name = secure_filename(audio_file.filename)
            extension = Path(original_name).suffix.lower()

            if extension not in ALLOWED_EXTENSIONS:
                errors.append(
                    f"{original_name}: Only WAV and MP3 files are allowed"
                )
                continue

            file_id = str(uuid.uuid4())
            stored_name = file_id + extension

            save_path = UPLOAD_FOLDER / stored_name

            audio_file.save(save_path)

            connection.execute("""
                INSERT INTO audio_files
                (id, filename, stored_name, format, status, upload_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                file_id,
                original_name,
                stored_name,
                extension.replace(".", ""),
                "Uploaded",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            uploaded_count += 1

        connection.commit()

    except Exception as error:
        connection.rollback()
        return jsonify({
            "message": str(error)
        }), 500

    finally:
        connection.close()

    if uploaded_count == 0:
        return jsonify({
            "message": "No valid files were uploaded.",
            "errors": errors
        }), 400

    return jsonify({
        "message": f"{uploaded_count} file(s) uploaded successfully!",
        "uploaded_count": uploaded_count,
        "errors": errors
    })


# --------------------------------------------------
# GET ALL UPLOADED FILES
# --------------------------------------------------

@app.route("/api/files", methods=["GET"])
def get_files():

    connection = get_db_connection()

    rows = connection.execute("""
        SELECT id, filename, format, status, upload_date
        FROM audio_files
        ORDER BY upload_date DESC
    """).fetchall()

    connection.close()

    files = [dict(row) for row in rows]

    return jsonify({
        "files": files
    })


# --------------------------------------------------
# DELETE AN UPLOADED FILE
# --------------------------------------------------

@app.route("/api/files/<file_id>", methods=["DELETE"])
def delete_file(file_id):

    connection = get_db_connection()

    row = connection.execute("""
        SELECT stored_name
        FROM audio_files
        WHERE id = ?
    """, (file_id,)).fetchone()

    if row is None:
        connection.close()
        return jsonify({
            "message": "File not found"
        }), 404

    file_path = UPLOAD_FOLDER / row["stored_name"]

    try:
        if file_path.exists():
            file_path.unlink()

        connection.execute("""
            DELETE FROM audio_files
            WHERE id = ?
        """, (file_id,))

        connection.commit()

    except Exception as error:
        connection.rollback()
        connection.close()

        return jsonify({
            "message": str(error)
        }), 500

    connection.close()

    return jsonify({
        "message": "File deleted successfully",
        "status": "success"
    })


# --------------------------------------------------
# PREDICT EMOTION FROM SAVED FILE
# --------------------------------------------------

@app.route("/api/predict/<file_id>", methods=["POST"])
def predict_saved_file(file_id):

    connection = get_db_connection()

    row = connection.execute("""
        SELECT filename, stored_name
        FROM audio_files
        WHERE id = ?
    """, (file_id,)).fetchone()

    if row is None:
        connection.close()
        return jsonify({
            "message": "Uploaded file not found"
        }), 404

    filename = row["filename"]
    file_path = UPLOAD_FOLDER / row["stored_name"]

    if not file_path.exists():
        connection.close()
        return jsonify({
            "message": "Audio file is missing from storage"
        }), 404

    try:
        emotion, confidence = predict_audio(file_path)

        current_date = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        connection.execute("""
            INSERT INTO predictions
            (file_id, filename, emotion, confidence, date)
            VALUES (?, ?, ?, ?, ?)
        """, (
            file_id,
            filename,
            emotion,
            confidence,
            current_date
        ))

        connection.execute("""
            UPDATE audio_files
            SET status = ?
            WHERE id = ?
        """, ("Analyzed", file_id))

        connection.commit()

        return jsonify({
            "filename": filename,
            "emotion": emotion,
            "confidence": confidence,
            "status": "success"
        })

    except Exception as error:
        connection.rollback()

        return jsonify({
            "message": str(error),
            "status": "failed"
        }), 500

    finally:
        connection.close()


# --------------------------------------------------
# GET PREDICTION HISTORY
# --------------------------------------------------

@app.route("/api/history", methods=["GET"])
def get_history():

    connection = get_db_connection()

    rows = connection.execute("""
        SELECT filename, emotion, confidence, date
        FROM predictions
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    history = [dict(row) for row in rows]

    return jsonify({
        "history": history
    })


# --------------------------------------------------
# DASHBOARD STATISTICS
# --------------------------------------------------

@app.route("/api/stats", methods=["GET"])
def get_stats():

    connection = get_db_connection()

    total_uploads = connection.execute("""
        SELECT COUNT(*) FROM audio_files
    """).fetchone()[0]

    completed_analyses = connection.execute("""
        SELECT COUNT(*) FROM predictions
    """).fetchone()[0]

    connection.close()

    return jsonify({
        "total_uploads": total_uploads,
        "completed_analyses": completed_analyses
    })


# --------------------------------------------------
# ORIGINAL DIRECT PREDICTION API
# --------------------------------------------------

@app.route("/api/predict", methods=["POST"])
def predict():

    if "audio" not in request.files:
        return jsonify({
            "error": "No audio file uploaded"
        }), 400

    audio_file = request.files["audio"]

    if not audio_file.filename:
        return jsonify({
            "error": "No selected file"
        }), 400

    extension = Path(
        secure_filename(audio_file.filename)
    ).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "error": "Only WAV and MP3 files are allowed"
        }), 400

    temp_path = UPLOAD_FOLDER / (
        "temp_" + str(uuid.uuid4()) + extension
    )

    try:
        audio_file.save(temp_path)

        emotion, confidence = predict_audio(temp_path)

        return jsonify({
            "emotion": emotion,
            "confidence": confidence,
            "status": "success"
        })

    except Exception as error:
        return jsonify({
            "error": str(error),
            "status": "failed"
        }), 500

    finally:
        if temp_path.exists():
            os.remove(temp_path)


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "message": "File is too large. Maximum request size is 100 MB."
    }), 413


# --------------------------------------------------
# RUN FLASK SERVER
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, port=5000)
