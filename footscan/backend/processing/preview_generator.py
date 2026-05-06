"""
FootScan — Preview Generator
Exports trimesh as GLB for Three.js rendering.
Assigns named sub-meshes for each shoe zone (for color customization).
"""
import logging
import tempfile
import trimesh
import numpy as np

logger = logging.getLogger(__name__)

SHOE_ZONES = ["upper", "sole", "laces", "toe_cap", "heel_cap", "insole"]

DEFAULT_COLORS = {
    "upper":    [255, 255, 255, 255],
    "sole":     [30,  30,  30,  255],
    "laces":    [200, 200, 200, 255],
    "toe_cap":  [255, 255, 255, 255],
    "heel_cap": [30,  30,  30,  255],
    "insole":   [245, 245, 220, 255],
}


def generate_preview(mesh: trimesh.Trimesh) -> str:
    """
    Split mesh into zones, assign default colors, export as GLB.
    Returns local path to GLB file.
    """
    scene  = _build_scene(mesh)
    output = tempfile.NamedTemporaryFile(suffix=".glb", delete=False)
    output.close()
    scene.export(output.name)
    logger.info(f"GLB preview generated: {output.name}")
    return output.name


def _build_scene(mesh: trimesh.Trimesh) -> trimesh.Scene:
    """
    Divide mesh into zones by vertex height (Z) and position (X).
    This is a simplified zone split — production would use named submeshes
    from the base STL template.
    """
    scene    = trimesh.Scene()
    vertices = mesh.vertices
    z_min, z_max = vertices[:, 2].min(), vertices[:, 2].max()
    x_min, x_max = vertices[:, 0].min(), vertices[:, 0].max()

    z_range = z_max - z_min or 1
    x_range = x_max - x_min or 1

    # Assign faces to zones
    face_zones = {}
    for zone in SHOE_ZONES:
        face_zones[zone] = []

    for i, face in enumerate(mesh.faces):
        face_verts = vertices[face]
        z_norm = (face_verts[:, 2].mean() - z_min) / z_range
        x_norm = (face_verts[:, 0].mean() - x_min) / x_range

        if z_norm < 0.15:
            zone = "sole"
        elif z_norm > 0.85:
            zone = "insole"
        elif x_norm > 0.85:
            zone = "toe_cap"
        elif x_norm < 0.10:
            zone = "heel_cap"
        elif z_norm > 0.60:
            zone = "laces"
        else:
            zone = "upper"

        face_zones[zone].append(i)

    for zone, face_indices in face_zones.items():
        if not face_indices:
            continue
        submesh = mesh.submesh([face_indices], append=True)
        color   = DEFAULT_COLORS.get(zone, [200, 200, 200, 255])
        submesh.visual.face_colors = color
        scene.add_geometry(submesh, node_name=zone)

    return scene