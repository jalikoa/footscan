"""
FootScan — Mesh Validator
Validates STL mesh for manufacturing tolerances.
"""
import logging
import trimesh

logger = logging.getLogger(__name__)

MIN_WALL_THICKNESS_MM = 1.5
MIN_VERTEX_COUNT      = 100
MAX_VERTEX_COUNT      = 500_000


def validate_mesh(mesh: trimesh.Trimesh) -> dict:
    errors  = []
    warnings = []

    # 1. Watertight (manifold) check — required for manufacturing
    if not mesh.is_watertight:
        errors.append("Mesh is not watertight (has holes). Cannot manufacture.")

    # 2. Volume check
    if mesh.volume < 1000:   # < 1cm³
        errors.append(f"Mesh volume too small: {mesh.volume:.1f} mm³")

    # 3. Vertex count
    vcount = len(mesh.vertices)
    if vcount < MIN_VERTEX_COUNT:
        errors.append(f"Too few vertices: {vcount} (min {MIN_VERTEX_COUNT})")
    if vcount > MAX_VERTEX_COUNT:
        warnings.append(f"High vertex count ({vcount}) — consider decimation")

    # 4. Degenerate faces
    degen = (~mesh.nondegenerate_faces()).sum()
    if degen > 0:
        errors.append(f"{degen} degenerate faces found")

    # 5. Bounding box sanity (foot must be between 150-340mm)
    extents = mesh.bounding_box.extents
    if extents[0] < 150 or extents[0] > 340:
        errors.append(f"Foot length out of range: {extents[0]:.1f}mm (expected 150-340mm)")

    is_valid = len(errors) == 0

    if is_valid:
        logger.info(f"Mesh validation passed: {vcount} vertices, volume={mesh.volume:.0f}mm³")
    else:
        logger.warning(f"Mesh validation failed: {errors}")

    return {
        "is_valid":     is_valid,
        "errors":       errors,
        "warnings":     warnings,
        "vertex_count": vcount,
        "face_count":   len(mesh.faces),
        "volume_mm3":   round(mesh.volume, 2) if mesh.is_watertight else None,
        "extents_mm":   [round(e, 1) for e in extents],
    }