"""
FootScan — STL Morpher
Loads base STL template and deforms it to match foot measurements.
Uses Free-Form Deformation (FFD) via RBF interpolation.
"""
import logging
import os
import numpy as np
import trimesh
from scipy.interpolate import RBFInterpolator

logger = logging.getLogger(__name__)

BASE_STL_DIR = os.environ.get("BASE_STL_DIR", "/app/base_stls")

BASE_TEMPLATES = {
    "flat":    "flat_arch_base.stl",
    "neutral": "neutral_arch_base.stl",
    "high":    "high_arch_base.stl",
}

# Fallback: generate a simple insole mesh if no templates exist
GENERATE_FALLBACK = True


def morph_stl(
    arch_type: str,
    length_mm: float,
    width_mm: float,
    arch_height_mm: float,
    point_cloud: np.ndarray,
) -> trimesh.Trimesh:
    """
    Load base STL for arch type, then deform to match measurements.
    Returns morphed trimesh.Trimesh object.
    """
    mesh = _load_base_mesh(arch_type)
    mesh = _scale_to_measurements(mesh, length_mm, width_mm, arch_height_mm)
    mesh = _apply_point_cloud_deformation(mesh, point_cloud)
    mesh = _smooth_mesh(mesh, iterations=5)
    return mesh


def _load_base_mesh(arch_type: str) -> trimesh.Trimesh:
    template = BASE_TEMPLATES.get(arch_type, BASE_TEMPLATES["neutral"])
    path     = os.path.join(BASE_STL_DIR, template)

    if os.path.exists(path):
        mesh = trimesh.load(path)
        logger.info(f"Loaded base STL: {path}")
        return mesh

    logger.warning(f"Base STL not found at {path} — generating parametric base")
    return _generate_parametric_insole(arch_type)


def _generate_parametric_insole(arch_type: str) -> trimesh.Trimesh:
    """
    Generate a parametric shoe insole mesh.
    Used when base STL library isn't present (dev/test mode).
    """
    # Create an elongated box as a basic insole shape
    box = trimesh.creation.box(extents=[260, 90, 15])

    # Add arch curve by moving vertices
    vertices = box.vertices.copy()
    for i, v in enumerate(vertices):
        # Normalise along length
        t = (v[0] + 130) / 260.0
        arch_curve = {
            "flat":    2.0,
            "neutral": 6.0,
            "high":    12.0,
        }.get(arch_type, 6.0)
        # Lift the midfoot region
        vertices[i, 2] += arch_curve * np.sin(np.pi * t) * (1 - abs(v[1] / 45))

    box.vertices = vertices
    return box


def _scale_to_measurements(
    mesh: trimesh.Trimesh,
    length_mm: float,
    width_mm: float,
    arch_height_mm: float,
) -> trimesh.Trimesh:
    """Scale mesh to actual foot measurements."""
    bounds = mesh.bounding_box.extents
    if bounds[0] == 0 or bounds[1] == 0 or bounds[2] == 0:
        return mesh

    scale = np.array([
        length_mm      / bounds[0],
        width_mm       / bounds[1],
        max(arch_height_mm + 10, 12) / bounds[2],
    ])
    matrix = np.diag([*scale, 1.0])
    mesh.apply_transform(matrix)
    return mesh


def _apply_point_cloud_deformation(
    mesh: trimesh.Trimesh,
    cloud: np.ndarray,
) -> trimesh.Trimesh:
    """
    RBF-based free-form deformation:
    Warp mesh vertices towards foot point cloud shape.
    """
    if len(cloud) < 10:
        return mesh

    try:
        # Sample target points from cloud
        idx     = np.random.choice(len(cloud), min(200, len(cloud)), replace=False)
        targets = cloud[idx]

        # Use RBF to compute displacement field
        source  = mesh.vertices[:, :2]
        rbf     = RBFInterpolator(targets[:, :2], targets[:, 2], kernel="thin_plate_spline", epsilon=1)
        z_disp  = rbf(source)

        new_verts = mesh.vertices.copy()
        new_verts[:, 2] += z_disp * 0.15   # blend 15% towards scan shape
        mesh.vertices   = new_verts
    except Exception as e:
        logger.warning(f"RBF deformation failed (non-fatal): {e}")

    return mesh


def _smooth_mesh(mesh: trimesh.Trimesh, iterations: int = 5) -> trimesh.Trimesh:
    """Laplacian smoothing to remove sharp artefacts."""
    try:
        trimesh.smoothing.filter_laplacian(mesh, iterations=iterations)
    except Exception as e:
        logger.warning(f"Mesh smoothing failed (non-fatal): {e}")
    return mesh