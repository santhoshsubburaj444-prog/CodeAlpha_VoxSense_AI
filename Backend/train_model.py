
import os
import numpy as np
import librosa
import tensorflow as tf
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from tensorflow.keras import layers, models
from tensorflow.keras.utils import to_categorical

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = BASE_DIR / "Dataset" / "RAVDESS"
MODEL_PATH = Path(__file__).resolve().parent / "emotion_model.keras"
ENCODER_PATH = Path(__file__).resolve().parent / "label_encoder.pkl"

# Configuration
SAMPLE_RATE = 22050
N_MFCC = 40
MAX_PAD_LEN = 174

# RAVDESS emotion labels
EMOTIONS = {
    "01": "neutral",
    "02": "calm",
    "03": "happy",
    "04": "sad",
    "05": "angry",
    "06": "fearful",
    "07": "disgust",
    "08": "surprised"
}


def extract_features(file_path):
    audio, sr = librosa.load(
        file_path,
        sr=SAMPLE_RATE,
        duration=3.5,
        offset=0.0
    )

    mfcc = librosa.feature.mfcc(
        y=audio,
        sr=sr,
        n_mfcc=N_MFCC
    )

    # Make all MFCC arrays the same length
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


def load_dataset():
    features = []
    labels = []

    audio_files = list(DATASET_PATH.rglob("*.wav"))

    print("Total audio files found:", len(audio_files))

    for index, file_path in enumerate(audio_files):

        try:
            parts = file_path.stem.split("-")

            if len(parts) != 7:
                continue

            emotion_code = parts[2]

            if emotion_code not in EMOTIONS:
                continue

            mfcc = extract_features(str(file_path))

            features.append(mfcc)
            labels.append(EMOTIONS[emotion_code])

            if (index + 1) % 100 == 0:
                print(f"Processed {index + 1}/{len(audio_files)} files")

        except Exception as error:
            print("Error processing:", file_path.name, error)

    return np.array(features), np.array(labels)


def build_model(input_shape, num_classes):

    model = models.Sequential([
        layers.Input(shape=input_shape),

        layers.Conv2D(32, (3, 3), activation="relu", padding="same"),
        layers.MaxPooling2D((2, 2)),

        layers.Conv2D(64, (3, 3), activation="relu", padding="same"),
        layers.MaxPooling2D((2, 2)),

        layers.Conv2D(128, (3, 3), activation="relu", padding="same"),
        layers.MaxPooling2D((2, 2)),

        layers.Flatten(),

        layers.Dense(128, activation="relu"),
        layers.Dropout(0.3),

        layers.Dense(num_classes, activation="softmax")
    ])

    model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )

    return model


if __name__ == "__main__":

    print("\nLoading RAVDESS dataset...")

    X, y = load_dataset()

    if len(X) == 0:
        raise ValueError(
            "No audio files were processed. Check the dataset folder."
        )

    print("\nFeature extraction completed!")
    print("Feature shape:", X.shape)
    print("Number of samples:", len(y))

    # Encode emotion labels
    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)

    y_categorical = to_categorical(y_encoded)

    # Add channel dimension
    X = X[..., np.newaxis]

    # Split training and testing data
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y_categorical,
        test_size=0.2,
        random_state=42,
        stratify=y_encoded
    )

    print("\nTraining samples:", len(X_train))
    print("Testing samples:", len(X_test))

    # Build CNN
    model = build_model(
        input_shape=X_train.shape[1:],
        num_classes=len(encoder.classes_)
    )

    model.summary()

    # Train CNN
    print("\nStarting CNN training...")

    model.fit(
        X_train,
        y_train,
        epochs=30,
        batch_size=32,
        validation_split=0.2,
        verbose=1
    )

    # Evaluate model
    loss, accuracy = model.evaluate(X_test, y_test)

    print("\nTest Accuracy:", round(accuracy * 100, 2), "%")

    # Save trained model and label encoder
    model.save(MODEL_PATH)
    joblib.dump(encoder, ENCODER_PATH)

    print("\nModel saved successfully!")
    print("Model location:", MODEL_PATH)
    print("Encoder location:", ENCODER_PATH)
