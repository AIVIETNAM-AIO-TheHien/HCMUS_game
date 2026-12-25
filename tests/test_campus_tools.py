"""Portable verification tests for build_campus.py and local read-only MCP tooling."""

from __future__ import annotations

import ast
import math
from pathlib import Path
import py_compile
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

    def finalize(self, collection: list[object]) -> dict[str, object]:
        summary = {
            "name": self.name,
            "materials": sorted(self.used_materials),
            "primitive_count": self.primitive_count,
            "invalid_ops": list(self.invalid_ops),
            "boxes": list(self.boxes),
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
                bc.build_corridor_academic_building(b["C"], mats, col, "-X", has_south_glass_stair=True, badge_letter="C")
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


class TestCampusMcpServer(unittest.TestCase):
    def test_local_mcp_smoke_passes(self) -> None:
        report = smoke_test_mcp.run_local_query_smoke()
        self.assertTrue(report["ok"])
        self.assertEqual(report["buildings_count"], 12)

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
