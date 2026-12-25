"""Smoke test for the local read-only stdio MCP campus inspection server.

Supports two modes:
1. Full stdio MCP client-server test (default when ``mcp`` SDK is available, e.g.
   with ``..\\CampusTools\\venv\\Scripts\\python.exe``): spawns
   ``campus_mcp_server.py`` over stdio, validates the exact fixed read-only tool
   list, and invokes ALL 8 registered read-only tools.
2. ``--local-only``: validates all 8 pure-Python query handlers directly without
   requiring the ``mcp`` SDK (usable in standard Python / CI environments).
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
from typing import Any

BLOCKOUT_DIR = Path(__file__).resolve().parent
if str(BLOCKOUT_DIR) not in sys.path:
    sys.path.insert(0, str(BLOCKOUT_DIR))

import campus_mcp_server as srv  # noqa: E402


def _assert_all_tool_payloads(results: dict[str, dict[str, Any]]) -> None:
    """Validate schemas and core assertions across all 8 read-only MCP tool outputs."""
    assert set(results.keys()) == set(srv.READ_ONLY_TOOL_NAMES), (
        f"Expected all 8 tools to be invoked, got: {sorted(results.keys())}"
    )

    overview = results["get_campus_overview"]
    assert overview["invariants_ok"] is True
    assert overview["counts"]["buildings"] == 11

    buildings = results["list_buildings"]
    assert buildings["count"] == 11
    assert len(buildings["buildings"]) == 11

    b_i = results["get_building_details"]
    assert b_i["found"] is True
    assert b_i["building"]["id"] == "I"
    assert b_i["building"]["storeys"] == 11

    adj = results["get_adjacencies"]
    assert adj["all_passed"] is True
    assert adj["overlaps"] == []
    assert adj["invariants"]["LEFT_CORRIDOR_ONLY_C_AND_H_NO_CANTEEN"] is True
    assert adj["invariants"]["GD2_REAR_LEFT"] is True
    assert adj["invariants"]["FLAGPOLE_INSIDE_BA_COURTYARD"] is True

    routes = results["list_landmarks_and_routes"]
    assert len(routes["gates"]) == 3
    assert routes["tree_summary"]["twin_plaza_rows"] == 8

    cams = results["list_cameras"]
    assert len(cams["cameras"]) == 5
    assert cams["framing_checks"]["Cam_Overview_34"]["all_in_frame"] is True
    assert cams["framing_checks"]["GD2_overview_visibility"]["visible"] is True
    assert cams["framing_checks"]["Cam_TopView_Plan_PNG_4x3"]["all_in_frame"] is True
    assert cams["framing_checks"]["Cam_TopView_Plan_GLB_16x9"]["all_in_frame"] is True
    assert cams["framing_checks"]["Cam_EyeLevel_Courtyard_BA_flagpole"]["all_in_frame"] is True

    gaps = results["get_survey_notes_and_gaps"]
    assert len(gaps["observations"]) >= 3
    assert len(gaps["gaps"]) >= 3

    artifacts = results["check_blockout_artifacts"]
    assert set(artifacts["artifacts"].keys()) == set(srv.EXPECTED_ARTIFACTS)


def run_local_query_smoke() -> dict[str, Any]:
    """Run direct read-only query checks across all 8 ``campus_mcp_server`` functions."""
    results: dict[str, dict[str, Any]] = {
        "get_campus_overview": srv.query_campus_overview(),
        "list_buildings": srv.query_list_buildings(),
        "get_building_details": srv.query_building_details("I"),
        "get_adjacencies": srv.query_adjacencies(),
        "list_landmarks_and_routes": srv.query_landmarks_and_routes(),
        "list_cameras": srv.query_cameras(),
        "get_survey_notes_and_gaps": srv.query_survey_notes_and_gaps(),
        "check_blockout_artifacts": srv.query_blockout_artifacts(),
    }
    _assert_all_tool_payloads(results)

    missing = srv.query_building_details("DOES_NOT_EXIST")
    assert missing["found"] is False

    return {
        "mode": "local_only",
        "ok": True,
        "tools_verified": sorted(results.keys()),
        "tools_called_count": len(results),
        "buildings_count": results["list_buildings"]["count"],
        "artifacts_all_present": results["check_blockout_artifacts"]["all_present"],
    }


def _extract_tool_text(call_result: Any) -> str:
    content = getattr(call_result, "content", None) or []
    parts = []
    for item in content:
        text = getattr(item, "text", None)
        if text is not None:
            parts.append(text)
    return "\n".join(parts)


async def run_stdio_mcp_smoke() -> dict[str, Any]:
    """Spawn ``campus_mcp_server.py`` over real MCP stdio transport and invoke ALL 8 tools."""
    from mcp import ClientSession, StdioServerParameters  # type: ignore
    from mcp.client.stdio import stdio_client  # type: ignore

    server_script = str(BLOCKOUT_DIR / "campus_mcp_server.py")
    params = StdioServerParameters(command=sys.executable, args=[server_script])

    tool_calls: tuple[tuple[str, dict[str, Any]], ...] = (
        ("get_campus_overview", {}),
        ("list_buildings", {}),
        ("get_building_details", {"building_id": "I"}),
        ("get_adjacencies", {}),
        ("list_landmarks_and_routes", {}),
        ("list_cameras", {}),
        ("get_survey_notes_and_gaps", {}),
        ("check_blockout_artifacts", {}),
    )

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools_resp = await session.list_tools()
            tool_names = [t.name for t in tools_resp.tools]
            assert set(tool_names) == set(srv.READ_ONLY_TOOL_NAMES), (
                f"Unexpected MCP tool set: {tool_names}"
            )

            results: dict[str, dict[str, Any]] = {}
            for name, arguments in tool_calls:
                raw_res = await session.call_tool(name, arguments)
                results[name] = json.loads(_extract_tool_text(raw_res))

            _assert_all_tool_payloads(results)

            return {
                "mode": "stdio_mcp",
                "ok": True,
                "tools_count": len(tool_names),
                "tools_called_count": len(results),
                "tools": sorted(results.keys()),
                "artifacts_all_present": results["check_blockout_artifacts"]["all_present"],
            }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke test the local read-only campus MCP server.")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Run direct query checks without launching the MCP stdio SDK.",
    )
    args = parser.parse_args(argv)

    if args.local_only:
        report = run_local_query_smoke()
    else:
        report = asyncio.run(run_stdio_mcp_smoke())

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
