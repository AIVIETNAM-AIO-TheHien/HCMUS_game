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
    def test_required_11_buildings_present_and_canteen_absent(self) -> None:
        expected_ids = {"I", "GD1", "INFO", "IT", "F", "GD2", "B", "C", "A", "E", "H"}
        self.assertEqual(len(cs.BUILDINGS), 11)
        self.assertEqual(set(cs.BUILDINGS_BY_ID.keys()), expected_ids)
        self.assertNotIn("CANTEEN", cs.BUILDINGS_BY_ID)
        self.assertIn("GD2", cs.BUILDINGS_BY_ID)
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
        # CỔNG VÀO BÃI GIỮ XE is RIGHT (+X) of Main Gate, between GD1/INFO and IT Center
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

        # Routes reflect right-side parking drive & left-side ATM pedestrian path (no removed blocks)
        routes = {r.id: r for r in cs.ROUTES}
        self.assertEqual(routes["DRIVE_RIGHT_PARKING"].kind, "vehicle_drive")
        self.assertGreater(routes["DRIVE_RIGHT_PARKING"].x0, b["INFO"].x1)
        self.assertLess(routes["DRIVE_RIGHT_PARKING"].x1, b["IT"].x0)
        self.assertEqual(routes["WALKWAY_LEFT_ATM_SIDE"].kind, "pedestrian_walkway")
        self.assertLess(routes["WALKWAY_LEFT_ATM_SIDE"].x1, b["I"].x0)
        for r in cs.ROUTES:
            self.assertNotIn("căng tin", r.description.lower())

    def test_trees_benches_flagpole_gate_logo_and_gd1_spec(self) -> None:
        self.assertIn("sơ đồ", cs.CAMPUS_META["axes_note"].lower())
        self.assertIn("căng tin", cs.CAMPUS_META["user_layout_override"].lower())

        # Flagpole + pedestal strictly inside B-A courtyard and clear of cross-campus road
        ba = next(c for c in cs.COURTYARDS if c.id == "BA_COURTYARD")
        spine = next(r for r in cs.ROUTES if r.id == "SPINE_CROSS_CAMPUS")
        self.assertGreater(cs.FLAGPOLE_POS[0], ba.x0)
        self.assertLess(cs.FLAGPOLE_POS[0], ba.x1)
        self.assertGreater(cs.FLAGPOLE_POS[1] - cs.FLAGPOLE_PEDESTAL_RADIUS, spine.y1)
        self.assertGreater(cs.FLAGPOLE_POS[1], ba.y0)

        # Gate 227 open-top spec with official hcmus-gate-logo.png & GD1 ground doors (no stairs)
        gate_main = next(g for g in cs.GATES if g.id == "GATE_MAIN")
        gate_text = " ".join(gate_main.features).lower()
        self.assertIn("hở", gate_text)
        self.assertNotIn("mái ngang", gate_text)
        self.assertIn("hcmus-gate-logo.png", gate_text)
        self.assertTrue((BLOCKOUT_DIR / cs.GATE_LOGO_FILENAME).is_file())

        gd1_text = " ".join(cs.BUILDINGS_BY_ID["GD1"].facade_cues).lower()
        self.assertIn("không bậc", gd1_text)
        self.assertIn("khung gỗ", gd1_text)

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

    def test_exactly_5_exported_cameras_frame_complete_campus(self) -> None:
        self.assertEqual(len(cs.CAMERAS), 5)
        self.assertEqual(len(cs.QA_CLOSEUP_CAMERAS), 2)

        overview_site = cs.check_camera_framing("Cam_Overview_34", margin=0.88, include_site_corners=True)
        self.assertTrue(overview_site["all_in_frame"], overview_site)

        # GD2 200-point actual stepped-roof grid + west facade + south clerestory must read cleanly in Cam_Overview_34
        gd2_vis = cs.check_gd2_visibility_from_overview(margin=0.90)
        self.assertTrue(gd2_vis["visible"], gd2_vis)
        self.assertGreaterEqual(gd2_vis["visible_roof_ratio"], 0.85, gd2_vis)
        self.assertEqual(gd2_vis["visible_upper_roof_points"], gd2_vis["total_upper_roof_points"], gd2_vis)
        self.assertGreaterEqual(gd2_vis["visible_west_facade_points"], 5, gd2_vis)
        self.assertGreaterEqual(gd2_vis["visible_south_clerestory_points"], 5, gd2_vis)

        # TopView PNG 1600x1200 (4:3) while 16:9 .blend/.glb also frames whole campus (Nguyen Van Cu to GD2)
        top_cam = next(c for c in cs.CAMERAS if c.name == "Cam_TopView_Plan")
        self.assertEqual((top_cam.render_width, top_cam.render_height), (1600, 1200))
        topview_png = cs.check_camera_framing("Cam_TopView_Plan", margin=0.92, include_site_corners=True)
        self.assertTrue(topview_png["all_in_frame"], topview_png)
        topview_glb = cs.check_camera_framing(
            "Cam_TopView_Plan",
            margin=0.92,
            include_site_corners=True,
            aspect_override=16.0 / 9.0,
            ortho_scale_override=top_cam.ortho_scale,
        )
        self.assertTrue(topview_glb["all_in_frame"], topview_glb)

        # B-A courtyard eye-level camera must frame both granite plinth and waving flag cloth
        ba_flag = cs.check_ba_camera_includes_flagpole_and_cloth(margin=0.90)
        self.assertTrue(ba_flag["all_in_frame"], ba_flag)

        # Temporary QA close-up cameras: Gate stepped back with margins, GD1 on building side of tree row
        qa_gate = next(c for c in cs.QA_CLOSEUP_CAMERAS if c.name == "QA_Cam_Gate227")
        for pt in ((-1.32, -43.74, 3.86), (16.88, -43.66, 4.15), (-1.32, -43.74, 0.0), (16.88, -43.66, 0.0)):
            nx, ny, d = cs.project_point_to_camera(pt, qa_gate)
            self.assertGreater(d, 14.0)
            self.assertLessEqual(abs(nx), 0.88, f"QA_Cam_Gate227 tight horizontal margin at {pt}: {nx}")
            self.assertLessEqual(abs(ny), 0.88, f"QA_Cam_Gate227 tight vertical margin at {pt}: {ny}")

        qa_gd1 = next(c for c in cs.QA_CLOSEUP_CAMERAS if c.name == "QA_Cam_GD1_West")
        east_tree_x = max(t.x for t in cs.TREE_SPECS if t.group == "Trees_TwinRows_MainPlaza")
        self.assertGreater(qa_gd1.location[0], east_tree_x + 1.8, "QA_Cam_GD1_West must sit on GD1 side of tree row")
        for pt in ((20.0, -25.8, 0.0), (20.0, -25.8, 3.3), (20.0, -18.2, 0.0), (20.0, -18.2, 3.3), (19.6, -22.0, 6.2)):
            nx, ny, d = cs.project_point_to_camera(pt, qa_gd1)
            self.assertGreater(d, 4.0)
            self.assertLessEqual(abs(nx), 0.88, f"QA_Cam_GD1_West clips door horizontally at {pt}: {nx}")
            self.assertLessEqual(abs(ny), 0.92, f"QA_Cam_GD1_West clips door/fins vertically at {pt}: {ny}")

        eye_level_cams = [c for c in cs.CAMERAS if 1.4 <= c.location[2] <= 1.85]
        self.assertEqual(len(eye_level_cams), 3)

    def test_survey_observations_verified_timestamps_and_gaps(self) -> None:
        obs_text = " ".join(
            item["source"] + " " + " ".join(item["observations"])
            for item in cs.SURVEY_OBSERVATIONS
        )
        for token in (
            "Sơ đồ trường.jpg",
            "hcmus-gate-logo.png",
            "gate-vietjack.png",
            "vid5.jpg",
            "20261225_165435.mp4 (00:04)",
            "20261225_165625.mp4 (00:04)",
            "20261225_165704.mp4 (00:04)",
            "20261225_170003.mp4 (00:04)",
            "20261225_170142.mp4 (00:04)",
            "IMG_7875.HEIC",
        ):
            self.assertIn(token, obs_text)

        gap_text = " ".join(g["area"] + " " + g["gap"] for g in cs.SURVEY_GAPS)
        self.assertIn("Dãy H", gap_text)
        self.assertIn("GĐ2", gap_text)
        self.assertIn("Trung tâm Tin học", gap_text)


if __name__ == "__main__":
    unittest.main()
