import pytest
from asm.core import AgenticSkillManager
from asm.model import AgenticSkill

@pytest.mark.asyncio
async def test_basic_registration_and_retrieval():
    manager = AgenticSkillManager()
    
    sql_skill = AgenticSkill(
        name="sql_executor",
        version="0.1.0",
        description="Executes SQL queries on a database.",
        schema={
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"columns": {"type": "array"}, "rows": {"type": "array"}}}
        },
        entrypoint="skills.sql_executor:SQLExecutor",
        package_ref="dummy-pkg",
        config={"connection_string": "sqlite:///:memory:"}
    )
    
    await manager.register_skill(sql_skill)
    
    retrieved = await manager.get_skill("sql_executor")
    assert retrieved is not None
    assert retrieved.name == "sql_executor"
    
    skills = await manager.list_skills()
    assert len(skills) == 1
