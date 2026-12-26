"""Deterministic Blender 5.3 background generator for HCMUS Nguyen Van Cu campus.

Builds a clean, editable, richly detailed architectural miniature of the
VNU-HCM University of Science (227 Nguyen Van Cu) campus directly from
``campus_spec.py``, using BMesh batching per semantic architectural object to
keep object counts low (~25 objects) and CPU Cycles rendering fast.

Example usage (from repository root):
    & "E:\\Blender 5.3\\blender.exe" --background --factory-startup --python-exit-code 1 ^
        --python Blender/Campus/Blockout/build_campus.py -- --smoke

    & "E:\\Blender 5.3\\blender.exe" --background --factory-startup --python-exit-code 1 ^
        --python Blender/Campus/Blockout/build_campus.py

    & "E:\\Blender 5.3\\blender.exe" --background --factory-startup --python-exit-code 1 ^
        --python Blender/Campus/Blockout/build_campus.py -- --verify-only
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import random
import struct
import sys
from typing import Any
import zlib

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import campus_spec as cs  # noqa: E402

try:
    import bpy  # type: ignore
    import bmesh  # type: ignore
    from mathutils import Euler, Matrix, Vector  # type: ignore
except ImportError as exc:  # pragma: no cover - outside Blender
    bpy = None  # type: ignore
    bmesh = None  # type: ignore
    Euler = Matrix = Vector = None  # type: ignore
    _BPY_IMPORT_ERROR = exc
else:
    _BPY_IMPORT_ERROR = None


# ---------------------------------------------------------------------------
# Curated architectural PBR material palette
# (Base Color stays unlinked so GLB, Viewport Solid, and Cycles all match.)
# ---------------------------------------------------------------------------
MATERIAL_SPECS: dict[str, dict[str, Any]] = {
    "Mat_Cream_Plaster": {"color": (0.76, 0.67, 0.51, 1.0), "roughness": 0.78, "metallic": 0.0},
    "Mat_Cream_Light": {"color": (0.85, 0.79, 0.67, 1.0), "roughness": 0.72, "metallic": 0.0},
    "Mat_Indochine_Yellow": {"color": (0.82, 0.70, 0.43, 1.0), "roughness": 0.76, "metallic": 0.0},
    "Mat_Terracotta_Roof": {"color": (0.49, 0.14, 0.08, 1.0), "roughness": 0.62, "metallic": 0.0},
    "Mat_Roof_Dark_A": {"color": (0.17, 0.14, 0.13, 1.0), "roughness": 0.68, "metallic": 0.04},
    "Mat_Coral_Red_I": {"color": (0.68, 0.21, 0.12, 1.0), "roughness": 0.58, "metallic": 0.0},
    "Mat_Fin_Red_GD1": {"color": (0.58, 0.15, 0.11, 1.0), "roughness": 0.60, "metallic": 0.0},
    "Mat_Maroon_Canopy": {"color": (0.36, 0.07, 0.08, 1.0), "roughness": 0.50, "metallic": 0.05},
    "Mat_Sign_Red": {"color": (0.64, 0.06, 0.06, 1.0), "roughness": 0.40, "metallic": 0.05},
    "Mat_HCMUS_Blue": {"color": (0.04, 0.16, 0.44, 1.0), "roughness": 0.38, "metallic": 0.05},
    "Mat_Banner_Sky": {"color": (0.28, 0.58, 0.84, 1.0), "roughness": 0.48, "metallic": 0.0},
    "Mat_Crisp_White": {"color": (0.90, 0.90, 0.89, 1.0), "roughness": 0.55, "metallic": 0.0},
    "Mat_IT_Facade": {"color": (0.80, 0.83, 0.86, 1.0), "roughness": 0.46, "metallic": 0.05},
    "Mat_Glass_Dark": {"color": (0.06, 0.10, 0.14, 1.0), "roughness": 0.10, "metallic": 0.18},
    "Mat_Glass_IT_Blue": {"color": (0.10, 0.23, 0.36, 1.0), "roughness": 0.08, "metallic": 0.25},
    "Mat_Bronze_Frame": {"color": (0.13, 0.11, 0.10, 1.0), "roughness": 0.36, "metallic": 0.65},
    "Mat_Shutter_Dark": {"color": (0.17, 0.19, 0.16, 1.0), "roughness": 0.65, "metallic": 0.05},
    "Mat_Steel_Brushed": {"color": (0.72, 0.74, 0.76, 1.0), "roughness": 0.26, "metallic": 0.85},
    "Mat_Vault_Slate": {"color": (0.11, 0.15, 0.22, 1.0), "roughness": 0.42, "metallic": 0.52},
    "Mat_Vault_Skylight": {"color": (0.85, 0.90, 0.94, 1.0), "roughness": 0.22, "metallic": 0.0},
    "Mat_Asphalt_Road": {"color": (0.13, 0.14, 0.15, 1.0), "roughness": 0.88, "metallic": 0.0},
    "Mat_Road_Marking": {"color": (0.89, 0.89, 0.87, 1.0), "roughness": 0.70, "metallic": 0.0},
    "Mat_Paving_Light": {"color": (0.64, 0.62, 0.59, 1.0), "roughness": 0.72, "metallic": 0.0},
    "Mat_Paving_Courtyard": {"color": (0.43, 0.44, 0.45, 1.0), "roughness": 0.82, "metallic": 0.0},
    "Mat_Roof_Deck": {"color": (0.37, 0.36, 0.34, 1.0), "roughness": 0.86, "metallic": 0.0},
    "Mat_Granite_Dark": {"color": (0.24, 0.25, 0.27, 1.0), "roughness": 0.50, "metallic": 0.05},
    "Mat_Brick_Planter": {"color": (0.45, 0.18, 0.13, 1.0), "roughness": 0.82, "metallic": 0.0},
    "Mat_Soil_Grass": {"color": (0.14, 0.29, 0.10, 1.0), "roughness": 0.90, "metallic": 0.0},
    "Mat_Wood_Teak": {"color": (0.28, 0.16, 0.08, 1.0), "roughness": 0.62, "metallic": 0.0},
    "Mat_Bark": {"color": (0.19, 0.14, 0.10, 1.0), "roughness": 0.92, "metallic": 0.0},
    "Mat_Foliage_Deep": {"color": (0.07, 0.20, 0.07, 1.0), "roughness": 0.78, "metallic": 0.0},
    "Mat_Foliage_Mid": {"color": (0.13, 0.32, 0.10, 1.0), "roughness": 0.75, "metallic": 0.0},
    "Mat_Foliage_Light": {"color": (0.23, 0.42, 0.12, 1.0), "roughness": 0.72, "metallic": 0.0},
    "Mat_Flag_Gold": {"color": (0.91, 0.70, 0.08, 1.0), "roughness": 0.38, "metallic": 0.20},
    "Mat_Base_Surround": {"color": (0.55, 0.54, 0.50, 1.0), "roughness": 0.88, "metallic": 0.0},
    "Mat_Lamp_Glow": {"color": (0.96, 0.92, 0.82, 1.0), "roughness": 0.20, "metallic": 0.0},
}

COLLECTIONS_ORDER: tuple[str, ...] = (
    "00_Site_and_Roads",
    "01_Buildings_Front",
    "02_Buildings_Core",
    "03_Landscape_and_Trees",
    "04_Street_and_Campus_Props",
    "05_Lighting_and_Cameras",
)


# ---------------------------------------------------------------------------
# Material & Collection Helpers
# ---------------------------------------------------------------------------
def _set_bsdf_input(bsdf: Any, candidate_names: tuple[str, ...], value: Any) -> None:
    for name in candidate_names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return


def create_materials() -> dict[str, Any]:
    """Create all named Principled BSDF materials visible in Viewport, Cycles, and GLB."""
    mats: dict[str, Any] = {}
    for name, spec in MATERIAL_SPECS.items():
        mat = bpy.data.materials.new(name=name)
        if hasattr(mat, "use_nodes") and not mat.use_nodes:
            try:
                mat.use_nodes = True
            except Exception:
                pass
        color = spec["color"]
        rough = float(spec["roughness"])
        metal = float(spec["metallic"])
        mat.diffuse_color = color
        mat.roughness = rough
        mat.metallic = metal

        nt = mat.node_tree
        if nt is not None:
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                nt.nodes.clear()
                bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
                out = nt.nodes.new("ShaderNodeOutputMaterial")
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            _set_bsdf_input(bsdf, ("Base Color",), color)
            _set_bsdf_input(bsdf, ("Roughness",), rough)
            _set_bsdf_input(bsdf, ("Metallic",), metal)
            _set_bsdf_input(bsdf, ("Specular IOR Level", "Specular"), 0.45)
        mats[name] = mat
    return mats


def ensure_collections(scene: Any) -> dict[str, Any]:
    """Create cleanly named scene collections in logical hierarchy order."""
    cols: dict[str, Any] = {}
    for name in COLLECTIONS_ORDER:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        cols[name] = col
    return cols


def reset_scene() -> Any:
    """Reset the active Blender scene cleanly while preserving default UI 3D Viewports."""
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene = bpy.context.scene
    scene.name = "HCMUS_Campus_NVC"

    # Remove factory default objects, collections, and datablocks cleanly
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for datablock_group in (
        bpy.data.meshes,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.materials,
        bpy.data.worlds,
    ):
        for item in list(datablock_group):
            if item.users == 0:
                datablock_group.remove(item)

    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    try:
        scene.unit_settings.length_unit = "METERS"
    except Exception:
        pass
    return scene


# ---------------------------------------------------------------------------
# Batched BMesh Architectural Builder
# ---------------------------------------------------------------------------
class MeshBatch:
    """Accumulates rich architectural geometry into one batched Blender mesh object."""

    def __init__(self, name: str, materials: dict[str, Any]) -> None:
        self.name = name
        self.materials = materials
        self.bm = bmesh.new()
        self._slot_map: dict[str, int] = {}
        self._slot_order: list[str] = []
        self._front_y_faces: list[Any] = []

    def _mat_index(self, mat_name: str) -> int:
        idx = self._slot_map.get(mat_name)
        if idx is None:
            idx = len(self._slot_order)
            self._slot_map[mat_name] = idx
            self._slot_order.append(mat_name)
        return idx

    def _tag_faces(self, geom: list[Any], mat_name: str, smooth: bool = False) -> None:
        idx = self._mat_index(mat_name)
        for elem in geom:
            if isinstance(elem, bmesh.types.BMFace):
                elem.material_index = idx
                elem.smooth = smooth

    def add_box(
        self,
        x0: float,
        y0: float,
        z0: float,
        x1: float,
        y1: float,
        z1: float,
        mat: str,
    ) -> None:
        sx = x1 - x0
        sy = y1 - y0
        sz = z1 - z0
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        cz = 0.5 * (z0 + z1)
        mat_xform = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat_xform)
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=False)

    def add_oriented_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_deg: tuple[float, float, float],
        mat: str,
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-5 or sy <= 1e-5 or sz <= 1e-5:
            return
        rot = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        xform = Matrix.Translation(center) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=xform)
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=False)

    def add_cylinder(
        self,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r_bottom: float,
        r_top: float,
        segments: int,
        mat: str,
        smooth: bool = True,
        tilt_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        depth = z1 - z0
        if depth <= 1e-5:
            return
        rot = Euler(tuple(math.radians(a) for a in tilt_deg), "XYZ").to_matrix().to_4x4()
        xform = Matrix.Translation((cx, cy, 0.5 * (z0 + z1))) @ rot
        res = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=r_bottom,
            radius2=r_top,
            depth=depth,
            matrix=xform,
        )
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=smooth)

    def add_icosphere(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        subdivisions: int,
        mat: str,
        smooth: bool = True,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        rot = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        scale = Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
        xform = Matrix.Translation(center) @ rot @ scale
        res = bmesh.ops.create_icosphere(
            self.bm,
            subdivisions=subdivisions,
            radius=1.0,
            matrix=xform,
        )
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag_faces(faces, mat, smooth=smooth)

    def add_prism(
        self,
        points_2d: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
    ) -> None:
        if len(points_2d) < 3 or z1 <= z0:
            return
        bottom = [self.bm.verts.new((x, y, z0)) for x, y in points_2d]
        top = [self.bm.verts.new((x, y, z1)) for x, y in points_2d]
        faces = []
        try:
            faces.append(self.bm.faces.new(list(reversed(bottom))))
        except ValueError:
            pass
        try:
            faces.append(self.bm.faces.new(top))
        except ValueError:
            pass
        n = len(points_2d)
        for i in range(n):
            j = (i + 1) % n
            try:
                faces.append(self.bm.faces.new((bottom[i], bottom[j], top[j], top[i])))
            except ValueError:
                pass
        self._tag_faces(faces, mat, smooth=False)

    def add_slope_wedge_y(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_bottom: float,
        z_top_y0: float,
        z_top_y1: float,
        mat: str,
    ) -> None:
        """Add an exact watertight 6-face sloped wedge along Y matching z_top_y0 at y0 and z_top_y1 at y1."""
        if x1 <= x0 + 1e-6 or y1 <= y0 + 1e-6 or z_top_y0 <= z_bottom + 1e-6 or z_top_y1 <= z_bottom + 1e-6:
            return
        b0 = self.bm.verts.new((x0, y0, z_bottom))
        b1 = self.bm.verts.new((x1, y0, z_bottom))
        b2 = self.bm.verts.new((x1, y1, z_bottom))
        b3 = self.bm.verts.new((x0, y1, z_bottom))
        t0 = self.bm.verts.new((x0, y0, z_top_y0))
        t1 = self.bm.verts.new((x1, y0, z_top_y0))
        t2 = self.bm.verts.new((x1, y1, z_top_y1))
        t3 = self.bm.verts.new((x0, y1, z_top_y1))
        faces = [
            self.bm.faces.new((b0, b3, b2, b1)),  # bottom
            self.bm.faces.new((t0, t1, t2, t3)),  # top linear ramp surface
            self.bm.faces.new((b0, b1, t1, t0)),  # south vertical face (y0)
            self.bm.faces.new((b2, b3, t3, t2)),  # north vertical face (y1)
            self.bm.faces.new((b3, b0, t0, t3)),  # west face (x0)
            self.bm.faces.new((b1, b2, t2, t1)),  # east face (x1)
        ]
        self._tag_faces(faces, mat, smooth=False)

    def add_hip_roof(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        z_eave: float,
        ridge_h: float,
        overhang: float,
        mat_tile: str,
        mat_fascia: str,
        eave_thick: float = 0.24,
    ) -> None:
        """Create a crisp architectural pitched hip roof with overhanging eave fascia and ridge cap."""
        rx0, ry0 = x0 - overhang, y0 - overhang
        rx1, ry1 = x1 + overhang, y1 + overhang
        w = rx1 - rx0
        d = ry1 - ry0
        # Fascia trim slab at eave
        self.add_box(rx0, ry0, z_eave - eave_thick, rx1, ry1, z_eave, mat_fascia)

        inset = min(w, d) * 0.48
        if d >= w:
            # Ridge runs along Y
            cx = 0.5 * (rx0 + rx1)
            ry_s = ry0 + inset
            ry_n = ry1 - inset
            p0 = self.bm.verts.new((rx0, ry0, z_eave))
            p1 = self.bm.verts.new((rx1, ry0, z_eave))
            p2 = self.bm.verts.new((rx1, ry1, z_eave))
            p3 = self.bm.verts.new((rx0, ry1, z_eave))
            r0 = self.bm.verts.new((cx, ry_s, z_eave + ridge_h))
            r1 = self.bm.verts.new((cx, ry_n, z_eave + ridge_h))
            roof_faces = [
                self.bm.faces.new((p0, p1, r0)),
                self.bm.faces.new((p1, p2, r1, r0)),
                self.bm.faces.new((p2, p3, r1)),
                self.bm.faces.new((p3, p0, r0, r1)),
            ]
            self._tag_faces(roof_faces, mat_tile, smooth=False)
            # Raised ridge cap beam
            self.add_box(cx - 0.16, ry_s - 0.15, z_eave + ridge_h - 0.08, cx + 0.16, ry_n + 0.15, z_eave + ridge_h + 0.18, mat_tile)
            # Subtle tile-batten relief ribs along slopes for rich crisp shading
            for step in range(1, 5):
                frac = step / 5.0
                z_rib = z_eave + ridge_h * frac
                dx = (0.5 * w) * (1.0 - frac)
                y_start = ry0 + inset * frac
                y_end = ry1 - inset * frac
                self.add_box(cx - dx - 0.05, y_start, z_rib - 0.04, cx - dx + 0.05, y_end, z_rib + 0.04, mat_tile)
                self.add_box(cx + dx - 0.05, y_start, z_rib - 0.04, cx + dx + 0.05, y_end, z_rib + 0.04, mat_tile)
        else:
            # Ridge runs along X
            cy = 0.5 * (ry0 + ry1)
            rx_w = rx0 + inset
            rx_e = rx1 - inset
            p0 = self.bm.verts.new((rx0, ry0, z_eave))
            p1 = self.bm.verts.new((rx1, ry0, z_eave))
            p2 = self.bm.verts.new((rx1, ry1, z_eave))
            p3 = self.bm.verts.new((rx0, ry1, z_eave))
            r0 = self.bm.verts.new((rx_w, cy, z_eave + ridge_h))
            r1 = self.bm.verts.new((rx_e, cy, z_eave + ridge_h))
            roof_faces = [
                self.bm.faces.new((p0, p1, r1, r0)),
                self.bm.faces.new((p1, p2, r1)),
                self.bm.faces.new((p2, p3, r0, r1)),
                self.bm.faces.new((p3, p0, r0)),
            ]
            self._tag_faces(roof_faces, mat_tile, smooth=False)
            self.add_box(rx_w - 0.15, cy - 0.16, z_eave + ridge_h - 0.08, rx_e + 0.15, cy + 0.16, z_eave + ridge_h + 0.18, mat_tile)

    def add_stairs(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        steps: int,
        direction: str,  # "+Y", "-Y", "+X", "-X"
        mat_step: str,
        mat_rail: str,
        rail_count: int = 2,
    ) -> None:
        """Add stepped granite entrance stairs with sleek stainless handrails."""
        dz = (z1 - z0) / max(steps, 1)
        for i in range(steps):
            zt = z0 + (i + 1) * dz
            frac = i / float(steps)
            if direction == "+Y":
                sy0 = y0 + (y1 - y0) * frac
                self.add_box(x0, sy0, z0, x1, y1, zt, mat_step)
            elif direction == "-Y":
                sy1 = y1 - (y1 - y0) * frac
                self.add_box(x0, y0, z0, x1, sy1, zt, mat_step)
            elif direction == "+X":
                sx0 = x0 + (x1 - x0) * frac
                self.add_box(sx0, y0, z0, x1, y1, zt, mat_step)
            else:
                sx1 = x1 - (x1 - x0) * frac
                self.add_box(x0, y0, z0, sx1, y1, zt, mat_step)

        # Handrails
        if rail_count < 2:
            return
        if direction in ("+Y", "-Y"):
            span_y = y1 - y0
            angle = math.degrees(math.atan2(z1 - z0, span_y))
            slope_len = math.hypot(span_y, z1 - z0)
            pitch = angle if direction == "+Y" else -angle
            for r_idx in range(rail_count):
                rx = x0 + 0.18 + (x1 - x0 - 0.36) * (r_idx / float(rail_count - 1))
                self.add_cylinder(rx, y0 + 0.1, z0, z0 + 0.95, 0.035, 0.035, 8, mat_rail)
                self.add_cylinder(rx, y1 - 0.1, z1, z1 + 0.95, 0.035, 0.035, 8, mat_rail)
                self.add_oriented_box(
                    (rx, 0.5 * (y0 + y1), 0.5 * (z0 + z1) + 0.92),
                    (0.06, slope_len, 0.06),
                    (pitch, 0.0, 0.0),
                    mat_rail,
                )
        else:
            span_x = x1 - x0
            angle = math.degrees(math.atan2(z1 - z0, span_x))
            slope_len = math.hypot(span_x, z1 - z0)
            roll = -angle if direction == "+X" else angle
            for r_idx in range(rail_count):
                ry = y0 + 0.18 + (y1 - y0 - 0.36) * (r_idx / float(rail_count - 1))
                self.add_cylinder(x0 + 0.1, ry, z0, z0 + 0.95, 0.035, 0.035, 8, mat_rail)
                self.add_cylinder(x1 - 0.1, ry, z1, z1 + 0.95, 0.035, 0.035, 8, mat_rail)
                self.add_oriented_box(
                    (0.5 * (x0 + x1), ry, 0.5 * (z0 + z1) + 0.92),
                    (slope_len, 0.06, 0.06),
                    (0.0, roll, 0.0),
                    mat_rail,
                )

    def add_block_letter(
        self,
        letter: str,
        center: tuple[float, float, float],
        facing: str,  # "-Y", "+Y", "+X", "-X"
        size: float,
        depth: float,
        mat: str,
    ) -> None:
        """Build a crisp, legible 3D architectural mesh glyph (digits & campus signage letters)."""
        # Normalized strokes in [-0.45..0.45] x [-0.50..0.50]: (u0, v0, u1, v1)
        t = 0.18
        strokes_map: dict[str, list[tuple[float, float, float, float]]] = {
            "2": [
                (-0.40, 0.34, 0.40, 0.50),
                (0.22, 0.00, 0.40, 0.50),
                (-0.40, -0.08, 0.40, 0.08),
                (-0.40, -0.50, -0.22, 0.08),
                (-0.40, -0.50, 0.40, -0.34),
            ],
            "7": [
                (-0.40, 0.34, 0.40, 0.50),
                (0.20, -0.50, 0.40, 0.50),
            ],
            "A": [
                (-0.42, -0.50, -0.42 + t, 0.46),
                (0.42 - t, -0.50, 0.42, 0.46),
                (-0.42, 0.32, 0.42, 0.50),
                (-0.32, -0.06, 0.32, 0.10),
            ],
            "B": [
                (-0.42, -0.50, -0.42 + t, 0.50),
                (-0.42, 0.33, 0.34, 0.50),
                (-0.42, -0.08, 0.34, 0.08),
                (-0.42, -0.50, 0.38, -0.33),
                (0.20, 0.02, 0.38, 0.44),
                (0.24, -0.46, 0.42, -0.02),
            ],
            "C": [
                (-0.40, -0.50, -0.40 + t, 0.50),
                (-0.40, 0.34, 0.40, 0.50),
                (-0.40, -0.50, 0.40, -0.34),
            ],
            "E": [
                (-0.42, -0.50, -0.42 + t, 0.50),
                (-0.42, 0.33, 0.42, 0.50),
                (-0.42, -0.08, 0.30, 0.08),
                (-0.42, -0.50, 0.42, -0.33),
            ],
            "F": [
                (-0.42, -0.50, -0.42 + t, 0.50),
                (-0.42, 0.33, 0.42, 0.50),
                (-0.42, -0.04, 0.28, 0.12),
            ],
            "H": [
                (-0.40, -0.50, -0.40 + t, 0.50),
                (0.40 - t, -0.50, 0.40, 0.50),
                (-0.40, -0.08, 0.40, 0.08),
            ],
            "I": [
                (-0.34, 0.34, 0.34, 0.50),
                (-0.10, -0.50, 0.10, 0.50),
                (-0.34, -0.50, 0.34, -0.34),
            ],
            "M": [
                (-0.44, -0.50, -0.26, 0.50),
                (0.26, -0.50, 0.44, 0.50),
                (-0.44, 0.32, -0.04, 0.50),
                (0.04, 0.32, 0.44, 0.50),
                (-0.10, -0.08, 0.10, 0.42),
            ],
            "S": [
                (-0.40, 0.34, 0.40, 0.50),
                (-0.40, 0.00, -0.22, 0.50),
                (-0.40, -0.08, 0.40, 0.08),
                (0.22, -0.50, 0.40, 0.08),
                (-0.40, -0.50, 0.40, -0.34),
            ],
            "T": [
                (-0.42, 0.34, 0.42, 0.50),
                (-0.10, -0.50, 0.10, 0.50),
            ],
            "U": [
                (-0.40, -0.50, -0.22, 0.50),
                (0.22, -0.50, 0.40, 0.50),
                (-0.40, -0.50, 0.40, -0.34),
            ],
        }
        cx, cy, cz = center
        for u0, v0, u1, v1 in strokes_map.get(letter.upper(), []):
            su0, su1 = u0 * size, u1 * size
            sv0, sv1 = v0 * size, v1 * size
            if facing == "-Y":
                self.add_box(cx + su0, cy - depth, cz + sv0, cx + su1, cy + 0.02, cz + sv1, mat)
            elif facing == "+Y":
                self.add_box(cx - su1, cy - 0.02, cz + sv0, cx - su0, cy + depth, cz + sv1, mat)
            elif facing == "+X":
                self.add_box(cx - 0.02, cy + su0, cz + sv0, cx + depth, cy + su1, cz + sv1, mat)
            elif facing == "-X":
                self.add_box(cx - depth, cy - su1, cz + sv0, cx + 0.02, cy - su0, cz + sv1, mat)

    def add_block_text(
        self,
        text: str,
        center: tuple[float, float, float],
        facing: str,
        char_size: float,
        char_step: float,
        depth: float,
        mat: str,
    ) -> None:
        """Place a centered horizontal line of readable 3D architectural mesh lettering."""
        chars = list(text.upper())
        if not chars:
            return
        total_span = (len(chars) - 1) * char_step
        cx, cy, cz = center
        for idx, ch in enumerate(chars):
            if ch == " ":
                continue
            offset = -0.5 * total_span + idx * char_step
            if facing == "-Y":
                pos = (cx + offset, cy, cz)
            elif facing == "+Y":
                pos = (cx - offset, cy, cz)
            elif facing == "+X":
                pos = (cx, cy + offset, cz)
            else:
                pos = (cx, cy - offset, cz)
            self.add_block_letter(ch, pos, facing, char_size, depth, mat)

    def add_front_y_quad(
        self,
        x0: float,
        x1: float,
        y_plane: float,
        z0: float,
        z1: float,
        mat: str,
    ) -> None:
        """Add a single-sided front-facing (-Y normal) planar quad for crisp vector/pixel signage."""
        if x1 <= x0 + 1e-6 or z1 <= z0 + 1e-6:
            return
        v0 = self.bm.verts.new((x0, y_plane, z0))
        v1 = self.bm.verts.new((x1, y_plane, z0))
        v2 = self.bm.verts.new((x1, y_plane, z1))
        v3 = self.bm.verts.new((x0, y_plane, z1))
        face = self.bm.faces.new((v0, v1, v2, v3))
        face.material_index = self._mat_index(mat)
        face.smooth = False
        self._front_y_faces.append(face)

    def finalize(self, collection: Any) -> Any:
        """Convert accumulated BMesh into a clean, single Blender object linked to ``collection``."""
        solid_faces = [f for f in self.bm.faces if f not in self._front_y_faces]
        if solid_faces:
            bmesh.ops.recalc_face_normals(self.bm, faces=solid_faces)
        for face in self._front_y_faces:
            face.normal_update()
            if face.normal.y > 0.0:
                face.normal_flip()
        mesh = bpy.data.meshes.new(name=f"{self.name}_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()

        for mat_name in self._slot_order:
            mesh.materials.append(self.materials[mat_name])

        mesh.update()
        obj = bpy.data.objects.new(name=self.name, object_data=mesh)
        collection.objects.link(obj)
        return obj


# ---------------------------------------------------------------------------
# Architectural Facade & Landmark Builders
# ---------------------------------------------------------------------------
def _add_window_ribbon_y(
    batch: MeshBatch,
    x0: float,
    x1: float,
    y_wall: float,
    z0: float,
    z1: float,
    facing_sign: float,  # -1.0 for south (-Y), +1.0 for north (+Y)
    mullion_step: float,
    mat_glass: str,
    mat_frame: str,
    mat_ledge: str | None = None,
    ledge_depth: float = 0.42,
) -> None:
    """Add dimensional recessed horizontal glass window band with mullions and sunshade ledge."""
    y_out = y_wall + facing_sign * 0.08
    y_in = y_wall - facing_sign * 0.16
    ya, yb = (y_out, y_in) if y_out < y_in else (y_in, y_out)
    batch.add_box(x0, ya, z0, x1, yb, z1, mat_glass)

    # Top and bottom slim horizontal frames
    fa, fb = (y_wall - 0.14, y_wall + 0.12)
    batch.add_box(x0, fa, z0, x1, fb, z0 + 0.09, mat_frame)
    batch.add_box(x0, fa, z1 - 0.09, x1, fb, z1, mat_frame)

    # Vertical mullions
    count = max(2, int(round((x1 - x0) / mullion_step)))
    for i in range(count + 1):
        mx = x0 + (x1 - x0) * (i / float(count))
        batch.add_box(mx - 0.05, fa, z0, mx + 0.05, fb, z1, mat_frame)

    # Projecting horizontal sunshade eyebrow
    if mat_ledge is not None:
        la = y_wall if facing_sign > 0 else y_wall - ledge_depth
        lb = y_wall + ledge_depth if facing_sign > 0 else y_wall
        batch.add_box(x0 - 0.15, la, z1 - 0.04, x1 + 0.15, lb, z1 + 0.16, mat_ledge)


def _add_window_ribbon_x(
    batch: MeshBatch,
    y0: float,
    y1: float,
    x_wall: float,
    z0: float,
    z1: float,
    facing_sign: float,  # +1.0 for east (+X), -1.0 for west (-X)
    mullion_step: float,
    mat_glass: str,
    mat_frame: str,
    mat_ledge: str | None = None,
    ledge_depth: float = 0.40,
) -> None:
    x_out = x_wall + facing_sign * 0.08
    x_in = x_wall - facing_sign * 0.16
    xa, xb = (x_out, x_in) if x_out < x_in else (x_in, x_out)
    batch.add_box(xa, y0, z0, xb, y1, z1, mat_glass)

    fa, fb = (x_wall - 0.14, x_wall + 0.12)
    batch.add_box(fa, y0, z0, fb, y1, z0 + 0.09, mat_frame)
    batch.add_box(fa, y0, z1 - 0.09, fb, y1, z1, mat_frame)

    count = max(2, int(round((y1 - y0) / mullion_step)))
    for i in range(count + 1):
        my = y0 + (y1 - y0) * (i / float(count))
        batch.add_box(fa, my - 0.05, z0, fb, my + 0.05, z1, mat_frame)

    if mat_ledge is not None:
        la = x_wall if facing_sign > 0 else x_wall - ledge_depth
        lb = x_wall + ledge_depth if facing_sign > 0 else x_wall
        batch.add_box(la, y0 - 0.15, z1 - 0.04, lb, y1 + 0.15, z1 + 0.16, mat_ledge)


def _add_diamond_lattice_south(
    batch: MeshBatch,
    x0: float,
    x1: float,
    y_face: float,
    z0: float,
    z1: float,
    nx: int,
    nz: int,
    mat_white: str,
    mat_glass: str,
) -> None:
    """Build crisp 3D white diamond-lattice architectural screen (Building I signature)."""
    # Recessed dark glazed backing so white diamonds pop with bold warm/cool contrast
    batch.add_box(x0 + 0.15, y_face + 0.22, z0 + 0.15, x1 - 0.15, y_face + 0.55, z1 - 0.15, mat_glass)
    # Outer white frame border
    frame_d = 0.34
    frame_t = 0.24
    batch.add_box(x0, y_face - frame_d, z0, x1, y_face + 0.15, z0 + frame_t, mat_white)
    batch.add_box(x0, y_face - frame_d, z1 - frame_t, x1, y_face + 0.15, z1, mat_white)
    batch.add_box(x0, y_face - frame_d, z0, x0 + frame_t, y_face + 0.15, z1, mat_white)
    batch.add_box(x1 - frame_t, y_face - frame_d, z0, x1, y_face + 0.15, z1, mat_white)

    cell_w = (x1 - x0) / float(nx)
    cell_h = (z1 - z0) / float(nz)
    diag_len = math.hypot(cell_w, cell_h)
    ang = math.degrees(math.atan2(cell_h, cell_w))

    for ix in range(nx):
        for iz in range(nz):
            cx = x0 + (ix + 0.5) * cell_w
            cz = z0 + (iz + 0.5) * cell_h
            batch.add_oriented_box((cx, y_face - 0.16, cz), (diag_len, 0.22, 0.14), (0.0, ang, 0.0), mat_white)
            batch.add_oriented_box((cx, y_face - 0.16, cz), (diag_len, 0.22, 0.14), (0.0, -ang, 0.0), mat_white)


def build_building_I(materials: dict[str, Any], col: Any) -> Any:
    """Build 11-storey Building I landmark (front-left) with all signature facade cues."""
    s = cs.BUILDINGS_BY_ID["I"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1, h = s.x0, s.y0, s.x1, s.y1, s.height
    cx = 0.5 * (x0 + x1)

    # 1. Granite base plinth
    b.add_box(x0 - 0.25, y0 - 0.25, 0.0, x1 + 0.25, y1 + 0.25, 1.35, "Mat_Granite_Dark")

    # 2. Recessed main structural core (terminates cleanly at underside of roof crown h-1.35)
    b.add_box(x0 + 0.35, y0 + 0.45, 1.35, x1 - 0.35, y1 - 0.45, h - 1.35, "Mat_Cream_Plaster")

    # 3. Coral-red vertical end accent piers (terminate cleanly at h-1.35 -> zero roof parapet overlap)
    pier_w = 2.4
    for px0, px1 in ((x0, x0 + pier_w), (x1 - pier_w, x1)):
        b.add_box(px0, y0 - 0.15, 1.35, px1, y1 + 0.15, h - 1.35, "Mat_Coral_Red_I")

    # 4. Monumental double-height front entrance portico (south face, matching vid6.jpg):
    # Wide terracotta-orange colonnade (6 giant columns), continuous overhanging red-orange fascia,
    # and signature HORIZONTAL white diamond-lattice frieze band tucked directly beneath the fascia!
    port_x0, port_x1 = x0 + pier_w + 0.4, x1 - pier_w - 0.4
    port_h = 9.4
    # Granite entrance podium terrace supporting the wide front colonnade
    b.add_box(port_x0 - 0.35, y0 - 1.65, 0.0, port_x1 + 0.35, y0 + 0.2, 1.35, "Mat_Granite_Dark")
    # Deep shaded entrance lobby glazing behind the giant columns
    b.add_box(port_x0 + 0.8, y0 + 1.4, 1.35, port_x1 - 0.8, y0 + 2.2, port_h - 0.5, "Mat_Glass_Dark")
    for mx in range(11):
        gx = (port_x0 + 1.2) + (port_x1 - port_x0 - 2.4) * (mx / 10.0)
        b.add_box(gx - 0.08, y0 + 1.32, 1.35, gx + 0.08, y0 + 1.55, port_h - 0.5, "Mat_Bronze_Frame")
    # 6 Giant red-orange/coral square entry columns across the monumental portico (vid6.jpg)
    n_cols = 6
    for ci in range(n_cols):
        col_x = (port_x0 + 1.1) + (port_x1 - port_x0 - 2.2) * (ci / float(n_cols - 1))
        b.add_box(col_x - 0.54, y0 - 1.25, 1.35, col_x + 0.54, y0 - 0.05, port_h - 0.55, "Mat_Coral_Red_I")
        b.add_box(col_x - 0.64, y0 - 1.35, 1.35, col_x + 0.64, y0 + 0.05, 1.75, "Mat_Granite_Dark")
    # Signature HORIZONTAL crisp white diamond-lattice frieze band right under the orange canopy (vid6.jpg!)
    _add_diamond_lattice_south(
        b, port_x0 + 0.6, port_x1 - 0.6, y0 - 0.35, 6.75, 8.75, nx=15, nz=1,
        mat_white="Mat_Crisp_White", mat_glass="Mat_Glass_Dark"
    )
    # Bold overhanging terracotta-orange portico canopy slab (vid6.jpg)
    b.add_box(port_x0 - 0.65, y0 - 2.15, port_h - 0.65, port_x1 + 0.65, y0 + 1.6, port_h + 0.45, "Mat_Coral_Red_I")
    b.add_box(port_x0 - 0.70, y0 - 2.20, port_h + 0.30, port_x1 + 0.70, y0 + 1.65, port_h + 0.55, "Mat_Cream_Light")
    # Broad granite entrance staircase centered in front of the portico with 4 stainless handrails
    stair_x0, stair_x1 = cx - 9.2, cx + 9.2
    b.add_stairs(stair_x0 + 0.4, stair_x1 - 0.4, y0 - 4.45, y0 - 1.60, 0.0, 1.35, 7, "+Y", "Mat_Paving_Light", "Mat_Steel_Brushed", rail_count=4)
    b.add_box(stair_x0, y0 - 4.55, 0.0, stair_x0 + 0.42, y0 - 1.60, 1.42, "Mat_Granite_Dark")
    b.add_box(stair_x1 - 0.42, y0 - 4.55, 0.0, stair_x1, y0 - 1.60, 1.42, "Mat_Granite_Dark")

    # 5. Horizontal beige-cream spandrel bands + recessed window ribbons across all upper storeys
    floor_h = 3.12
    for fl in range(11):
        zf = 1.4 + fl * floor_h
        if zf + floor_h > h - 1.0:
            break
        # Continuous crisp beige-cream horizontal spandrel & window bands across full width above portico
        if fl >= 3:
            b.add_box(x0 + pier_w, y0 - 0.12, zf, x1 - pier_w, y0 + 0.52, zf + 1.15, "Mat_Cream_Light")
            _add_window_ribbon_y(
                b, x0 + pier_w + 0.2, x1 - pier_w - 0.2, y0, zf + 1.15, zf + floor_h - 0.15, -1.0, 2.3,
                "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", ledge_depth=0.48
            )
        # North facade (facing Building C alley, verified in IMG_7877.HEIC)
        b.add_box(x0 + pier_w, y1 - 0.52, zf, x1 - pier_w, y1 + 0.12, zf + 1.12, "Mat_Cream_Light")
        if fl >= 1:
            _add_window_ribbon_y(
                b, x0 + pier_w + 0.4, x1 - pier_w - 0.4, y1, zf + 1.12, zf + floor_h - 0.18, +1.0, 2.6,
                "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", ledge_depth=0.35
            )
        # East & West facade bands (visible in 3/4 street overview!)
        b.add_box(x1 - 0.45, y0 + 2.2, zf, x1 + 0.18, y1 - 2.2, zf + 1.12, "Mat_Cream_Light")
        b.add_box(x0 - 0.18, y0 + 2.2, zf, x0 + 0.45, y1 - 2.2, zf + 1.12, "Mat_Cream_Light")
        if fl >= 1:
            _add_window_ribbon_x(
                b, y0 + 2.5, y1 - 2.5, x1, zf + 1.12, zf + floor_h - 0.18, +1.0, 2.4,
                "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", ledge_depth=0.35
            )
            _add_window_ribbon_x(
                b, y0 + 2.5, y1 - 2.5, x0, zf + 1.12, zf + floor_h - 0.18, -1.0, 2.4,
                "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", ledge_depth=0.35
            )

    # Subtle vertical pilaster ribs dividing the main south tower into 3 crisp bays (end cleanly at roof crown)
    for px in (cx - 9.45, cx + 9.45):
        b.add_box(px - 0.35, y0 - 0.28, 9.8, px + 0.35, y0 + 0.45, h - 1.35, "Mat_Cream_Light")

    # North ground blue-and-white Campus Innovation banner (observed in IMG_7877.HEIC)
    b.add_box(x0 + 5.0, y1 + 0.08, 1.5, x1 - 5.0, y1 + 0.22, 3.3, "Mat_Banner_Sky")
    b.add_box(x0 + 5.6, y1 + 0.18, 2.15, x1 - 5.6, y1 + 0.25, 2.85, "Mat_Crisp_White")

    # 7. Rooftop crown parapet, recessed roof deck, mechanical penthouse, blue roof sign panel & 3D 'I' badge
    b.add_box(x0 - 0.25, y0 - 0.25, h - 1.35, x1 + 0.25, y1 + 0.25, h - 0.55, "Mat_Cream_Light")
    # 4 perimeter parapet walls framing a recessed architectural roof deck (zero Z-fighting)
    pt = 0.55
    b.add_box(x0 - 0.25, y0 - 0.25, h - 0.55, x1 + 0.25, y0 + pt, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.25, y1 - pt, h - 0.55, x1 + 0.25, y1 + 0.25, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.25, y0 + pt, h - 0.55, x0 + pt, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x1 - pt, y0 + pt, h - 0.55, x1 + 0.25, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x0 + pt, y0 + pt, h - 0.55, x1 - pt, y1 - pt, h - 0.35, "Mat_Roof_Deck")
    # Recessed rooftop penthouse & stair core
    b.add_box(cx - 8.5, y0 + 4.2, h - 0.35, cx + 8.5, y1 - 4.2, h + 2.1, "Mat_Cream_Plaster")
    b.add_box(cx - 8.7, y0 + 4.0, h + 1.9, cx + 8.7, y1 - 4.0, h + 2.25, "Mat_Cream_Light")
    # HCMUS Blue signage band on top crown
    b.add_box(cx - 6.5, y0 - 0.38, h - 1.15, cx + 6.5, y0 - 0.20, h - 0.25, "Mat_HCMUS_Blue")
    b.add_box(cx - 5.2, y0 - 0.43, h - 0.82, cx + 5.2, y0 - 0.34, h - 0.58, "Mat_Crisp_White")
    # Bold 'I' landmark letter on upper right-front corner
    b.add_block_letter("I", (x1 - 1.2, y0 - 0.16, h - 3.6), "-Y", size=2.3, depth=0.22, mat="Mat_Crisp_White")
    return b.finalize(col)


def _decode_png_rgba_stdlib(png_path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Stdlib-only RGBA PNG alpha-run decoder (used outside Blender for portable tests)."""
    raw = png_path.read_bytes()
    if len(raw) < 33 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Invalid PNG file: {png_path}")
    w, h, bd, ct, _comp, _filt, interlace = struct.unpack_from(">IIBBBBB", raw, 16)
    if bd != 8 or ct not in (4, 6) or interlace != 0:
        raise ValueError(f"Unsupported PNG format for logo runs: {w}x{h} bd={bd} ct={ct} interlace={interlace}")
    pos = 8
    idats: list[bytes] = []
    while pos + 12 <= len(raw):
        clen, ctype = struct.unpack_from(">I4s", raw, pos)
        if ctype == b"IDAT":
            idats.append(raw[pos + 8 : pos + 8 + clen])
        elif ctype == b"IEND":
            break
        pos += 12 + clen
    data = zlib.decompress(b"".join(idats))
    bpp = 4 if ct == 6 else 2
    stride = w * bpp
    recon = bytearray(h * stride)
    for y in range(h):
        ftype = data[y * (1 + stride)]
        row = data[y * (1 + stride) + 1 : (y + 1) * (1 + stride)]
        out_off = y * stride
        for i in range(stride):
            a = recon[out_off + i - bpp] if i >= bpp else 0
            b_val = recon[out_off - stride + i] if y > 0 else 0
            c_val = recon[out_off - stride + i - bpp] if (y > 0 and i >= bpp) else 0
            v = row[i]
            if ftype == 1:
                v = (v + a) & 255
            elif ftype == 2:
                v = (v + b_val) & 255
            elif ftype == 3:
                v = (v + ((a + b_val) >> 1)) & 255
            elif ftype == 4:
                p = a + b_val - c_val
                pa, pb, pc = abs(p - a), abs(p - b_val), abs(p - c_val)
                pr = a if (pa <= pb and pa <= pc) else (b_val if pb <= pc else c_val)
                v = (v + pr) & 255
            recon[out_off + i] = v

    runs: list[tuple[int, int, int]] = []
    for y in range(h):
        row_from_bottom = (h - 1) - y
        x = 0
        while x < w:
            alpha = recon[y * stride + x * bpp + (bpp - 1)]
            if alpha >= 102:
                x0 = x
                x += 1
                while x < w and recon[y * stride + x * bpp + (bpp - 1)] >= 102:
                    x += 1
                runs.append((row_from_bottom, x0, x))
            else:
                x += 1
    return w, h, runs


def load_logo_alpha_runs(
    logo_path: Path,
    alpha_threshold: float = 0.40,
) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Load horizontal opaque alpha runs from ``hcmus-gate-logo.png`` via Blender ``image.pixels`` (stdlib fallback outside Blender)."""
    abs_logo = logo_path.expanduser().resolve()
    if not abs_logo.is_file():
        raise FileNotFoundError(f"Official HCMUS gate logo PNG not found: {abs_logo}")

    if bpy is not None and hasattr(bpy, "data") and hasattr(bpy.data, "images"):
        img = bpy.data.images.load(str(abs_logo), check_existing=False)
        try:
            w, h = int(img.size[0]), int(img.size[1])
            ch = max(int(getattr(img, "channels", 4)), 4)
            pixels = list(img.pixels)
        finally:
            bpy.data.images.remove(img)
        runs: list[tuple[int, int, int]] = []
        row_floats = w * ch
        for row in range(h):
            base = row * row_floats
            x = 0
            while x < w:
                if pixels[base + x * ch + 3] >= alpha_threshold:
                    x0 = x
                    x += 1
                    while x < w and pixels[base + x * ch + 3] >= alpha_threshold:
                        x += 1
                    runs.append((row, x0, x))
                else:
                    x += 1
        return w, h, runs

    return _decode_png_rgba_stdlib(abs_logo)


def build_building_GD1(materials: dict[str, Any], col: Any) -> Any:
    """Build Lecture Hall 1 (GD1) matching vid5.jpg: flat ground-level west entry with 2 large wood-framed doors & red fins."""
    s = cs.BUILDINGS_BY_ID["GD1"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1, h = s.x0, s.y0, s.x1, s.y1, s.height

    # Low ground curb plinth on non-entry sides only (west entrance approach stays 100% flush ground-level, NO stairs!)
    b.add_box(x0 + 0.25, y0 - 0.15, 0.0, x1 + 0.15, y1 + 0.15, 0.28, "Mat_Granite_Dark")
    # Cream main volume seated cleanly down to ground Z=0.0
    b.add_box(x0 + 0.25, y0 + 0.25, 0.0, x1 - 0.25, y1 - 0.25, h - 0.65, "Mat_Cream_Light")

    # South, North, East recessed glazed window bands across both storeys
    for z_lo, z_hi in ((1.6, 4.5), (5.9, 9.1)):
        _add_window_ribbon_y(b, x0 + 1.4, x1 - 1.4, y0, z_lo, z_hi, -1.0, 2.2, "Mat_Glass_Dark", "Mat_Bronze_Frame")
        _add_window_ribbon_y(b, x0 + 1.8, x1 - 1.8, y1, z_lo, z_hi, +1.0, 2.4, "Mat_Glass_Dark", "Mat_Bronze_Frame")
        _add_window_ribbon_x(b, y0 + 1.5, y1 - 1.5, x1, z_lo, z_hi, +1.0, 2.2, "Mat_Glass_Dark", "Mat_Bronze_Frame")

    # West entrance facade (-X, matching vid5.jpg):
    # Ground level: 2 distinct LARGE wood-framed dark-glazed double doors at Z=0.0..3.25 with clear flat approach!
    door_specs = ((-25.8, -22.5), (-21.5, -18.2))
    for dy0, dy1 in door_specs:
        d_mid = 0.5 * (dy0 + dy1)
        # Recessed dark glazed double-door leaves + sidelights
        b.add_box(x0 + 0.08, dy0 + 0.14, 0.05, x0 + 0.42, dy1 - 0.14, 3.12, "Mat_Glass_Dark")
        # Bold outer wood jambs, header, and threshold sill (Mat_Wood_Teak)
        b.add_box(x0 - 0.06, dy0, 0.0, x0 + 0.28, dy0 + 0.16, 3.28, "Mat_Wood_Teak")
        b.add_box(x0 - 0.06, dy1 - 0.16, 0.0, x0 + 0.28, dy1, 3.28, "Mat_Wood_Teak")
        b.add_box(x0 - 0.06, dy0, 3.12, x0 + 0.28, dy1, 3.30, "Mat_Wood_Teak")
        b.add_box(x0 - 0.04, dy0, 2.44, x0 + 0.24, dy1, 2.58, "Mat_Wood_Teak")  # transom bar
        # Vertical wood stiles dividing wide double doors & flanking sidelights
        for my in (dy0 + 0.72, d_mid, dy1 - 0.72):
            b.add_box(x0 - 0.03, my - 0.06, 0.0, x0 + 0.22, my + 0.06, 3.16, "Mat_Wood_Teak")
        # Sleek vertical stainless door handles on each double leaf
        b.add_box(x0 - 0.08, d_mid - 0.18, 0.95, x0 - 0.02, d_mid - 0.13, 1.55, "Mat_Steel_Brushed")
        b.add_box(x0 - 0.08, d_mid + 0.13, 0.95, x0 - 0.02, d_mid + 0.18, 1.55, "Mat_Steel_Brushed")

    # Ground-level low dark louvered flank windows outside the two entrance doors (vid5.jpg)
    _add_window_ribbon_x(b, y0 + 0.9, -27.2, x0 + 0.25, 1.15, 2.55, -1.0, 1.4, "Mat_Shutter_Dark", "Mat_Wood_Teak")
    _add_window_ribbon_x(b, -16.8, y1 - 0.9, x0 + 0.25, 1.15, 2.55, -1.0, 1.4, "Mat_Shutter_Dark", "Mat_Wood_Teak")

    # Upper-storey dark shuttered window groups on west facade (above the red-fin balcony strip, matching vid5.jpg)
    _add_window_ribbon_x(b, -28.4, -23.6, x0 + 0.25, 6.75, 9.05, -1.0, 1.2, "Mat_Shutter_Dark", "Mat_Wood_Teak")
    _add_window_ribbon_x(b, -20.4, -15.6, x0 + 0.25, 6.75, 9.05, -1.0, 1.2, "Mat_Shutter_Dark", "Mat_Wood_Teak")

    # Flat cantilevered entrance canopy on slim dark posts (clear open ground approach, NO stairs!)
    b.add_box(x0 - 2.35, -27.2, 3.72, x0 + 0.30, -16.8, 4.14, "Mat_Cream_Light")
    b.add_box(x0 - 2.40, -27.25, 3.94, x0 - 2.28, -16.75, 4.14, "Mat_Fin_Red_GD1")
    for py in (-26.9, -22.0, -17.1):
        b.add_cylinder(x0 - 2.15, py, 0.0, 3.72, 0.08, 0.08, 10, "Mat_Bronze_Frame", smooth=True)

    # Iconic rhythmic vertical terracotta-red sunshade fins (GD1 signature!)
    fin_z0, fin_z1 = 1.55, h - 0.85
    fin_step = 1.15
    # South facade vertical red fins
    n_s = int((x1 - x0 - 2.0) / fin_step)
    for i in range(n_s + 1):
        fx = x0 + 1.0 + i * ((x1 - x0 - 2.0) / max(n_s, 1))
        b.add_box(fx - 0.08, y0 - 0.58, fin_z0, fx + 0.08, y0 + 0.25, fin_z1, "Mat_Fin_Red_GD1")
    # West facade upper balcony vertical red-fin railing band right above the canopy (vid5.jpg!)
    n_w = int((y1 - y0 - 2.0) / 0.85)
    for i in range(n_w + 1):
        fy = y0 + 1.0 + i * ((y1 - y0 - 2.0) / max(n_w, 1))
        b.add_box(x0 - 0.42, fy - 0.07, 4.28, x0 + 0.25, fy + 0.07, 6.25, "Mat_Fin_Red_GD1")
    # Framing horizontal red-terracotta sill/rail bars on west fin band
    b.add_box(x0 - 0.46, y0 + 0.8, 4.24, x0 + 0.25, y1 - 0.8, 4.42, "Mat_Fin_Red_GD1")
    b.add_box(x0 - 0.46, y0 + 0.8, 6.12, x0 + 0.25, y1 - 0.8, 6.30, "Mat_Fin_Red_GD1")
    # East facade vertical red fins
    n_e = int((y1 - y0 - 2.2) / fin_step)
    for i in range(n_e + 1):
        fy = y0 + 1.1 + i * ((y1 - y0 - 2.2) / max(n_e, 1))
        b.add_box(x1 - 0.25, fy - 0.08, fin_z0, x1 + 0.58, fy + 0.08, fin_z1, "Mat_Fin_Red_GD1")

    # Roof cornice + recessed roof deck
    b.add_box(x0 - 0.45, y0 - 0.45, h - 0.85, x1 + 0.45, y1 + 0.45, h - 0.42, "Mat_Cream_Light")
    pt = 0.48
    b.add_box(x0 - 0.45, y0 - 0.45, h - 0.42, x1 + 0.45, y0 + pt, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.45, y1 - pt, h - 0.42, x1 + 0.45, y1 + 0.45, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.45, y0 + pt, h - 0.42, x0 + pt, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x1 - pt, y0 + pt, h - 0.42, x1 + 0.45, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x0 + pt, y0 + pt, h - 0.42, x1 - pt, y1 - pt, h - 0.28, "Mat_Roof_Deck")
    b.add_box(x0 - 0.48, y0 - 0.48, h - 0.26, x1 + 0.48, y1 + 0.48, h - 0.08, "Mat_Fin_Red_GD1")
    return b.finalize(col)


def build_building_info(materials: dict[str, Any], col: Any) -> Any:
    """Build 2-storey Information Office (Van phong thong tin) at front-right."""
    s = cs.BUILDINGS_BY_ID["INFO"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1, h = s.x0, s.y0, s.x1, s.y1, s.height

    b.add_box(x0 - 0.15, y0 - 0.15, 0.0, x1 + 0.15, y1 + 0.15, 0.55, "Mat_Granite_Dark")
    b.add_box(x0, y0, 0.55, x1, y1, h - 0.5, "Mat_Cream_Light")
    # Ground storefront glazing & upper window bands
    _add_window_ribbon_y(b, x0 + 1.0, x1 - 1.0, y0, 0.8, 3.2, -1.0, 1.8, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame")
    _add_window_ribbon_y(b, x0 + 1.0, x1 - 1.0, y0, 4.2, 6.2, -1.0, 1.8, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame", "Mat_Crisp_White", 0.35)
    _add_window_ribbon_x(b, y0 + 1.0, y1 - 1.0, x0, 0.8, 3.2, -1.0, 1.8, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame")
    _add_window_ribbon_x(b, y0 + 1.0, y1 - 1.0, x0, 4.2, 6.2, -1.0, 1.8, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame", "Mat_Crisp_White", 0.35)
    # Crisp projecting canopy with HCMUS blue fascia
    b.add_box(x0 - 1.2, y0 - 1.3, 3.35, x1 + 0.3, y0 + 0.3, 3.80, "Mat_Crisp_White")
    b.add_box(x0 - 1.24, y0 - 1.35, 3.45, x1 + 0.34, y0 - 1.25, 3.78, "Mat_HCMUS_Blue")
    # Recessed roof deck inside crisp white parapet + entrance steps
    b.add_box(x0 - 0.25, y0 - 0.25, h - 0.55, x1 + 0.25, y1 + 0.25, h - 0.28, "Mat_Crisp_White")
    pt = 0.38
    b.add_box(x0 - 0.25, y0 - 0.25, h - 0.28, x1 + 0.25, y0 + pt, h, "Mat_Crisp_White")
    b.add_box(x0 - 0.25, y1 - pt, h - 0.28, x1 + 0.25, y1 + 0.25, h, "Mat_Crisp_White")
    b.add_box(x0 - 0.25, y0 + pt, h - 0.28, x0 + pt, y1 - pt, h, "Mat_Crisp_White")
    b.add_box(x1 - pt, y0 + pt, h - 0.28, x1 + 0.25, y1 - pt, h, "Mat_Crisp_White")
    b.add_box(x0 + pt, y0 + pt, h - 0.28, x1 - pt, y1 - pt, h - 0.16, "Mat_Roof_Deck")
    b.add_stairs(x0 + 2.2, x1 - 2.2, y0 - 1.4, y0 - 0.1, 0.0, 0.55, 3, "+Y", "Mat_Paving_Light", "Mat_Steel_Brushed", rail_count=2)
    return b.finalize(col)


def build_building_it_center(materials: dict[str, Any], col: Any) -> Any:
    """Build 6-storey contemporary IT Center (Trung tam Tin hoc) on far-right edge."""
    s = cs.BUILDINGS_BY_ID["IT"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1, h = s.x0, s.y0, s.x1, s.y1, s.height

    b.add_box(x0 - 0.2, y0 - 0.2, 0.0, x1 + 0.2, y1 + 0.2, 0.8, "Mat_Granite_Dark")
    b.add_box(x0 + 0.3, y0 + 0.3, 0.8, x1 - 0.3, y1 - 0.3, h - 0.8, "Mat_IT_Facade")

    floor_h = 3.35
    for fl in range(6):
        zf = 0.8 + fl * floor_h
        if zf + floor_h > h - 0.5:
            break
        # Spandrel bands
        b.add_box(x0 - 0.05, y0 - 0.05, zf, x1 + 0.05, y1 + 0.05, zf + 0.95, "Mat_IT_Facade")
        # Contemporary blue-glass curtain wall bays
        _add_window_ribbon_y(b, x0 + 1.0, x1 - 1.0, y0, zf + 0.95, zf + floor_h - 0.15, -1.0, 2.1, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame", "Mat_IT_Facade", 0.32)
        _add_window_ribbon_y(b, x0 + 1.2, x1 - 1.2, y1, zf + 0.95, zf + floor_h - 0.15, +1.0, 2.4, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame")
        _add_window_ribbon_x(b, y0 + 1.4, y1 - 1.4, x0, zf + 0.95, zf + floor_h - 0.15, -1.0, 2.5, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame", "Mat_IT_Facade", 0.32)
        _add_window_ribbon_x(b, y0 + 1.8, y1 - 1.8, x1, zf + 0.95, zf + floor_h - 0.15, +1.0, 2.8, "Mat_Glass_IT_Blue", "Mat_Bronze_Frame")

    # Vertical modern pilasters on west & south facades (terminate cleanly at roof fascia h-0.85 -> zero coplanar overlap!)
    for vy in (y0 + 1.2, y0 + 9.5, y0 + 19.5, y1 - 1.2):
        b.add_box(x0 - 0.28, vy - 0.32, 0.8, x0 + 0.25, vy + 0.32, h - 0.85, "Mat_Crisp_White")
    for vx in (x0 + 1.0, 0.5 * (x0 + x1), x1 - 1.0):
        b.add_box(vx - 0.32, y0 - 0.28, 0.8, vx + 0.32, y0 + 0.25, h - 0.85, "Mat_Crisp_White")

    # South-west entrance canopy + HCMUS blue accent + steps
    b.add_box(x0 - 1.8, y0 - 1.6, 4.1, x1 - 3.5, y0 + 0.4, 4.7, "Mat_Crisp_White")
    b.add_box(x0 - 1.85, y0 - 1.65, 4.22, x1 - 3.45, y0 - 1.55, 4.65, "Mat_HCMUS_Blue")
    b.add_stairs(x0 + 2.0, x1 - 4.0, y0 - 1.8, y0 - 0.15, 0.0, 0.8, 4, "+Y", "Mat_Paving_Light", "Mat_Steel_Brushed", rail_count=2)

    # Rooftop parapet framing recessed roof deck + penthouse
    b.add_box(x0 - 0.25, y0 - 0.25, h - 0.85, x1 + 0.25, y1 + 0.25, h - 0.42, "Mat_Crisp_White")
    pt = 0.48
    b.add_box(x0 - 0.25, y0 - 0.25, h - 0.42, x1 + 0.25, y0 + pt, h, "Mat_Crisp_White")
    b.add_box(x0 - 0.25, y1 - pt, h - 0.42, x1 + 0.25, y1 + 0.25, h, "Mat_Crisp_White")
    b.add_box(x0 - 0.25, y0 + pt, h - 0.42, x0 + pt, y1 - pt, h, "Mat_Crisp_White")
    b.add_box(x1 - pt, y0 + pt, h - 0.42, x1 + 0.25, y1 - pt, h, "Mat_Crisp_White")
    b.add_box(x0 + pt, y0 + pt, h - 0.42, x1 - pt, y1 - pt, h - 0.28, "Mat_Roof_Deck")
    b.add_box(x0 + 3.0, y0 + 8.0, h - 0.28, x1 - 3.0, y1 - 8.0, h + 1.9, "Mat_IT_Facade")
    return b.finalize(col)


def build_building_A(materials: dict[str, Any], col: Any) -> Any:
    """Build historic 3-storey Indochine Building A with pitched terracotta roof & timber brackets."""
    s = cs.BUILDINGS_BY_ID["A"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1 = s.x0, s.y0, s.x1, s.y1
    eave_z = 12.2
    ridge_h = s.height - eave_z  # 3.2 m

    # Masonry plinth & warm butter-yellow 3-storey body
    b.add_box(x0 - 0.15, y0 - 0.15, 0.0, x1 + 0.15, y1 + 0.15, 0.55, "Mat_Paving_Courtyard")
    b.add_box(x0, y0, 0.55, x1, y1, eave_z, "Mat_Indochine_Yellow")

    # Continuous terracotta-red pitched ground verandah awning (west courtyard + south + east)
    ver_z0, ver_z1 = 3.55, 4.45
    # West verandah (wider, iconic courtyard colonnade from IMG_7889 / IMG_7890)
    b.add_oriented_box((x0 - 1.15, 0.5 * (y0 + y1), 3.98), (2.55, y1 - y0 + 2.2, 0.18), (0.0, -18.0, 0.0), "Mat_Terracotta_Roof")
    # East verandah
    b.add_oriented_box((x1 + 0.85, 0.5 * (y0 + y1), 3.98), (1.95, y1 - y0 + 2.0, 0.18), (0.0, 18.0, 0.0), "Mat_Terracotta_Roof")
    # South & North end ground awnings
    b.add_oriented_box((0.5 * (x0 + x1), y0 - 0.90, 3.98), (x1 - x0 + 3.4, 2.05, 0.18), (18.0, 0.0, 0.0), "Mat_Terracotta_Roof")
    b.add_oriented_box((0.5 * (x0 + x1), y1 + 0.75, 3.98), (x1 - x0 + 3.2, 1.75, 0.18), (-18.0, 0.0, 0.0), "Mat_Terracotta_Roof")

    # Raised mini-hipped terracotta doorway hoods on west verandah (verified in IMG_7889!)
    for dy in (y0 + 8.0, 0.5 * (y0 + y1), y1 - 8.0):
        b.add_hip_roof(x0 - 2.35, dy - 2.3, x0 - 0.05, dy + 2.3, 4.30, 0.65, 0.15, "Mat_Terracotta_Roof", "Mat_Crisp_White", eave_thick=0.10)

    # Square cream verandah columns along west courtyard walkway & raised floor curb
    b.add_box(x0 - 2.25, y0 - 0.8, 0.0, x0, y1 + 0.8, 0.35, "Mat_Paving_Light")
    n_cols = 11
    for i in range(n_cols + 1):
        cy = y0 + (y1 - y0) * (i / float(n_cols))
        b.add_box(x0 - 2.15, cy - 0.22, 0.35, x0 - 1.72, cy + 0.22, 3.65, "Mat_Cream_Light")
        b.add_box(x0 - 2.22, cy - 0.28, 0.35, x0 - 1.65, cy + 0.28, 0.68, "Mat_Cream_Plaster")
        b.add_box(x0 - 2.22, cy - 0.28, 3.45, x0 - 1.65, cy + 0.28, 3.68, "Mat_Crisp_White")

    # 2nd-floor thin terracotta stringcourse rain hood wrapping all 4 sides (IMG_7886 / IMG_7889)
    b.add_oriented_box((x0 - 0.52, 0.5 * (y0 + y1), 7.82), (1.15, y1 - y0 + 1.2, 0.12), (0.0, -20.0, 0.0), "Mat_Terracotta_Roof")
    b.add_oriented_box((x1 + 0.52, 0.5 * (y0 + y1), 7.82), (1.15, y1 - y0 + 1.2, 0.12), (0.0, 20.0, 0.0), "Mat_Terracotta_Roof")
    b.add_oriented_box((0.5 * (x0 + x1), y0 - 0.52, 7.82), (x1 - x0 + 1.4, 1.15, 0.12), (20.0, 0.0, 0.0), "Mat_Terracotta_Roof")
    b.add_oriented_box((0.5 * (x0 + x1), y1 + 0.52, 7.82), (x1 - x0 + 1.4, 1.15, 0.12), (-20.0, 0.0, 0.0), "Mat_Terracotta_Roof")

    # Deeply recessed colonial dark louvered timber windows on all 3 storeys
    n_win_y = 11
    for z_lo, z_hi in ((1.0, 3.05), (4.85, 7.05), (8.65, 10.75)):
        for i in range(n_win_y):
            wy = y0 + 1.8 + (y1 - y0 - 3.6) * (i / float(n_win_y - 1))
            # West & East windows + cream sills
            b.add_box(x0 - 0.10, wy - 0.68, z_lo, x0 + 0.15, wy + 0.68, z_hi, "Mat_Shutter_Dark")
            b.add_box(x0 - 0.18, wy - 0.78, z_lo - 0.12, x0 + 0.05, wy + 0.78, z_lo, "Mat_Crisp_White")
            b.add_box(x1 - 0.15, wy - 0.68, z_lo, x1 + 0.10, wy + 0.68, z_hi, "Mat_Shutter_Dark")
            b.add_box(x1 - 0.05, wy - 0.78, z_lo - 0.12, x1 + 0.18, wy + 0.78, z_lo, "Mat_Crisp_White")
        # South & North end triple windows
        for wx in (x0 + 2.4, 0.5 * (x0 + x1), x1 - 2.4):
            b.add_box(wx - 0.65, y0 - 0.10, z_lo, wx + 0.65, y0 + 0.15, z_hi, "Mat_Shutter_Dark")
            b.add_box(wx - 0.74, y0 - 0.18, z_lo - 0.12, wx + 0.74, y0 + 0.05, z_lo, "Mat_Crisp_White")
            b.add_box(wx - 0.65, y1 - 0.15, z_lo, wx + 0.65, y1 + 0.10, z_hi, "Mat_Shutter_Dark")

    # Main shallow dark Indochine hip roof (IMG_7886 / IMG_7889) contrasting with red lower awnings
    b.add_hip_roof(x0, y0, x1, y1, eave_z, ridge_h, overhang=1.45, mat_tile="Mat_Roof_Dark_A", mat_fascia="Mat_Bronze_Frame", eave_thick=0.22)

    # Signature triangular white/cream timber roof eave brackets (IMG_7886 / IMG_7899)
    n_brk = 14
    for i in range(n_brk + 1):
        by = y0 + (y1 - y0) * (i / float(n_brk))
        b.add_oriented_box((x0 - 0.65, by, eave_z - 0.72), (1.35, 0.14, 0.16), (0.0, 38.0, 0.0), "Mat_Crisp_White")
        b.add_oriented_box((x1 + 0.65, by, eave_z - 0.72), (1.35, 0.14, 0.16), (0.0, -38.0, 0.0), "Mat_Crisp_White")
    for bx in (x0 + 1.2, x0 + 4.0, x1 - 4.0, x1 - 1.2):
        b.add_oriented_box((bx, y0 - 0.65, eave_z - 0.72), (0.14, 1.35, 0.16), (-38.0, 0.0, 0.0), "Mat_Crisp_White")
        b.add_oriented_box((bx, y1 + 0.65, eave_z - 0.72), (0.14, 1.35, 0.16), (38.0, 0.0, 0.0), "Mat_Crisp_White")

    # Bold 3D red 'A' badges on south facade and west courtyard wall (IMG_7886 / IMG_7890)
    b.add_block_letter("A", (0.5 * (x0 + x1) - 0.8, y0 - 0.05, 5.4), "-Y", size=1.25, depth=0.18, mat="Mat_Sign_Red")
    b.add_block_letter("A", (x0 - 0.05, 0.5 * (y0 + y1) + 4.0, 5.4), "-X", size=1.15, depth=0.18, mat="Mat_Sign_Red")
    return b.finalize(col)


def build_corridor_academic_building(
    spec: cs.BuildingSpec,
    materials: dict[str, Any],
    col: Any,
    corridor_side: str,  # "+X", "-X", "-Y"
    *,
    has_south_glass_stair: bool = False,
    has_west_glass_stair: bool = False,
    has_corridor_flags: bool = False,
    has_f_central_portal: bool = False,
    badge_letter: str | None = None,
) -> Any:
    """Build authentic 4- or 5-storey open-corridor Saigon university academic block (B, C, E, F, H)."""
    b = MeshBatch(spec.object_name, materials)
    x0, y0, x1, y1, h = spec.x0, spec.y0, spec.x1, spec.y1, spec.height
    storeys = spec.storeys
    floor_h = (h - 1.0) / float(storeys)
    corr_d = 2.15

    # Ground plinth & inner classroom mass (strictly non-overlapping with end stair walls -> zero Cycles Z-fighting!)
    b.add_box(x0 - 0.10, y0 - 0.10, 0.0, x1 + 0.10, y1 + 0.10, 0.35, "Mat_Paving_Light")
    ix0, iy0, ix1, iy1 = x0, y0, x1, y1
    if corridor_side == "+X":
        ix1 = x1 - corr_d
    elif corridor_side == "-X":
        ix0 = x0 + corr_d
    elif corridor_side == "-Y":
        iy0 = y0 + corr_d

    if corridor_side in ("+X", "-X"):
        b.add_box(ix0, y0 + 3.2, 0.35, ix1, y1 - 2.2, h - 0.95, "Mat_Cream_Plaster")
        b.add_box(x0, y0, 0.35, x1, y0 + 3.2, h - 0.95, "Mat_Cream_Plaster")
        b.add_box(x0, y1 - 2.2, 0.35, x1, y1, h - 0.95, "Mat_Cream_Plaster")
    else:
        b.add_box(x0 + 2.4, iy0, 0.35, x1 - 2.4, iy1, h - 0.95, "Mat_Cream_Plaster")
        b.add_box(x0, y0, 0.35, x0 + 2.4, y1, h - 0.95, "Mat_Cream_Plaster")
        b.add_box(x1 - 2.4, y0, 0.35, x1, y1, h - 0.95, "Mat_Cream_Plaster")

    # Floor-by-floor open corridor decks, solid parapets, square columns & recessed windows
    for fl in range(storeys):
        zf = 0.35 + fl * floor_h
        # Continuous corridor deck slab & solid balcony parapet (fl >= 1)
        if fl >= 1:
            if corridor_side in ("+X", "-X"):
                b.add_box(x0 - 0.06, y0 + 3.16, zf - 0.16, x1 + 0.06, y1 - 2.16, zf + 0.12, "Mat_Cream_Light")
                # Subtle horizontal cornice band wrapping the south end stair wall cleanly
                b.add_box(x0 - 0.08, y0 - 0.08, zf - 0.14, x1 + 0.08, y0 + 3.22, zf + 0.10, "Mat_Cream_Light")
            else:
                b.add_box(x0 + 2.36, y0 - 0.06, zf - 0.16, x1 - 2.36, y1 + 0.06, zf + 0.12, "Mat_Cream_Light")
            par_h = 1.08
            if corridor_side == "+X":
                b.add_box(x1 - 0.22, y0 + 3.18, zf + 0.10, x1 + 0.08, y1 - 2.18, zf + par_h, "Mat_Cream_Light")
            elif corridor_side == "-X":
                b.add_box(x0 - 0.08, y0 + 3.18, zf + 0.10, x0 + 0.22, y1 - 2.18, zf + par_h, "Mat_Cream_Light")
            elif corridor_side == "-Y":
                b.add_box(x0 + 2.38, y0 - 0.08, zf + 0.10, x1 - 2.38, y0 + 0.22, zf + par_h, "Mat_Cream_Light")

        # Recessed classroom windows inside corridor & on back facade
        w_z0 = zf + 1.05
        w_z1 = zf + floor_h - 0.48
        if corridor_side == "+X":
            _add_window_ribbon_x(b, y0 + 3.6, y1 - 2.6, ix1, w_z0, w_z1, +1.0, 2.8, "Mat_Glass_Dark", "Mat_Bronze_Frame")
            _add_window_ribbon_x(b, y0 + 3.6, y1 - 2.6, x0, w_z0, w_z1, -1.0, 2.8, "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", 0.36)
        elif corridor_side == "-X":
            _add_window_ribbon_x(b, y0 + 3.6, y1 - 2.6, ix0, w_z0, w_z1, -1.0, 2.8, "Mat_Glass_Dark", "Mat_Bronze_Frame")
            _add_window_ribbon_x(b, y0 + 3.6, y1 - 2.6, x1, w_z0, w_z1, +1.0, 2.8, "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", 0.36)
        elif corridor_side == "-Y":
            _add_window_ribbon_y(b, x0 + 2.8, x1 - 2.8, iy0, w_z0, w_z1, -1.0, 3.2, "Mat_Glass_Dark", "Mat_Bronze_Frame")
            _add_window_ribbon_y(b, x0 + 2.8, x1 - 2.8, y1, w_z0, w_z1, +1.0, 3.2, "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", 0.36)

        # Clean stairwell accent windows on south end of Building E (fl >= 1)
        if has_west_glass_stair and fl >= 1:
            _add_window_ribbon_y(b, x0 + 2.8, x1 - 1.8, y0, w_z0 + 0.1, w_z1 - 0.1, -1.0, 2.0, "Mat_Glass_Dark", "Mat_Bronze_Frame", "Mat_Cream_Light", 0.28)

        # Festive miniature red corridor flags on Building B (IMG_7883 / IMG_7887)
        if has_corridor_flags and fl in (1, 2, 3):
            for fy in (-5.0, 2.0, 9.0, 16.0, 23.0, 30.0):
                b.add_oriented_box((x1 + 0.30, fy, zf + 1.05), (0.62, 0.04, 0.42), (0.0, -24.0, 0.0), "Mat_Sign_Red")

    # Rhythmic vertical corridor columns spanning full height
    if corridor_side in ("+X", "-X"):
        col_x = x1 - 0.24 if corridor_side == "+X" else x0 + 0.24
        n_bays = max(4, int(round((y1 - y0 - 5.4) / 4.2)))
        for i in range(n_bays + 1):
            cy = (y0 + 3.22) + (y1 - y0 - 5.44) * (i / float(n_bays))
            b.add_box(col_x - 0.22, cy - 0.22, 0.35, col_x + 0.22, cy + 0.22, h - 0.95, "Mat_Cream_Plaster")
    else:
        col_y = y0 + 0.24
        n_bays = max(8, int(round((x1 - x0 - 4.8) / 4.4)))
        for i in range(n_bays + 1):
            cx = (x0 + 2.42) + (x1 - x0 - 4.84) * (i / float(n_bays))
            b.add_box(cx - 0.24, col_y - 0.24, 0.35, cx + 0.24, col_y + 0.24, h - 0.95, "Mat_Cream_Plaster")

    # Roof slab & crisp recessed perimeter parapet (distinct warm-grey roof deck, zero Z-fighting)
    b.add_box(x0 - 0.20, y0 - 0.20, h - 0.95, x1 + 0.20, y1 + 0.20, h - 0.48, "Mat_Cream_Light")
    pt = 0.48
    b.add_box(x0 - 0.20, y0 - 0.20, h - 0.48, x1 + 0.20, y0 + pt, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.20, y1 - pt, h - 0.48, x1 + 0.20, y1 + 0.20, h, "Mat_Cream_Light")
    b.add_box(x0 - 0.20, y0 + pt, h - 0.48, x0 + pt, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x1 - pt, y0 + pt, h - 0.48, x1 + 0.20, y1 - pt, h, "Mat_Cream_Light")
    b.add_box(x0 + pt, y0 + pt, h - 0.48, x1 - pt, y1 - pt, h - 0.32, "Mat_Roof_Deck")

    # Wing-specific iconic details verified from photos
    if has_south_glass_stair:
        # Full-height bronze-framed vertical glass stairwell on Building C's south face (IMG_7879)
        sx0, sx1 = x0 + 1.4, x0 + 4.4
        b.add_box(sx0, y0 - 0.14, 0.8, sx1, y0 + 0.25, h - 1.1, "Mat_Glass_Dark")
        for gx in (sx0, sx0 + 1.0, sx0 + 2.0, sx1):
            b.add_box(gx - 0.06, y0 - 0.20, 0.8, gx + 0.06, y0 + 0.10, h - 1.1, "Mat_Bronze_Frame")
        for fl in range(storeys * 2):
            gz = 0.8 + fl * (floor_h * 0.5)
            if gz < h - 1.2:
                b.add_box(sx0, y0 - 0.20, gz - 0.05, sx1, y0 + 0.10, gz + 0.05, "Mat_Bronze_Frame")
        # Inner C Courtyard (-X) facade rhythm: structural pilasters & ground walkway curb facing Canteen/H
        b.add_box(x0 - 0.55, y0 + 3.2, 0.0, x0 - 0.10, y1 - 2.2, 0.25, "Mat_Paving_Light")
        for py in (-4.0, 4.0, 12.0, 20.0, 28.0):
            b.add_box(x0 - 0.26, py - 0.24, 0.35, x0 + 0.08, py + 0.24, h - 0.95, "Mat_Cream_Light")

    if has_west_glass_stair:
        # Full-height bronze-framed vertical stairwell on Building E facing A–E alley (IMG_7898 / IMG_7901)
        sy0, sy1 = y1 - 12.5, y1 - 8.8
        b.add_box(x0 - 0.16, sy0, 0.8, x0 + 0.25, sy1, h - 1.0, "Mat_Glass_Dark")
        for gy in (sy0, sy0 + 1.2, sy0 + 2.4, sy1):
            b.add_box(x0 - 0.22, gy - 0.06, 0.8, x0 + 0.10, gy + 0.06, h - 1.0, "Mat_Bronze_Frame")
        for fl in range(storeys * 2):
            gz = 0.8 + fl * (floor_h * 0.5)
            if gz < h - 1.1:
                b.add_box(x0 - 0.22, sy0, gz - 0.05, x0 + 0.10, sy1, gz + 0.05, "Mat_Bronze_Frame")
        # Red tiled wide ground entrance stairs (IMG_7898 / IMG_7903)
        b.add_stairs(x0 - 1.6, x0 + 0.1, y1 - 8.2, y1 - 3.6, 0.0, 0.85, 5, "+X", "Mat_Brick_Planter", "Mat_Steel_Brushed", rail_count=2)
        # Projecting south-west corner entrance porch carrying bold red 'E' (IMG_7885)
        b.add_box(x0 - 0.65, y0 - 0.65, 3.6, x0 + 4.4, y0 + 3.2, 4.7, "Mat_Cream_Light")
        b.add_cylinder(x0 + 0.3, y0 + 0.2, 0.35, 3.6, 0.28, 0.28, 12, "Mat_Cream_Plaster")

    if has_f_central_portal:
        # Building F central projecting bay aligned on X = +5.0 (IMG_7891 / IMG_7892 / IMG_7893)
        px0, px1 = -0.6, 10.6
        py0 = y0 - 1.85
        b.add_box(px0, py0, 0.35, px0 + 1.35, y0 + 0.6, h + 0.45, "Mat_Cream_Plaster")
        b.add_box(px1 - 1.35, py0, 0.35, px1, y0 + 0.6, h + 0.45, "Mat_Cream_Plaster")
        b.add_box(px0 - 0.15, py0 - 0.15, h - 0.6, px1 + 0.15, y0 + 0.5, h + 0.55, "Mat_Cream_Light")
        for fl in range(1, storeys):
            zf = 0.35 + fl * floor_h
            b.add_box(px0 + 1.2, py0 - 0.05, zf - 0.12, px1 - 1.2, y0 + 0.4, zf + 1.05, "Mat_Cream_Light")
        # Iconic maroon-red entrance canopy with crisp white lettering relief!
        b.add_box(px0 + 0.4, py0 - 1.45, 3.45, px1 - 0.4, y0 + 0.4, 4.45, "Mat_Maroon_Canopy")
        b.add_box(px0 + 1.3, py0 - 1.52, 3.78, px1 - 1.3, py0 - 1.42, 4.12, "Mat_Crisp_White")
        b.add_stairs(px0 + 1.2, px1 - 1.2, py0 - 1.3, py0 + 0.4, 0.0, 0.55, 3, "+Y", "Mat_Paving_Light", "Mat_Steel_Brushed", rail_count=2)

    # Bold red 3D building letter badges matching real survey locations
    if badge_letter == "B":
        b.add_block_letter("B", (x1 - 1.4, y0 - 0.06, 5.2), "-Y", size=1.35, depth=0.20, mat="Mat_Sign_Red")
        b.add_block_letter("B", (x1 + 0.06, 12.5, 4.6), "+X", size=1.10, depth=0.18, mat="Mat_Sign_Red")
    elif badge_letter == "C":
        b.add_block_letter("C", (x0 + 5.8, y0 - 0.06, 5.2), "-Y", size=1.35, depth=0.20, mat="Mat_Sign_Red")
    elif badge_letter == "E":
        b.add_block_letter("E", (x0 + 1.6, y0 - 0.68, 4.15), "-Y", size=1.15, depth=0.20, mat="Mat_Sign_Red")
    elif badge_letter == "F":
        b.add_block_letter("F", (5.0, y0 - 1.92, 11.4), "-Y", size=1.30, depth=0.20, mat="Mat_Sign_Red")
    elif badge_letter == "H":
        b.add_block_letter("H", (x1 + 0.06, y0 + 2.5, 5.2), "+X", size=1.20, depth=0.18, mat="Mat_Sign_Red")

    return b.finalize(col)


def build_cb_vault_canopy(materials: dict[str, Any], col: Any) -> Any:
    """Build the ribbed translucent-skylight barrel vault & study tables between C and B."""
    cfg = cs.CB_VAULT_CANOPY
    b = MeshBatch(cfg["object_name"], materials)
    x0, x1 = cfg["x0"], cfg["x1"]
    y0, y1 = cfg["y0"], cfg["y1"]
    cx = 0.5 * (x0 + x1)
    rx = 0.5 * (x1 - x0) + 0.15
    spring_z = cfg["spring_z"]
    rise = cfg["rise"]

    # Segmented curved barrel-vault shell with alternating skylight strips (IMG_7879 / IMG_7881 / IMG_7895)
    n_arc = 14
    n_len = 14
    dy = (y1 - y0) / float(n_len)
    for iy in range(n_len):
        ya = y0 + iy * dy
        yb = ya + dy
        is_sky_bay = (iy % 2 == 1)
        for ia in range(n_arc):
            t0 = math.pi * (ia / float(n_arc))
            t1 = math.pi * ((ia + 1) / float(n_arc))
            tm = 0.5 * (t0 + t1)
            px = cx - rx * math.cos(tm)
            pz = spring_z + rise * math.sin(tm)
            dx = rx * (math.cos(t0) - math.cos(t1))
            dz = rise * (math.sin(t1) - math.sin(t0))
            seg_w = math.hypot(dx, dz) + 0.04
            tilt = math.degrees(math.atan2(dz, dx))
            # Skylight panels sit cleanly on upper-flank strips just like IMG_7881
            is_sky = is_sky_bay and (3 <= ia <= 5 or 8 <= ia <= 10)
            mat = "Mat_Vault_Skylight" if is_sky else "Mat_Vault_Slate"
            b.add_oriented_box((px, 0.5 * (ya + yb), pz), (seg_w, dy + 0.02, 0.14), (0.0, -tilt, 0.0), mat)

        # Transverse arched steel trusses between bays
        for ia in range(n_arc):
            t0 = math.pi * (ia / float(n_arc))
            t1 = math.pi * ((ia + 1) / float(n_arc))
            tm = 0.5 * (t0 + t1)
            px = cx - (rx - 0.12) * math.cos(tm)
            pz = spring_z + (rise - 0.12) * math.sin(tm)
            dx = (rx - 0.12) * (math.cos(t0) - math.cos(t1))
            dz = (rise - 0.12) * (math.sin(t1) - math.sin(t0))
            seg_w = math.hypot(dx, dz) + 0.02
            tilt = math.degrees(math.atan2(dz, dx))
            b.add_oriented_box((px, ya, pz), (seg_w, 0.16, 0.20), (0.0, -tilt, 0.0), "Mat_Bronze_Frame")

    # Iconic south entrance arched sign canopy: 'NHÀ XE CÁN BỘ NHÂN VIÊN' (IMG_7879)
    b.add_box(x0 + 0.4, y0 - 0.8, 3.4, x1 - 0.4, y0 + 1.8, 3.65, "Mat_Crisp_White")
    b.add_box(x0 + 0.35, y0 - 0.90, 3.65, x1 - 0.35, y0 - 0.65, 4.95, "Mat_Crisp_White")
    b.add_box(x0 + 0.75, y0 - 0.95, 4.60, x1 - 0.75, y0 - 0.85, 4.85, "Mat_HCMUS_Blue")
    b.add_box(x0 + 1.15, y0 - 0.95, 3.95, x1 - 1.15, y0 - 0.85, 4.30, "Mat_HCMUS_Blue")
    for sx in (x0 + 0.65, x1 - 0.65):
        b.add_cylinder(sx, y0 - 0.6, 0.0, 3.65, 0.09, 0.09, 8, "Mat_Steel_Brushed")

    # Open-air wooden student self-study tables & benches underneath (IMG_7895 / IMG_7896)
    for ty in (8.0, 13.0, 18.0, 23.0, 28.0):
        for tx in (cx - 2.1, cx + 2.1):
            b.add_box(tx - 1.15, ty - 0.50, 0.72, tx + 1.15, ty + 0.50, 0.79, "Mat_Wood_Teak")
            b.add_box(tx - 1.05, ty - 0.95, 0.44, tx + 1.05, ty - 0.65, 0.50, "Mat_Wood_Teak")
            b.add_box(tx - 1.05, ty + 0.65, 0.44, tx + 1.05, ty + 0.95, 0.50, "Mat_Wood_Teak")
            for lx in (tx - 0.95, tx + 0.95):
                b.add_box(lx - 0.05, ty - 0.42, 0.0, lx + 0.05, ty + 0.42, 0.72, "Mat_Bronze_Frame")

    return b.finalize(col)


def build_building_GD2(materials: dict[str, Any], col: Any) -> Any:
    """Build rear north-west Lecture Hall 2 (GD2) with stepped roof and covered connector to F."""
    s = cs.BUILDINGS_BY_ID["GD2"]
    b = MeshBatch(s.object_name, materials)
    x0, y0, x1, y1, h = s.x0, s.y0, s.x1, s.y1, s.height

    b.add_box(x0 - 0.15, y0 - 0.15, 0.0, x1 + 0.15, y1 + 0.15, 0.65, "Mat_Granite_Dark")
    b.add_box(x0, y0, 0.65, x1, y1, h - 1.8, "Mat_Cream_Plaster")
    # Stepped upper auditorium clerestory roof volume
    b.add_box(x0 + 2.0, y0 + 1.4, h - 1.85, x1 - 2.0, y1 - 1.4, h, "Mat_Cream_Light")
    _add_window_ribbon_y(b, x0 + 2.6, x1 - 2.6, y0 + 1.4, h - 1.45, h - 0.35, -1.0, 2.4, "Mat_Glass_Dark", "Mat_Bronze_Frame")

    # Rhythmic sunshade fins & windows on south/east faces
    _add_window_ribbon_y(b, x0 + 1.5, x1 - 1.5, y0, 1.8, 4.6, -1.0, 2.2, "Mat_Glass_Dark", "Mat_Bronze_Frame")
    _add_window_ribbon_y(b, x0 + 1.5, x1 - 1.5, y0, 5.6, 8.2, -1.0, 2.2, "Mat_Glass_Dark", "Mat_Bronze_Frame")
    n_fins = 12
    for i in range(n_fins + 1):
        fx = x0 + 1.2 + (x1 - x0 - 2.4) * (i / float(n_fins))
        b.add_box(fx - 0.08, y0 - 0.45, 1.5, fx + 0.08, y0 + 0.20, h - 2.0, "Mat_Fin_Red_GD1")

    # Covered breezeway connecting south face of GD2 (y=49.0) toward north face of F (clears F's north eaves at y=47.20)
    b.add_box(-55.5, 47.42, 0.0, -50.5, y0, 0.20, "Mat_Paving_Light")
    b.add_box(-55.8, 47.42, 3.45, -50.2, y0 + 0.2, 3.85, "Mat_Cream_Light")
    for cx in (-55.4, -50.6):
        b.add_box(cx - 0.16, 47.95, 0.20, cx + 0.16, 48.35, 3.45, "Mat_Cream_Plaster")

    return b.finalize(col)


# ---------------------------------------------------------------------------
# Site, Roads, Gates, Landscape Trees, Flagpole & Street Furniture
# ---------------------------------------------------------------------------
def build_site_and_roads(materials: dict[str, Any], col: Any) -> Any:
    """Build architectural presentation ground pad, Nguyen Van Cu street, drives, and walkways."""
    b = MeshBatch("Ground_Campus_Base", materials)
    sb = cs.SITE_BASE_BOUNDS
    sx0, sx1, sy0, sy1 = sb["x0"], sb["x1"], sb["y0"], sb["y1"]

    # Clean thick architectural maquette base slab (strictly below street asphalt Z=-0.18)
    b.add_box(sx0, sy0, -1.60, sx1, sy1, -0.18, "Mat_Base_Surround")
    # Main campus yard datum slab (extends cleanly behind Building F & GD2 to Y=61.5)
    b.add_box(-73.0, -43.0, -0.18, 74.0, 61.5, 0.00, "Mat_Paving_Courtyard")

    # 1. Nguyen Van Cu avenue (-Y street front) + dropped-curb parking driveway + road markings + zebra crosswalk
    b.add_box(sx0, -58.5, -0.18, sx1, -48.0, -0.08, "Mat_Asphalt_Road")
    b.add_box(sx0, sy0, -0.18, sx1, -58.5, 0.02, "Mat_Paving_Light")  # opposite sidewalk strip
    # Curb stones along street edge of Nguyen Van Cu (split cleanly at Right Parking Gate driveway X=45.8..54.0!)
    b.add_box(sx0, -48.18, -0.18, 45.8, -47.82, 0.07, "Mat_Granite_Dark")
    b.add_box(54.0, -48.18, -0.18, sx1, -47.82, 0.07, "Mat_Granite_Dark")
    # Explicit watertight sloped wedge apron (1.00 m run = exact 10.2% slope) matching street asphalt
    # (Z=-0.08 @ Y=-48.20) and driveway top (Z=+0.022 @ Y=-47.20) with zero bump at either end!
    b.add_slope_wedge_y(45.8, 54.0, -48.20, -47.20, -0.16, -0.08, 0.022, "Mat_Granite_Dark")
    # Dashed white centerline along Nguyen Van Cu (cleanly proud of asphalt -0.08)
    for dx in range(-72, 74, 8):
        b.add_box(dx, -53.40, -0.08, dx + 4.2, -53.10, -0.065, "Mat_Road_Marking")
    # Solid road edge lines
    b.add_box(sx0, -48.45, -0.08, sx1, -48.28, -0.065, "Mat_Road_Marking")
    b.add_box(sx0, -58.22, -0.08, sx1, -58.05, -0.065, "Mat_Road_Marking")
    # Zebra pedestrian crosswalk right in front of Main Gate 227 (X = 1.0..9.0)
    for zx in range(1, 10):
        b.add_box(zx - 0.25, -57.7, -0.08, zx + 0.30, -48.8, -0.064, "Mat_Road_Marking")

    # 2. Nguyen Van Cu Sidewalk (Y = -48..-43, split cleanly at Right Parking Gate driveway X=45.8..54.0)
    b.add_box(sx0, -48.0, -0.18, 45.8, -43.0, 0.045, "Mat_Paving_Light")
    b.add_box(54.0, -48.0, -0.18, sx1, -43.0, 0.045, "Mat_Paving_Light")

    # 3. Internal Campus Asphalt Drives (strictly non-overlapping segments -> zero Cycles coplanar Z-fighting!)
    # Continuous Right-side Parking Gate Drive (+X): uses explicit coordinates (same helper as wedge)
    # so vertices at Y=-47.20, Z=+0.022 are bit-for-bit identical in float32 (zero microgap!).
    b.add_slope_wedge_y(45.8, 54.0, -47.20, 45.0, -0.18, 0.022, 0.022, "Mat_Asphalt_Road")
    # Cross-Campus Spine Road (cleanly meets Right Parking Drive at X=45.8 with zero overlap!)
    b.add_box(-56.5, -18.5, -0.02, 45.8, -11.2, 0.022, "Mat_Asphalt_Road")
    # B–A Courtyard Loop Drive (starts cleanly past the Flagpole entry apron at Y=-4.2)
    b.add_box(-3.2, -4.2, -0.02, 13.2, 34.0, 0.022, "Mat_Asphalt_Road")

    # 4. Crisp Light-Granite Pedestrian Routes (proud of drives -> zero Z-fighting!)
    # Central Ceremonial Main Gate Promenade (X = 1.0..9.0, ends cleanly at Cross-Campus Spine Road Y=-18.5)
    b.add_box(1.0, -43.0, 0.00, 9.0, -18.5, 0.055, "Mat_Paving_Light")
    # Decorative subtle dark granite border strips flanking the Main Gate Promenade
    b.add_box(0.85, -43.0, 0.00, 1.12, -18.5, 0.062, "Mat_Granite_Dark")
    b.add_box(8.88, -43.0, 0.00, 9.15, -18.5, 0.062, "Mat_Granite_Dark")
    # Ceremonial Flagpole Entry Apron just INSIDE B–A Courtyard mouth (clear of cross road Y=-18.5..-11.2!)
    b.add_box(-3.2, -11.2, 0.00, 13.2, -4.2, 0.048, "Mat_Paving_Light")
    # Left ATM & Side Pedestrian Path (-X, beside Building I toward open left courtyard & Building H)
    b.add_box(-56.5, -43.0, 0.00, -49.0, -18.5, 0.048, "Mat_Paving_Light")
    # Front Building I grand forecourt paving
    b.add_box(-49.0, -43.0, 0.00, -7.0, -36.0, 0.048, "Mat_Paving_Light")
    # Clear flat ground-level approach plaza right up to GD1's west doors & Info Office (NO stairs!)
    b.add_box(15.0, -43.0, 0.00, 45.6, -30.0, 0.045, "Mat_Paving_Light")
    b.add_box(15.0, -30.0, 0.00, 20.25, -18.5, 0.045, "Mat_Paving_Light")
    # Front IT Center pedestrian apron (right of Right Parking Drive X=54.0)
    b.add_box(54.2, -43.0, 0.00, 69.5, -36.0, 0.045, "Mat_Paving_Light")
    # Open left courtyard / Inner C pedestrian promenade & cross paths (split cleanly -> zero coplanar overlap!)
    b.add_box(-45.5, -11.2, 0.00, -40.5, 36.0, 0.055, "Mat_Paving_Light")
    b.add_box(-50.0, 12.8, 0.00, -45.5, 17.8, 0.055, "Mat_Paving_Light")
    b.add_box(-40.5, 12.8, 0.00, -36.0, 17.8, 0.055, "Mat_Paving_Light")
    # Open paved terrace across vacated front-left space south of Building H (no invented blocks)
    b.add_box(-64.0, -11.2, 0.00, -50.0, 17.8, 0.042, "Mat_Paving_Light")
    # B–A Courtyard perimeter tiled walkways
    b.add_box(-5.0, -11.0, 0.00, -3.2, 36.0, 0.055, "Mat_Paving_Light")
    b.add_box(13.2, -11.0, 0.00, 15.0, 36.0, 0.055, "Mat_Paving_Light")

    # 5. Landscaped Green Planting Beds & Brick Tree Planters
    # Twin tree row planting strips in Main Plaza
    b.add_box(-4.2, -39.5, 0.00, -0.3, -15.0, 0.28, "Mat_Paving_Light")
    b.add_box(-3.9, -39.2, 0.15, -0.6, -15.3, 0.30, "Mat_Soil_Grass")
    b.add_box(10.3, -39.5, 0.00, 14.2, -15.0, 0.28, "Mat_Paving_Light")
    b.add_box(10.6, -39.2, 0.15, 13.9, -15.3, 0.30, "Mat_Soil_Grass")
    # Front-right GD1 garden bed (cleanly left of Info Office X=37.5)
    b.add_box(19.5, -40.2, 0.00, 35.8, -34.2, 0.25, "Mat_Paving_Light")
    b.add_box(19.8, -39.9, 0.12, 35.5, -34.5, 0.27, "Mat_Soil_Grass")
    # Open landscaped green lawn island in the vacated front-left plot south of Building H (Canteen removed)
    b.add_box(-61.5, -8.5, 0.042, -53.5, 12.5, 0.22, "Mat_Paving_Light")
    b.add_box(-61.1, -8.1, 0.12, -53.9, 12.1, 0.25, "Mat_Soil_Grass")
    # Inner C Courtyard lush lawn beds on both sides of the central stone walkway
    for gy0, gy1 in ((-8.5, 11.2), (19.2, 33.0)):
        b.add_box(-49.2, gy0, 0.00, -45.9, gy1, 0.20, "Mat_Brick_Planter")
        b.add_box(-48.9, gy0 + 0.25, 0.10, -46.2, gy1 - 0.25, 0.22, "Mat_Soil_Grass")
        b.add_box(-40.1, gy0, 0.00, -36.8, gy1, 0.20, "Mat_Brick_Planter")
        b.add_box(-39.8, gy0 + 0.25, 0.10, -37.1, gy1 - 0.25, 0.22, "Mat_Soil_Grass")

    # Iconic brick-walled octagonal planter around the giant B–A Courtyard Rain Tree (IMG_7890 / IMG_7891)
    b.add_cylinder(4.6, 27.2, 0.0, 0.62, 3.25, 3.25, 8, "Mat_Brick_Planter", smooth=False)
    b.add_cylinder(4.6, 27.2, 0.50, 0.66, 2.95, 2.95, 8, "Mat_Soil_Grass", smooth=False)
    # Brick planter around the ancient A–E Alley tree (IMG_7898 / IMG_7901)
    b.add_cylinder(30.0, 29.0, 0.0, 0.58, 1.85, 1.85, 6, "Mat_Brick_Planter", smooth=False)
    b.add_cylinder(30.0, 29.0, 0.48, 0.62, 1.58, 1.58, 6, "Mat_Soil_Grass", smooth=False)

    return b.finalize(col)


def build_gates_and_fence(materials: dict[str, Any], col: Any) -> Any:
    """Build Nguyen Van Cu fence, Main Gate 227, Right Parking Gate (+X), and Left ATM/Side Path (-X)."""
    b = MeshBatch("Perimeter_Fence_and_Gates", materials)
    y_f = -43.0

    # Front street fence segments (openings: Left ATM -53, Main Gate 227 -1.3..17.0 with clear bay 0.8..9.2, Right Parking Gate +50)
    fence_spans = [
        (-72.0, -56.0),
        (-50.0, -1.3),
        (17.0, 45.8),
        (54.2, 72.0),
    ]
    for fx0, fx1 in fence_spans:
        # Low crisp white masonry dwarf wall
        b.add_box(fx0, y_f - 0.22, 0.0, fx1, y_f + 0.22, 0.88, "Mat_Crisp_White")
        b.add_box(fx0, y_f - 0.26, 0.82, fx1, y_f + 0.26, 0.94, "Mat_Paving_Light")
        # Horizontal iron fence rails
        b.add_box(fx0, y_f - 0.04, 1.10, fx1, y_f + 0.04, 1.18, "Mat_Bronze_Frame")
        b.add_box(fx0, y_f - 0.04, 2.08, fx1, y_f + 0.04, 2.16, "Mat_Bronze_Frame")
        # Masonry piers every ~4.5 m + clean iron bars
        n_piers = max(2, int(round((fx1 - fx0) / 4.5)))
        for i in range(n_piers + 1):
            px = fx0 + (fx1 - fx0) * (i / float(n_piers))
            b.add_box(px - 0.26, y_f - 0.28, 0.0, px + 0.26, y_f + 0.28, 2.35, "Mat_Crisp_White")
            b.add_box(px - 0.32, y_f - 0.34, 2.32, px + 0.32, y_f + 0.34, 2.46, "Mat_Paving_Light")
        n_pickets = max(4, int((fx1 - fx0) / 0.45))
        for i in range(1, n_pickets):
            rx = fx0 + (fx1 - fx0) * (i / float(n_pickets))
            b.add_box(rx - 0.02, y_f - 0.02, 0.92, rx + 0.02, y_f + 0.02, 2.24, "Mat_Bronze_Frame")

    # Side & rear perimeter boundary walls (neat clean enclosure aligned to Y=61.5 behind Building F & GD2)
    b.add_box(-72.2, -43.0, 0.0, -71.8, 61.5, 2.4, "Mat_Cream_Light")
    b.add_box(71.8, -43.0, 0.0, 72.2, 61.5, 2.4, "Mat_Cream_Light")
    b.add_box(-72.2, 61.1, 0.0, 72.2, 61.5, 2.4, "Mat_Cream_Light")

    # 1. Iconic MAIN GATE 227 NGUYEN VAN CU (vid0.jpg / 20261225_165435.mp4 00:04):
    # Open sky above entrance (NO overhead spanning roof!), wide 8.4 m unobstructed opening X=0.8..9.2
    # centered at X=5.0 aligned with crosswalk & Main Gate Promenade (X=1.0..9.0)!
    # Left white masonry gate pillar (X=-1.2..+0.8) with readable 3D mesh lettering '227'
    b.add_box(-1.2, y_f - 0.65, 0.0, 0.8, y_f + 0.65, 3.65, "Mat_Crisp_White")
    b.add_box(-1.32, y_f - 0.74, 3.65, 0.92, y_f + 0.74, 3.86, "Mat_Paving_Light")
    b.add_block_text("227", (-0.2, y_f - 0.65, 2.70), "-Y", char_size=0.46, char_step=0.48, depth=0.09, mat="Mat_HCMUS_Blue")
    b.add_box(-0.85, y_f - 0.70, 2.26, 0.45, y_f - 0.64, 2.33, "Mat_HCMUS_Blue")

    # Dark wrought-iron open gate leaves swung inward cleanly along the outer edges (X=0.92 & X=9.08 -> X=1..9 clear!)
    for gx_leaf in (0.92, 9.08):
        b.add_box(gx_leaf - 0.07, y_f + 0.45, 0.15, gx_leaf + 0.07, y_f + 3.45, 0.27, "Mat_Bronze_Frame")
        b.add_box(gx_leaf - 0.07, y_f + 0.45, 2.32, gx_leaf + 0.07, y_f + 3.45, 2.46, "Mat_Bronze_Frame")
        b.add_box(gx_leaf - 0.07, y_f + 0.45, 1.25, gx_leaf + 0.07, y_f + 3.45, 1.35, "Mat_Bronze_Frame")
        for k in range(11):
            py_bar = y_f + 0.55 + k * 0.28
            b.add_box(gx_leaf - 0.03, py_bar - 0.025, 0.25, gx_leaf + 0.03, py_bar + 0.025, 2.52, "Mat_Bronze_Frame")

    # Intermediate white masonry gate pier (right edge of unobstructed 8.4 m bay, X=9.2..10.5)
    b.add_box(9.2, y_f - 0.58, 0.0, 10.5, y_f + 0.58, 3.55, "Mat_Crisp_White")
    b.add_box(9.10, y_f - 0.66, 3.55, 10.60, y_f + 0.66, 3.74, "Mat_Paving_Light")

    # Right iconic white-and-blue HCMUS monument sign wall (X=10.8..16.8, completely clear of X=1..9 promenade!)
    b.add_box(10.8, y_f - 0.55, 0.0, 16.8, y_f + 0.55, 1.48, "Mat_Crisp_White")
    b.add_box(10.8, y_f - 0.55, 1.48, 11.02, y_f + 0.55, 3.74, "Mat_Crisp_White")
    b.add_box(16.58, y_f - 0.55, 1.48, 16.8, y_f + 0.55, 3.74, "Mat_Crisp_White")
    b.add_box(11.02, y_f - 0.42, 1.48, 16.58, y_f + 0.55, 3.74, "Mat_Crisp_White")
    # Bold royal HCMUS blue sign face + crisp white cornice + blue crown stripe
    b.add_box(11.02, y_f - 0.60, 1.48, 16.58, y_f - 0.42, 3.74, "Mat_HCMUS_Blue")
    b.add_box(10.72, y_f - 0.64, 3.74, 16.88, y_f + 0.62, 3.96, "Mat_Crisp_White")
    b.add_box(10.76, y_f - 0.66, 3.96, 16.84, y_f + 0.60, 4.15, "Mat_HCMUS_Blue")
    # Official HCMUS gate logo (hcmus-gate-logo.png, 206x65) converted from alpha runs to crisp
    # white front-facing planar quads inside the same gate mesh batch (aspect ratio preserved!)
    logo_path = SCRIPT_DIR / cs.GATE_LOGO_FILENAME
    logo_px_w, logo_px_h, alpha_runs = load_logo_alpha_runs(logo_path)
    logo_cx = 13.80
    logo_cz = 2.61
    max_w, max_h = 5.10, 1.85
    aspect = logo_px_w / float(logo_px_h)
    if max_w / max_h > aspect:
        logo_h = max_h
        logo_w = logo_h * aspect
    else:
        logo_w = max_w
        logo_h = logo_w / aspect
    lx0 = logo_cx - 0.5 * logo_w
    lz0 = logo_cz - 0.5 * logo_h
    pw_m = logo_w / float(logo_px_w)
    ph_m = logo_h / float(logo_px_h)
    y_logo = y_f - 0.625
    for row, rx0, rx1 in alpha_runs:
        b.add_front_y_quad(
            lx0 + rx0 * pw_m,
            lx0 + rx1 * pw_m,
            y_logo,
            lz0 + row * ph_m,
            lz0 + (row + 1) * ph_m,
            "Mat_Crisp_White",
        )

    # Compact white-and-glass security guard house tucked behind right monument wall (clear of tree row X=12.2)
    b.add_box(13.8, y_f + 0.85, 0.0, 16.4, y_f + 3.05, 2.85, "Mat_Crisp_White")
    b.add_box(13.72, y_f + 1.15, 1.15, 16.48, y_f + 2.75, 2.25, "Mat_Glass_Dark")
    b.add_box(13.6, y_f + 0.65, 2.85, 16.6, y_f + 3.25, 3.05, "Mat_HCMUS_Blue")

    # 2. RIGHT PARKING GATE (+X, CỔNG VÀO BÃI GIỮ XE between GD1/Info and IT Center, X = +50.0)
    g_park = next(g for g in cs.GATES if g.id == "GATE_PARKING")
    px = g_park.x_center
    pw = g_park.width
    b.add_box(px - pw * 0.5 - 0.45, y_f - 0.45, 0.0, px - pw * 0.5 + 0.45, y_f + 0.45, 4.15, "Mat_Crisp_White")
    b.add_box(px + pw * 0.5 - 0.45, y_f - 0.45, 0.0, px + pw * 0.5 + 0.45, y_f + 0.45, 4.15, "Mat_Crisp_White")
    b.add_box(px - pw * 0.5 - 0.65, y_f - 0.65, 3.75, px + pw * 0.5 + 0.65, y_f + 0.65, 4.42, "Mat_Crisp_White")
    b.add_box(px - 3.5, y_f - 0.72, 3.86, px + 3.5, y_f - 0.60, 4.35, "Mat_HCMUS_Blue")
    b.add_box(px - 2.6, y_f - 0.76, 4.02, px + 2.6, y_f - 0.68, 4.20, "Mat_Crisp_White")
    # Parking guard booth & raised open red barrier arm (tucked on right side, protecting centered 2.5m x 2.1m driveway)
    b.add_box(px + pw * 0.5 - 2.0, y_f + 0.65, 0.0, px + pw * 0.5 - 0.35, y_f + 2.45, 2.55, "Mat_Crisp_White")
    b.add_box(px + pw * 0.5 - 2.06, y_f + 0.95, 1.15, px + pw * 0.5 - 0.30, y_f + 2.15, 2.10, "Mat_Glass_Dark")
    # Barrier housing pedestal + visible raised open red barrier arm (~82 deg upright, completely clear of X=48.65..51.35)
    b.add_box(px + 2.35, y_f + 0.36, 0.022, px + 2.65, y_f + 0.60, 1.02, "Mat_Crisp_White")
    b.add_oriented_box((px + 2.67, y_f + 0.48, 2.24), (0.11, 0.10, 2.52), (0.0, 8.0, 0.0), "Mat_Sign_Red")

    # 3. LEFT ATM KIOSK & SIDE PATH (-X, beside Building I; no parking sign or barrier)
    g_left = next(g for g in cs.GATES if g.id == "GATE_LEFT_ATM")
    lx = g_left.x_center
    lw = g_left.width
    b.add_box(lx - lw * 0.5 - 0.35, y_f - 0.35, 0.0, lx - lw * 0.5 + 0.35, y_f + 0.35, 3.35, "Mat_Crisp_White")
    b.add_box(lx + lw * 0.5 - 0.35, y_f - 0.35, 0.0, lx + lw * 0.5 + 0.35, y_f + 0.35, 3.35, "Mat_Crisp_White")
    b.add_box(lx - lw * 0.5 - 0.45, y_f - 0.42, 3.15, lx + lw * 0.5 + 0.45, y_f + 0.42, 3.55, "Mat_Crisp_White")
    # Compact modern ATM kiosk booth tucked cleanly beside the left side path (real 3D 'ATM' lettering)
    b.add_box(lx + lw * 0.5 + 0.35, y_f - 0.35, 0.0, lx + lw * 0.5 + 2.85, y_f + 1.65, 2.85, "Mat_Crisp_White")
    b.add_box(lx + lw * 0.5 + 0.30, y_f - 0.42, 2.25, lx + lw * 0.5 + 2.90, y_f + 0.20, 2.80, "Mat_HCMUS_Blue")
    b.add_block_text("ATM", (lx + lw * 0.5 + 1.60, y_f - 0.42, 2.52), "-Y", char_size=0.34, char_step=0.38, depth=0.06, mat="Mat_Crisp_White")
    b.add_box(lx + lw * 0.5 + 0.65, y_f - 0.40, 0.90, lx + lw * 0.5 + 2.55, y_f - 0.25, 2.05, "Mat_Glass_IT_Blue")

    return b.finalize(col)


def _add_sculpted_tree(b: MeshBatch, t: cs.TreeSpec) -> None:
    """Add an architectural sculptural shade tree with branching trunk & multi-lobe 3-tone crown."""
    rng = random.Random(t.seed)
    cx, cy = t.x, t.y
    h = t.height
    cr = t.canopy_radius

    if t.style == "rain_tree":
        # Monumental spreading B–A courtyard ancient rain tree (IMG_7888 / IMG_7890 / IMG_7891)
        trunk_h = h * 0.44
        b.add_cylinder(cx, cy, 0.45, trunk_h, 0.68, 0.46, 10, "Mat_Bark", smooth=True, tilt_deg=(4.0, -5.0, 0.0))
        # Dramatic gnarled wide-spreading primary boughs
        boughs = [
            (-2.6, -1.8, 0.68, -28.0, -24.0),
            (2.8, -1.4, 0.72, 26.0, -18.0),
            (-2.4, 2.2, 0.74, -22.0, 26.0),
            (2.5, 2.0, 0.70, 24.0, 22.0),
            (0.0, 0.2, 0.80, 4.0, -4.0),
        ]
        for bx, by, zf, tx, ty in boughs:
            b.add_cylinder(cx + bx * 0.45, cy + by * 0.45, trunk_h - 0.6, h * zf, 0.32, 0.16, 8, "Mat_Bark", smooth=True, tilt_deg=(ty, tx, 0.0))
        # Wide layered parasol foliage clusters (deep underside + mid body + sunlit top lobes)
        lobe_offsets = [
            (0.0, 0.0, h * 0.82, cr * 0.68, cr * 0.64, h * 0.24, "Mat_Foliage_Light"),
            (-cr * 0.48, -cr * 0.22, h * 0.72, cr * 0.52, cr * 0.48, h * 0.20, "Mat_Foliage_Mid"),
            (cr * 0.48, -cr * 0.18, h * 0.74, cr * 0.50, cr * 0.46, h * 0.20, "Mat_Foliage_Mid"),
            (-cr * 0.42, cr * 0.36, h * 0.70, cr * 0.52, cr * 0.48, h * 0.20, "Mat_Foliage_Deep"),
            (cr * 0.42, cr * 0.34, h * 0.73, cr * 0.48, cr * 0.46, h * 0.19, "Mat_Foliage_Mid"),
            (0.0, -cr * 0.46, h * 0.68, cr * 0.44, cr * 0.40, h * 0.17, "Mat_Foliage_Deep"),
            (0.0, cr * 0.45, h * 0.66, cr * 0.46, cr * 0.42, h * 0.18, "Mat_Foliage_Deep"),
            (-cr * 0.22, -cr * 0.10, h * 0.88, cr * 0.38, cr * 0.36, h * 0.15, "Mat_Foliage_Light"),
            (cr * 0.24, cr * 0.12, h * 0.87, cr * 0.36, cr * 0.34, h * 0.15, "Mat_Foliage_Light"),
        ]
        for ox, oy, oz, rx, ry, rz, mat in lobe_offsets:
            b.add_icosphere((cx + ox, cy + oy, oz), (rx, ry, rz), 2, mat, smooth=True, rot_deg=(0.0, 0.0, rng.uniform(0, 180)))
        return

    # Standard mature campus shade trees (varied height, tilt, multi-lobe silhouette)
    trunk_h = h * (0.48 if t.style == "alley_ancient" else 0.42)
    r_base = 0.34 if t.style == "alley_ancient" else 0.24
    r_top = r_base * 0.58
    b.add_cylinder(
        cx, cy, 0.0, trunk_h, r_base, r_top, 8, "Mat_Bark", smooth=True,
        tilt_deg=(rng.uniform(-4, 4), rng.uniform(-4, 4), 0.0),
    )
    # 3 slim upper branches supporting the crown
    for k in range(3):
        ang = rng.uniform(0, math.tau) + k * (math.tau / 3.0)
        dx = math.cos(ang) * cr * 0.24
        dy = math.sin(ang) * cr * 0.24
        b.add_cylinder(
            cx + dx * 0.5, cy + dy * 0.5, trunk_h - 0.5, h * 0.66, r_top * 0.72, r_top * 0.35,
            6, "Mat_Bark", smooth=True, tilt_deg=(math.sin(ang) * 18.0, -math.cos(ang) * 18.0, 0.0),
        )

    # Multi-lobe varied crown (1 central + 4-5 perimeter lobes + 1 sunlit cap)
    crown_z = h * 0.68
    b.add_icosphere((cx, cy, crown_z), (cr * 0.74, cr * 0.72, h * 0.24), 2, "Mat_Foliage_Mid", smooth=True)
    n_lobes = 5 if t.style == "shade_plaza" else 4
    palette = ("Mat_Foliage_Deep", "Mat_Foliage_Mid", "Mat_Foliage_Light")
    for k in range(n_lobes):
        ang = rng.uniform(-0.25, 0.25) + k * (math.tau / n_lobes)
        dist = cr * rng.uniform(0.34, 0.48)
        ox = cx + math.cos(ang) * dist
        oy = cy + math.sin(ang) * dist
        oz = crown_z + rng.uniform(-h * 0.08, h * 0.09)
        lr = cr * rng.uniform(0.42, 0.56)
        lz = h * rng.uniform(0.15, 0.22)
        mat = palette[2] if oz > crown_z + 0.15 else palette[k % 2]
        b.add_icosphere((ox, oy, oz), (lr, lr * rng.uniform(0.88, 1.12), lz), 2, mat, smooth=True)
    # Sun-catching top cap
    b.add_icosphere(
        (cx + rng.uniform(-0.4, 0.4), cy + rng.uniform(-0.4, 0.4), h * 0.85),
        (cr * 0.52, cr * 0.48, h * 0.16),
        2, "Mat_Foliage_Light", smooth=True,
    )


def build_tree_groups(materials: dict[str, Any], col: Any) -> list[Any]:
    """Batch campus trees into 3 clean zone objects in ``03_Landscape_and_Trees``."""
    groups: dict[str, list[cs.TreeSpec]] = {}
    for t in cs.TREE_SPECS:
        groups.setdefault(t.group, []).append(t)

    objs = []
    for group_name, trees in groups.items():
        batch = MeshBatch(group_name, materials)
        for t in trees:
            _add_sculpted_tree(batch, t)
        objs.append(batch.finalize(col))
    return objs


def build_flagpole(materials: dict[str, Any], col: Any) -> Any:
    """Build circular tiered granite flagpole pedestal & waving Vietnamese flag (IMG_7887)."""
    b = MeshBatch("Landmark_Flagpole", materials)
    fx, fy = cs.FLAGPOLE_POS

    # 3-tier circular white granite stepped pedestal
    b.add_cylinder(fx, fy, 0.00, 0.24, 2.85, 2.85, 24, "Mat_Paving_Light", smooth=True)
    b.add_cylinder(fx, fy, 0.24, 0.48, 2.35, 2.35, 24, "Mat_Crisp_White", smooth=True)
    b.add_cylinder(fx, fy, 0.48, 0.72, 1.85, 1.85, 24, "Mat_Paving_Light", smooth=True)
    # White anchor plinth around pole base
    b.add_box(fx - 0.32, fy - 0.32, 0.72, fx + 0.32, fy + 0.32, 1.55, "Mat_Crisp_White")
    # Tapered 15.5 m brushed-steel mast + gold finial sphere
    pole_top = 15.8
    b.add_cylinder(fx, fy, 0.72, pole_top, 0.11, 0.055, 12, "Mat_Steel_Brushed", smooth=True)
    b.add_icosphere((fx, fy, pole_top + 0.14), (0.14, 0.14, 0.14), 2, "Mat_Flag_Gold", smooth=True)

    # Gently waving Vietnamese red flag (4 undulating panels + golden star emblem)
    flag_h = 1.85
    flag_z0 = pole_top - 0.25 - flag_h
    seg_w = 0.72
    wave_y = (0.0, 0.12, -0.06, 0.14)
    for i in range(4):
        sx = fx + 0.08 + (i + 0.5) * seg_w
        sy = fy + wave_y[i]
        yaw = 10.0 if i % 2 == 0 else -10.0
        b.add_oriented_box((sx, sy, flag_z0 + 0.5 * flag_h), (seg_w + 0.04, 0.05, flag_h), (0.0, 0.0, yaw), "Mat_Sign_Red")
    # Golden star emblem on both faces of the flag
    star_x = fx + 0.08 + 1.45
    star_z = flag_z0 + 0.5 * flag_h
    b.add_oriented_box((star_x, fy + 0.06, star_z), (0.48, 0.11, 0.48), (0.0, 45.0, 0.0), "Mat_Flag_Gold")
    b.add_oriented_box((star_x, fy + 0.06, star_z), (0.48, 0.11, 0.48), (0.0, 0.0, 0.0), "Mat_Flag_Gold")

    return b.finalize(col)


def build_benches_and_street_props(materials: dict[str, Any], col: Any) -> list[Any]:
    """Build batched white concrete campus benches, directory board, street lamps, and bollards."""
    b_bench = MeshBatch("Campus_Benches_and_Planters", materials)
    for bench in cs.BENCH_SPECS:
        yaw = math.radians(bench.yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)

        def _loc(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
            return (bench.x + lx * c - ly * s, bench.y + lx * s + ly * c, lz)

        # Seat slab, angled backrest, and twin concrete legs
        b_bench.add_oriented_box(_loc(0.0, 0.0, 0.46), (1.75, 0.50, 0.09), (0.0, 0.0, bench.yaw_deg), "Mat_Crisp_White")
        b_bench.add_oriented_box(_loc(0.0, -0.22, 0.76), (1.75, 0.09, 0.48), (-12.0, 0.0, bench.yaw_deg), "Mat_Crisp_White")
        for lx in (-0.62, 0.62):
            b_bench.add_oriented_box(_loc(lx, 0.0, 0.22), (0.12, 0.46, 0.44), (0.0, 0.0, bench.yaw_deg), "Mat_Paving_Light")

    # Small decorative shrub clusters inside Main Plaza twin tree beds & GD1 garden
    for sy in (-39.0, -33.5, -26.5, -19.5):
        for sx in (-2.2, 12.2):
            b_bench.add_icosphere((sx, sy, 0.65), (0.85, 0.95, 0.48), 1, "Mat_Foliage_Deep", smooth=True)
    for sx in (21.5, 25.5, 29.5, 34.5):
        b_bench.add_icosphere((sx, -38.8, 0.55), (0.80, 0.75, 0.42), 1, "Mat_Foliage_Deep", smooth=True)
    obj_benches = b_bench.finalize(col)

    b_props = MeshBatch("Campus_Signage_and_StreetFurniture", materials)
    # Street lamps along Nguyen Van Cu sidewalk (clear of Gate 227 pillars/HCMUS wall, Right Parking Gate +50, and Left ATM -53)
    lamp_coords = [
        (-66.0, -47.4), (-44.0, -47.4), (-22.0, -47.4), (-3.2, -47.4),
        (18.6, -47.4), (31.0, -47.4), (44.0, -47.4), (56.5, -47.4), (69.0, -47.4),
        (0.6, -34.0), (0.6, -21.0), (9.4, -34.0), (9.4, -21.0),
    ]
    for lx, ly in lamp_coords:
        pole_h = 6.2 if ly < -44.0 else 4.2
        b_props.add_cylinder(lx, ly, 0.0, pole_h, 0.09, 0.055, 8, "Mat_Bronze_Frame", smooth=True)
        b_props.add_box(lx - 0.06, ly - 0.55, pole_h - 0.12, lx + 0.06, ly + 0.08, pole_h, "Mat_Bronze_Frame")
        b_props.add_box(lx - 0.22, ly - 0.68, pole_h - 0.18, lx + 0.22, ly - 0.28, pole_h - 0.06, "Mat_Lamp_Glow")

    # Campus directory map stand near Building B south-east corner (observed in IMG_7883.HEIC!)
    b_props.add_cylinder(-4.6, -12.4, 0.0, 2.2, 0.06, 0.06, 8, "Mat_Steel_Brushed")
    b_props.add_cylinder(-2.8, -12.4, 0.0, 2.2, 0.06, 0.06, 8, "Mat_Steel_Brushed")
    b_props.add_box(-4.65, -12.48, 1.05, -2.75, -12.32, 2.15, "Mat_Crisp_White")
    b_props.add_box(-4.55, -12.52, 1.92, -2.85, -12.46, 2.10, "Mat_HCMUS_Blue")

    # Sleek pedestrian bollards flanking the Main Gate Promenade entrance (clear of X=1..9 corridor & open gate leaves)
    for bx in (0.6, 9.4):
        b_props.add_cylinder(bx, -39.2, 0.0, 0.85, 0.09, 0.08, 8, "Mat_Steel_Brushed", smooth=True)

    obj_props = b_props.finalize(col)
    return [obj_benches, obj_props]


# ---------------------------------------------------------------------------
# Art-Directed Daylight Lighting, World Sky & Cameras
# ---------------------------------------------------------------------------
def setup_lighting_and_world(scene: Any, col: Any) -> Any:
    """Configure crisp art-directed warm-sun / cool-sky tropical daylight with soft shadows."""
    # World Sky Shader (clean procedural sky dome: warm pale horizon -> cool azure zenith)
    world = bpy.data.worlds.new("World_HCMUS_Daylight")
    scene.world = world
    if hasattr(world, "use_nodes") and not world.use_nodes:
        try:
            world.use_nodes = True
        except Exception:
            pass
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_range = nt.nodes.new("ShaderNodeMapRange")
    map_range.clamp = True
    map_range.inputs["From Min"].default_value = 0.0
    map_range.inputs["From Max"].default_value = 0.55
    map_range.inputs["To Min"].default_value = 0.0
    map_range.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.86, 0.90, 0.95, 1.0)  # Soft luminous horizon
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.24, 0.52, 0.90, 1.0)  # Cool azure zenith sky fill

    bg_bounce = nt.nodes.new("ShaderNodeBackground")
    bg_bounce.inputs["Strength"].default_value = 1.25  # Cool-blue fill inside architectural shadows

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.82, 0.89, 0.96, 1.0)  # Clean bright sky backdrop for camera rays
    bg_cam.inputs["Strength"].default_value = 1.05

    light_path = nt.nodes.new("ShaderNodeLightPath")
    mix_shader = nt.nodes.new("ShaderNodeMixShader")
    out_world = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], map_range.inputs["Value"])
    nt.links.new(map_range.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_bounce.inputs["Color"])
    nt.links.new(light_path.outputs["Is Camera Ray"], mix_shader.inputs["Fac"])
    nt.links.new(bg_bounce.outputs["Background"], mix_shader.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_shader.inputs[2])
    nt.links.new(mix_shader.outputs["Shader"], out_world.inputs["Surface"])

    # Warm crisp afternoon Key Sun raking from south-west across south & west facades
    # (separates sunlit south/west faces from cool-blue sky-shaded east faces!)
    sun_data = bpy.data.lights.new(name="Sun_Key_Daylight", type="SUN")
    sun_data.energy = 4.4
    sun_data.color = (1.0, 0.93, 0.82)  # Warm golden-daylight key
    sun_data.angle = math.radians(2.6)  # Crisp yet soft architectural shadow penumbra
    sun_obj = bpy.data.objects.new(name="Sun_Key_Daylight", object_data=sun_data)
    sun_obj.location = (-60.0, -70.0, 90.0)
    sun_dir = Vector((0.52, 0.60, -0.61)).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sun_obj)
    return sun_obj


def setup_cameras(scene: Any, col: Any) -> dict[str, Any]:
    """Create overview, orthographic top-view, and eye-level walkthrough cameras."""
    cam_objs: dict[str, Any] = {}
    for spec in cs.CAMERAS:
        cam_data = bpy.data.cameras.new(name=spec.name)
        cam_data.type = spec.camera_type
        cam_data.clip_start = 0.2
        cam_data.clip_end = 1000.0
        cam_data.sensor_width = 36.0
        if spec.camera_type == "ORTHO":
            cam_data.ortho_scale = spec.ortho_scale
        else:
            cam_data.lens = spec.lens_mm

        cam_obj = bpy.data.objects.new(name=spec.name, object_data=cam_data)
        cam_obj.location = Vector(spec.location)
        direction = Vector(spec.target) - Vector(spec.location)
        if direction.length > 1e-6:
            if abs(direction.normalized().z) > 0.999:
                cam_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            else:
                cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(cam_obj)
        cam_objs[spec.name] = cam_obj

    scene.camera = cam_objs["Cam_Overview_34"]
    return cam_objs


def configure_default_viewports(scene: Any | None = None) -> int:
    """Configure saved 3D Viewports to Solid Material colors, studio shadows, overlays off, framed on whole model."""
    vp = cs.VIEWPORT_DEFAULT
    eye = Vector(vp["eye"])
    target = Vector(vp["target"])
    view_dist = (eye - target).length
    view_rot = (target - eye).to_track_quat("-Z", "Y")

    # Align Solid-mode studio soft shadows with our elevated daylight key direction
    active_scene = scene or bpy.context.scene
    if active_scene is not None and hasattr(active_scene, "display"):
        try:
            active_scene.display.light_direction = Vector((-0.52, -0.60, 0.61)).normalized()
            active_scene.display.shadow_shift = 0.10
            active_scene.display.shadow_focus = 0.0
        except Exception:
            pass

    # Ensure Layout workspace is active when opening Campus.blend
    layout_ws = bpy.data.workspaces.get("Layout")
    if layout_ws is not None and bpy.context.window is not None:
        try:
            bpy.context.window.workspace = layout_ws
        except Exception:
            pass

    screens: list[Any] = []
    seen_screen_ids: set[int] = set()
    for scr in list(bpy.data.screens) + [s for ws in bpy.data.workspaces for s in ws.screens]:
        sid = id(scr)
        if sid not in seen_screen_ids:
            seen_screen_ids.add(sid)
            screens.append(scr)

    configured = 0
    for screen in screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                shading = space.shading
                shading.type = vp["shading_type"]
                try:
                    shading.light = vp["light"]
                except Exception:
                    pass
                try:
                    shading.color_type = vp["color_type"]
                except Exception:
                    pass
                try:
                    shading.show_shadows = True
                    shading.shadow_intensity = float(vp["shadow_intensity"])
                except Exception:
                    pass
                try:
                    shading.show_cavity = True
                    shading.cavity_type = "WORLD"
                except Exception:
                    pass
                try:
                    shading.show_specular_highlight = True
                except Exception:
                    pass
                try:
                    shading.background_type = "VIEWPORT"
                    shading.background_color = tuple(vp["background_color"])
                except Exception:
                    pass

                # Disable grid & clutter overlays so opening Campus.blend shows clean finished miniature
                overlay = space.overlay
                overlay.show_overlays = False
                for attr in (
                    "show_floor",
                    "show_axis_x",
                    "show_axis_y",
                    "show_cursor",
                    "show_extras",
                    "show_relationship_lines",
                ):
                    if hasattr(overlay, attr):
                        try:
                            setattr(overlay, attr, False)
                        except Exception:
                            pass

                space.lens = float(vp["lens_mm"])
                space.clip_start = 0.2
                space.clip_end = 1000.0

                r3d = space.region_3d
                if r3d is not None:
                    r3d.view_perspective = "PERSP"
                    r3d.view_location = target.copy()
                    r3d.view_distance = float(view_dist)
                    r3d.view_rotation = view_rot.copy()
                configured += 1
    return configured


def configure_cycles_cpu(scene: Any, samples: int) -> None:
    """Configure efficient CPU-only Cycles with OpenImageDenoise and AgX color management."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    for denoiser in ("OPENIMAGEDENOISE",):
        try:
            scene.cycles.denoiser = denoiser
        except Exception:
            pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    # Art-directed color management (AgX if available in Blender 4+/5.3, fallback safely)
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            continue
    for look in ("AgX - Medium High Contrast", "AgX - Base Contrast", "None"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0


# ---------------------------------------------------------------------------
# Export, Render & Reopen Verification
# ---------------------------------------------------------------------------
def export_glb(filepath: Path) -> None:
    """Export self-contained GLB using Blender 5.3-safe glTF kwargs inspection."""
    abs_path = filepath.expanduser().resolve()
    op_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    candidate_kwargs: dict[str, Any] = {
        "filepath": str(abs_path),
        "export_format": "GLB",
        "use_selection": False,
        "export_apply": True,
        "export_materials": "EXPORT",
        "export_cameras": True,
        "export_lights": False,
        "export_yup": True,
    }
    safe_kwargs = {k: v for k, v in candidate_kwargs.items() if k in op_props}
    bpy.ops.export_scene.gltf(**safe_kwargs)


def expected_preview_dimensions(smoke: bool = False) -> dict[str, tuple[int, int]]:
    """Return exact expected (width, height) per preview PNG for full vs smoke build modes."""
    dims: dict[str, tuple[int, int]] = {}
    for spec in cs.CAMERAS:
        if not spec.output_filename:
            continue
        if smoke:
            dims[spec.output_filename] = (480, 270 if spec.name == "Cam_Overview_34" else 360)
        else:
            dims[spec.output_filename] = (spec.render_width, spec.render_height)
    return dims


def render_previews(
    scene: Any,
    cameras: dict[str, Any],
    output_dir: Path,
    *,
    smoke: bool = False,
    samples_override: int | None = None,
) -> list[Path]:
    """Render polished perspective 3/4 overview (16:9) and orthographic top-view (1600x1200 4:3) PNGs."""
    abs_out_dir = output_dir.expanduser().resolve()
    target_dims = expected_preview_dimensions(smoke=smoke)
    rendered: list[Path] = []
    for spec in cs.CAMERAS:
        if not spec.output_filename:
            continue
        cam_obj = cameras[spec.name]
        scene.camera = cam_obj
        orig_ortho_scale = getattr(cam_obj.data, "ortho_scale", None)
        if spec.camera_type == "ORTHO" and spec.render_ortho_scale is not None:
            cam_obj.data.ortho_scale = spec.render_ortho_scale

        res_x, res_y = target_dims[spec.output_filename]
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        if smoke:
            samples = samples_override or 8
        else:
            default_samples = 48 if spec.name == "Cam_Overview_34" else 32
            samples = samples_override or default_samples
        scene.render.resolution_percentage = 100
        configure_cycles_cpu(scene, samples=samples)
        out_path = (abs_out_dir / spec.output_filename).resolve()
        scene.render.filepath = str(out_path)
        try:
            bpy.ops.render.render(write_still=True)
        finally:
            if spec.camera_type == "ORTHO" and orig_ortho_scale is not None:
                cam_obj.data.ortho_scale = orig_ortho_scale
        rendered.append(out_path)

    # Restore overview camera and 1920x1080 default scene resolution
    scene.camera = cameras["Cam_Overview_34"]
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    return rendered


def render_qa_closeups(
    scene: Any,
    output_dir: Path,
    *,
    smoke: bool = False,
    samples_override: int | None = None,
) -> list[Path]:
    """Render optional visual QA close-ups (Gate 227 & GD1 West) using temporary cameras that are deleted afterward."""
    abs_out_dir = output_dir.expanduser().resolve()
    abs_out_dir.mkdir(parents=True, exist_ok=True)
    orig_cam = scene.camera
    orig_rx, orig_ry = scene.render.resolution_x, scene.render.resolution_y
    rendered: list[Path] = []
    temp_objs: list[Any] = []
    temp_datas: list[Any] = []
    try:
        for spec in cs.QA_CLOSEUP_CAMERAS:
            cam_data = bpy.data.cameras.new(name=spec.name)
            cam_data.type = spec.camera_type
            cam_data.lens = spec.lens_mm
            cam_data.clip_start = 0.2
            cam_data.clip_end = 1000.0
            cam_data.sensor_width = 36.0
            cam_obj = bpy.data.objects.new(name=spec.name, object_data=cam_data)
            cam_obj.location = Vector(spec.location)
            direction = Vector(spec.target) - Vector(spec.location)
            cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(cam_obj)
            temp_objs.append(cam_obj)
            temp_datas.append(cam_data)

            scene.camera = cam_obj
            scene.render.resolution_x = 640 if smoke else spec.render_width
            scene.render.resolution_y = 360 if smoke else spec.render_height
            scene.render.resolution_percentage = 100
            configure_cycles_cpu(scene, samples=samples_override or (12 if smoke else 36))
            out_path = (abs_out_dir / str(spec.output_filename)).resolve()
            scene.render.filepath = str(out_path)
            bpy.ops.render.render(write_still=True)
            rendered.append(out_path)
    finally:
        scene.camera = orig_cam
        scene.render.resolution_x = orig_rx
        scene.render.resolution_y = orig_ry
        for obj in temp_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for data in temp_datas:
            if data.users == 0:
                bpy.data.cameras.remove(data)
    return rendered


def validate_glb_artifact(glb_path: Path) -> tuple[list[str], dict[str, Any]]:
    """Parse binary glTF 2.0 container directly to verify drawable geometry, nodes, and top-view frustum."""
    errors: list[str] = []
    info: dict[str, Any] = {}
    if not glb_path.is_file():
        return [f"Missing GLB artifact: {glb_path}"], info
    raw = glb_path.read_bytes()
    info["size_bytes"] = len(raw)
    if len(raw) < 28:
        return [f"GLB too small ({len(raw)} bytes): {glb_path}"], info

    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2:
        return [f"Invalid GLB header (magic={magic!r}, version={version}): {glb_path}"], info
    if total_len != len(raw):
        errors.append(f"GLB declared length {total_len} != actual file size {len(raw)}")

    chunk0_len, chunk0_type = struct.unpack_from("<I4s", raw, 12)
    if chunk0_type != b"JSON" or 20 + chunk0_len > len(raw):
        return [f"Invalid GLB JSON chunk header: {chunk0_type!r}"], info

    try:
        gltf = json.loads(raw[20 : 20 + chunk0_len].decode("utf-8"))
    except Exception as exc:
        return [f"Corrupt GLB JSON chunk: {exc}"], info

    bin_offset = 20 + chunk0_len
    bin_len = 0
    has_bin = False
    if bin_offset + 8 <= len(raw):
        bin_len, bin_type = struct.unpack_from("<I4s", raw, bin_offset)
        has_bin = bin_type == b"BIN\x00" and bin_len > 0 and bin_offset + 8 + bin_len <= len(raw)
    if not has_bin:
        errors.append("GLB missing valid non-empty BIN chunk")

    meshes = gltf.get("meshes", [])
    nodes = gltf.get("nodes", [])
    materials = gltf.get("materials", [])
    cameras = gltf.get("cameras", [])
    buffers = gltf.get("buffers", [])
    buffer_views = gltf.get("bufferViews", [])
    accessors = gltf.get("accessors", [])

    info["meshes_count"] = len(meshes)
    info["nodes_count"] = len(nodes)
    info["materials_count"] = len(materials)
    info["cameras_count"] = len(cameras)
    info["accessors_count"] = len(accessors)

    if not meshes or not materials or not buffers or not buffer_views or not accessors:
        errors.append(
            f"GLB missing core geometry tables (meshes={len(meshes)}, materials={len(materials)}, "
            f"buffers={len(buffers)}, bufferViews={len(buffer_views)}, accessors={len(accessors)})"
        )
    elif has_bin and int(buffers[0].get("byteLength", 0)) > bin_len:
        errors.append(f"GLB buffer byteLength {buffers[0].get('byteLength')} exceeds BIN chunk {bin_len}")

    comp_byte_sizes = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    type_comp_counts = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}

    def _accessor_is_valid(
        acc_idx: Any,
        *,
        expected_type: str,
        allowed_comp_types: set[int],
        min_count: int,
    ) -> bool:
        if not has_bin or not isinstance(acc_idx, int) or not (0 <= acc_idx < len(accessors)):
            return False
        acc = accessors[acc_idx]
        if not isinstance(acc, dict):
            return False
        acc_type = acc.get("type")
        comp_type = acc.get("componentType")
        count = acc.get("count")
        if (
            acc_type != expected_type
            or not isinstance(comp_type, int)
            or comp_type not in allowed_comp_types
            or not isinstance(count, int)
            or count < min_count
        ):
            return False
        bv_idx = acc.get("bufferView")
        if not isinstance(bv_idx, int) or not (0 <= bv_idx < len(buffer_views)):
            return False
        bv = buffer_views[bv_idx]
        if not isinstance(bv, dict):
            return False
        buf_idx = bv.get("buffer", 0)
        if not isinstance(buf_idx, int) or not (0 <= buf_idx < len(buffers)):
            return False
        buf_def = buffers[buf_idx]
        if not isinstance(buf_def, dict):
            return False
        buf_len = buf_def.get("byteLength", 0)
        bv_off = bv.get("byteOffset", 0)
        bv_len = bv.get("byteLength", 0)
        acc_off = acc.get("byteOffset", 0)
        if (
            not isinstance(buf_len, int)
            or not isinstance(bv_off, int)
            or not isinstance(bv_len, int)
            or not isinstance(acc_off, int)
            or buf_len <= 0
            or bv_off < 0
            or bv_len <= 0
            or acc_off < 0
        ):
            return False
        comp_bytes = comp_byte_sizes[comp_type]
        elem_size = type_comp_counts[acc_type] * comp_bytes
        if acc_off % comp_bytes != 0:
            return False
        bv_stride = bv.get("byteStride")
        if bv_stride is not None:
            if not isinstance(bv_stride, int) or bv_stride < elem_size or bv_stride % comp_bytes != 0:
                return False
            stride = bv_stride
        else:
            stride = elem_size
        required_bytes = acc_off + (count - 1) * stride + elem_size
        if required_bytes > bv_len:
            return False
        bv_end = bv_off + bv_len
        if bv_end > buf_len or bv_end > bin_len:
            return False
        return True

    def _mesh_is_drawable(mesh_idx: Any) -> bool:
        if not isinstance(mesh_idx, int) or not (0 <= mesh_idx < len(meshes)):
            return False
        mesh_def = meshes[mesh_idx]
        if not isinstance(mesh_def, dict):
            return False
        prims = mesh_def.get("primitives")
        if not isinstance(prims, list) or not prims:
            return False
        for prim in prims:
            if not isinstance(prim, dict):
                continue
            attrs = prim.get("attributes")
            if not isinstance(attrs, dict) or "POSITION" not in attrs:
                continue
            if not _accessor_is_valid(
                attrs["POSITION"],
                expected_type="VEC3",
                allowed_comp_types={5126},
                min_count=8,
            ):
                continue
            if "indices" in prim and prim["indices"] is not None:
                if not _accessor_is_valid(
                    prim["indices"],
                    expected_type="SCALAR",
                    allowed_comp_types={5121, 5123, 5125},
                    min_count=3,
                ):
                    continue
            return True
        return False

    node_by_name = {n.get("name"): n for n in nodes if isinstance(n, dict) and n.get("name")}
    required_drawable_nodes = (
        [b.object_name for b in cs.BUILDINGS]
        + [
            cs.CB_VAULT_CANOPY["object_name"],
            "Ground_Campus_Base",
            "Perimeter_Fence_and_Gates",
            "Landmark_Flagpole",
        ]
    )
    missing_nodes = [name for name in required_drawable_nodes if name not in node_by_name]
    if missing_nodes:
        errors.append(f"GLB missing required scene nodes: {missing_nodes}")

    non_drawable = [
        name
        for name in required_drawable_nodes
        if name in node_by_name and not _mesh_is_drawable(node_by_name[name].get("mesh"))
    ]
    if non_drawable:
        errors.append(f"GLB nodes lack valid drawable mesh primitives/POSITION accessors: {non_drawable}")

    if len(cameras) != len(cs.CAMERAS):
        errors.append(f"GLB expected exactly {len(cs.CAMERAS)} cameras, found {len(cameras)}")

    # Verify exported Cam_TopView_Plan orthographic frustum covers Nguyen Van Cu (-58.5) through rear GD2 (+59.0)
    top_cam_idx = next(
        (i for i, c in enumerate(cameras) if isinstance(c, dict) and c.get("name") == "Cam_TopView_Plan"),
        None,
    )
    if top_cam_idx is None:
        errors.append("GLB missing Cam_TopView_Plan camera")
    else:
        top_cam = cameras[top_cam_idx]
        ortho = top_cam.get("orthographic") if top_cam.get("type") == "orthographic" else None
        if not isinstance(ortho, dict):
            errors.append("GLB Cam_TopView_Plan is not orthographic")
        else:
            xmag = float(ortho.get("xmag", 0.0))
            ymag = float(ortho.get("ymag", 0.0))
            # Find node translation (glTF is Y-up: glTF_X = Blender_X, glTF_Z = -Blender_Y)
            cx, cy = 1.0, 1.5
            for node in nodes:
                if isinstance(node, dict) and node.get("camera") == top_cam_idx:
                    tr = node.get("translation")
                    if isinstance(tr, list) and len(tr) == 3:
                        cx = float(tr[0])
                        cy = -float(tr[2])
                    break
            info["glb_top_cam_coverage"] = {
                "x_min": round(cx - xmag, 2),
                "x_max": round(cx + xmag, 2),
                "y_min": round(cy - ymag, 2),
                "y_max": round(cy + ymag, 2),
            }
            req_x0 = min(b.x0 for b in cs.BUILDINGS)
            req_x1 = max(b.x1 for b in cs.BUILDINGS)
            req_y0 = -58.5  # Nguyen Van Cu street front
            req_y1 = max(b.y1 for b in cs.BUILDINGS)  # Rear GD2 (+59.0)
            if cx - xmag > req_x0 or cx + xmag < req_x1:
                errors.append(
                    f"GLB Cam_TopView_Plan X coverage [{cx - xmag:.2f}, {cx + xmag:.2f}] misses [{req_x0}, {req_x1}]"
                )
            if cy - ymag > req_y0 or cy + ymag < req_y1:
                errors.append(
                    f"GLB Cam_TopView_Plan Y coverage [{cy - ymag:.2f}, {cy + ymag:.2f}] misses [{req_y0}, {req_y1}]"
                )

    return errors, info


def validate_png_artifact(
    png_path: Path,
    *,
    min_width: int = 320,
    min_height: int = 180,
    expected_width: int | None = None,
    expected_height: int | None = None,
) -> tuple[list[str], dict[str, int]]:
    """Validate PNG signature, IHDR metadata, exact/minimum resolution, chunk CRC-32s, and zlib IDAT scanlines."""
    errors: list[str] = []
    info: dict[str, int] = {}
    if not png_path.is_file():
        return [f"Missing PNG artifact: {png_path}"], info
    raw = png_path.read_bytes()
    info["size_bytes"] = len(raw)
    if len(raw) < 33 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        return [f"Invalid PNG signature: {png_path}"], info

    ihdr_len, ihdr_type = struct.unpack_from(">I4s", raw, 8)
    if ihdr_type != b"IHDR" or ihdr_len != 13:
        return [f"Invalid PNG IHDR chunk: {png_path}"], info
    width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack_from(">IIBBBBB", raw, 16)
    info["width"] = width
    info["height"] = height
    if expected_width is not None and expected_height is not None:
        if (width, height) != (expected_width, expected_height):
            errors.append(
                f"PNG {png_path.name} resolution {width}x{height} != expected {expected_width}x{expected_height}"
            )
    elif width < min_width or height < min_height:
        errors.append(f"PNG {png_path.name} resolution {width}x{height} below minimum {min_width}x{min_height}")
    if bit_depth not in (1, 2, 4, 8, 16) or color_type not in (0, 2, 3, 4, 6):
        errors.append(f"PNG {png_path.name} invalid bit_depth={bit_depth} or color_type={color_type}")
    if compression != 0 or filter_method != 0 or interlace not in (0, 1):
        errors.append(f"PNG {png_path.name} invalid header flags ({compression}, {filter_method}, {interlace})")

    pos = 8
    idat_chunks: list[bytes] = []
    has_iend = False
    while pos + 12 <= len(raw):
        clen, ctype = struct.unpack_from(">I4s", raw, pos)
        data_start = pos + 8
        data_end = data_start + clen
        crc_end = data_end + 4
        if crc_end > len(raw):
            errors.append(f"PNG {png_path.name} truncated chunk {ctype!r}")
            break
        chunk_data = raw[data_start:data_end]
        stored_crc = struct.unpack_from(">I", raw, data_end)[0]
        calc_crc = zlib.crc32(ctype + chunk_data) & 0xFFFFFFFF
        if stored_crc != calc_crc:
            errors.append(
                f"PNG {png_path.name} CRC mismatch in {ctype!r} (stored=0x{stored_crc:08x}, calc=0x{calc_crc:08x})"
            )
        if ctype == b"IDAT":
            idat_chunks.append(chunk_data)
        elif ctype == b"IEND":
            has_iend = True
            break
        pos = crc_end

    if not idat_chunks or not has_iend:
        errors.append(f"PNG {png_path.name} missing IDAT ({bool(idat_chunks)}) or IEND ({has_iend})")
        return errors, info

    try:
        decompressed = zlib.decompress(b"".join(idat_chunks))
    except zlib.error as exc:
        errors.append(f"PNG {png_path.name} corrupt IDAT zlib stream: {exc}")
        return errors, info

    channels_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    channels = channels_map.get(color_type, 0)
    if interlace == 0 and channels > 0 and width > 0 and height > 0:
        row_bytes = (width * channels * bit_depth + 7) // 8
        stride = 1 + row_bytes
        expected_len = height * stride
        if len(decompressed) != expected_len:
            errors.append(
                f"PNG {png_path.name} decoded byte length {len(decompressed)} != expected {expected_len}"
            )
        else:
            bad_filter = next((r for r in range(height) if decompressed[r * stride] > 4), None)
            if bad_filter is not None:
                errors.append(f"PNG {png_path.name} invalid scanline filter byte at row {bad_filter}")
    elif not decompressed:
        errors.append(f"PNG {png_path.name} empty decompressed IDAT payload")

    return errors, info


def verify_reopened_blend(
    blend_path: Path,
    output_dir: Path,
    expect_previews: bool = True,
    *,
    smoke: bool = False,
) -> dict[str, Any]:
    """Reopen ``Campus.blend`` and verify scene layout, GD2 visibility, viewport, GLB footprint, and exact PNG sizes."""
    abs_blend = blend_path.expanduser().resolve()
    abs_out_dir = output_dir.expanduser().resolve()
    try:
        bpy.ops.wm.open_mainfile(filepath=str(abs_blend), load_ui=True)
    except TypeError:
        bpy.ops.wm.open_mainfile(filepath=str(abs_blend))
    scene = bpy.context.scene

    errors: list[str] = []
    if scene.unit_settings.system != "METRIC" or abs(scene.unit_settings.scale_length - 1.0) > 1e-6:
        errors.append(f"Unexpected units: {scene.unit_settings.system}, scale={scene.unit_settings.scale_length}")

    present_cols = {c.name for c in bpy.data.collections}
    missing_cols = [c for c in COLLECTIONS_ORDER if c not in present_cols]
    if missing_cols:
        errors.append(f"Missing collections: {missing_cols}")

    present_objs = {o.name: o for o in bpy.data.objects}
    expected_buildings = (
        [b.object_name for b in cs.BUILDINGS]
        + [
            cs.CB_VAULT_CANOPY["object_name"],
            "Ground_Campus_Base",
            "Perimeter_Fence_and_Gates",
            "Landmark_Flagpole",
            "Trees_TwinRows_MainPlaza",
            "Trees_Courtyard_Landmarks",
            "Trees_Street_and_Perimeter",
            "Campus_Benches_and_Planters",
            "Campus_Signage_and_StreetFurniture",
            "Sun_Key_Daylight",
        ]
    )
    missing_objs = [name for name in expected_buildings if name not in present_objs]
    if missing_objs:
        errors.append(f"Missing required scene objects: {missing_objs}")

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    if len(mesh_objs) > 60:
        errors.append(f"Too many unbatched mesh objects: {len(mesh_objs)} (> 60)")
    for obj in mesh_objs:
        if len(obj.data.polygons) == 0:
            errors.append(f"Empty mesh object: {obj.name}")
        if len(obj.data.materials) == 0:
            errors.append(f"Mesh object missing materials: {obj.name}")

    # Verify actual reopened world positions & extents of key buildings and flagpole
    def _world_bounds(obj: Any) -> tuple[float, float, float, float, float, float]:
        pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        return (
            min(p.x for p in pts),
            min(p.y for p in pts),
            min(p.z for p in pts),
            max(p.x for p in pts),
            max(p.y for p in pts),
            max(p.z for p in pts),
        )

    b_bounds: dict[str, tuple[float, float, float, float, float, float]] = {}
    for spec in cs.BUILDINGS:
        obj = present_objs.get(spec.object_name)
        if obj is None:
            continue
        bx0, by0, bz0, bx1, by1, bz1 = _world_bounds(obj)
        b_bounds[spec.id] = (bx0, by0, bz0, bx1, by1, bz1)
        cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
        if abs(cx - spec.center[0]) > 4.0 or abs(cy - spec.center[1]) > 4.0:
            errors.append(
                f"{spec.object_name} world center ({cx:.1f}, {cy:.1f}) drifts from spec ({spec.center[0]:.1f}, {spec.center[1]:.1f})"
            )
        if bz1 < spec.height - 0.5:
            errors.append(f"{spec.object_name} max Z {bz1:.2f} below spec height {spec.height:.2f}")

    if {"I", "GD1", "IT", "F", "GD2", "H", "C", "B", "A", "E"}.issubset(b_bounds):
        if not (b_bounds["I"][3] < b_bounds["GD1"][0] < b_bounds["IT"][0]):
            errors.append("Reopened front building X-order I < GD1 < IT violated")
        if b_bounds["I"][5] <= max(b_bounds[k][5] for k in ("GD1", "IT", "F", "GD2", "H")):
            errors.append("Reopened Building_I is not tallest landmark")
        if any(b_bounds[k][4] > b_bounds["F"][4] for k in ("H", "C", "B", "A", "E")):
            errors.append("Reopened Building_F does not sit behind H/C/B/A/E (+Y)")
        if b_bounds["GD2"][1] <= b_bounds["F"][4]:
            errors.append("Reopened Building_GD2 is not behind Building_F (+Y)")
        if "Cam_Overview_34" in present_objs:
            cam_loc = tuple(present_objs["Cam_Overview_34"].location)
            gd2_spec = cs.BUILDINGS_BY_ID["GD2"]
            reopened_occluders = [
                b_bounds[k] for k in b_bounds if k != "GD2"
            ]
            vis_grid = 0
            for ix in range(20):
                sx = gd2_spec.x0 + (gd2_spec.x1 - gd2_spec.x0) * (ix + 0.5) / 20.0
                for iy in range(10):
                    sy = gd2_spec.y0 + (gd2_spec.y1 - gd2_spec.y0) * (iy + 0.5) / 10.0
                    in_up = (gd2_spec.x0 + 2.0 <= sx <= gd2_spec.x1 - 2.0) and (gd2_spec.y0 + 1.4 <= sy <= gd2_spec.y1 - 1.4)
                    sz = gd2_spec.height if in_up else (gd2_spec.height - 1.8)
                    if not any(cs._ray_hits_aabb(cam_loc, (sx, sy, sz), box) for box in reopened_occluders):
                        vis_grid += 1
            if vis_grid < 160:
                errors.append(f"Reopened Building_GD2 overview roof visibility too low ({vis_grid}/200 < 160)")
    if "Building_Canteen" in present_objs:
        errors.append("Removed building still present in scene: Building_Canteen")

    if "Landmark_Flagpole" in present_objs:
        fx0, fy0, _, fx1, fy1, _ = _world_bounds(present_objs["Landmark_Flagpole"])
        if fy0 < -11.2:
            errors.append(f"Reopened Landmark_Flagpole overlaps cross-campus road (y_min={fy0:.2f} < -11.2)")

    # Verify reopened right parking ramp + driveway seam (strict vertical ray, zero microgap at Y=-47.200!)
    if "Ground_Campus_Base" in present_objs:
        g_obj = present_objs["Ground_Campus_Base"]
        g_mesh = g_obj.data
        g_mw = g_obj.matrix_world
        g_verts = [g_mw @ v.co for v in g_mesh.vertices]

        def _max_ground_z_at(px: float, py: float) -> float | None:
            best_z: float | None = None
            for poly in g_mesh.polygons:
                pts = [g_verts[vi] for vi in poly.vertices]
                if len(pts) < 3:
                    continue
                if px < min(p.x for p in pts) or px > max(p.x for p in pts):
                    continue
                if py < min(p.y for p in pts) or py > max(p.y for p in pts):
                    continue
                # Strict 2D barycentric containment (zero epsilon fudge -> catches any micrometre seam gap!)
                p0 = pts[0]
                for i in range(1, len(pts) - 1):
                    p1, p2 = pts[i], pts[i + 1]
                    det = (p1.y - p2.y) * (p0.x - p2.x) + (p2.x - p1.x) * (p0.y - p2.y)
                    if abs(det) < 1e-10:
                        continue
                    w0 = ((p1.y - p2.y) * (px - p2.x) + (p2.x - p1.x) * (py - p2.y)) / det
                    w1 = ((p2.y - p0.y) * (px - p2.x) + (p0.x - p2.x) * (py - p2.y)) / det
                    w2 = 1.0 - w0 - w1
                    if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
                        z_hit = w0 * p0.z + w1 * p1.z + w2 * p2.z
                        if best_z is None or z_hit > best_z:
                            best_z = z_hit
            return best_z

        for sx in (46.8, 49.9, 53.0):
            for sy, exp_z in (
                (-48.200, -0.08),
                (-47.700, -0.029),
                (-47.200005, 0.022),
                (-47.200, 0.022),
                (-47.199995, 0.022),
                (-45.000, 0.022),
            ):
                meas_z = _max_ground_z_at(sx, sy)
                if meas_z is None or abs(meas_z - exp_z) > 1e-3:
                    errors.append(
                        f"Right parking ramp ground Z at ({sx:.1f}, {sy:.6f}) = {meas_z} != expected {exp_z:.3f}"
                    )

    expected_cams = [c.name for c in cs.CAMERAS]
    scene_cams = [o.name for o in bpy.data.objects if o.type == "CAMERA"]
    missing_cams = [c for c in expected_cams if c not in present_objs or present_objs[c].type != "CAMERA"]
    if missing_cams:
        errors.append(f"Missing cameras: {missing_cams}")
    if len(scene_cams) != len(expected_cams):
        errors.append(f"Expected exactly {len(expected_cams)} cameras in blend, found {len(scene_cams)}: {scene_cams}")

    # Verify saved default 3D viewport is Solid + Material colors + framed on whole campus + overlays off
    framed_viewports = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                r3d = space.region_3d
                if (
                    space.shading.type == "SOLID"
                    and getattr(space.shading, "color_type", None) == "MATERIAL"
                    and getattr(space.shading, "show_shadows", False) is True
                    and space.overlay.show_overlays is False
                    and r3d is not None
                    and r3d.view_distance > 50.0
                ):
                    framed_viewports += 1
    if framed_viewports == 0:
        errors.append("No saved 3D viewport found with Solid/Material shading, shadows, overlays off, and framed distance")

    if bpy.data.images:
        unpacked = [img.name for img in bpy.data.images if img.packed_file is None and img.source == "FILE"]
        if unpacked:
            errors.append(f"External unpacked images found: {unpacked}")

    artifacts: dict[str, int] = {}
    if not abs_blend.is_file() or abs_blend.stat().st_size == 0:
        errors.append(f"Missing or empty blend artifact: {abs_blend}")
    else:
        artifacts[abs_blend.name] = abs_blend.stat().st_size

    glb_errs, glb_info = validate_glb_artifact(abs_out_dir / "Campus.glb")
    errors.extend(glb_errs)
    if "size_bytes" in glb_info:
        artifacts["Campus.glb"] = int(glb_info["size_bytes"])

    png_info: dict[str, dict[str, int]] = {}
    if expect_previews:
        expected_dims = expected_preview_dimensions(smoke=smoke)
        for fname, (exp_w, exp_h) in expected_dims.items():
            perrs, pmeta = validate_png_artifact(
                abs_out_dir / fname,
                expected_width=exp_w,
                expected_height=exp_h,
            )
            errors.extend(perrs)
            if "size_bytes" in pmeta:
                artifacts[fname] = pmeta["size_bytes"]
                png_info[fname] = pmeta

    return {
        "ok": len(errors) == 0,
        "blend_path": str(abs_blend),
        "blender_version": ".".join(str(x) for x in bpy.app.version),
        "collections_count": len(bpy.data.collections),
        "objects_count": len(bpy.data.objects),
        "mesh_objects_count": len(mesh_objs),
        "materials_count": len(bpy.data.materials),
        "cameras_count": sum(1 for o in bpy.data.objects if o.type == "CAMERA"),
        "framed_viewports_count": framed_viewports,
        "total_vertices": total_verts,
        "total_polygons": total_polys,
        "glb_summary": glb_info,
        "png_summary": png_info,
        "artifacts_bytes": artifacts,
        "errors": errors,
    }


def build_entire_campus(
    output_dir: Path,
    *,
    smoke: bool = False,
    skip_render: bool = False,
    samples: int | None = None,
    verify_reopen: bool = True,
    render_qa: bool = False,
) -> dict[str, Any]:
    """Build full 11-building HCMUS NVC scene, save ``Campus.blend``, export ``Campus.glb``, and render previews."""
    if _BPY_IMPORT_ERROR is not None:
        raise RuntimeError(f"build_campus.py must be executed inside Blender 5.3: {_BPY_IMPORT_ERROR}")

    # Sanity-check pure-Python spec invariants before building geometry
    invariants = cs.check_spatial_invariants()
    failed_inv = [k for k, ok in invariants.items() if not ok]
    if failed_inv:
        raise ValueError(f"Campus spec invariants failed: {failed_inv}")

    abs_out_dir = output_dir.expanduser().resolve()
    abs_out_dir.mkdir(parents=True, exist_ok=True)
    scene = reset_scene()
    materials = create_materials()
    cols = ensure_collections(scene)

    # 00 Site, Roads & Gates
    build_site_and_roads(materials, cols["00_Site_and_Roads"])
    build_gates_and_fence(materials, cols["00_Site_and_Roads"])

    # 01 Front Buildings
    build_building_I(materials, cols["01_Buildings_Front"])
    build_building_GD1(materials, cols["01_Buildings_Front"])
    build_building_info(materials, cols["01_Buildings_Front"])
    build_building_it_center(materials, cols["01_Buildings_Front"])

    # 02 Core & Rear Buildings (11 buildings total: CANTEEN removed per user update; GD2/C/H retained)
    b = cs.BUILDINGS_BY_ID
    build_corridor_academic_building(b["F"], materials, cols["02_Buildings_Core"], "-Y", has_f_central_portal=True, badge_letter="F")
    build_building_GD2(materials, cols["02_Buildings_Core"])
    build_corridor_academic_building(b["B"], materials, cols["02_Buildings_Core"], "+X", has_corridor_flags=True, badge_letter="B")
    build_corridor_academic_building(b["C"], materials, cols["02_Buildings_Core"], "+X", has_south_glass_stair=True, badge_letter="C")
    build_cb_vault_canopy(materials, cols["02_Buildings_Core"])
    build_building_A(materials, cols["02_Buildings_Core"])
    build_corridor_academic_building(b["E"], materials, cols["02_Buildings_Core"], "-X", has_west_glass_stair=True, badge_letter="E")
    build_corridor_academic_building(b["H"], materials, cols["02_Buildings_Core"], "+X", badge_letter="H")

    # 03 Landscape & Trees
    build_tree_groups(materials, cols["03_Landscape_and_Trees"])

    # 04 Flagpole, Benches & Street Furniture
    build_flagpole(materials, cols["04_Street_and_Campus_Props"])
    build_benches_and_street_props(materials, cols["04_Street_and_Campus_Props"])

    # 05 Daylight Lighting & Cameras (strictly 5 exported cameras)
    setup_lighting_and_world(scene, cols["05_Lighting_and_Cameras"])
    cameras = setup_cameras(scene, cols["05_Lighting_and_Cameras"])

    # Configure default 3D Viewport (Solid + Material colors + studio shadows + overlays off + framed whole model)
    configure_default_viewports(scene)

    # Set clean default Cycles CPU render parameters stored in Campus.blend
    configure_cycles_cpu(scene, samples=samples or (8 if smoke else 48))
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080

    # Save portable Campus.blend (with resolved absolute path)
    blend_path = (abs_out_dir / "Campus.blend").resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    # Export portable self-contained Campus.glb
    glb_path = (abs_out_dir / "Campus.glb").resolve()
    export_glb(glb_path)

    # Render art-directed perspective 3/4 overview & orthographic top view (1600x1200)
    if not skip_render:
        render_previews(scene, cameras, abs_out_dir, smoke=smoke, samples_override=samples)
        if render_qa:
            render_qa_closeups(scene, abs_out_dir, smoke=smoke, samples_override=samples)

    # Reopen saved Campus.blend to verify portability, viewport setup, exact preview dims, and geometry integrity
    if verify_reopen:
        report = verify_reopened_blend(blend_path, abs_out_dir, expect_previews=not skip_render, smoke=smoke)
    else:
        report = {"ok": True, "blend_path": str(blend_path), "glb_path": str(glb_path)}

    print("=== CAMPUS_BUILD_REPORT ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report.get("ok", False):
        raise SystemExit(1)
    return report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        raw = sys.argv
        argv = raw[raw.index("--") + 1 :] if "--" in raw else []
    parser = argparse.ArgumentParser(description="Build HCMUS Nguyen Van Cu campus miniature in Blender 5.3.")
    parser.add_argument("--output-dir", type=Path, default=SCRIPT_DIR, help="Output directory (defaults to Blockout).")
    parser.add_argument("--smoke", action="store_true", help="Fast smoke build with low-res low-sample preview renders.")
    parser.add_argument("--skip-render", action="store_true", help="Build .blend and .glb without rendering PNG previews.")
    parser.add_argument("--verify-only", action="store_true", help="Reopen existing Campus.blend and verify outputs only.")
    parser.add_argument("--no-verify-reopen", action="store_true", help="Skip reopening Campus.blend after build.")
    parser.add_argument("--render-qa-closeups", action="store_true", help="Also render optional Gate 227 & GD1 West QA close-up PNGs (cameras not saved).")
    parser.add_argument("--qa-closeups-only", action="store_true", help="Reopen existing Campus.blend and render only optional QA close-up PNGs.")
    parser.add_argument("--samples", type=int, default=None, help="Override Cycles CPU render samples.")
    args = parser.parse_args(argv)
    args.output_dir = args.output_dir.expanduser().resolve()
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.qa_closeups_only:
        blend_path = (args.output_dir / "Campus.blend").resolve()
        if not blend_path.is_file():
            blend_path = (SCRIPT_DIR / "Campus.blend").resolve()
        try:
            bpy.ops.wm.open_mainfile(filepath=str(blend_path), load_ui=True)
        except TypeError:
            bpy.ops.wm.open_mainfile(filepath=str(blend_path))
        paths = render_qa_closeups(bpy.context.scene, args.output_dir, smoke=args.smoke, samples_override=args.samples)
        print("=== CAMPUS_QA_CLOSEUPS ===")
        print(json.dumps({"ok": True, "rendered": [str(p) for p in paths]}, indent=2, ensure_ascii=False))
        return 0

    if args.verify_only:
        blend_path = args.output_dir / "Campus.blend"
        report = verify_reopened_blend(
            blend_path,
            args.output_dir,
            expect_previews=not args.skip_render,
            smoke=args.smoke,
        )
        print("=== CAMPUS_VERIFY_REPORT ===")
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ok"] else 1

    build_entire_campus(
        args.output_dir,
        smoke=args.smoke,
        skip_render=args.skip_render,
        samples=args.samples,
        verify_reopen=not args.no_verify_reopen,
        render_qa=args.render_qa_closeups,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
