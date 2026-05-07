import pytest
from asm.core import AgenticSkillManager
from asm.model import AgenticSkill

@pytest.mark.asyncio
async def test_semantic_discovery():
    manager = AgenticSkillManager()
    
    sql_skill = AgenticSkill(
        name="sql_executor",
        version="0.2.0",
        description="Executes SELECT queries on PostgreSQL databases.",
        schema={
            "input_schema": {},
            "output_schema": {}
        },
        entrypoint="skills.sql_executor:SQLExecutor",
        package_ref="dummy-pkg",
        tags=["database", "sql", "read-only"]
    )
    
    search_skill = AgenticSkill(
        name="web_search",
        version="1.0.0",
        description="Searches the live web for real-time news and information.",
        schema={
            "input_schema": {},
            "output_schema": {}
        },
        entrypoint="skills.search:WebSearch",
        package_ref="dummy-pkg",
        tags=["web", "search", "real-time"]
    )
    
    await manager.register_skill(sql_skill)
    await manager.register_skill(search_skill)

    # Retrieve Skill Card
    card = await manager.get_skill_card("sql_executor")
    assert card is not None
    assert card.name == "sql_executor"
    assert "database" in card.tags

    # Semantic Discovery
    db_results = await manager.discover_skills("database")
    assert len(db_results) == 1
    assert db_results[0].name == "sql_executor"

    web_results = await manager.discover_skills("live web")
    assert len(web_results) == 1
    assert web_results[0].name == "web_search"
