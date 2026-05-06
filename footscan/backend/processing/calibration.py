"""
FootScan — Camera Calibration
Uses A4 paper or ArUco markers as scale reference.
Returns pixel→mm ratio and camera correction matrix.
"""
import logging
import numpy as np
import cv2

logger = logging.getLogger(__name__)

A4_WIDTH_MM  = 210.0
A4_HEIGHT_MM = 297.0
ARUCO_SIZE_MM = 50.0


def run_calibration(images: dict) -> dict:
    """
    Main calibration entry point.
    images: { angle: local_file_path }
    Returns: { scale_factor_mm_per_px, camera_matrix, dist_coeffs, method }
    """
    top_image_path = images.get("top")
    if not top_image_path:
        raise ValueError("Top-angle image required for calibration.")

    img = cv2.imread(top_image_path)
    if img is None:
        raise ValueError(f"Cannot read image: {top_image_path}")

    # Try ArUco first (more accurate), fall back to A4 detection
    result = _try_aruco_calibration(img)
    if result:
        logger.info(f"Calibration via ArUco: scale={result['scale_factor_mm_per_px']:.4f} mm/px")
        return result

    result = _try_a4_calibration(img)
    if result:
        logger.info(f"Calibration via A4: scale={result['scale_factor_mm_per_px']:.4f} mm/px")
        return result

    # Fallback: assume standard phone distance (rough estimate)
    logger.warning("Calibration reference not detected — using fallback scale estimate")
    h, w = img.shape[:2]
    fallback_scale = A4_WIDTH_MM / (w * 0.6)
    return {
        "scale_factor_mm_per_px": fallback_scale,
        "camera_matrix":          np.eye(3).tolist(),
        "dist_coeffs":            np.zeros(5).tolist(),
        "method":                 "fallback",
        "confidence":             0.3,
    }


def _try_aruco_calibration(img: np.ndarray) -> dict:
    try:
        aruco_dict   = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        aruco_params = cv2.aruco.DetectorParameters()
        detector     = cv2.aruco.ArucoDetector(aruco_dict, aruco_params)
        corners, ids, _ = detector.detectMarkers(img)

        if ids is None or len(ids) == 0:
            return None

        # Use first detected marker
        c = corners[0][0]
        side_px = np.mean([
            np.linalg.norm(c[0] - c[1]),
            np.linalg.norm(c[1] - c[2]),
            np.linalg.norm(c[2] - c[3]),
            np.linalg.norm(c[3] - c[0]),
        ])
        scale = ARUCO_SIZE_MM / side_px
        return {
            "scale_factor_mm_per_px": scale,
            "camera_matrix":          np.eye(3).tolist(),
            "dist_coeffs":            np.zeros(5).tolist(),
            "method":                 "aruco",
            "confidence":             0.95,
        }
    except Exception as e:
        logger.debug(f"ArUco calibration failed: {e}")
        return None


def _try_a4_calibration(img: np.ndarray) -> dict:
    try:
        gray    = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges   = cv2.Canny(blurred, 50, 150)

        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours    = sorted(contours, key=cv2.contourArea, reverse=True)

        for contour in contours[:5]:
            peri    = cv2.arcLength(contour, True)
            approx  = cv2.approxPolyDP(contour, 0.02 * peri, True)

            if len(approx) == 4:
                rect = _order_rect_points(approx.reshape(4, 2).astype(np.float32))
                w_px = np.linalg.norm(rect[0] - rect[1])
                h_px = np.linalg.norm(rect[1] - rect[2])

                aspect = max(w_px, h_px) / min(w_px, h_px)
                a4_aspect = A4_HEIGHT_MM / A4_WIDTH_MM  # ~1.414

                if abs(aspect - a4_aspect) < 0.15:
                    scale_w = A4_WIDTH_MM  / min(w_px, h_px)
                    scale_h = A4_HEIGHT_MM / max(w_px, h_px)
                    scale   = (scale_w + scale_h) / 2
                    return {
                        "scale_factor_mm_per_px": scale,
                        "camera_matrix":          np.eye(3).tolist(),
                        "dist_coeffs":            np.zeros(5).tolist(),
                        "method":                 "a4",
                        "confidence":             0.75,
                    }
        return None
    except Exception as e:
        logger.debug(f"A4 calibration failed: {e}")
        return None


def _order_rect_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype=np.float32)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    rect[1] = pts[np.argmin(d)]
    rect[3] = pts[np.argmax(d)]
    return rect


def check_image_quality(image_path: str) -> dict:
    """
    Blur detection using Laplacian variance.
    Returns { is_sharp, blur_score, passed }
    """
    img  = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return {"is_sharp": False, "blur_score": 0, "passed": False}
    score = cv2.Laplacian(img, cv2.CV_64F).var()
    return {"is_sharp": score > 100, "blur_score": round(score, 2), "passed": score > 100}