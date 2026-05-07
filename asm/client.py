import httpx
import importlib
import subprocess
import sys
from typing import Any, Callable, Dict, List, Optional

from asm.exceptions import ASMError, SkillLoadingError
from asm.model import AgenticSkill, SkillCard, logger

class ASMClient:
    """
    Professional Async Client for the Agentic Skill Manager.
    Acts as the conduit for orchestrators to discover, download, and dynamically import 
    skill metadata and code from the ASM registry hub.
    """
    def __init__(self, base_url: str = "http://localhost:8000", timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def close(self):
        """Close the underlying HTTPX client."""
        await self._client.aclose()

    async def _handle_response(self, response: httpx.Response):
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error(f"ASM Client Error: {e.response.text}")
            raise ASMError(f"ASM Server returned error: {e.response.text}") from e
        return response.json()

    async def register_skill(self, skill: AgenticSkill) -> bool:
        """Register a new skill metadata package with the ASM hub."""
        response = await self._client.post("/skills", json=skill.model_dump(by_alias=True))
        await self._handle_response(response)
        return True

    async def get_skill(self, name: str) -> Optional[AgenticSkill]:
        """Fetch a skill definition by name."""
        try:
            response = await self._client.get(f"/skills/{name}")
            data = await self._handle_response(response)
            return AgenticSkill.model_validate(data)
        except ASMError:
            return None

    async def get_skill_card(self, name: str) -> Optional[SkillCard]:
        """Fetch a skill's standardized card for semantic discovery."""
        try:
            response = await self._client.get(f"/skills/{name}/card")
            data = await self._handle_response(response)
            return SkillCard.model_validate(data)
        except ASMError:
            return None

    async def discover_skills(self, query: str) -> List[SkillCard]:
        """Perform semantic discovery for skills."""
        response = await self._client.get("/skills/discover", params={"q": query})
        data = await self._handle_response(response)
        return [SkillCard.model_validate(card) for card in data]

    async def list_skills(self, tags: Optional[List[str]] = None) -> List[AgenticSkill]:
        """List all available skills with optional filtering."""
        params = {"tags": tags} if tags else {}
        response = await self._client.get("/skills", params=params)
        data = await self._handle_response(response)
        return [AgenticSkill.model_validate(s) for s in data]

    # --- Dynamic Package Import ---

    async def import_skill_by_query(self, query: str, auto_install: bool = True) -> Optional[Any]:
        """
        The ultimate "NPM for Skills" feature.
        Allows an AI agent to query the hub, fetch the best matching skill package,
        install its dependencies locally, and instantiate it dynamically.
        """
        logger.info(f"ASMClient: Searching hub for skill matching '{query}'...")
        cards = await self.discover_skills(query)
        if not cards:
            logger.warning(f"ASMClient: No skills found for query '{query}'")
            return None

        # Take the top match
        top_match = cards[0]
        logger.info(f"ASMClient: Found best match '{top_match.name}'. Fetching package definition...")
        
        skill = await self.get_skill(top_match.name)
        if not skill:
            raise ASMError(f"Failed to retrieve full definition for {top_match.name}")

        return await self._load_skill(skill, auto_install)

    async def _load_skill(self, skill: AgenticSkill, auto_install: bool) -> Any:
        """Handles the local installation and instantiation of the skill package."""
        if auto_install and skill.package_ref:
            logger.info(f"ASMClient: Installing package '{skill.package_ref}' via pip...")
            # Use sys.executable to ensure we install into the current environment
            cmd = [sys.executable, "-m", "pip", "install", skill.package_ref]
            try:
                subprocess.run(cmd, check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to install {skill.package_ref}: {e.stderr}")
                raise SkillLoadingError(f"Dependency installation failed: {e.stderr}")

        # Verify all dependencies are present before attempting import
        self._verify_dependencies(skill.dependencies)

        logger.info(f"ASMClient: Dynamically importing {skill.entrypoint}...")
        try:
            module_path, attr_name = skill.entrypoint.split(":")
            module = importlib.import_module(module_path)
            skill_class = getattr(module, attr_name)
            
            # Instantiate with injected configuration
            instance = skill_class(skill.config)
            
            # Note: The caller (orchestrator) is responsible for calling .initialize() 
            # if the object implements StatefulSkill protocol.
            return instance
            
        except Exception as e:
            logger.error(f"ASMClient: Failed to load skill class: {e}")
            raise SkillLoadingError(f"Failed to instantiate skill '{skill.name}': {e}")

    def _verify_dependencies(self, dependencies: List[str]) -> None:
        """Verifies that all declared dependencies are installed in the local environment."""
        if not dependencies:
            return
            
        from importlib.metadata import version, PackageNotFoundError
        import re
        
        missing = []
        for dep in dependencies:
            # Extract base package name (e.g. 'pydantic>=2.0' -> 'pydantic')
            base_pkg = re.split(r'[<>=!~]', dep)[0].strip()
            if not base_pkg:
                continue
            try:
                version(base_pkg)
            except PackageNotFoundError:
                # Some packages have different import names than install names.
                # In a robust implementation, we would map them or use pkg_resources.
                # This is a solid heuristic for most packages.
                missing.append(dep)
                
        if missing:
            missing_str = ", ".join(missing)
            logger.error(f"ASMClient: Missing dependencies detected: {missing_str}")
            raise SkillLoadingError(f"Cannot load skill due to missing dependencies: {missing_str}. Please install them.")

    # --- Framework Adapters ---

    def to_langchain_tool(self, skill: AgenticSkill, execute_fn: Callable) -> Any:
        """Adapter for LangChain Tool integration."""
        try:
            from langchain.tools import Tool
            return Tool(
                name=skill.name,
                description=skill.description,
                func=execute_fn
            )
        except ImportError:
            raise ImportError("LangChain not found. Install with 'pip install langchain'")

    def to_mcp_tool(self, skill: AgenticSkill) -> Dict[str, Any]:
        """Adapter for Model Context Protocol (MCP) Tool definitions."""
        return {
            "name": skill.name,
            "description": skill.description,
            "inputSchema": skill.schema_def.input_schema
        }
