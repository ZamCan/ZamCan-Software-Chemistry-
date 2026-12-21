import asyncio
import importlib.util
from pathlib import Path
import sys
import unittest


@unittest.skipUnless(importlib.util.find_spec("mcp") is not None,"optional MCP SDK not installed")
class MCPTests(unittest.TestCase):
    def test_stdio_roundtrip(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def check():
            params=StdioServerParameters(command=sys.executable,args=["-m","zcm.perception_mcp"],
                                         cwd=Path(__file__).resolve().parents[1])
            async with stdio_client(params) as (reader,writer):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    tools=await session.list_tools()
                    self.assertEqual({t.name for t in tools.tools},{"perception_capabilities","scientific_perception"})
                    capabilities=await session.call_tool("perception_capabilities",{})
                    self.assertFalse(capabilities.isError)
                    self.assertFalse(capabilities.structuredContent["capture"]["camera"])
                    self.assertIn("rectified_plane_measurement",capabilities.structuredContent["operations"])
                    self.assertIn("multiview_measurement",capabilities.structuredContent["operations"])
                    self.assertIn("recognize_image",capabilities.structuredContent["operations"])
                    args={"operation":"length_2d","payload":{"a":[0,0],"b":[3,4]},"mode":"professional"}
                    result=await session.call_tool("scientific_perception",args)
                    self.assertFalse(result.isError)
                    self.assertEqual(result.structuredContent["value"],5)
                    self.assertEqual(result.structuredContent["unit"],"px")
                    args["mode"]="exam_practice"
                    denied=await session.call_tool("scientific_perception",args)
                    self.assertEqual(denied.structuredContent["status"],"restricted")
        
        # Keep a hard deadline, including subprocess startup and teardown on slow CI.
        asyncio.run(asyncio.wait_for(check(),timeout=90))


if __name__=="__main__":
    unittest.main()
