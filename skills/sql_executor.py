import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator

from asm.model import logger
from asm.exceptions import SafetyViolationError

class SQLExecutorConfig(BaseModel):
    connection_string: str = Field(..., description="Database connection string")
    read_only: bool = Field(True, description="Enforce strict read-only mode")

class SQLQuery(BaseModel):
    query: str = Field(..., description="The SELECT query to execute")

    @field_validator('query')
    @classmethod
    def validate_read_only(cls, v: str) -> str:
        """Pydantic-level safety harness to block destructive SQL."""
        destructive = re.compile(
            r"\b(DROP|DELETE|UPDATE|INSERT|TRUNCATE|ALTER|GRANT|REVOKE|CREATE)\b", 
            re.IGNORECASE
        )
        if destructive.search(v):
            raise SafetyViolationError(
                f"Destructive SQL detected. Only SELECT operations allowed."
            )
        
        if not re.search(r"\bSELECT\b", v, re.IGNORECASE):
            raise SafetyViolationError("Query must be a SELECT statement.")
            
        return v

class SQLExecutor:
    """
    A professional-grade, stateful Agentic Skill for SQL execution.
    Demonstrates stateful initialization and strict safety guardrails.
    """
    def __init__(self, config: Dict[str, Any]):
        self.config = SQLExecutorConfig.model_validate(config)
        self._pool: Optional[Dict[str, Any]] = None

    async def initialize(self):
        """Stateful initialization: Simulated connection pool."""
        logger.info(f"SQLExecutor: Initializing pool for {self.config.connection_string}")
        self._pool = {"status": "connected"}

    async def shutdown(self):
        """Stateful shutdown: Closing connections."""
        logger.info("SQLExecutor: Shutting down connection pool")
        self._pool = None

    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a validated safe query."""
        if not self._pool:
            await self.initialize()

        # Phase 1: Safety Validation
        query_data = SQLQuery.model_validate(params)

        # Phase 2: Mock Execution
        logger.info(f"SQLExecutor: Executing safe query: {query_data.query}")
        return {
            "columns": ["id", "name"],
            "rows": [[1, "Sample Data"]],
            "metadata": {"source": self.config.connection_string}
        }
