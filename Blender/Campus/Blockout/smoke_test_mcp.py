"""Smoke test for the local read-only stdio MCP campus inspection server.

Supports two modes:
1. Full stdio MCP client-server test (default when ``mcp`` SDK is available, e.g.
   with ``..\\CampusTools\\venv\\Scripts\\python.exe``): spawns
   ``campus_mcp_server.py`` over stdio, validates the exact fixed read-only tool
   list, and calls representative queries.
2. ``--local-only``: validates all pure-Python query handlers directly without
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


def run_local_query_smoke() -> dict[str, Any]:
    """Run direct read-only query checks against ``campus_mcp_server`` functions."""
    overview = srv.query_campus_overview()
    assert overview["invariants_ok"] is True
    assert overview["counts"]["buildings"] == 12

    buildings = srv.query_list_buildings()
    assert buildings["count"] == 12

    b_i = srv.query_building_details("I")
    assert b_i["found"] is True
    assert b_i["building"]["storeys"] == 11

    missing = srv.query_building_details("DOES_NOT_EXIST")
    assert missing["found"] is False

    adj = srv.query_adjacencies()
    assert adj["all_passed"] is True
    assert adj["overlaps"] == []

    routes = srv.query_landmarks_and_routes()
    assert len(routes["gates"]) == 3
    assert routes["tree_summary"]["twin_plaza_rows"] == 8

    cams = srv.query_cameras()
    assert cams["framing_checks"]["Cam_Overview_34"]["all_in_frame"] is True
    assert cams["framing_checks"]["Cam_TopView_Plan"]["all_in_frame"] is True

    gaps = srv.query_survey_notes_and_gaps()
    assert len(gaps["observations"]) >= 3
    assert len(gaps["gaps"]) >= 3

    artifacts = srv.query_blockout_artifacts()
    assert set(artifacts["artifacts"].keys()) == set(srv.EXPECTED_ARTIFACTS)

    return {
        "mode": "local_only",
        "ok": True,
        "tools_verified": list(srv.READ_ONLY_TOOL_NAMES),
        "buildings_count": buildings["count"],
        "artifacts_all_present": artifacts["all_present"],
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
    """Spawn ``campus_mcp_server.py`` over real MCP stdio transport and verify tools."""
    from mcp import ClientSession, StdioServerParameters  # type: ignore
    from mcp.client.stdio import stdio_client  # type: ignore

    server_script = str(BLOCKOUT_DIR / "campus_mcp_server.py")
    params = StdioServerParameters(command=sys.executable, args=[server_script])

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools_resp = await session.list_tools()
            tool_names = [t.name for t in tools_resp.tools]
            assert set(tool_names) == set(srv.READ_ONLY_TOOL_NAMES), (
                f"Unexpected MCP tool set: {tool_names}"
            )

            overview_res = await session.call_tool("get_campus_overview", {})
            overview = json.loads(_extract_tool_text(overview_res))
            assert overview["invariants_ok"] is True
            assert overview["counts"]["buildings"] == 12

            bi_res = await session.call_tool("get_building_details", {"building_id": "I"})
            bi = json.loads(_extract_tool_text(bi_res))
            assert bi["found"] is True
            assert bi["building"]["id"] == "I"

            adj_res = await session.call_tool("get_adjacencies", {})
            adj = json.loads(_extract_tool_text(adj_res))
            assert adj["all_passed"] is True

            art_res = await session.call_tool("check_blockout_artifacts", {})
            art = json.loads(_extract_tool_text(art_res))
            assert set(art["artifacts"].keys()) == set(srv.EXPECTED_ARTIFACTS)

            return {
                "mode": "stdio_mcp",
                "ok": True,
                "tools_count": len(tool_names),
                "tools": sorted(tool_names),
                "artifacts_all_present": art["all_present"],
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
