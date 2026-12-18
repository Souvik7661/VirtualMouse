"""
ml_trainer.py — Module D: Adaptive ML Gesture Training System

Allows users to record custom gesture samples and train a
scikit-learn classifier on top of MediaPipe landmarks.
Trained model is saved to disk and hot-loaded by the gesture detector.
"""

import os
import csv
import time
import threading
import numpy as np
import joblib
from typing import List, Tuple, Optional, Callable
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score

import utils.config as cfg


class MLTrainer:
    """
    Records gesture samples, trains a RandomForest classifier,
    and saves the model + label encoder to disk.

    Workflow:
        trainer = MLTrainer()
        trainer.start_recording("thumbs_up")
        # ... collect frames ...
        trainer.stop_recording()
        trainer.train(callback=my_progress_fn)
        trainer.save_model()
    """

    def __init__(self, event_callback: Optional[Callable[[dict], None]] = None):
        self._callback = event_callback
        self._recording = False
        self._current_label: str = ""
        self._buffer: List[List[float]] = []

        # Dataset: list of (label, feature_vector)
        self._dataset: List[Tuple[str, List[float]]] = []
        self._load_dataset()

        # Model
        self._model: Optional[RandomForestClassifier] = None
        self._encoder = LabelEncoder()
        self._load_model()

        self.last_accuracy: float = 0.0
        self.class_counts: dict = {}
        self._update_class_counts()

    # ── Dataset I/O ───────────────────────────────────────────────────────────

    def _load_dataset(self):
        path = cfg.ML_DATASET_PATH
        if not os.path.exists(path):
            return
        with open(path, "r", newline="") as f:
            reader = csv.reader(f)
            next(reader, None)   # skip header
            for row in reader:
                if len(row) < 2:
                    continue
                label = row[0]
                features = [float(v) for v in row[1:]]
                self._dataset.append((label, features))
        self._emit({"type": "ml_status", "message": f"Loaded {len(self._dataset)} samples."})

    def _save_dataset(self):
        os.makedirs(os.path.dirname(cfg.ML_DATASET_PATH), exist_ok=True)
        with open(cfg.ML_DATASET_PATH, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["label"] + [f"f{i}" for i in range(63)])  # 21 lm × 3
            for label, features in self._dataset:
                writer.writerow([label] + features)

    # ── Model I/O ─────────────────────────────────────────────────────────────

    def _load_model(self):
        path = cfg.ML_MODEL_PATH
        enc_path = path.replace(".pkl", "_encoder.pkl")
        if os.path.exists(path) and os.path.exists(enc_path):
            self._model = joblib.load(path)
            self._encoder = joblib.load(enc_path)
            self._emit({"type": "ml_status", "message": "Model loaded from disk."})

    def save_model(self):
        os.makedirs(cfg.MODELS_DIR, exist_ok=True)
        joblib.dump(self._model, cfg.ML_MODEL_PATH)
        joblib.dump(self._encoder, cfg.ML_MODEL_PATH.replace(".pkl", "_encoder.pkl"))
        self._emit({"type": "ml_status", "message": "Model saved."})

    # ── Feature Engineering ───────────────────────────────────────────────────

    @staticmethod
    def landmarks_to_features(
        landmarks: List[Tuple[float, float, float]]
    ) -> List[float]:
        """
        Flatten 21 landmarks × 3 coords into a 63-dim feature vector.
        Normalise relative to wrist (landmark 0) for translation invariance.
        """
        if len(landmarks) < 21:
            return [0.0] * 63
        wrist = landmarks[0]
        features = []
        for lm in landmarks:
            features.extend([
                lm[0] - wrist[0],
                lm[1] - wrist[1],
                lm[2] - wrist[2],
            ])
        return features

    # ── Recording ─────────────────────────────────────────────────────────────

    def start_recording(self, label: str):
        """Begin capturing samples for the given gesture label."""
        self._current_label = label
        self._buffer = []
        self._recording = True
        self._emit({"type": "ml_recording", "label": label, "recording": True})

    def stop_recording(self):
        """Stop recording and commit buffered samples to the dataset."""
        self._recording = False
        n = len(self._buffer)
        for feats in self._buffer:
            self._dataset.append((self._current_label, feats))
        self._save_dataset()
        self._update_class_counts()
        self._emit({
            "type": "ml_recording",
            "label": self._current_label,
            "recording": False,
            "samples_added": n,
        })

    def feed_landmarks(self, landmarks: List[Tuple[float, float, float]]):
        """
        Call this every frame while recording is active.
        Throttled to ~10 samples/sec.
        """
        if not self._recording:
            return
        feats = self.landmarks_to_features(landmarks)
        self._buffer.append(feats)

    # ── Training ──────────────────────────────────────────────────────────────

    def train(self, callback: Optional[Callable[[dict], None]] = None):
        """
        Train the classifier in a background thread.
        Progress events are emitted via callback and internal _emit.
        """
        if len(self._dataset) < cfg.ML_MIN_SAMPLES:
            msg = f"Need at least {cfg.ML_MIN_SAMPLES} samples. Have {len(self._dataset)}."
            self._emit({"type": "ml_error", "message": msg})
            return

        def _train_thread():
            self._emit({"type": "ml_training", "progress": 0, "status": "started"})
            labels = [d[0] for d in self._dataset]
            features = [d[1] for d in self._dataset]

            X = np.array(features)
            y = self._encoder.fit_transform(labels)

            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=cfg.ML_TEST_SPLIT, random_state=42, stratify=y
            )

            self._emit({"type": "ml_training", "progress": 30, "status": "fitting"})
            clf = RandomForestClassifier(
                n_estimators=100,
                max_depth=15,
                random_state=42,
                n_jobs=-1,
            )
            clf.fit(X_train, y_train)

            self._emit({"type": "ml_training", "progress": 80, "status": "evaluating"})
            preds = clf.predict(X_test)
            acc = accuracy_score(y_test, preds)
            self.last_accuracy = float(acc)
            self._model = clf

            self._emit({
                "type": "ml_training",
                "progress": 100,
                "status": "done",
                "accuracy": round(acc * 100, 2),
                "samples": len(self._dataset),
                "classes": list(self._encoder.classes_),
            })
            self.save_model()

        threading.Thread(target=_train_thread, daemon=True).start()

    # ── Prediction ────────────────────────────────────────────────────────────

    def predict(
        self, landmarks: List[Tuple[float, float, float]]
    ) -> Optional[Tuple[str, float]]:
        """
        Predict gesture label + confidence for given landmarks.
        Returns (label, confidence) or None if model not trained.
        """
        if self._model is None:
            return None
        feats = self.landmarks_to_features(landmarks)
        X = np.array([feats])
        idx = self._model.predict(X)[0]
        prob = self._model.predict_proba(X)[0][idx]
        label = self._encoder.inverse_transform([idx])[0]
        return label, float(prob)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _update_class_counts(self):
        counts: dict = {}
        for label, _ in self._dataset:
            counts[label] = counts.get(label, 0) + 1
        self.class_counts = counts

    def _emit(self, data: dict):
        if self._callback:
            try:
                self._callback(data)
            except Exception:
                pass

    def get_status(self) -> dict:
        return {
            "dataset_size": len(self._dataset),
            "class_counts": self.class_counts,
            "model_trained": self._model is not None,
            "last_accuracy": self.last_accuracy,
            "recording": self._recording,
            "current_label": self._current_label,
        }
