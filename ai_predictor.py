
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image, UnidentifiedImageError
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


# Project paths
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"


# Available crop models
CROP_CONFIG = {
    "maize": {
        "model": "maize_disease_model.keras",
        "classes": "maize_class_names.json",
    },
    "wheat": {
        "model": "wheat_disease_model.keras",
        "classes": "wheat_class_names.json",
    },
    "groundnut": {
        "model": "groundnut_disease_model.keras",
        "classes": "groundnut_class_names.json",
    },
}


# Human-readable disease names
DISPLAY_NAMES = {
    "maize__blight": "Maize Blight",
    "maize__common_rust": "Maize Common Rust",
    "maize__gray_leaf_spot": "Maize Gray Leaf Spot",
    "maize__healthy": "Healthy Maize Leaf",

    "wheat__healthy": "Healthy Wheat Leaf",
    "wheat__septoria": "Wheat Septoria",
    "wheat__stripe_rust": "Wheat Stripe Rust",

    "groundnut__groundnut__alternaria__leafspot":
        "Groundnut Alternaria Leaf Spot",

    "groundnut__groundnut__early__late__leafspot":
        "Groundnut Early/Late Leaf Spot",

    "groundnut__groundnut__healthy":
        "Healthy Groundnut Leaf",

    "groundnut__groundnut__rosette":
        "Groundnut Rosette",

    "groundnut__groundnut__rust":
        "Groundnut Rust",
}


# Load only one model at a time to save RAM
_loaded_crop = None
_loaded_model = None
_loaded_labels = None


def load_crop_model(crop):

    global _loaded_crop, _loaded_model, _loaded_labels

    crop = crop.lower().strip()

    if crop not in CROP_CONFIG:
        raise ValueError("Please select a valid crop.")

    # Reuse model if already loaded
    if _loaded_crop == crop and _loaded_model is not None:
        return _loaded_model, _loaded_labels

    config = CROP_CONFIG[crop]

    model_path = MODEL_DIR / config["model"]
    labels_path = MODEL_DIR / config["classes"]

    if not model_path.is_file() or not labels_path.is_file():
        raise FileNotFoundError(
            f"Model files for {crop} were not found in the models folder."
        )

    # Load class names
    labels = json.loads(
        labels_path.read_text(encoding="utf-8")
    )

    # Load trained TensorFlow model
    model = tf.keras.models.load_model(
        model_path,
        custom_objects={
            "preprocess_input": preprocess_input
        },
        compile=False,
    )

    _loaded_crop = crop
    _loaded_model = model
    _loaded_labels = labels

    return model, labels


def predict_disease(image_file, crop):

    # Load selected crop model
    model, labels = load_crop_model(crop)

    try:
        # Open and verify image
        image = Image.open(image_file)
        image.verify()

        # Reopen image and convert to RGB
        image = Image.open(image_file).convert("RGB")

        # Resize image to model input size
        image = image.resize((224, 224))

    except (UnidentifiedImageError, OSError, ValueError):
        raise ValueError(
            "The uploaded file is not a valid image."
        )

    # Convert image into NumPy array
    image_array = np.asarray(
        image,
        dtype=np.float32
    )

    # Add batch dimension
    image_array = np.expand_dims(
        image_array,
        axis=0
    )

    # Generate prediction
    predictions = model.predict(
        image_array,
        verbose=0
    )[0]

    if len(predictions) != len(labels):
        raise ValueError(
            "Model labels do not match the prediction output."
        )

    # Get highest probability class
    predicted_index = int(np.argmax(predictions))

    predicted_class = labels[predicted_index]

    confidence = float(
        predictions[predicted_index]
    ) * 100

    # Return prediction result
    return {
        "crop": crop.capitalize(),

        "class_name": predicted_class,

        "disease": DISPLAY_NAMES.get(
            predicted_class,
            predicted_class.replace("_", " ").title()
        ),

        "confidence": round(confidence, 2),

        "status": (
            "Healthy"
            if "healthy" in predicted_class.lower()
            else "Disease Detected"
        ),

        "warning": (
            "AI prediction is an estimate, not a confirmed diagnosis. "
            "Please verify with an agricultural expert."
        ),
    }
