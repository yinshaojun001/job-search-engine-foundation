from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://gap:gap@localhost:5432/gap_analysis"
    redis_url: str = "redis://localhost:6379/0"
    llm_provider: str = "deepseek"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.deepseek.com/v1"
    openai_model: str = "deepseek-chat"
    boss_base_url: str = "https://www.zhipin.com"
    boss_chrome_cdp_url: str = "http://chrome:9222"
    boss_wait_seconds: float = 2.0
    crawl_cache_hours: int = 24
    crawl_max_pages: int = 3
    crawl_max_jobs_per_keyword: int = 30
    upload_dir: str = "/app/uploads"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = {"env_file": ".env", "env_prefix": "GAP_"}


settings = Settings()
