import argparse
import os
import json
import time
import numpy as np
import tensorflow as tf
import mediapipe as mp
import cv2
from collections import deque, Counter
import logging
from tts import speak


def resolve_model_paths():
    base_repo = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    model_path = os.path.join(base_repo, "models", "landmark_cnn.h5")
    classes_path = os.path.join(base_repo, "models", "landmark_classes.json")
    return model_path, classes_path


def load_model_and_classes(allow_mock=False):
    model_path, classes_path = resolve_model_paths()
    # Also allow model/classes that live under the `app/models/` folder
    app_model_path = os.path.join(os.path.dirname(__file__), "models", "landmark_cnn.h5")
    app_classes_path = os.path.join(os.path.dirname(__file__), "models", "landmark_classes.json")
    # Load class names if available
    class_names = None
    if os.path.exists(classes_path):
        with open(classes_path, "r", encoding="utf-8") as fh:
            class_names = json.load(fh)

    # If model exists in repo/models, load it. Otherwise check app/models.
    picked_model_path = None
    picked_classes_path = None
    if os.path.exists(model_path):
        picked_model_path = model_path
        picked_classes_path = classes_path
    elif os.path.exists(app_model_path):
        picked_model_path = app_model_path
        # prefer app_classes if present, else repo classes
        picked_classes_path = app_classes_path if os.path.exists(app_classes_path) else classes_path

    if picked_model_path:
        model = tf.keras.models.load_model(picked_model_path)
        if picked_classes_path is None or not os.path.exists(picked_classes_path):
            raise FileNotFoundError(f"Classes file not found: {picked_classes_path}")
        with open(picked_classes_path, "r", encoding="utf-8") as fh:
            class_names = json.load(fh)
        return model, class_names

    # No model file found
    if not allow_mock:
        raise FileNotFoundError(
            f"Model file not found: {model_path}\n\nPlease place your trained model 'landmark_cnn.h5' in the repository 'models' folder, or run with --mock to use a dummy predictor."
        )

    # Create a dummy model for development/testing when model is missing
    if class_names is None:
        # Default fallback classes (A-Z + del, nothing, space)
        class_names = [
            *[chr(ord('A') + i) for i in range(26)],
            "del",
            "nothing",
            "space",
        ]

    class DummyModel:
        def predict(self, arr, verbose=0):
            # Return a uniform-ish probability vector with a slight bias towards a random class
            batch = arr.shape[0]
            n = len(class_names)
            out = np.zeros((batch, n), dtype=float)
            for i in range(batch):
                idx = np.random.randint(0, n)
                vec = np.random.random(n) * 0.2
                vec[idx] += 0.8
                out[i] = vec / vec.sum()
            return out

    model = DummyModel()
    return model, class_names


def init_mediapipe(static_image_mode=False):
    try:
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=1,
            min_detection_confidence=0.3,
            min_tracking_confidence=0.3
        )
        mp_draw = mp.solutions.drawing_utils
        return mp_hands, hands, mp_draw
    except Exception:
        # Mediapipe not available or incompatible in this environment
        return None, None, None


def predict_from_landmarks(model, class_names, hand_landmarks):
    lm_vec = [c for p in hand_landmarks.landmark for c in (p.x, p.y, p.z)]
    preds = model.predict(np.expand_dims(lm_vec, 0), verbose=0)[0]
    conf = float(preds.max())
    letter = class_names[int(preds.argmax())]
    return letter, conf


def run_image_mode(image_path, model, class_names, allow_mock=False):
    mp_hands, hands, mp_draw = init_mediapipe(static_image_mode=True)
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    # If mediapipe is not available, allow mock-mode prediction
    if hands is None:
        # Try to fall back to the image-based ASL recognizer (if available)
        try:
            try:
                from app.recognizer import ASLRecognizer
            except Exception:
                from recognizer import ASLRecognizer
            rec = ASLRecognizer()
            letter, conf = rec.predict(img)
            print(f"(image-fallback) Predicted: {letter} (confidence={conf:.2f})")
            return
        except Exception:
            if not allow_mock:
                raise RuntimeError("MediaPipe not available; install 'mediapipe' or run with --mock")
            # Run a mock/dummy prediction (uses model.predict on a dummy input)
            dummy = np.zeros((1, 63), dtype=float)
            preds = model.predict(dummy)
            idx = int(np.argmax(preds[0]))
            conf = float(preds[0][idx])
            letter = class_names[idx]
            print(f"(mock) Predicted: {letter} (confidence={conf:.2f})")
            return

    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)
    if not results.multi_hand_landmarks:
        print("No hands detected in image")
        return
    hand = results.multi_hand_landmarks[0]
    letter, conf = predict_from_landmarks(model, class_names, hand)
    print(f"Predicted: {letter} (confidence={conf:.2f})")


def run_camera_loop(model, class_names, no_gui=False, camera_index=0, allow_mock=False):
    mp_hands, hands, mp_draw = init_mediapipe(static_image_mode=False)
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera index {camera_index}")

    sentence = ""
    pred_buffer = deque(maxlen=10)
    buffer_vote = 6
    last_added = ""

    try:
        if hands is None and allow_mock:
            # Simple mock loop: print random predictions periodically
            try:
                while True:
                    dummy = np.zeros((1, 63), dtype=float)
                    preds = model.predict(dummy)
                    idx = int(np.argmax(preds[0]))
                    conf = float(preds[0][idx])
                    letter = class_names[idx]
                    print(f"(mock) {letter} ({conf:.2f})", end='\r', flush=True)
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass
            return

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(img_rgb)
            h, w, _ = frame.shape

            if results.multi_hand_landmarks:
                hand = results.multi_hand_landmarks[0]
                letter, conf = predict_from_landmarks(model, class_names, hand)

                if conf > 0.8:
                    pred_buffer.append(letter)
                    vote_letter, vote_count = Counter(pred_buffer).most_common(1)[0]
                    if vote_count >= buffer_vote and vote_letter != last_added:
                        if vote_letter == "space":
                            sentence += " "
                        elif vote_letter == "del":
                            sentence = sentence[:-1]
                        else:
                            sentence += vote_letter
                        last_added = vote_letter
                        pred_buffer.clear()

                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
            else:
                pred_buffer.clear()
                last_added = ""

            if not no_gui:
                cv2.rectangle(frame, (0, h - 60), (w, h), (0, 0, 0), -1)
                cv2.putText(frame, sentence, (10, h - 20), cv2.FONT_HERSHEY_SIMPLEX,
                            1.2, (255, 255, 255), 2)
                cv2.imshow("Sign2Voice: Real-time ASL", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                if key == ord('c'):
                    sentence = ""
                if key == ord('s'):
                    speak(sentence)
            else:
                # Headless mode: print sentence updates every second
                print(sentence, end='\r', flush=True)
                time.sleep(0.05)
    finally:
        cap.release()
        if not no_gui:
            cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', '-i', help='Run prediction on an image and exit')
    parser.add_argument('--no-gui', action='store_true', help='Run without opening windows')
    parser.add_argument('--camera', type=int, default=0, help='Camera index')
    parser.add_argument('--mock', action='store_true', help='Allow running without the real trained model (uses dummy predictor)')
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    model, class_names = load_model_and_classes(allow_mock=args.mock)

    if args.image:
        run_image_mode(args.image, model, class_names, allow_mock=args.mock)
        return

    run_camera_loop(model, class_names, no_gui=args.no_gui, camera_index=args.camera, allow_mock=args.mock)


if __name__ == '__main__':
    main()
