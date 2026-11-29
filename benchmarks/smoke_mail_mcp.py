"""Exercise the actual stdio server using the official MCP Python client."""
import asyncio
import json
import sys
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params=StdioServerParameters(command=sys.executable,args=["-m","indexing_workflow.mail_harness",
        "--store","artifacts/mail-harness-evaluation","--scope","pseudonym","mcp"])
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            listed=await session.list_tools()
            assert len(listed.tools)==7
            result=await session.call_tool("search_evidence",{"query":"PROJECT_42 shipping label"})
            assert not result.isError
            packet=json.loads(result.content[0].text)
            assert packet["evidence"]
            opened=await session.call_tool("open_evidence",{"unit_id":packet["evidence"][0]["id"]})
            cite=json.loads(opened.content[0].text)["citation"]
            saved=await session.call_tool("save_memory",{"note":"PROJECT_42 decisions need the later reply checked.","citations":[cite]})
            assert json.loads(saved.content[0].text)["status"]=="unverified_note"
            memory=await session.call_tool("find_memory",{"query":"PROJECT_42"})
            assert json.loads(memory.content[0].text)
    print("Official MCP client passed initialize, discovery, search, open, cited memory save and recall.")
if __name__=="__main__":
    asyncio.run(main())
