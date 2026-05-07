import pytest
from pydantic import ValidationError
from asm.core import AgenticSkillManager
from asm.model import AgenticSkill
from asm.exceptions import SafetyViolationError

@pytest.mark.asyncio
async def test_safety_guardrails_and_stateful_lifecycle():
    manager = AgenticSkillManager()
    
    sql_skill = AgenticSkill(
        name="sql_executor",
        version="0.3.0",
        description="Safe SQL execution hub for read-only analytical queries.",
        schema={
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"rows": {"type": "array"}}}
        },
        entrypoint="skills.sql_executor:SQLExecutor",
        package_ref="dummy-pkg",
        config={"connection_string": "sqlite:///:memory:"},
        is_stateful=True,
        tags=["data", "sql"]
    )
    
    await manager.register_skill(sql_skill)
    
    # Get instance (should initialize)
    executor = await manager.get_skill_instance("sql_executor")
    assert executor._pool is not None
    
    # Safe query
    safe_params = {"query": "SELECT * FROM users LIMIT 10"}
    result = await executor.execute(safe_params)
    assert "rows" in result

    # Destructive queries should raise SafetyViolationError (via Pydantic)
    destructive_queries = [
        {"query": "DELETE FROM users WHERE id = 1"},
        {"query": "DROP TABLE secrets"},
        {"query": "UPDATE settings SET value = 'hacked'"}
    ]
    
    for q_params in destructive_queries:
        with pytest.raises((ValidationError, SafetyViolationError)):
            await executor.execute(q_params)

    # Shutdown
    await manager.shutdown()
    assert executor._pool is None
