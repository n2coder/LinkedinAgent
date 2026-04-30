from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/linkedin_agent"
    OPENAI_API_KEY: str = ""
    SECRET_KEY: str  # Required — no default; must be set in .env
    AGENT_API_KEY: str  # Required — must match the local agent's AGENT_API_KEY

    DAILY_LIMIT: int = 25
    CHUNK_SIZE_MIN: int = 3
    CHUNK_SIZE_MAX: int = 5
    PAUSE_MIN_MINUTES: int = 10
    PAUSE_MAX_MINUTES: int = 60

    JWT_SECRET: str  # Required — no default; must be set in .env
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 72
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # --- NEW: OpenAI cost control ---
    OPENAI_DAILY_BUDGET: float = 2.0  # Daily USD budget for OpenAI calls
    OPENAI_COST_PER_1K_PROMPT: float = 0.00015  # gpt-4o-mini prompt cost
    OPENAI_COST_PER_1K_COMPLETION: float = 0.00060  # gpt-4o-mini completion cost
    OPENAI_MAX_MESSAGES_PER_BATCH: int = 25  # Max connection messages per bulk gen

    class Config:
        env_file = ".env"


settings = Settings()
