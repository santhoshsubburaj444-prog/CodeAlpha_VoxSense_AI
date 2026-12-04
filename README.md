# VoxSense AI 🎙️
### Hear the Voice. Understand the Emotion.

VoxSense AI is an AI-powered Speech Emotion Recognition system that analyzes audio recordings and predicts emotions expressed through speech using a Convolutional Neural Network (CNN).

## Features
- Upload MP3 and WAV audio files.
- Predict emotions from speech recordings.
- Display emotion and confidence score.
- Support eight emotion categories.
- Store uploaded audio locally.
- Maintain prediction history using SQLite.
- Dashboard statistics.
- Custom upload and delete confirmation popups.

## Emotion Categories
1. Neutral
2. Calm
3. Happy
4. Sad
5. Angry
6. Fearful
7. Disgust
8. Surprised

## Technologies
- Python
- TensorFlow and Keras
- Librosa
- Flask
- HTML, CSS and JavaScript
- SQLite

## Model Information
- Dataset: RAVDESS
- Audio samples: 1,440
- Architecture: CNN
- Training epochs: 30
- Test accuracy: 52.43%

Note: Confidence scores are model-generated estimates and do not guarantee prediction accuracy.

## Installation

Clone the repository:

    git clone YOUR_GITHUB_REPOSITORY_URL

Install dependencies:

    python -m venv venv
    venv\Scripts\activate
    pip install -r Backend/requirements.txt

Run the backend:

    cd Backend
    python app.py

Run the frontend in another terminal:

    cd Frontend
    python -m http.server 5500

Open http://127.0.0.1:5500

## Project Structure

    Speech Recognition/
    ├── Backend/
    ├── Frontend/
    ├── README.md
    └── .gitignore

## Future Improvements
- Improve model accuracy.
- Explore advanced deep learning architectures.
- Implement real-time emotion recognition.
- Improve audio preprocessing.

## Author
Developed as a Speech Emotion Recognition project.

**VoxSense AI – Hear the Voice. Understand the Emotion.**