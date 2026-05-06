"""
FootScan — Point Cloud Builder
Combines multiple angle images into a 3D point cloud using PCA alignment.
"""
import logging
import numpy as np
import cv2

logger = logging.getLogger(__name__)


def build_point_cloud(images: dict, calibration: dict) -> np.ndarray:
    """
    Extract foot contour from each angle and build a point cloud.
    Returns Nx3 numpy array of 3D points in mm.
    """
    scale = calibration["scale_factor_mm_per_px"]
    all_points = []

    for angle, path in images.items():
        try:
            pts = _extract_contour_points(path, angle, scale)
            if pts is not None and len(pts) > 0:
                all_points.append(pts)
        except Exception as e:
            logger.warning(f"Failed to process angle {angle}: {e}")

    if not all_points:
        raise ValueError("No contour points extracted from any image.")

    cloud = np.vstack(all_points)
    cloud = _pca_align(cloud)
    cloud = _remove_outliers(cloud)

    logger.info(f"Point cloud: {len(cloud)} points")
    return cloud


def _extract_contour_points(path: str, angle: str, scale: float) -> np.ndarray:
    img  = cv2.imread(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    _, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    largest = max(contours, key=cv2.contourArea)
    pts_2d  = largest.reshape(-1, 2).astype(np.float32) * scale  # px → mm

    # Assign Z based on angle
    z_map = {
        "top":      0.0,
        "left":    -30.0,
        "right":    30.0,
        "heel":     0.0,
        "toe":      0.0,
        "angle_45": 15.0,
        "sole":    -5.0,
    }
    z = z_map.get(angle, 0.0)
    pts_3d = np.column_stack([pts_2d, np.full(len(pts_2d), z)])
    return pts_3d


def _pca_align(cloud: np.ndarray) -> np.ndarray:
    """
    PCA alignment — rotate point cloud so primary axis aligns with X.
    Ensures consistent orientation regardless of how user placed foot.
    """
    centre = cloud.mean(axis=0)
    centred = cloud - centre

    _, _, Vt = np.linalg.svd(centred, full_matrices=False)
    aligned = centred @ Vt.T

    # Ensure foot points in positive X direction
    if aligned[:, 0].mean() < 0:
        aligned[:, 0] *= -1

    return aligned


def _remove_outliers(cloud: np.ndarray, z_thresh: float = 3.0) -> np.ndarray:
    """Remove statistical outliers using z-score."""
    mean = cloud.mean(axis=0)
    std  = cloud.std(axis=0)
    std[std == 0] = 1  # prevent division by zero
    z_scores = np.abs((cloud - mean) / std)
    mask = (z_scores < z_thresh).all(axis=1)
    return cloud[mask]


def extract_foot_measurements(cloud: np.ndarray, scale: float) -> dict:
    """
    Extract key measurements from point cloud.
    Returns measurements in mm.
    """
    length = cloud[:, 0].max() - cloud[:, 0].min()
    width  = cloud[:, 1].max() - cloud[:, 1].min()
    height = cloud[:, 2].max() - cloud[:, 2].min()

    return {
        "length_mm": round(length, 1),
        "width_mm":  round(width,  1),
        "height_mm": round(height, 1),
    }