class ASMError(Exception):
    """Base exception for all ASM errors."""
    pass

class SkillNotFoundError(ASMError):
    """Raised when a skill is not found in the registry."""
    def __init__(self, name: str):
        super().__init__(f"Skill '{name}' not found.")

class SkillLoadingError(ASMError):
    """Raised when a skill implementation fails to load."""
    pass

class SafetyViolationError(ASMError):
    """Raised when a safety guardrail is triggered."""
    pass

class RegistryError(ASMError):
    """Raised for errors related to skill registration/persistence."""
    pass
