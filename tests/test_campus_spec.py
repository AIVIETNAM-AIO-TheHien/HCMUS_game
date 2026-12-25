"""Portable verification tests for HCMUS Nguyen Van Cu campus metric specification."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BLOCKOUT_DIR = ROOT / "Blender" / "Campus" / "Blockout"
if str(BLOCKOUT_DIR) not in sys.path:
    sys.path.insert(0, str(BLOCKOUT_DIR))

import campus_spec as cs  # noqa: E402


class TestCampusSpec(unittest.TestCase):
    def test_required_buildings_present_and_valid(self) -> None:
        expected_ids = {"I", "GD1", "INFO", "IT", "F", "B", "C", "A", "E", "H", "CANTEEN", "GD2"}
        self.assertEqual(set(cs.BUILDINGS_BY_ID.keys()), expected_ids)
        object_names = set()
        for b in cs.BUILDINGS:
            self.assertGreater(b.width, 5.0, f"{b.id} width too small")
            self.assertGreater(b.depth, 5.0, f"{b.id} depth too small")
            self.assertGreater(b.height, 4.0, f"{b.id} height too small")
            self.assertGreaterEqual(b.storeys, 1)
            self.assertNotIn(b.object_name, object_names)
            object_names.add(b.object_name)
            self.assertTrue(b.facade_cues, f"{b.id} missing facade cues")
            self.assertTrue(b.references, f"{b.id} missing survey references")

    def test_no_building_footprint_overlaps(self) -> None:
        self.assertEqual(cs.check_no_building_overlaps(), [])

    def test_spatial_adjacencies_and_proportions(self) -> None:
        invariants = cs.check_spatial_invariants()
        for name, passed in invariants.items():
            self.assertTrue(passed, f"Spatial invariant failed: {name}")

    def test_east_parking_gate_and_left_atm_side_path(self) -> None:
        gates = {g.id: g for g in cs.GATES}
        self.assertEqual(set(gates.keys()), {"GATE_MAIN", "GATE_PARKING", "GATE_LEFT_ATM"})
        for g in gates.values():
            self.assertEqual(g.y_line, -43.0)

        b = cs.BUILDINGS_BY_ID
        # Map correction: CỔNG VÀO BÃI GIỮ XE is RIGHT (+X) of Main Gate, between GD1/INFO and IT Center
        self.assertGreater(gates["GATE_PARKING"].x_center, gates["GATE_MAIN"].x_center)
        self.assertGreater(gates["GATE_PARKING"].x_center, b["GD1"].x1)
        self.assertGreater(gates["GATE_PARKING"].x_center, b["INFO"].x1)
        self.assertLess(gates["GATE_PARKING"].x_center, b["IT"].x0)
        self.assertIn("BÃI GIỮ XE", gates["GATE_PARKING"].sign_text.upper())

        # Left (-X) is ATM / side path with NO unverified parking label
        self.assertLess(gates["GATE_LEFT_ATM"].x_center, gates["GATE_MAIN"].x_center)
        self.assertLess(gates["GATE_LEFT_ATM"].x_center, b["I"].x0)
        self.assertIn("ATM", gates["GATE_LEFT_ATM"].sign_text.upper())
        self.assertNotIn("GIỮ XE", gates["GATE_LEFT_ATM"].name_vi.upper())
        self.assertNotIn("GIỮ XE", gates["GATE_LEFT_ATM"].sign_text.upper())

        # Routes reflect right-side parking drive & left-side ATM pedestrian path
        routes = {r.id: r for r in cs.ROUTES}
        self.assertEqual(routes["DRIVE_RIGHT_PARKING"].kind, "vehicle_drive")
        self.assertGreater(routes["DRIVE_RIGHT_PARKING"].x0, b["INFO"].x1)
        self.assertLess(routes["DRIVE_RIGHT_PARKING"].x1, b["IT"].x0)
        self.assertEqual(routes["WALKWAY_LEFT_ATM_SIDE"].kind, "pedestrian_walkway")
        self.assertLess(routes["WALKWAY_LEFT_ATM_SIDE"].x1, b["I"].x0)

    def test_trees_benches_flagpole_and_diagram_axes_note(self) -> None:
        self.assertIn("sơ đồ", cs.CAMPUS_META["axes_note"].lower())

        # QA fidelity: flagpole + pedestal strictly inside B-A courtyard and clear of cross-campus road
        ba = next(c for c in cs.COURTYARDS if c.id == "BA_COURTYARD")
        spine = next(r for r in cs.ROUTES if r.id == "SPINE_CROSS_CAMPUS")
        self.assertGreater(cs.FLAGPOLE_POS[0], ba.x0)
        self.assertLess(cs.FLAGPOLE_POS[0], ba.x1)
        self.assertGreater(cs.FLAGPOLE_POS[1] - cs.FLAGPOLE_PEDESTAL_RADIUS, spine.y1)
        self.assertGreater(cs.FLAGPOLE_POS[1], ba.y0)

        # Gate 227 open-top spec & Building A shallow dark roof + red awnings & C +X corridor
        gate_main = next(g for g in cs.GATES if g.id == "GATE_MAIN")
        gate_text = " ".join(gate_main.features).lower()
        self.assertIn("hở", gate_text)
        self.assertNotIn("mái ngang", gate_text)
        self.assertIn("227", gate_main.sign_text)
        self.assertIn("HCMUS", gate_main.sign_text)
        self.assertEqual(cs.BUILDINGS_BY_ID["A"].roof_type, "shallow_dark_hip_with_red_awnings")
        self.assertLess(cs.BUILDINGS_BY_ID["A"].height, 14.5)
        self.assertTrue(any("+X" in cue for cue in cs.BUILDINGS_BY_ID["C"].facade_cues))

        twin_trees = [t for t in cs.TREE_SPECS if t.group == "Trees_TwinRows_MainPlaza"]
        self.assertEqual(len(twin_trees), 8)
        west_x = {t.x for t in twin_trees if t.x < cs.FLAGPOLE_POS[0]}
        east_x = {t.x for t in twin_trees if t.x > cs.FLAGPOLE_POS[0]}
        self.assertEqual(len(west_x), 1)
        self.assertEqual(len(east_x), 1)

        rain_trees = [t for t in cs.TREE_SPECS if t.style == "rain_tree"]
        self.assertEqual(len(rain_trees), 1)
        self.assertGreaterEqual(len(cs.BENCH_SPECS), 10)

    def test_cameras_frame_complete_campus_and_front_plinth_corners(self) -> None:
        overview_site = cs.check_camera_framing("Cam_Overview_34", margin=0.88, include_site_corners=True)
        self.assertTrue(overview_site["all_in_frame"], overview_site)

        top_cam = next(c for c in cs.CAMERAS if c.name == "Cam_TopView_Plan")
        # 16:9 matches GLB export aspect ratio so GLB and PNG cover Nguyen Van Cu (-58.5) & rear GD2 (+59.0)
        self.assertEqual((top_cam.render_width, top_cam.render_height), (1920, 1080))
        topview_site = cs.check_camera_framing("Cam_TopView_Plan", margin=0.92, include_site_corners=True)
        self.assertTrue(topview_site["all_in_frame"], topview_site)

        eye_level_cams = [c for c in cs.CAMERAS if 1.4 <= c.location[2] <= 1.85]
        self.assertGreaterEqual(len(eye_level_cams), 3)

    def test_survey_observations_verified_timestamps_and_gaps(self) -> None:
        obs_text = " ".join(
            item["source"] + " " + " ".join(item["observations"])
            for item in cs.SURVEY_OBSERVATIONS
        )
        for token in (
            "Sơ đồ trường.jpg",
            "20261225_165435.mp4 (00:04)",
            "20261225_165625.mp4 (00:04)",
            "20261225_165704.mp4 (00:04)",
            "20261225_170003.mp4 (00:04)",
            "20261225_170142.mp4 (00:04)",
            "IMG_7875.HEIC",
        ):
            self.assertIn(token, obs_text)

        gap_text = " ".join(g["area"] + " " + g["gap"] for g in cs.SURVEY_GAPS)
        self.assertIn("GĐ2", gap_text)
        self.assertIn("Trung tâm Tin học", gap_text)


if __name__ == "__main__":
    unittest.main()
