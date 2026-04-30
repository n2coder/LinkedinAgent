from pydantic_settings import BaseSettings


class AgentSettings(BaseSettings):
    BACKEND_URL: str = "http://localhost:8000"
    AGENT_API_KEY: str = "local-agent-secret-key"

    # Browser
    HEADLESS: bool = False
    SLOW_MO: int = 50
    BROWSER_DATA_DIR: str = "./browser_data"

    # Timing (seconds)
    IDLE_MIN: int = 20
    IDLE_MAX: int = 60
    SCROLL_DELAY_MIN: float = 0.5
    SCROLL_DELAY_MAX: float = 2.0
    HESITATION_MIN: float = 1.5
    HESITATION_MAX: float = 4.0
    ACTION_DELAY_MIN: int = 30
    ACTION_DELAY_MAX: int = 120

    # Session
    COOKIES_FILE: str = "./session_cookies.json"
    LINKEDIN_URL: str = "https://www.linkedin.com"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = AgentSettings()
