import pytest
from asm.client import ASMClient
from asm.model import AgenticSkill

@pytest.mark.asyncio
async def test_universal_compatibility_adapters():
    skill = AgenticSkill(
        name="weather_reporter",
        version="1.0.0",
        description="Provides real-time weather updates.",
        schema={
            "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"temp": {"type": "number"}}}
        },
        entrypoint="skills.weather:WeatherSkill",
        package_ref="dummy-pkg",
        tags=["utility", "weather"]
    )
    
    client = ASMClient(base_url="http://mock-server")
    
    # MCP Tool
    mcp_tool = client.to_mcp_tool(skill)
    assert mcp_tool["name"] == "weather_reporter"
    assert "inputSchema" in mcp_tool
    
    await client.close()
