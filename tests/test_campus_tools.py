"""Portable verification tests for build_campus.py and local read-only MCP tooling."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
import py_compile
import re
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
BLOCKOUT_DIR = ROOT / "Blender" / "Campus" / "Blockout"
if str(BLOCKOUT_DIR) not in sys.path:
    sys.path.insert(0, str(BLOCKOUT_DIR))

import build_campus as bc  # noqa: E402
import campus_mcp_server as srv  # noqa: E402
import campus_spec as cs  # noqa: E402
import smoke_test_mcp  # noqa: E402


class _RecordingBatch:
    """Pure-Python MeshBatch stand-in to exercise every geometry builder outside Blender."""

    def __init__(self, name: str, materials: dict[str, object]) -> None:
        self.name = name
        self.materials = materials
        self.used_materials: set[str] = set()
        self.primitive_count = 0
        self.invalid_ops: list[str] = []
        self.boxes: list[tuple[float, float, float, float, float, float, str]] = []
        self.oriented_boxes: list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], str]] = []
        self.cylinders: list[tuple[float, float, float, float, float, float, str]] = []
        self.slope_wedges: list[tuple[float, float, float, float, float, float, float, str]] = []
        self.front_y_quads: list[tuple[float, float, float, float, float, str]] = []
        self.texts: list[str] = []
        self.stairs_count = 0

    def _record(self, mat: str, count: int = 1) -> None:
        if mat not in self.materials:
            self.invalid_ops.append(f"{self.name}: unknown material '{mat}'")
        self.used_materials.add(mat)
        self.primitive_count += count

    def add_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, mat: str) -> None:
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            self.invalid_ops.append(
                f"{self.name}: invalid box ({x0:.3f},{y0:.3f},{z0:.3f})->({x1:.3f},{y1:.3f},{z1:.3f})"
            )
        self.boxes.append((x0, y0, z0, x1, y1, z1, mat))
        self._record(mat)

    def add_oriented_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rot_deg: tuple[float, float, float],
        mat: str,
    ) -> None:
        if any(s <= 0.0 or not math.isfinite(s) for s in size):
            self.invalid_ops.append(f"{self.name}: invalid oriented_box size={size}")
        if any(not math.isfinite(v) for v in (*center, *rot_deg)):
            self.invalid_ops.append(f"{self.name}: non-finite oriented_box transform")
        self.oriented_boxes.append((center, size, rot_deg, mat))
        self._record(mat)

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
        if z1 <= z0 or r_bottom < 0.0 or r_top < 0.0 or segments < 3:
            self.invalid_ops.append(
                f"{self.name}: invalid cylinder z=({z0},{z1}) r=({r_bottom},{r_top}) seg={segments}"
            )
        self.cylinders.append((cx, cy, z0, z1, r_bottom, r_top, mat))
        self._record(mat)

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
        if x1 <= x0 or y1 <= y0 or z_top_y0 <= z_bottom or z_top_y1 <= z_bottom:
            self.invalid_ops.append(
                f"{self.name}: invalid slope_wedge_y ({x0},{y0})->({x1},{y1}) z=({z_bottom},{z_top_y0},{z_top_y1})"
            )
        self.slope_wedges.append((x0, x1, y0, y1, z_bottom, z_top_y0, z_top_y1, mat))
        self._record(mat)

    def add_icosphere(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        subdivisions: int,
        mat: str,
        smooth: bool = True,
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        if any(r <= 0.0 for r in radii) or subdivisions < 1:
            self.invalid_ops.append(f"{self.name}: invalid icosphere radii={radii}")
        self._record(mat)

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
        if x1 <= x0 or y1 <= y0 or ridge_h <= 0.0:
            self.invalid_ops.append(f"{self.name}: invalid hip_roof")
        self._record(mat_tile, 2)
        self._record(mat_fascia, 1)

    def add_stairs(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        steps: int,
        direction: str,
        mat_step: str,
        mat_rail: str,
        rail_count: int = 2,
    ) -> None:
        if x1 <= x0 or y1 <= y0 or z1 <= z0 or steps < 1:
            self.invalid_ops.append(f"{self.name}: invalid stairs")
        self.stairs_count += 1
        self._record(mat_step, steps)
        if rail_count >= 2:
            self._record(mat_rail, rail_count * 3)

    def add_block_letter(
        self,
        letter: str,
        center: tuple[float, float, float],
        facing: str,
        size: float,
        depth: float,
        mat: str,
    ) -> None:
        if size <= 0.0 or depth <= 0.0 or facing not in ("-Y", "+Y", "+X", "-X"):
            self.invalid_ops.append(f"{self.name}: invalid block letter {letter}")
        self._record(mat, 3)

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
        if not text or char_size <= 0.0 or char_step <= 0.0 or depth <= 0.0:
            self.invalid_ops.append(f"{self.name}: invalid block text '{text}'")
        self.texts.append(text.upper())
        for ch in text:
            if ch != " ":
                self.add_block_letter(ch, center, facing, char_size, depth, mat)

    def add_front_y_quad(
        self,
        x0: float,
        x1: float,
        y_plane: float,
        z0: float,
        z1: float,
        mat: str,
    ) -> None:
        if x1 <= x0 or z1 <= z0:
            self.invalid_ops.append(f"{self.name}: invalid front_y_quad ({x0},{z0})->({x1},{z1})")
        self.front_y_quads.append((x0, x1, y_plane, z0, z1, mat))
        self._record(mat)

    def finalize(self, collection: list[object]) -> dict[str, object]:
        summary = {
            "name": self.name,
            "materials": sorted(self.used_materials),
            "primitive_count": self.primitive_count,
            "invalid_ops": list(self.invalid_ops),
            "boxes": list(self.boxes),
            "oriented_boxes": list(self.oriented_boxes),
            "cylinders": list(self.cylinders),
            "slope_wedges": list(self.slope_wedges),
            "front_y_quads": list(self.front_y_quads),
            "texts": list(self.texts),
            "stairs_count": self.stairs_count,
        }
        collection.append(summary)
        return summary


class _DummyVec:
    """Minimal mathutils.Vector stand-in for headless viewport configuration tests."""

    def __init__(self, xyz: tuple[float, float, float]) -> None:
        self.x, self.y, self.z = (float(xyz[0]), float(xyz[1]), float(xyz[2]))

    def __sub__(self, other: _DummyVec) -> _DummyVec:
        return _DummyVec((self.x - other.x, self.y - other.y, self.z - other.z))

    @property
    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self) -> _DummyVec:
        d = self.length or 1.0
        return _DummyVec((self.x / d, self.y / d, self.z / d))

    def copy(self) -> _DummyVec:
        return _DummyVec((self.x, self.y, self.z))

    def to_track_quat(self, _track: str, _up: str) -> _DummyVec:
        return self.normalized()


class TestBuildCampusPortable(unittest.TestCase):
    def test_all_python_sources_compile_cleanly(self) -> None:
        for fname in ("campus_spec.py", "build_campus.py", "campus_mcp_server.py", "smoke_test_mcp.py"):
            py_compile.compile(str(BLOCKOUT_DIR / fname), doraise=True)

    def test_blender_53_api_and_security_hygiene(self) -> None:
        src = (BLOCKOUT_DIR / "build_campus.py").read_text(encoding="utf-8")
        # Removed in Blender 4.1+ / 5.x
        self.assertNotIn("use_auto_smooth", src)
        self.assertNotIn('inputs["Specular"]', src)
        # Ensure batched BMesh construction rather than primitive_cube_add loops
        self.assertNotIn("primitive_cube_add", src)
        # Removed builder (Canteen) must stay gone; GD2 must be retained
        self.assertNotIn("def build_building_canteen", src)
        self.assertIn("def build_building_GD2", src)
        # Regression guard: r3d.update() crashes headless Blender 5.3 via GPU_matrix_frustum_set
        self.assertNotIn("r3d.update(", src)
        self.assertNotIn("region_3d.update(", src)
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "update" and isinstance(node.func.value, ast.Name):
                    self.assertNotIn(node.func.value.id, {"r3d", "region_3d"})
        # No arbitrary shell execution or network calls
        imported = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertFalse(imported & {"subprocess", "urllib", "http", "socket", "requests"})

    def test_cli_arg_parsing_resolves_relative_output_dir_and_qa_flags(self) -> None:
        default_args = bc.parse_args([])
        self.assertFalse(default_args.smoke)
        self.assertFalse(default_args.verify_only)
        self.assertFalse(default_args.skip_render)
        self.assertFalse(default_args.render_qa_closeups)
        self.assertFalse(default_args.qa_closeups_only)
        self.assertTrue(default_args.output_dir.is_absolute())

        smoke_args = bc.parse_args(["--smoke", "--samples", "12", "--output-dir", "relative/tmp_out", "--render-qa-closeups"])
        self.assertTrue(smoke_args.smoke)
        self.assertTrue(smoke_args.render_qa_closeups)
        self.assertEqual(smoke_args.samples, 12)
        self.assertTrue(smoke_args.output_dir.is_absolute())
        self.assertEqual(smoke_args.output_dir, (Path.cwd() / "relative" / "tmp_out").resolve())

        qa_args = bc.parse_args(["--qa-closeups-only", "--output-dir", "qa_tmp"])
        self.assertTrue(qa_args.qa_closeups_only)
        self.assertTrue(qa_args.output_dir.is_absolute())

    def test_configure_default_viewports_sets_properties_without_calling_r3d_update(self) -> None:
        def _forbidden_update() -> None:
            raise AssertionError("r3d.update() must never be called (crashes Blender -b GPU_matrix_frustum_set)")

        r3d = SimpleNamespace(
            view_perspective=None,
            view_location=None,
            view_distance=0.0,
            view_rotation=None,
            update=_forbidden_update,
        )
        shading = SimpleNamespace(
            type=None,
            light=None,
            color_type=None,
            show_shadows=False,
            shadow_intensity=0.0,
            show_cavity=False,
            cavity_type=None,
            show_specular_highlight=False,
            background_type=None,
            background_color=None,
        )
        overlay = SimpleNamespace(
            show_overlays=True,
            show_floor=True,
            show_axis_x=True,
            show_axis_y=True,
            show_cursor=True,
            show_extras=True,
            show_relationship_lines=True,
        )
        space = SimpleNamespace(
            type="VIEW_3D",
            shading=shading,
            overlay=overlay,
            lens=50.0,
            clip_start=0.1,
            clip_end=100.0,
            region_3d=r3d,
        )
        area = SimpleNamespace(type="VIEW_3D", spaces=[space])
        screen = SimpleNamespace(areas=[area])
        layout_ws = SimpleNamespace(screens=[screen])
        scene = SimpleNamespace(display=SimpleNamespace(light_direction=None, shadow_shift=0.0, shadow_focus=1.0))

        class _WsMap(list):
            def get(self, name: str) -> object | None:
                return layout_ws if name == "Layout" else None

        fake_bpy = SimpleNamespace(
            data=SimpleNamespace(workspaces=_WsMap([layout_ws]), screens=[screen]),
            context=SimpleNamespace(scene=scene, window=SimpleNamespace(workspace=None)),
        )

        orig_bpy, orig_vec = bc.bpy, bc.Vector
        bc.bpy = fake_bpy  # type: ignore[assignment]
        bc.Vector = _DummyVec  # type: ignore[assignment]
        try:
            count = bc.configure_default_viewports(scene)
        finally:
            bc.bpy, bc.Vector = orig_bpy, orig_vec

        self.assertEqual(count, 1)
        self.assertEqual(shading.type, "SOLID")
        self.assertEqual(shading.color_type, "MATERIAL")
        self.assertEqual(shading.light, "STUDIO")
        self.assertTrue(shading.show_shadows)
        self.assertFalse(overlay.show_overlays)
        self.assertFalse(overlay.show_floor)
        self.assertEqual(r3d.view_perspective, "PERSP")
        self.assertGreater(r3d.view_distance, 150.0)
        self.assertIsNotNone(r3d.view_rotation)
        self.assertIsNotNone(r3d.view_location)

    def test_mock_dry_run_of_all_20_batched_geometry_builders(self) -> None:
        original_batch = bc.MeshBatch
        bc.MeshBatch = _RecordingBatch  # type: ignore[misc]
        try:
            mats = {k: object() for k in bc.MATERIAL_SPECS}

            def _run_once() -> list[dict[str, object]]:
                col: list[object] = []
                bc.build_site_and_roads(mats, col)
                bc.build_gates_and_fence(mats, col)
                bc.build_building_I(mats, col)
                bc.build_building_GD1(mats, col)
                bc.build_building_info(mats, col)
                bc.build_building_it_center(mats, col)
                b = cs.BUILDINGS_BY_ID
                bc.build_corridor_academic_building(b["F"], mats, col, "-Y", has_f_central_portal=True, badge_letter="F")
                bc.build_building_GD2(mats, col)
                bc.build_corridor_academic_building(b["B"], mats, col, "+X", has_corridor_flags=True, badge_letter="B")
                bc.build_corridor_academic_building(b["C"], mats, col, "+X", has_south_glass_stair=True, badge_letter="C")
                bc.build_cb_vault_canopy(mats, col)
                bc.build_building_A(mats, col)
                bc.build_corridor_academic_building(b["E"], mats, col, "-X", has_west_glass_stair=True, badge_letter="E")
                bc.build_corridor_academic_building(b["H"], mats, col, "+X", badge_letter="H")
                bc.build_tree_groups(mats, col)
                bc.build_flagpole(mats, col)
                bc.build_benches_and_street_props(mats, col)
                return col  # type: ignore[return-value]

            run1 = _run_once()
            run2 = _run_once()
        finally:
            bc.MeshBatch = original_batch  # type: ignore[misc]

        # Deterministic output, batched into 20 semantic mesh objects (11 buildings + site/vault/trees/props)
        self.assertEqual(run1, run2)
        self.assertEqual(len(run1), 20)
        obj_names = {o["name"] for o in run1}
        self.assertNotIn("Building_Canteen", obj_names)
        self.assertIn("Building_GD2", obj_names)

        all_errors = [err for obj in run1 for err in obj["invalid_ops"]]  # type: ignore[index]
        self.assertEqual(all_errors, [], f"Invalid geometry primitives: {all_errors}")
        for obj in run1:
            self.assertGreaterEqual(len(obj["materials"]), 2, f"{obj['name']} lacks material variety")  # type: ignore[arg-type]
            self.assertGreaterEqual(obj["primitive_count"], 10, f"{obj['name']} too sparse")  # type: ignore[arg-type]

        # Ground Z-layering & zero coplanar same-Z overlaps
        ground = next(o for o in run1 if o["name"] == "Ground_Campus_Base")
        boxes = ground["boxes"]  # type: ignore[index]
        surround_top = max(b[5] for b in boxes if b[6] == "Mat_Base_Surround")
        street_asphalt_top = min(b[5] for b in boxes if b[6] == "Mat_Asphalt_Road" and b[1] <= -50.0)
        marking_top = min(b[5] for b in boxes if b[6] == "Mat_Road_Marking")
        internal_drive_top = max(b[5] for b in boxes if b[6] == "Mat_Asphalt_Road" and b[3] > -20.0)
        promenade_top = max(b[5] for b in boxes if b[6] == "Mat_Paving_Light" and b[0] == 1.0 and b[3] == 9.0)
        self.assertGreater(street_asphalt_top, surround_top)
        self.assertGreater(marking_top, street_asphalt_top)
        self.assertGreater(promenade_top, internal_drive_top)

        # Right Parking Gate (X=45.8..54.0): explicit watertight wedge ramp + explicit driveway asphalt (bit-identical seam at Y=-47.200!)
        blocking_curb = [
            bx for bx in boxes
            if bx[6] == "Mat_Granite_Dark" and bx[5] > 0.0 and bx[1] <= -47.8 and bx[4] >= -48.2 and bx[0] < 54.0 and bx[3] > 45.8
        ]
        self.assertEqual(blocking_curb, [], f"High curb blocks right parking gate driveway: {blocking_curb}")

        # Must use explicit coordinates (NO rotated box ramp, NO matrix-rounded add_box driveway seam!)
        self.assertEqual(ground["oriented_boxes"], [], "Ground_Campus_Base must use explicit wedge, not rotated box ramp")  # type: ignore[index]
        wedges = ground["slope_wedges"]  # type: ignore[index]
        ramp_wedges = [w for w in wedges if w[7] == "Mat_Granite_Dark" and w[0] == 45.8 and w[1] == 54.0]
        drive_wedges = [w for w in wedges if w[7] == "Mat_Asphalt_Road" and w[0] == 45.8 and w[1] == 54.0]
        self.assertEqual(len(ramp_wedges), 1, f"Expected 1 explicit parking apron wedge, got {ramp_wedges}")
        self.assertEqual(len(drive_wedges), 1, f"Expected 1 explicit parking driveway asphalt segment, got {drive_wedges}")

        wx0, wx1, wy0, wy1, wzb, wzt0, wzt1, _ = ramp_wedges[0]
        dx0, dx1, dy0, dy1, dzb, dzt0, dzt1, _ = drive_wedges[0]
        self.assertEqual((wx0, wx1, dx0, dx1), (45.8, 54.0, 45.8, 54.0))
        self.assertAlmostEqual(wy0, -48.20, places=6)
        self.assertAlmostEqual(wy1, -47.20, places=6)
        self.assertAlmostEqual(dy0, -47.20, places=6)
        self.assertAlmostEqual(dy1, 45.0, places=6)
        self.assertLess(wzb, -0.08)
        self.assertAlmostEqual(wzt0, -0.08, places=6)
        self.assertAlmostEqual(wzt1, 0.022, places=6)
        self.assertAlmostEqual(dzt0, 0.022, places=6)
        self.assertAlmostEqual(dzt1, 0.022, places=6)
        self.assertAlmostEqual((wzt1 - wzt0) / (wy1 - wy0), 0.102, places=6)

        # Verify bit-for-bit float32 seam equality & strict zero-epsilon ray hits at Y=-47.200 and both sides (center + offset)
        f32 = lambda val: struct.unpack("<f", struct.pack("<f", val))[0]
        self.assertEqual(f32(wy1), f32(dy0), "Ramp end Y and driveway start Y must match bit-for-bit in float32")
        self.assertEqual(f32(wzt1), f32(dzt0), "Ramp top Z and driveway top Z must match bit-for-bit in float32")

        def _ground_top_z_strict_f32(px: float, py: float) -> float:
            zs: list[float] = []
            for bx in boxes:
                # Mirror Blender add_box float32 center +/- half-size rounding
                cx, cy = f32(0.5 * (bx[0] + bx[3])), f32(0.5 * (bx[1] + bx[4]))
                hx, hy = f32(0.5 * (bx[3] - bx[0])), f32(0.5 * (bx[4] - bx[1]))
                if f32(cx - hx) <= px <= f32(cx + hx) and f32(cy - hy) <= py <= f32(cy + hy):
                    zs.append(f32(bx[5]))
            for x0, x1, y0, y1, _zb, zt0, zt1, _m in wedges:
                fx0, fx1, fy0, fy1 = f32(x0), f32(x1), f32(y0), f32(y1)
                if fx0 <= px <= fx1 and fy0 <= py <= fy1:
                    t = (py - fy0) / (fy1 - fy0)
                    zs.append(f32(zt0) + t * (f32(zt1) - f32(zt0)))
            return max(zs)

        for sample_x in (46.8, 49.9, 53.0):
            # Exact seam Y=-47.200 and both +/-5 um sides MUST hit Z=+0.022 (never fall through to -0.18!)
            for seam_y in (-47.200005, -47.200, -47.199995):
                z_seam = _ground_top_z_strict_f32(sample_x, seam_y)
                self.assertAlmostEqual(z_seam, 0.022, places=5, msg=f"Microgap or bump at ({sample_x}, {seam_y}): {z_seam}")
            self.assertAlmostEqual(_ground_top_z_strict_f32(sample_x, -48.20), -0.08, places=5)
            self.assertAlmostEqual(_ground_top_z_strict_f32(sample_x, -45.0), 0.022, places=5)
            # Continuous monotonic 10.2% ramp with zero bump across 11 samples from Y=-48.20 to Y=-47.20
            ramp_zs = [_ground_top_z_strict_f32(sample_x, -48.20 + 0.1 * k) for k in range(11)]
            for k in range(len(ramp_zs) - 1):
                self.assertGreater(ramp_zs[k + 1], ramp_zs[k])
                self.assertAlmostEqual(ramp_zs[k + 1] - ramp_zs[k], 0.0102, places=5)

        # Ensure NO object (incl raised red barrier arm!) obstructs the centered 2.5m wide x 2.1m high parking driveway
        for obj in run1:
            if obj["name"] == "Ground_Campus_Base":
                continue
            for bx in obj["boxes"]:  # type: ignore[index]
                if bx[3] > 48.65 and bx[0] < 51.25 and bx[4] > -48.5 and bx[1] < -40.0 and bx[2] < 2.5:
                    self.fail(f"{obj['name']} box obstructs centered 2.5m x 2.1m parking driveway: {bx}")
            for ob in obj["oriented_boxes"]:  # type: ignore[index]
                (ox, oy, oz), (sx_o, sy_o, sz_o), _rot, _m = ob
                half_r = 0.5 * math.hypot(sx_o, sy_o, sz_o)
                if ox + half_r > 48.65 and ox - half_r < 51.25 and oy + half_r > -48.5 and oy - half_r < -40.0 and oz - half_r < 2.5:
                    self.fail(f"{obj['name']} oriented_box obstructs centered 2.5m x 2.1m parking driveway: {ob}")
            for cy in obj["cylinders"]:  # type: ignore[index]
                cx_c, cy_c, cz0, _cz1, rb, rt, _m = cy
                r_max = max(rb, rt)
                if cx_c + r_max > 48.65 and cx_c - r_max < 51.25 and cy_c + r_max > -48.5 and cy_c - r_max < -40.0 and cz0 < 2.5:
                    self.fail(f"{obj['name']} cylinder obstructs centered 2.5m x 2.1m parking driveway: {cy}")

        # Verify raised open red barrier arm angle via actual transformed endpoint vertical rise
        gates_obj_for_arm = next(o for o in run1 if o["name"] == "Perimeter_Fence_and_Gates")
        raised_arms = [
            ob for ob in gates_obj_for_arm["oriented_boxes"]  # type: ignore[index]
            if ob[3] == "Mat_Sign_Red" and ob[0][0] > 51.5
        ]
        self.assertEqual(len(raised_arms), 1, f"Expected visible raised open red barrier arm, got {raised_arms}")
        (arm_cx, arm_cy, arm_cz), (arm_sx, arm_sy, arm_sz), (rx_deg, ry_deg, rz_deg), _ = raised_arms[0]
        # Compute actual rotated endpoints along the arm's longest local axis (XYZ Euler matching MeshBatch.add_oriented_box)
        longest = max(arm_sx, arm_sy, arm_sz)
        if longest == arm_sz:
            half_axis = (0.0, 0.0, 0.5 * arm_sz)
        elif longest == arm_sx:
            half_axis = (0.5 * arm_sx, 0.0, 0.0)
        else:
            half_axis = (0.0, 0.5 * arm_sy, 0.0)

        def _rot_xyz(v: tuple[float, float, float]) -> tuple[float, float, float]:
            vx, vy, vz = v
            rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
            vy, vz = vy * math.cos(rx) - vz * math.sin(rx), vy * math.sin(rx) + vz * math.cos(rx)
            vx, vz = vx * math.cos(ry) + vz * math.sin(ry), -vx * math.sin(ry) + vz * math.cos(ry)
            vx, vy = vx * math.cos(rz) - vy * math.sin(rz), vx * math.sin(rz) + vy * math.cos(rz)
            return (vx, vy, vz)

        dv = _rot_xyz(half_axis)
        p_a = (arm_cx - dv[0], arm_cy - dv[1], arm_cz - dv[2])
        p_b = (arm_cx + dv[0], arm_cy + dv[1], arm_cz + dv[2])
        bot_pt, top_pt = (p_a, p_b) if p_a[2] <= p_b[2] else (p_b, p_a)
        arm_rise = top_pt[2] - bot_pt[2]
        arm_horiz = math.hypot(top_pt[0] - bot_pt[0], top_pt[1] - bot_pt[1])
        arm_angle_deg = math.degrees(math.atan2(arm_rise, arm_horiz))
        self.assertGreaterEqual(arm_rise, 2.30, f"Barrier arm vertical rise too small: {arm_rise:.3f}m")
        self.assertGreaterEqual(arm_angle_deg, 75.0, f"Barrier arm not raised open: {arm_angle_deg:.1f}deg")
        self.assertGreater(bot_pt[0], 51.5, f"Barrier pivot encroaches on driveway: x={bot_pt[0]:.2f}")
        self.assertGreater(top_pt[0], 51.5, f"Barrier tip encroaches on driveway: x={top_pt[0]:.2f}")
        self.assertLess(top_pt[2], 3.70, f"Raised barrier tip hits overhead lintel: z={top_pt[2]:.2f}")

        for i, a in enumerate(boxes):
            for c in boxes[i + 1 :]:
                ox = min(a[3], c[3]) - max(a[0], c[0])
                oy = min(a[4], c[4]) - max(a[1], c[1])
                self.assertFalse(
                    ox > 1e-4 and oy > 1e-4 and abs(a[5] - c[5]) < 1e-4,
                    f"Coplanar overlapping ground boxes: {a} vs {c}",
                )

        # No coplanar roof-top overlaps on IT Center or Building I
        for bname, bid in (("Building_ITCenter", "IT"), ("Building_I", "I")):
            bobj = next(o for o in run1 if o["name"] == bname)
            roof_h = cs.BUILDINGS_BY_ID[bid].height
            top_boxes = [bx for bx in bobj["boxes"] if abs(bx[5] - roof_h) < 1e-3]  # type: ignore[index]
            for i, a in enumerate(top_boxes):
                for c in top_boxes[i + 1 :]:
                    ox = min(a[3], c[3]) - max(a[0], c[0])
                    oy = min(a[4], c[4]) - max(a[1], c[1])
                    self.assertFalse(
                        ox > 1e-4 and oy > 1e-4,
                        f"{bname} coplanar overlapping boxes at roof z={roof_h}: {a} vs {c}",
                    )

        # Gate 227: open-top, unobstructed X=1..9, 3D '227' pillar, real hcmus-gate-logo.png alpha-run quads (NO simulated 'HCMUS' block text!)
        gates_obj = next(o for o in run1 if o["name"] == "Perimeter_Fence_and_Gates")
        self.assertIn("227", gates_obj["texts"])  # type: ignore[operator]
        self.assertIn("ATM", gates_obj["texts"])  # type: ignore[operator]
        self.assertNotIn("HCMUS", gates_obj["texts"])  # type: ignore[operator]
        logo_quads = gates_obj["front_y_quads"]  # type: ignore[index]
        self.assertGreater(len(logo_quads), 500, "Official hcmus-gate-logo.png must generate crisp white alpha-run quads")
        # Aspect ratio of generated logo quads matches 206:65 (~3.17) cleanly within pixel bounds
        lx_min = min(q[0] for q in logo_quads)
        lx_max = max(q[1] for q in logo_quads)
        lz_min = min(q[3] for q in logo_quads)
        lz_max = max(q[4] for q in logo_quads)
        logo_aspect = (lx_max - lx_min) / (lz_max - lz_min)
        self.assertAlmostEqual(logo_aspect, 206.0 / 65.0, delta=0.25)
        self.assertGreater(lx_min, 11.0)
        self.assertLess(lx_max, 16.6)
        overhead_spanning = [
            bx for bx in gates_obj["boxes"]  # type: ignore[index]
            if bx[0] < 1.0 and bx[3] > 9.0 and bx[2] >= 3.0
        ]
        self.assertEqual(overhead_spanning, [])
        blocking_main_corridor = [
            bx for bx in gates_obj["boxes"]  # type: ignore[index]
            if bx[3] > 1.05 and bx[0] < 8.95 and bx[4] > -44.2 and bx[1] < -42.2
        ]
        self.assertEqual(blocking_main_corridor, [])

        # GD1 west entrance (vid5.jpg): NO stairs, 2 distinct large wood-framed dark-glazed doors at ground level
        gd1_obj = next(o for o in run1 if o["name"] == "Building_GD1")
        self.assertEqual(gd1_obj["stairs_count"], 0, "GD1 west entrance must have NO stairs")
        self.assertIn("Mat_Wood_Teak", gd1_obj["materials"])  # type: ignore[operator]
        gd1_ground_doors = [
            bx for bx in gd1_obj["boxes"]  # type: ignore[index]
            if bx[6] == "Mat_Glass_Dark" and bx[0] < 20.25 and bx[2] < 0.2 and bx[5] >= 3.0
        ]
        self.assertEqual(len(gd1_ground_doors), 2, f"GD1 must have 2 large ground glazed doors, got {gd1_ground_doors}")

        # Building C open corridor columns on +X side facing C-B vault
        bldg_c = next(o for o in run1 if o["name"] == "Building_C")
        c_spec = cs.BUILDINGS_BY_ID["C"]
        plus_x_cols = [
            bx for bx in bldg_c["boxes"]  # type: ignore[index]
            if bx[0] >= c_spec.x1 - 0.6 and bx[3] <= c_spec.x1 + 0.1 and (bx[5] - bx[2]) > 15.0
        ]
        self.assertGreaterEqual(len(plus_x_cols), 5)

        # Building A uses shallow dark upper roof + terracotta-red lower awnings
        bldg_a = next(o for o in run1 if o["name"] == "Building_A")
        self.assertIn("Mat_Roof_Dark_A", bldg_a["materials"])  # type: ignore[operator]
        self.assertIn("Mat_Terracotta_Roof", bldg_a["materials"])  # type: ignore[operator]

        # Measured box bounds satisfy reopened .blend ordering checks for all 11 buildings (incl GD2 behind F!)
        def _box_bounds(obj_name: str) -> tuple[float, float, float, float, float, float]:
            obj = next(o for o in run1 if o["name"] == obj_name)
            bxs = obj["boxes"]  # type: ignore[index]
            return (
                min(x[0] for x in bxs),
                min(x[1] for x in bxs),
                min(x[2] for x in bxs),
                max(x[3] for x in bxs),
                max(x[4] for x in bxs),
                max(x[5] for x in bxs),
            )

        b_i = _box_bounds("Building_I")
        b_gd1 = _box_bounds("Building_GD1")
        b_it = _box_bounds("Building_ITCenter")
        b_f = _box_bounds("Building_F")
        b_gd2 = _box_bounds("Building_GD2")
        self.assertLess(b_i[3], b_gd1[0])
        self.assertLess(b_gd1[0], b_it[0])
        self.assertGreater(b_i[5], max(b_gd1[5], b_it[5], b_f[5], b_gd2[5]))
        self.assertGreater(b_gd2[1], b_f[4], f"Building_GD2 y_min {b_gd2[1]} must sit behind Building_F y_max {b_f[4]}")
        for spec in cs.BUILDINGS:
            bb = _box_bounds(spec.object_name)
            cx, cy = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4])
            self.assertLessEqual(abs(cx - spec.center[0]), 4.0, f"{spec.object_name} center_x drift")
            self.assertLessEqual(abs(cy - spec.center[1]), 4.0, f"{spec.object_name} center_y drift")

    def test_glb_and_png_artifact_validators_catch_corrupt_hollow_and_clipped_files(self) -> None:
        required_drawable = (
            [b.object_name for b in cs.BUILDINGS]
            + [
                cs.CB_VAULT_CANOPY["object_name"],
                "Ground_Campus_Base",
                "Perimeter_Fence_and_Gates",
                "Landmark_Flagpole",
            ]
        )

        def _make_glb(
            xmag: float,
            ymag: float,
            *,
            include_primitives: bool = True,
            bind_node_meshes: bool = True,
            camera_count: int = 5,
            bv_byte_length_override: int | None = None,
            acc_byte_offset: int = 0,
            byte_stride: int | None = None,
            bin_truncate_bytes: int | None = None,
            include_indices: bool = False,
            indices_bv_len_override: int | None = None,
        ) -> bytes:
            verts = [(x, y, z) for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)]
            pos_bytes = b"".join(struct.pack("<fff", *v) for v in verts)
            idx_bytes = struct.pack("<HHH", 0, 1, 2) + b"\x00\x00" if include_indices else b""
            bin_bytes = pos_bytes + idx_bytes
            if bin_truncate_bytes is not None:
                bin_bytes = bin_bytes[:bin_truncate_bytes]
            while len(bin_bytes) % 4 != 0:
                bin_bytes += b"\x00"
            pos_bv: dict[str, object] = {
                "buffer": 0,
                "byteOffset": 0,
                "byteLength": len(pos_bytes) if bv_byte_length_override is None else bv_byte_length_override,
            }
            if byte_stride is not None:
                pos_bv["byteStride"] = byte_stride
            bvs: list[dict[str, object]] = [pos_bv]
            accs: list[dict[str, object]] = [
                {
                    "bufferView": 0,
                    "byteOffset": acc_byte_offset,
                    "componentType": 5126,
                    "count": len(verts),
                    "type": "VEC3",
                }
            ]
            prim: dict[str, object] = {"attributes": {"POSITION": 0}}
            if include_indices:
                bvs.append(
                    {
                        "buffer": 0,
                        "byteOffset": len(pos_bytes),
                        "byteLength": 6 if indices_bv_len_override is None else indices_bv_len_override,
                    }
                )
                accs.append(
                    {
                        "bufferView": 1,
                        "componentType": 5123,
                        "count": 3,
                        "type": "SCALAR",
                    }
                )
                prim["indices"] = 1
            mesh_def: dict[str, object] = {"name": "campus_mesh"}
            if include_primitives:
                mesh_def["primitives"] = [prim]
            nodes = []
            for name in required_drawable:
                nd: dict[str, object] = {"name": name}
                if bind_node_meshes:
                    nd["mesh"] = 0
                nodes.append(nd)
            cameras: list[dict[str, object]] = [
                {
                    "name": "Cam_TopView_Plan",
                    "type": "orthographic",
                    "orthographic": {"xmag": xmag, "ymag": ymag, "znear": 0.2, "zfar": 1000.0},
                }
            ]
            for idx in range(1, camera_count):
                cameras.append(
                    {
                        "name": f"Cam_{idx}",
                        "type": "perspective",
                        "perspective": {"yfov": 0.6, "znear": 0.2},
                    }
                )
            nodes.append({"name": "Cam_TopView_Plan", "camera": 0, "translation": [1.0, 195.0, -1.5]})

            gltf = {
                "asset": {"version": "2.0"},
                "buffers": [{"byteLength": len(bin_bytes)}],
                "bufferViews": bvs,
                "accessors": accs,
                "meshes": [mesh_def],
                "materials": [{"name": "mat0"}],
                "cameras": cameras,
                "nodes": nodes,
            }
            json_bytes = json.dumps(gltf).encode("utf-8")
            while len(json_bytes) % 4 != 0:
                json_bytes += b" "
            total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
            return (
                struct.pack("<4sII", b"glTF", 2, total_len)
                + struct.pack("<I4s", len(json_bytes), b"JSON")
                + json_bytes
                + struct.pack("<I4s", len(bin_bytes), b"BIN\x00")
                + bin_bytes
            )

        def _png_chunk(ctype: bytes, payload: bytes, *, bad_crc: bool = False) -> bytes:
            crc = 0 if bad_crc else (zlib.crc32(ctype + payload) & 0xFFFFFFFF)
            return struct.pack(">I4s", len(payload), ctype) + payload + struct.pack(">I", crc)

        def _make_png(
            width: int,
            height: int,
            *,
            raw_idat: bytes | None = None,
            bad_crc: bool = False,
        ) -> bytes:
            ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
            if raw_idat is None:
                scanlines = (b"\x00" + b"\x00" * (width * 4)) * height
                idat_payload = zlib.compress(scanlines)
            else:
                idat_payload = raw_idat
            return (
                b"\x89PNG\r\n\x1a\n"
                + _png_chunk(b"IHDR", ihdr, bad_crc=bad_crc)
                + _png_chunk(b"IDAT", idat_payload, bad_crc=bad_crc)
                + _png_chunk(b"IEND", b"", bad_crc=bad_crc)
            )

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            # Corrupt text files must fail
            bad_glb = p / "bad.glb"
            bad_glb.write_text("corrupt text", encoding="utf-8")
            errs, _ = bc.validate_glb_artifact(bad_glb)
            self.assertTrue(errs)

            bad_png = p / "bad.png"
            bad_png.write_text("corrupt png", encoding="utf-8")
            perrs, _ = bc.validate_png_artifact(bad_png)
            self.assertTrue(perrs)

            # Hollow GLB (no primitives), unbound nodes, wrong camera count, and clipped Y frustum MUST FAIL
            hollow_glb = p / "hollow.glb"
            hollow_glb.write_bytes(_make_glb(121.0, 68.0625, include_primitives=False))
            errs, _ = bc.validate_glb_artifact(hollow_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            unbound_glb = p / "unbound.glb"
            unbound_glb.write_bytes(_make_glb(121.0, 68.0625, bind_node_meshes=False))
            errs, _ = bc.validate_glb_artifact(unbound_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            extra_cam_glb = p / "extra_cam.glb"
            extra_cam_glb.write_bytes(_make_glb(121.0, 68.0625, camera_count=7))
            errs, _ = bc.validate_glb_artifact(extra_cam_glb)
            self.assertTrue(any("expected exactly 5 cameras" in e for e in errs), errs)

            clipped_glb = p / "clipped.glb"
            clipped_glb.write_bytes(_make_glb(92.0, 51.75))
            errs, _ = bc.validate_glb_artifact(clipped_glb)
            self.assertTrue(any("Y coverage" in e for e in errs), errs)

            # Short/under-sized bufferView (e.g. 1 byte or 48 bytes for 96-byte POSITION accessor), bad offset/stride, or short indices MUST FAIL
            short_bv_glb = p / "short_bv.glb"
            short_bv_glb.write_bytes(_make_glb(121.0, 68.0625, bv_byte_length_override=1))
            errs, _ = bc.validate_glb_artifact(short_bv_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            trunc_bin_glb = p / "trunc_bin.glb"
            trunc_bin_glb.write_bytes(_make_glb(121.0, 68.0625, bin_truncate_bytes=48))
            errs, _ = bc.validate_glb_artifact(trunc_bin_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            bad_offset_glb = p / "bad_offset.glb"
            bad_offset_glb.write_bytes(_make_glb(121.0, 68.0625, acc_byte_offset=12))
            errs, _ = bc.validate_glb_artifact(bad_offset_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            bad_stride_glb = p / "bad_stride.glb"
            bad_stride_glb.write_bytes(_make_glb(121.0, 68.0625, byte_stride=8))
            errs, _ = bc.validate_glb_artifact(bad_stride_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            short_idx_glb = p / "short_idx.glb"
            short_idx_glb.write_bytes(_make_glb(121.0, 68.0625, include_indices=True, indices_bv_len_override=2))
            errs, _ = bc.validate_glb_artifact(short_idx_glb)
            self.assertTrue(any("drawable mesh" in e for e in errs), errs)

            # Genuine drawable 5-camera GLB with full 96-byte POSITION + valid indices + 16:9 top camera MUST PASS
            good_glb = p / "good.glb"
            good_glb.write_bytes(_make_glb(121.0, 68.0625, include_indices=True))
            errs, info = bc.validate_glb_artifact(good_glb)
            self.assertEqual(errs, [], errs)
            self.assertIn("glb_top_cam_coverage", info)

            # Exact per-camera & per-mode PNG dimension checks (swapped or smoke-sized PNGs rejected in full mode!)
            full_dims = bc.expected_preview_dimensions(smoke=False)
            smoke_dims = bc.expected_preview_dimensions(smoke=True)
            self.assertEqual(full_dims, {"Campus_Overview.png": (1920, 1080), "Campus_TopView.png": (1600, 1200)})
            self.assertEqual(smoke_dims, {"Campus_Overview.png": (480, 270), "Campus_TopView.png": (480, 360)})

            smoke_top_png = p / "smoke_top.png"
            smoke_top_png.write_bytes(_make_png(480, 360))
            perrs, pinfo = bc.validate_png_artifact(smoke_top_png, expected_width=480, expected_height=360)
            self.assertEqual(perrs, [], perrs)
            self.assertEqual((pinfo["width"], pinfo["height"]), (480, 360))
            # Smoke 480x360 MUST FAIL full-mode 1600x1200 check
            perrs, _ = bc.validate_png_artifact(smoke_top_png, expected_width=1600, expected_height=1200)
            self.assertTrue(any("1600x1200" in e for e in perrs), perrs)
            # Swapped 1920x1080 overview copied as TopView MUST FAIL 1600x1200 check
            swapped_top_png = p / "swapped_top.png"
            swapped_top_png.write_bytes(_make_png(1920, 1080))
            perrs, _ = bc.validate_png_artifact(swapped_top_png, expected_width=1600, expected_height=1200)
            self.assertTrue(any("1600x1200" in e for e in perrs), perrs)
            # Valid full-res 1600x1200 TopView passes exact check
            full_top_png = p / "full_top.png"
            full_top_png.write_bytes(_make_png(1600, 1200))
            perrs, _ = bc.validate_png_artifact(full_top_png, expected_width=1600, expected_height=1200)
            self.assertEqual(perrs, [], perrs)

            corrupt_idat_png = p / "corrupt_idat.png"
            corrupt_idat_png.write_bytes(_make_png(480, 360, raw_idat=b"data"))
            perrs, _ = bc.validate_png_artifact(corrupt_idat_png)
            self.assertTrue(any("zlib" in e for e in perrs), perrs)

            bad_crc_png = p / "bad_crc.png"
            bad_crc_png.write_bytes(_make_png(480, 360, bad_crc=True))
            perrs, _ = bc.validate_png_artifact(bad_crc_png)
            self.assertTrue(any("CRC" in e for e in perrs), perrs)

            trunc_scanline_png = p / "trunc_scanline.png"
            trunc_scanline_png.write_bytes(_make_png(480, 360, raw_idat=zlib.compress(b"\x00\x00\x00")))
            perrs, _ = bc.validate_png_artifact(trunc_scanline_png)
            self.assertTrue(any("decoded byte length" in e for e in perrs), perrs)

            tiny_png = p / "tiny.png"
            tiny_png.write_bytes(_make_png(64, 64))
            perrs, _ = bc.validate_png_artifact(tiny_png)
            self.assertTrue(perrs)

    def test_docs_blender_cli_commands_include_python_exit_code_1(self) -> None:
        files = [
            ROOT / "README.md",
            ROOT / "docs" / "CAMPUS_SURVEY.md",
            ROOT / "docs" / "plans" / "active" / "campus-nvc-blockout.md",
            BLOCKOUT_DIR / "build_campus.py",
        ]
        for fpath in files:
            text = fpath.read_text(encoding="utf-8")
            for m in re.finditer(r"blender\.exe[^\n]*(?:\^\r?\n[^\n]*)?", text):
                cmd = m.group(0)
                if "--python " in cmd:
                    self.assertIn("--python-exit-code 1", cmd, f"{fpath.name} missing --python-exit-code 1: {cmd}")
                    self.assertLess(
                        cmd.index("--python-exit-code 1"),
                        cmd.index("--python "),
                        f"{fpath.name}: --python-exit-code 1 must precede --python: {cmd}",
                    )


class TestCampusMcpServer(unittest.TestCase):
    def test_local_mcp_smoke_passes(self) -> None:
        report = smoke_test_mcp.run_local_query_smoke()
        self.assertTrue(report["ok"])
        self.assertEqual(report["buildings_count"], 11)
        self.assertEqual(report["tools_called_count"], 8)

    def test_stdio_mcp_smoke_invokes_all_8_tools(self) -> None:
        src = (BLOCKOUT_DIR / "smoke_test_mcp.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        stdio_fn = next(
            node for node in ast.walk(tree)
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "run_stdio_mcp_smoke"
        )
        tool_calls_literal: list[str] = []
        for node in ast.walk(stdio_fn):
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "tool_calls":
                if isinstance(node.value, ast.Tuple):
                    for elt in node.value.elts:
                        if isinstance(elt, ast.Tuple) and elt.elts and isinstance(elt.elts[0], ast.Constant):
                            tool_calls_literal.append(str(elt.elts[0].value))
        self.assertEqual(set(tool_calls_literal), set(srv.READ_ONLY_TOOL_NAMES))
        self.assertEqual(len(tool_calls_literal), 8)

    def test_mcp_server_is_strictly_read_only_and_fixed_queries(self) -> None:
        self.assertEqual(len(srv.READ_ONLY_TOOL_NAMES), 8)
        for tool_name in srv.READ_ONLY_TOOL_NAMES:
            self.assertFalse(
                any(bad in tool_name for bad in ("exec", "eval", "run", "write", "delete", "shell", "cmd")),
                f"Suspicious non-read-only tool name: {tool_name}",
            )

        src = (BLOCKOUT_DIR / "campus_mcp_server.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        imported = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertFalse(imported & {"subprocess", "shutil", "socket", "http", "urllib"})
        self.assertNotIn("eval(", src)
        self.assertNotIn("exec(", src)
        self.assertNotIn("os.system", src)

    def test_query_edge_cases_and_artifact_status(self) -> None:
        bi = srv.query_building_details("  i ")
        self.assertTrue(bi["found"])
        self.assertEqual(bi["building"]["id"], "I")

        # Removed Canteen returns found=False; retained GD2 returns found=True
        self.assertFalse(srv.query_building_details("CANTEEN")["found"])
        self.assertTrue(srv.query_building_details("GD2")["found"])

        bad_zone = srv.query_list_buildings(zone="nonexistent")
        self.assertIn("error", bad_zone)
        self.assertEqual(bad_zone["buildings"], [])

        front_left = srv.query_list_buildings(zone="front_left")
        self.assertEqual(front_left["count"], 1)
        self.assertEqual(front_left["buildings"][0]["id"], "I")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            empty_status = srv.query_blockout_artifacts(blockout_dir=tmp_path)
            self.assertFalse(empty_status["all_present"])
            for name in srv.EXPECTED_ARTIFACTS:
                (tmp_path / name).write_bytes(b"test")
            full_status = srv.query_blockout_artifacts(blockout_dir=tmp_path)
            self.assertTrue(full_status["all_present"])


if __name__ == "__main__":
    unittest.main()
