from pydantic_settings import BaseSettings, SettingsConfigDict

class ASMSettings(BaseSettings):
    """
    Server configuration using pydantic-settings.
    Can be overridden via environment variables (e.g. ASM_PORT=9000).
    """
    model_config = SettingsConfigDict(env_prefix="ASM_", env_file=".env")

    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # In-memory by default, could be 'sql' in the future
    registry_type: str = "memory"
