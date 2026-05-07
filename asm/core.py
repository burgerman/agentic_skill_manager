import importlib
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable, Type

from asm.exceptions import SkillLoadingError, SkillNotFoundError
from asm.model import AgenticSkill, SkillCard, SkillRegistryEntry, logger

@runtime_checkable
class StatefulSkill(Protocol):
    """Protocol for skills requiring lifecycle management."""
    async def initialize(self) -> None: ...
    async def shutdown(self) -> None: ...
    async def execute(self, params: Dict[str, Any]) -> Dict[str, Any]: ...

class SkillRegistry(ABC):
    """Abstract interface for skill storage/persistence."""
    @abstractmethod
    async def register(self, skill: AgenticSkill) -> None: ...
    
    @abstractmethod
    async def get(self, name: str) -> Optional[AgenticSkill]: ...
    
    @abstractmethod
    async def list_all(self, tags: Optional[List[str]] = None) -> List[AgenticSkill]: ...

class InMemorySkillRegistry(SkillRegistry):
    """Lightweight in-memory implementation of SkillRegistry."""
    def __init__(self):
        self._registry: Dict[str, SkillRegistryEntry] = {}

    async def register(self, skill: AgenticSkill) -> None:
        self._registry[skill.name] = SkillRegistryEntry(skill=skill)

    async def get(self, name: str) -> Optional[AgenticSkill]:
        entry = self._registry.get(name)
        return entry.skill if entry else None

    async def list_all(self, tags: Optional[List[str]] = None) -> List[AgenticSkill]:
        skills = [entry.skill for entry in self._registry.values() if entry.is_active]
        if tags:
            skills = [s for s in skills if any(tag in s.tags for tag in tags)]
        return skills

class AgenticSkillManager:
    """
    The orchestrator for Agentic Skills.
    Handles registration, discovery, and instance lifecycle management.
    """
    def __init__(self, registry: Optional[SkillRegistry] = None):
        self.registry = registry or InMemorySkillRegistry()
        self._active_instances: Dict[str, Any] = {}

    async def register_skill(self, skill: AgenticSkill) -> None:
        logger.info(f"Registering skill: {skill.name} (v{skill.version})")
        await self.registry.register(skill)

    async def get_skill(self, name: str) -> Optional[AgenticSkill]:
        return await self.registry.get(name)

    async def list_skills(self, tags: Optional[List[str]] = None) -> List[AgenticSkill]:
        return await self.registry.list_all(tags=tags)

    async def get_skill_card(self, name: str) -> Optional[SkillCard]:
        skill = await self.get_skill(name)
        return skill.generate_card() if skill else None

    async def discover_skills(self, query: str) -> List[SkillCard]:
        """Simple keyword-based semantic discovery."""
        all_skills = await self.list_skills()
        query = query.lower()
        results = [
            s.generate_card() for s in all_skills 
            if query in s.description.lower() or any(query in tag.lower() for tag in s.tags)
        ]
        return results

    async def get_skill_instance(self, name: str) -> Any:
        """
        Dynamically loads and initializes a skill instance.
        Ensures stateful skills are initialized as singletons.
        """
        if name in self._active_instances:
            return self._active_instances[name]

        skill = await self.get_skill(name)
        if not skill:
            raise SkillNotFoundError(name)

        logger.info(f"Loading skill instance: {name} from {skill.entrypoint}")
        try:
            module_path, attr_name = skill.entrypoint.split(":")
            module = importlib.import_module(module_path)
            skill_class = getattr(module, attr_name)
            
            instance = skill_class(skill.config)
            
            if isinstance(instance, StatefulSkill):
                await instance.initialize()
            
            self._active_instances[name] = instance
            return instance
            
        except (ImportError, AttributeError, ValueError) as e:
            logger.error(f"Failed to load skill '{name}': {e}")
            raise SkillLoadingError(f"Error loading '{name}': {e}") from e

    async def shutdown(self):
        """Cleanly shuts down all active stateful skill instances."""
        logger.info("Shutting down AgenticSkillManager and active instances...")
        for name, instance in self._active_instances.items():
            if isinstance(instance, StatefulSkill):
                try:
                    await instance.shutdown()
                except Exception as e:
                    logger.warning(f"Error during shutdown of skill '{name}': {e}")
        self._active_instances.clear()
