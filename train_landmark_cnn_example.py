
import os
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split


def load_data(path: str):
    data = np.load(path, allow_pickle=True)
    X, y, classes = data["X"], data["y"], list(data["classes"])
    return X, y, classes


def build_model(num_classes: int):
    model = models.Sequential(
        [
            layers.Reshape((21, 3), input_shape=(63,)),
            layers.Conv1D(64, 3, activation="relu"),
            layers.Conv1D(128, 3, activation="relu"),
            layers.Flatten(),
            layers.Dense(256, activation="relu"),
            layers.Dropout(0.3),
            layers.Dense(num_classes, activation="softmax"),
        ]
    )
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main():
    # Paths
    project_root = os.path.dirname(os.path.abspath(__file__))
    npz_path = os.path.join(project_root, "data", "processed", "landmarks_train.npz")
    out_dir = os.path.join(project_root, "app", "models")
    os.makedirs(out_dir, exist_ok=True)

    print(f"Loading landmark data from: {npz_path}")
    X, y, classes = load_data(npz_path)

    print(f"Total samples: {len(X)}, classes: {len(classes)}")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, stratify=y, random_state=42
    )
    print(f"Train: {len(X_train)}, Test: {len(X_test)}")

    model = build_model(num_classes=len(classes))
    model.summary()

    print("Starting training...")
    history = model.fit(
        X_train,
        y_train,
        epochs=20,
        batch_size=128,
        validation_split=0.1,
        verbose=2,
    )

    print("Evaluating on test set...")
    test_loss, test_acc = model.evaluate(X_test, y_test, verbose=0)
    print(f"Test accuracy: {test_acc:.4f}")

    model_path = os.path.join(out_dir, "landmark_cnn.h5")
    classes_path = os.path.join(out_dir, "landmark_classes.json")

    print(f"Saving model to: {model_path}")
    model.save(model_path)

    print(f"Saving class names to: {classes_path}")
    with open(classes_path, "w", encoding="utf-8") as f:
        json.dump(classes, f, ensure_ascii=False, indent=2)

    print("Training complete. Model artifacts saved.")


if __name__ == "__main__":
    main()


