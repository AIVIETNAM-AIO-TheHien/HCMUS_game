"""Local read-only stdio MCP inspection server for HCMUS Nguyen Van Cu campus.

Exposes ONLY fixed, deterministic, read-only campus inspection queries backed by
``campus_spec.py`` and read-only status checks on the four expected artifact
files inside ``Blender/Campus/Blockout/``.

Security & scope guarantees:
- Local stdio transport only (no HTTP listener, no network sockets).
- Zero arbitrary code execution, shell calls, or filesystem writes.
- Strict allowlist of artifact filenames inside ``BLOCKOUT_DIR``.

Usage (with existing CampusTools venv containing ``mcp`` SDK):
    & "..\\CampusTools\\venv\\Scripts\\python.exe" Blender/Campus/Blockout/campus_mcp_server.py
"""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Any

BLOCKOUT_DIR = Path(__file__).resolve().parent
if str(BLOCKOUT_DIR) not in sys.path:
    sys.path.insert(0, str(BLOCKOUT_DIR))

import campus_spec as cs  # noqa: E402

EXPECTED_ARTIFACTS: tuple[str, ...] = (
    "Campus.blend",
    "Campus.glb",
    "Campus_Overview.png",
    "Campus_TopView.png",
)

READ_ONLY_TOOL_NAMES: tuple[str, ...] = (
    "get_campus_overview",
    "list_buildings",
    "get_building_details",
    "get_adjacencies",
    "list_landmarks_and_routes",
    "list_cameras",
    "get_survey_notes_and_gaps",
    "check_blockout_artifacts",
)


# ---------------------------------------------------------------------------
# Pure-Python Read-Only Query Engine
# ---------------------------------------------------------------------------
def query_campus_overview() -> dict[str, Any]:
    """Return campus metadata, coordinate conventions, scale assumptions, and summary counts."""
    min_x = min(b.x0 for b in cs.BUILDINGS)
    max_x = max(b.x1 for b in cs.BUILDINGS)
    min_y = min(b.y0 for b in cs.BUILDINGS)
    max_y = max(b.y1 for b in cs.BUILDINGS)
    max_z = max(b.height for b in cs.BUILDINGS)
    return {
        "campus": cs.CAMPUS_META,
        "built_extents_m": {
            "x_min": min_x,
            "x_max": max_x,
            "y_min": min_y,
            "y_max": max_y,
            "z_max": max_z,
        },
        "counts": {
            "buildings": len(cs.BUILDINGS),
            "gates": len(cs.GATES),
            "courtyards": len(cs.COURTYARDS),
            "routes": len(cs.ROUTES),
            "trees": len(cs.TREE_SPECS),
            "benches": len(cs.BENCH_SPECS),
            "cameras": len(cs.CAMERAS),
        },
        "invariants_ok": all(cs.check_spatial_invariants().values()),
    }


def query_list_buildings(zone: str | None = None) -> dict[str, Any]:
    """List campus buildings with footprint, height, storeys, and survey confidence."""
    zone_norm = zone.strip().lower() if zone else None
    valid_zones = sorted({b.zone for b in cs.BUILDINGS})
    if zone_norm and zone_norm not in valid_zones:
        return {
            "error": f"Unknown zone '{zone}'. Valid zones: {valid_zones}",
            "valid_zones": valid_zones,
            "buildings": [],
        }

    items = []
    for b in cs.BUILDINGS:
        if zone_norm and b.zone != zone_norm:
            continue
        items.append(
            {
                "id": b.id,
                "object_name": b.object_name,
                "name_vi": b.name_vi,
                "name_en": b.name_en,
                "zone": b.zone,
                "storeys": b.storeys,
                "height_m": b.height,
                "width_m": b.width,
                "depth_m": b.depth,
                "roof_type": b.roof_type,
                "evidence_level": b.evidence_level,
            }
        )
    return {
        "zone_filter": zone_norm,
        "count": len(items),
        "buildings": items,
    }


def query_building_details(building_id: str) -> dict[str, Any]:
    """Return full metric specification, facade cues, and references for one building ID."""
    key = building_id.strip().upper()
    spec = cs.BUILDINGS_BY_ID.get(key)
    if spec is None:
        return {
            "found": False,
            "error": f"Unknown building_id '{building_id}'. Valid IDs: {sorted(cs.BUILDINGS_BY_ID)}",
            "valid_ids": sorted(cs.BUILDINGS_BY_ID),
        }
    return {
        "found": True,
        "building": spec.to_dict(),
    }


def query_adjacencies() -> dict[str, Any]:
    """Return spatial adjacency rules, live invariant verification results, and overlap checks."""
    invariants = cs.check_spatial_invariants()
    overlaps = cs.check_no_building_overlaps()
    return {
        "all_passed": all(invariants.values()) and len(overlaps) == 0,
        "overlaps": overlaps,
        "invariants": invariants,
        "rules": list(cs.ADJACENCY_RULES),
        "cb_vault_canopy": cs.CB_VAULT_CANOPY,
    }


def query_landmarks_and_routes() -> dict[str, Any]:
    """Return gates, courtyards, roads/pedestrian routes, flagpole, tree rows, and benches."""
    return {
        "gates": [asdict(g) for g in cs.GATES],
        "courtyards": [asdict(c) for c in cs.COURTYARDS],
        "routes": [asdict(r) for r in cs.ROUTES],
        "flagpole_xy_m": list(cs.FLAGPOLE_POS),
        "tree_summary": {
            "total": len(cs.TREE_SPECS),
            "twin_plaza_rows": sum(1 for t in cs.TREE_SPECS if t.group == "Trees_TwinRows_MainPlaza"),
            "courtyard_landmarks": sum(1 for t in cs.TREE_SPECS if t.group == "Trees_Courtyard_Landmarks"),
            "street_and_perimeter": sum(1 for t in cs.TREE_SPECS if t.group == "Trees_Street_and_Perimeter"),
        },
        "bench_count": len(cs.BENCH_SPECS),
    }


def query_cameras() -> dict[str, Any]:
    """Return all 5 exported cameras, default viewport, and PNG/GLB/GD2/flagpole framing checks."""
    top_cam = next(c for c in cs.CAMERAS if c.name == "Cam_TopView_Plan")
    return {
        "cameras": [asdict(c) for c in cs.CAMERAS],
        "viewport_default": cs.VIEWPORT_DEFAULT,
        "framing_checks": {
            "Cam_Overview_34": cs.check_camera_framing("Cam_Overview_34", margin=0.90, include_site_corners=True),
            "GD2_overview_visibility": cs.check_gd2_visibility_from_overview(),
            "Cam_TopView_Plan_PNG_4x3": cs.check_camera_framing("Cam_TopView_Plan", margin=0.92, include_site_corners=True),
            "Cam_TopView_Plan_GLB_16x9": cs.check_camera_framing(
                "Cam_TopView_Plan",
                margin=0.92,
                include_site_corners=True,
                aspect_override=16.0 / 9.0,
                ortho_scale_override=top_cam.ortho_scale,
            ),
            "Cam_EyeLevel_Courtyard_BA_flagpole": cs.check_ba_camera_includes_flagpole_and_cloth(),
        },
    }


def query_survey_notes_and_gaps() -> dict[str, Any]:
    """Return verified survey reference observations, scale assumptions, and documented visual gaps."""
    return {
        "scale_calibration": cs.CAMPUS_META["scale_calibration"],
        "observations": list(cs.SURVEY_OBSERVATIONS),
        "gaps": list(cs.SURVEY_GAPS),
    }


def query_blockout_artifacts(blockout_dir: Path | None = None) -> dict[str, Any]:
    """Read-only existence and byte-size status of expected outputs in ``Blender/Campus/Blockout``."""
    base = (blockout_dir or BLOCKOUT_DIR).resolve()
    files: dict[str, dict[str, Any]] = {}
    for name in EXPECTED_ARTIFACTS:
        path = base / name
        exists = path.is_file()
        files[name] = {
            "exists": exists,
            "size_bytes": path.stat().st_size if exists else 0,
        }
    return {
        "directory": "Blender/Campus/Blockout",
        "all_present": all(info["exists"] and info["size_bytes"] > 0 for info in files.values()),
        "artifacts": files,
    }


# ---------------------------------------------------------------------------
# MCP Stdio Server Registration (using existing ``mcp`` SDK)
# ---------------------------------------------------------------------------
def build_mcp_server() -> Any:
    """Instantiate the read-only FastMCP server with the fixed campus inspection tools."""
    from mcp.server.fastmcp import FastMCP  # type: ignore

    mcp = FastMCP("hcmus-campus-nvc-inspector")

    @mcp.tool()
    def get_campus_overview() -> str:
        """Get overview metadata, metric coordinate axes, extents, and element counts for HCMUS NVC campus."""
        return json.dumps(query_campus_overview(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def list_buildings(zone: str | None = None) -> str:
        """List the 11 active HCMUS NVC buildings, optionally filtered by zone (front_left, front_right, far_right, core_middle, rear_spine, rear_left)."""
        return json.dumps(query_list_buildings(zone=zone), ensure_ascii=False, indent=2)

    @mcp.tool()
    def get_building_details(building_id: str) -> str:
        """Get metric footprint, height, facade cues, and survey references for one building ID (I, GD1, INFO, IT, F, GD2, B, C, A, E, H)."""
        return json.dumps(query_building_details(building_id=building_id), ensure_ascii=False, indent=2)

    @mcp.tool()
    def get_adjacencies() -> str:
        """Inspect campus spatial adjacency rules, overlap checks, and alignment invariants."""
        return json.dumps(query_adjacencies(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def list_landmarks_and_routes() -> str:
        """List gates on Nguyen Van Cu, courtyards, roads, clear pedestrian routes, flagpole, trees, and benches."""
        return json.dumps(query_landmarks_and_routes(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def list_cameras() -> str:
        """List all campus Blender cameras (overview 3/4, orthographic top view, eye-level) with frustum framing checks."""
        return json.dumps(query_cameras(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def get_survey_notes_and_gaps() -> str:
        """Inspect documented local survey reference filenames, actual observations, scale assumptions, and gaps."""
        return json.dumps(query_survey_notes_and_gaps(), ensure_ascii=False, indent=2)

    @mcp.tool()
    def check_blockout_artifacts() -> str:
        """Read-only status check for Campus.blend, Campus.glb, Campus_Overview.png, and Campus_TopView.png."""
        return json.dumps(query_blockout_artifacts(), ensure_ascii=False, indent=2)

    return mcp


def main() -> int:
    server = build_mcp_server()
    try:
        server.run(transport="stdio")
    except TypeError:
        server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
