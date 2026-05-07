import pytest
from httpx import ASGITransport, AsyncClient
from asm.server.main import app, manager
from asm.model import AgenticSkill
from asm.client import ASMClient
from asm.exceptions import SkillLoadingError

class MockASMClient(ASMClient):
    def __init__(self, app):
        super().__init__(base_url="http://testserver")
        self._client = AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")

@pytest.fixture(autouse=True)
def clear_manager():
    # Clear registry before each test
    manager.registry._registry.clear()
    manager._active_instances.clear()
    yield

@pytest.mark.asyncio
async def test_dynamic_import_success():
    sql_skill = AgenticSkill(
        name="local_sql_executor",
        version="0.5.0",
        description="Local SQLite execution.",
        schema={
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"rows": {"type": "array"}}}
        },
        entrypoint="skills.sql_executor:SQLExecutor",
        package_ref="pydantic", # Faking an existing package
        config={"connection_string": "sqlite:///:memory:"},
        is_stateful=True,
        tags=["database"]
    )
    
    await manager.register_skill(sql_skill)

    async with MockASMClient(app) as client:
        # auto_install=False to avoid pip issues in test env
        skill_instance = await client.import_skill_by_query("database", auto_install=False)
        assert skill_instance is not None
        assert hasattr(skill_instance, "execute")
        
        await skill_instance.initialize()
        result = await skill_instance.execute({"query": "SELECT * FROM imported_data"})
        assert "rows" in result

@pytest.mark.asyncio
async def test_dependency_verification_failure():
    skill_missing_deps = AgenticSkill(
        name="tensor_skill",
        version="0.1.0",
        description="Requires tensorflow",
        schema={"input_schema": {}, "output_schema": {}},
        entrypoint="skills.tensor:TensorSkill",
        package_ref="tensor-pkg",
        dependencies=["tensorflow>=2.0.0", "numpy_missing_pkg"]
    )
    
    await manager.register_skill(skill_missing_deps)

    async with MockASMClient(app) as client:
        with pytest.raises(SkillLoadingError, match="Cannot load skill due to missing dependencies"):
            await client.import_skill_by_query("tensorflow", auto_install=False)
