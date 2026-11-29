"""Exercise the actual stdio server using the official MCP Python client."""
import asyncio
import json
import sys
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params=StdioServerParameters(command=sys.executable,args=["-m","indexing_workflow.mail_harness",
        "--store",json.loads(Path("reports/mail_harness/metrics.json").read_text())["store_path"],"--scope","pseudonym","mcp"])
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            listed=await session.list_tools()
            assert len(listed.tools)==8
            result=await session.call_tool("search_evidence",{"query":"PROJECT_42 shipping label"})
            assert not result.isError
            packet=json.loads(result.content[0].text)
            assert packet["evidence"]
            opened=await session.call_tool("open_evidence",{"unit_id":packet["evidence"][0]["id"]})
            cite=json.loads(opened.content[0].text)["citation"]
            saved=await session.call_tool("save_memory",{"note":"PROJECT_42 decisions need the later reply checked.","citations":[cite]})
            candidate=json.loads(saved.content[0].text)
            assert candidate["status"]=="unverified_note" and candidate["review_status"]=="pending"
            image_search=await session.call_tool("search_evidence",{"query":"DELIVERY GATE C FRIDAY"})
            evidence=json.loads(image_search.content[0].text)["evidence"]
            asset=next(u["locator"]["asset_id"] for u in evidence if u["kind"]=="ocr")
            visual=await session.call_tool("inspect_image",{"asset_id":asset,"max_side":512})
            assert not visual.isError and any(c.type=="image" for c in visual.content)
            memory=await session.call_tool("find_memory",{"query":"PROJECT_42"})
            assert candidate["id"] not in {n["id"] for n in json.loads(memory.content[0].text)}
    print("Official MCP client passed initialize, discovery, search, open, pending note save/exclusion and an actual image-content response.")
if __name__=="__main__":
    asyncio.run(main())
