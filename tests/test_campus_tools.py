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
        self.texts: list[str] = []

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

    def finalize(self, collection: list[object]) -> dict[str, object]:
        summary = {
            "name": self.name,
            "materials": sorted(self.used_materials),
            "primitive_count": self.primitive_count,
            "invalid_ops": list(self.invalid_ops),
            "boxes": list(self.boxes),
            "texts": list(self.texts),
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

    def test_cli_arg_parsing_resolves_relative_output_dir(self) -> None:
        default_args = bc.parse_args([])
        self.assertFalse(default_args.smoke)
        self.assertFalse(default_args.verify_only)
        self.assertFalse(default_args.skip_render)
        self.assertTrue(default_args.output_dir.is_absolute())

        smoke_args = bc.parse_args(["--smoke", "--samples", "12", "--output-dir", "relative/tmp_out"])
        self.assertTrue(smoke_args.smoke)
        self.assertEqual(smoke_args.samples, 12)
        self.assertTrue(smoke_args.output_dir.is_absolute())
        self.assertEqual(smoke_args.output_dir, (Path.cwd() / "relative" / "tmp_out").resolve())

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

    def test_mock_dry_run_of_all_geometry_builders(self) -> None:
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
                bc.build_corridor_academic_building(b["B"], mats, col, "+X", has_corridor_flags=True, badge_letter="B")
                bc.build_corridor_academic_building(b["C"], mats, col, "+X", has_south_glass_stair=True, badge_letter="C")
                bc.build_cb_vault_canopy(mats, col)
                bc.build_building_A(mats, col)
                bc.build_corridor_academic_building(b["E"], mats, col, "-X", has_west_glass_stair=True, badge_letter="E")
                bc.build_corridor_academic_building(b["H"], mats, col, "+X", badge_letter="H")
                bc.build_building_canteen(mats, col)
                bc.build_building_GD2(mats, col)
                bc.build_tree_groups(mats, col)
                bc.build_flagpole(mats, col)
                bc.build_benches_and_street_props(mats, col)
                return col  # type: ignore[return-value]

            run1 = _run_once()
            run2 = _run_once()
        finally:
            bc.MeshBatch = original_batch  # type: ignore[misc]

        # Deterministic output
        self.assertEqual(run1, run2)
        # Batched into 21 semantic mesh objects
        self.assertEqual(len(run1), 21)
        all_errors = [err for obj in run1 for err in obj["invalid_ops"]]  # type: ignore[index]
        self.assertEqual(all_errors, [], f"Invalid geometry primitives: {all_errors}")
        for obj in run1:
            self.assertGreaterEqual(len(obj["materials"]), 2, f"{obj['name']} lacks material variety")  # type: ignore[arg-type]
            self.assertGreaterEqual(obj["primitive_count"], 10, f"{obj['name']} too sparse")  # type: ignore[arg-type]

        # Regression guard: Nguyen Van Cu asphalt & road markings sit strictly proud of base surround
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

        # Regression guard: right parking drive (+X) is asphalt, left ATM side path (-X) is pedestrian paving
        right_parking_asphalt = [b for b in boxes if b[6] == "Mat_Asphalt_Road" and b[0] >= 45.0 and b[3] <= 54.5]
        left_atm_paving = [b for b in boxes if b[6] == "Mat_Paving_Light" and b[0] <= -56.0 and b[3] <= -48.5]
        self.assertTrue(right_parking_asphalt)
        self.assertTrue(left_atm_paving)

        # Regression guard: no two Ground_Campus_Base boxes overlap coplanarly at the same top Z (prevents Cycles black patches)
        for i, a in enumerate(boxes):
            for c in boxes[i + 1 :]:
                ox = min(a[3], c[3]) - max(a[0], c[0])
                oy = min(a[4], c[4]) - max(a[1], c[1])
                self.assertFalse(
                    ox > 1e-4 and oy > 1e-4 and abs(a[5] - c[5]) < 1e-4,
                    f"Coplanar overlapping ground boxes: {a} vs {c}",
                )

        # Regression guard (Finding 6): no coplanar roof-top overlaps on IT Center or Building I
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

        # Regression guard (Finding 2): Gate 227 has open sky over main bay & readable 3D '227' + 'HCMUS' mesh text
        gates_obj = next(o for o in run1 if o["name"] == "Perimeter_Fence_and_Gates")
        self.assertIn("227", gates_obj["texts"])  # type: ignore[operator]
        self.assertIn("HCMUS", gates_obj["texts"])  # type: ignore[operator]
        self.assertIn("ATM", gates_obj["texts"])  # type: ignore[operator]
        overhead_spanning = [
            bx for bx in gates_obj["boxes"]  # type: ignore[index]
            if bx[0] < -1.5 and bx[3] > 5.0 and bx[2] >= 3.0
        ]
        self.assertEqual(overhead_spanning, [], f"Main Gate 227 must stay open-top, found: {overhead_spanning}")

        # Regression guard (Finding 3): Building C open corridor columns sit on +X side facing C-B vault
        bldg_c = next(o for o in run1 if o["name"] == "Building_C")
        c_spec = cs.BUILDINGS_BY_ID["C"]
        plus_x_cols = [
            bx for bx in bldg_c["boxes"]  # type: ignore[index]
            if bx[0] >= c_spec.x1 - 0.6 and bx[3] <= c_spec.x1 + 0.1 and (bx[5] - bx[2]) > 15.0
        ]
        self.assertGreaterEqual(len(plus_x_cols), 5, "Building C must have open corridor columns on +X facing C-B vault")

        # Regression guard (QA Fidelity): Building A uses shallow dark upper roof + terracotta-red lower awnings
        bldg_a = next(o for o in run1 if o["name"] == "Building_A")
        self.assertIn("Mat_Roof_Dark_A", bldg_a["materials"])  # type: ignore[operator]
        self.assertIn("Mat_Terracotta_Roof", bldg_a["materials"])  # type: ignore[operator]

        # Regression guard: measured box bounds (incl. eaves/stairs/breezeways) satisfy reopened .blend ordering checks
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
        self.assertGreater(b_gd2[1], b_f[4], f"GD2 y_min {b_gd2[1]:.2f} overlaps F y_max {b_f[4]:.2f}")
        for spec in cs.BUILDINGS:
            bb = _box_bounds(spec.object_name)
            cx, cy = 0.5 * (bb[0] + bb[3]), 0.5 * (bb[1] + bb[4])
            self.assertLessEqual(abs(cx - spec.center[0]), 4.0, f"{spec.object_name} center_x drift")
            self.assertLessEqual(abs(cy - spec.center[1]), 4.0, f"{spec.object_name} center_y drift")

    def test_glb_and_png_artifact_validators_catch_corrupt_and_clipped_files(self) -> None:
        def _make_glb(xmag: float, ymag: float) -> bytes:
            gltf = {
                "asset": {"version": "2.0"},
                "meshes": [{"name": "m0"}],
                "materials": [{"name": "mat0"}],
                "cameras": [
                    {
                        "name": "Cam_TopView_Plan",
                        "type": "orthographic",
                        "orthographic": {"xmag": xmag, "ymag": ymag, "znear": 0.2, "zfar": 1000.0},
                    }
                ],
                "nodes": [
                    *({"name": b.object_name} for b in cs.BUILDINGS),
                    {"name": "Cam_TopView_Plan", "camera": 0, "translation": [1.0, 195.0, -1.5]},
                ],
            }
            json_bytes = json.dumps(gltf).encode("utf-8")
            while len(json_bytes) % 4 != 0:
                json_bytes += b" "
            bin_bytes = b"\x00\x00\x00\x00"
            total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
            return (
                struct.pack("<4sII", b"glTF", 2, total_len)
                + struct.pack("<I4s", len(json_bytes), b"JSON")
                + json_bytes
                + struct.pack("<I4s", len(bin_bytes), b"BIN\x00")
                + bin_bytes
            )

        def _make_png(width: int, height: int) -> bytes:
            ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
            return (
                b"\x89PNG\r\n\x1a\n"
                + struct.pack(">I4s", 13, b"IHDR") + ihdr + b"\x00\x00\x00\x00"
                + struct.pack(">I4s", 4, b"IDAT") + b"data" + b"\x00\x00\x00\x00"
                + struct.pack(">I4s", 0, b"IEND") + b"\x00\x00\x00\x00"
            )

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            # Corrupt text files must fail validation (Finding 4)
            bad_glb = p / "bad.glb"
            bad_glb.write_text("corrupt text", encoding="utf-8")
            errs, _ = bc.validate_glb_artifact(bad_glb)
            self.assertTrue(errs)

            bad_png = p / "bad.png"
            bad_png.write_text("corrupt png", encoding="utf-8")
            perrs, _ = bc.validate_png_artifact(bad_png)
            self.assertTrue(perrs)

            # Clipped 16:9 GLB top camera (old ymag=51.75) must FAIL (Finding 1)
            clipped_glb = p / "clipped.glb"
            clipped_glb.write_bytes(_make_glb(92.0, 51.75))
            errs, _ = bc.validate_glb_artifact(clipped_glb)
            self.assertTrue(any("Y coverage" in e for e in errs), errs)

            # Fixed 16:9 GLB top camera (xmag=121.0, ymag=68.0625) must PASS
            good_glb = p / "good.glb"
            good_glb.write_bytes(_make_glb(121.0, 68.0625))
            errs, info = bc.validate_glb_artifact(good_glb)
            self.assertEqual(errs, [], errs)
            self.assertIn("glb_top_cam_coverage", info)

            # Valid PNG passes, undersized PNG fails
            good_png = p / "good.png"
            good_png.write_bytes(_make_png(1920, 1080))
            perrs, pinfo = bc.validate_png_artifact(good_png)
            self.assertEqual(perrs, [])
            self.assertEqual((pinfo["width"], pinfo["height"]), (1920, 1080))

            tiny_png = p / "tiny.png"
            tiny_png.write_bytes(_make_png(64, 64))
            perrs, _ = bc.validate_png_artifact(tiny_png)
            self.assertTrue(perrs)

    def test_docs_blender_cli_commands_include_python_exit_code_1(self) -> None:
        # Regression guard (Finding 5): every Blender --python command in docs/docstring must pass --python-exit-code 1
        files = [
            ROOT / "README.md",
            ROOT / "docs" / "CAMPUS_SURVEY.md",
            ROOT / "docs" / "plans" / "active" / "campus-nvc-blockout.md",
            BLOCKOUT_DIR / "build_campus.py",
        ]
        for fpath in files:
            text = fpath.read_text(encoding="utf-8")
            # Match single-line or line-continued blender.exe invocations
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
        self.assertEqual(report["buildings_count"], 12)
        self.assertEqual(report["tools_called_count"], 8)

    def test_stdio_mcp_smoke_invokes_all_8_tools(self) -> None:
        # Regression guard (Finding 7): run_stdio_mcp_smoke must explicitly invoke all 8 READ_ONLY_TOOL_NAMES
        src = (BLOCKOUT_DIR / "smoke_test_mcp.py").read_text(encoding="utf-8")
        stdio_fn_src = src[src.index("async def run_stdio_mcp_smoke"):]
        for tool_name in srv.READ_ONLY_TOOL_NAMES:
            self.assertIn(f'"{tool_name}"', stdio_fn_src, f"run_stdio_mcp_smoke missing tool call: {tool_name}")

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
