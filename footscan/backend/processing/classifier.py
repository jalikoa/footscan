"""
FootScan — Arch Type Classifier
TensorFlow model classifies foot arch type (flat/neutral/high)
and derives key measurements from point cloud.
"""
import logging
import os
import numpy as np

logger = logging.getLogger(__name__)

MODEL_PATH = os.environ.get("ARCH_CLASSIFIER_PATH", "/app/ml_models/arch_classifier.h5")

_model = None


def _load_model():
    global _model
    if _model is not None:
        return _model
    try:
        import tensorflow as tf
        if os.path.exists(MODEL_PATH):
            _model = tf.keras.models.load_model(MODEL_PATH)
            logger.info("Arch classifier model loaded.")
        else:
            logger.warning(f"No model at {MODEL_PATH} — using rule-based fallback.")
            _model = None
    except Exception as e:
        logger.error(f"Failed to load arch classifier: {e}")
        _model = None
    return _model


def classify_arch(cloud: np.ndarray, scale_factor: float) -> dict:
    """
    Classify arch type and extract measurements from point cloud.
    Returns dict with: arch_type, length_mm, width_mm, arch_height_mm,
                       confidence, shoe_size, pca_data
    """
    from processing.point_cloud import extract_foot_measurements

    measurements = extract_foot_measurements(cloud, scale_factor)
    length_mm    = measurements["length_mm"]
    width_mm     = measurements["width_mm"]
    arch_height_mm = measurements.get("height_mm", 0) * 0.4  # approximate

    model = _load_model()
    if model:
        arch_type, confidence = _tf_classify(model, cloud, length_mm, width_mm, arch_height_mm)
    else:
        arch_type, confidence = _rule_based_classify(arch_height_mm, width_mm, length_mm)

    shoe_size = _length_to_eu_size(length_mm)

    # Compress PCA data for storage (downsample cloud)
    pca_sample = cloud[::10].tolist()[:500]  # max 500 points

    return {
        "arch_type":      arch_type,
        "length_mm":      length_mm,
        "width_mm":       width_mm,
        "arch_height_mm": round(arch_height_mm, 1),
        "confidence":     confidence,
        "shoe_size":      shoe_size,
        "pca_data":       {"cloud_sample": pca_sample, "scale": scale_factor},
    }


def _tf_classify(model, cloud: np.ndarray, length: float, width: float, height: float):
    try:
        # Normalise inputs
        features = np.array([[
            length / 340.0,
            width  / 160.0,
            height / 80.0,
            width  / length,   # width/length ratio
        ]], dtype=np.float32)

        probs  = model.predict(features, verbose=0)[0]
        labels = ["flat", "neutral", "high"]
        idx    = int(np.argmax(probs))
        return labels[idx], float(probs[idx])
    except Exception as e:
        logger.error(f"TF inference failed: {e}")
        return _rule_based_classify(height, width, length)


def _rule_based_classify(arch_height: float, width: float, length: float):
    """
    Rule-based fallback:
    Flat arch:    arch_height < 15mm or width/length > 0.42
    High arch:    arch_height > 35mm or width/length < 0.35
    Neutral:      everything in between
    """
    ratio = width / length if length > 0 else 0.38

    if arch_height < 15 or ratio > 0.42:
        return "flat",    0.70
    elif arch_height > 35 or ratio < 0.35:
        return "high",    0.70
    else:
        return "neutral", 0.75


def _length_to_eu_size(length_mm: float) -> str:
    sizes = [
        (215, "35"), (222, "36"), (228, "37"), (235, "38"),
        (242, "39"), (248, "40"), (255, "41"), (262, "42"),
        (268, "43"), (275, "44"), (282, "45"), (290, "46"),
        (298, "47"),
    ]
    for threshold, size in sizes:
        if length_mm < threshold:
            return size
    return "48+"