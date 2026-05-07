from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query

from asm.core import AgenticSkillManager
from asm.model import AgenticSkill, SkillCard, logger
from asm.server.config import ASMSettings

# Configuration
settings = ASMSettings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan manager for ASM lifecycle."""
    logger.info("ASM Server starting up...")
    yield
    logger.info("ASM Server shutting down...")
    # Clean up local active instances if the server itself is using them, 
    # though in a pure registry, the server might not instantiate skills at all.
    await manager.shutdown()

app = FastAPI(
    title="Agentic Skill Manager (ASM)",
    version="0.4.1",
    description="Professional Open-Source Hub for Agentic AI Skill Discovery and Management",
    lifespan=lifespan
)

# Shared Manager Instance
manager = AgenticSkillManager()

def get_manager() -> AgenticSkillManager:
    return manager

@app.post("/skills", status_code=201, tags=["Registry"])
async def register_skill(skill: AgenticSkill, manager: AgenticSkillManager = Depends(get_manager)):
    """Register a new Agentic Skill in the hub."""
    await manager.register_skill(skill)
    return {"message": f"Skill '{skill.name}' successfully registered."}

@app.get("/skills", response_model=List[AgenticSkill], tags=["Registry"])
async def list_skills(
    tags: Optional[List[str]] = Query(None), 
    manager: AgenticSkillManager = Depends(get_manager)
):
    """List all registered skills with optional tag filtering."""
    return await manager.list_skills(tags=tags)

@app.get("/skills/discover", response_model=List[SkillCard], tags=["Discovery"])
async def discover_skills(q: str, manager: AgenticSkillManager = Depends(get_manager)):
    """Semantic discovery of skills by keyword or description."""
    return await manager.discover_skills(q)

@app.get("/skills/{name}", response_model=AgenticSkill, tags=["Registry"])
async def get_skill(name: str, manager: AgenticSkillManager = Depends(get_manager)):
    """Retrieve full details of a specific skill."""
    skill = await manager.get_skill(name)
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{name}' not found.")
    return skill

@app.get("/skills/{name}/card", response_model=SkillCard, tags=["Discovery"])
async def get_skill_card(name: str, manager: AgenticSkillManager = Depends(get_manager)):
    """Fetch the standardized Skill Card for a skill."""
    card = await manager.get_skill_card(name)
    if not card:
        raise HTTPException(status_code=404, detail=f"Skill '{name}' not found.")
    return card

@app.get("/mcp/tools")
async def mcp_tools_discovery(manager: AgenticSkillManager = Depends(get_manager)):
    """
    Dedicated endpoint for MCP-compatible tool discovery.
    Allows ASM to act as a discovery bridge for Model Context Protocol.
    """
    skills = await manager.list_skills()
    return {
        "tools": [
            {
                "name": s.name,
                "description": s.description,
                "inputSchema": s.schema_def.input_schema
            } for s in skills
        ]
    }

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "version": "0.4.1"}
