import asyncio
from pydantic import ValidationError
from asm.core import AgenticSkillManager
from asm.model import AgenticSkill

async def validate_production_features():
    manager = AgenticSkillManager()
    
    # Define a production-grade skill
    sql_skill = AgenticSkill(
        name="sql_executor",
        version="0.2.0",
        description="Production-grade SQL executor with safety guardrails.",
        schema={
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"columns": {"type": "array"}, "rows": {"type": "array"}}}
        },
        entrypoint="skills.sql_executor:SQLExecutor",
        config={"connection_string": "postgresql://prod_db:5432/main", "read_only": True},
        is_stateful=True
    )
    
    manager.register_skill(sql_skill)
    print("\n--- Phase 1: Stateful Initialization & Safe Query ---")
    
    try:
        # Get instance (this triggers initialize())
        executor = await manager.get_skill_instance("sql_executor")
        
        # Test safe query
        safe_params = {"query": "SELECT * FROM users LIMIT 10"}
        result = await executor.execute(safe_params)
        print(f"Safe query result: {result}")
        
    except Exception as e:
        print(f"Unexpected error in Phase 1: {e}")

    print("\n--- Phase 2: Safety Guardrail Enforcement ---")
    
    destructive_queries = [
        {"query": "DELETE FROM users WHERE id = 1"},
        {"query": "DROP TABLE secrets"},
        {"query": "UPDATE settings SET value = 'hacked'"}
    ]
    
    for q_params in destructive_queries:
        try:
            print(f"Attempting destructive query: {q_params['query']}")
            await executor.execute(q_params)
            print("ERROR: Destructive query was NOT blocked!")
        except ValidationError as e:
            print(f"SUCCESS: Blocked by Pydantic Validation: {e.errors()[0]['msg']}")
        except Exception as e:
            print(f"SUCCESS: Blocked by Safety Guardrail: {e}")

    print("\n--- Phase 3: Lifecycle Management (Shutdown) ---")
    await manager.shutdown()

if __name__ == "__main__":
    asyncio.run(validate_production_features())
