import asyncio

from fastmcp import Client
from synapse.mcp.server import create


def test_mcp_gap_groups_and_role_lookup(local_engine, session_id):
    row = local_engine.upload(session_id, "platform.txt", b"Docker Python")

    async def call():
        async with Client(create(local_engine)) as client:
            item = dict(batch=session_id, candidate=row["id"])
            roles = await client.call_tool("find_roles", item)
            assert len(roles.data) == 5
            gaps = await client.call_tool("get_bridgeable_gaps",
                                          dict(**item, skills=["Kubernetes", "Figma", "Python"]))
            assert [g["skill"] for g in gaps.data["bridgeable"]] == ["Kubernetes"]
            assert [g["skill"] for g in gaps.data["missing"]] == ["Figma"]

    asyncio.run(call())
