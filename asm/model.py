import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("asm")

class SkillSchema(BaseModel):
    """Defines the I/O schemas for a skill using JSON Schema format."""
    model_config = ConfigDict(extra='allow')
    
    input_schema: Dict[str, Any] = Field(..., description="JSON schema for the skill input")
    output_schema: Dict[str, Any] = Field(..., description="JSON schema for the skill output")

class SkillCard(BaseModel):
    """
    Standardized JSON representation of a skill for Semantic Discovery.
    Orchestrators use this to understand if a skill fits the task.
    """
    name: str
    version: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    tags: List[str] = Field(default_factory=list)
    is_stateful: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)

class AgenticSkill(BaseModel):
    """
    The core definition of an Agentic Skill.
    Includes implementation details, configuration, and metadata.
    """
    name: str = Field(..., description="Unique name of the skill")
    version: str = Field(..., description="Semantic version of the skill")
    description: str = Field(..., description="Detailed description of what the skill does")
    schema_def: SkillSchema = Field(..., alias="schema")
    entrypoint: str = Field(..., description="Python path to the skill class (e.g. 'module.sub:Class')")
    package_ref: str = Field(..., description="The pip installable package name or URI (e.g., 'asm-sql-skill', 'git+https://...')")
    config: Dict[str, Any] = Field(default_factory=dict, description="Static configuration injected at initialization")
    is_stateful: bool = Field(False, description="Whether the skill maintains persistent state")
    dependencies: List[str] = Field(default_factory=list, description="List of pip package dependencies required by this skill")
    
    tags: List[str] = Field(default_factory=list, description="Searchable tags for discovery")
    framework_metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata for external frameworks")

    model_config = ConfigDict(populate_by_name=True)

    def generate_card(self) -> SkillCard:
        """Generates the standardized SkillCard for this skill."""
        return SkillCard(
            name=self.name,
            version=self.version,
            description=self.description,
            input_schema=self.schema_def.input_schema,
            output_schema=self.schema_def.output_schema,
            tags=self.tags,
            is_stateful=self.is_stateful,
            metadata=self.framework_metadata
        )

class SkillRegistryEntry(BaseModel):
    """Internal model for a skill in the registry."""
    skill: AgenticSkill
    is_active: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)
