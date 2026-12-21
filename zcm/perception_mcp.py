"""Local-only MCP server for ZCM perception tools.

No network, camera, microphone or arbitrary filesystem access. The host supplies
bounded observations explicitly. MCP clients should treat all results as estimates.
"""
from __future__ import annotations

import json
from typing import Any, Literal
from scm.perception import capabilities, perceive


def create_server():
    from mcp.server.fastmcp import FastMCP
    server = FastMCP("ZCM scientific perception")

    @server.tool()
    def perception_capabilities() -> dict[str, Any]:
        """List supported scientific perception operations and available local dependencies."""
        return capabilities()

    @server.tool()
    def scientific_perception(
        operation: Literal["length_2d","circle_2d","rectangle_2d","distance_3d","ideal_geometry",
                           "image_colour","image_outline","acoustic","motion_track","sensor_summary",
                           "object_hypothesis","rectified_plane_measurement","multiview_measurement","recognize_image"],
        payload: dict[str, Any],
        mode: Literal["learning","professional","exam_practice"],
    ) -> dict[str, Any]:
        """Analyze supplied sensor observations locally; never infer identity or uncalibrated physical dimensions."""
        try:
            out=perceive(operation,payload,mode=mode)
            json.dumps(out,allow_nan=False)
            return out
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            return {"status":"invalid_input","reason":str(exc)}

    return server


def main():
    create_server().run(transport="stdio")


if __name__=="__main__":
    main()
