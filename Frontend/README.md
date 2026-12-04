# VoxSense AI – Speech Emotion Recognition System

**Hear the Voice. Understand the Emotion.**

VoxSense AI is an AI-powered Speech Emotion Recognition system that analyzes uploaded audio recordings and predicts the emotional state expressed in speech using a Convolutional Neural Network (CNN).

## Features

- Upload multiple audio files in WAV and MP3 formats.
- Predict emotions from uploaded speech recordings.
- Display predicted emotion and confidence score.
- Support eight emotion categories.
- Maintain uploaded audio files locally.
- Store prediction history using SQLite.
- View dashboard statistics.
- Delete uploaded audio files with confirmation.
- Interactive dashboard with a modern dark-themed interface.

## Emotion Categories

1. Neutral
2. Calm
3. Happy
4. Sad
5. Angry
6. Fearful
7. Disgust
8. Surprised

## Technologies Used

**Machine Learning:** Python, TensorFlow, Keras, Librosa, NumPy, Scikit-learn

**Backend:** Flask, Flask-CORS

**Frontend:** HTML, CSS, JavaScript

**Database:** SQLite

## Project Structure

```text
Speech Recognition/
├── Backend/
│   ├── app.py
│   ├── train_model.py
│   ├── emotion_model.keras
│   ├── label_encoder.pkl
│   ├── requirements.txt
│   └── uploads/
├── Frontend/
│   ├── index.html
│   ├── stle.css
│   └── scrip.js
├── Dataset/
└── README.md
```

## Installation and Execution

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Speech-Recognition
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r Backend/requirements.txt
```

### 4. Start the Flask backend

```bash
cd Backend
python app.py
```

Backend URL: `http://127.0.0.1:5000`

### 5. Start the frontend

Open another terminal:

```bash
cd Frontend
python -m http.server 5500
```

Open the application:

`http://127.0.0.1:5500`

## Model Information

- Model architecture: Convolutional Neural Network (CNN)
- Dataset: RAVDESS
- Audio samples used for training: 1,440
- Training epochs: 30
- Test accuracy: 52.43%

**Note:** Prediction confidence is a model-generated score and should not be interpreted as guaranteed accuracy.

## Storage

Uploaded audio files and prediction records are stored locally on the machine running the Flask backend.

## Future Improvements

- Improve model accuracy.
- Explore advanced deep learning architectures.
- Add real-time emotion recognition.
- Improve audio preprocessing and model evaluation.

## Author

Developed as a Speech Emotion Recognition project.

---

**VoxSense AI – Hear the Voice. Understand the Emotion.**