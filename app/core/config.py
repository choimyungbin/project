from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    project_name: str = Field(default="mini LLM serving system", alias="PROJECT_NAME")

    vllm_base_url: AnyHttpUrl = Field(default="http://localhost:8001/v1", alias="VLLM_BASE_URL")
    vllm_model: str = Field(default="TinyLlama/TinyLlama-1.1B-Chat-v1.0", alias="VLLM_MODEL")
    vllm_api_key: str | None = Field(default=None, alias="VLLM_API_KEY")
    mock_inference: bool = Field(default=False, alias="MOCK_INFERENCE")

    max_queue_size: int = Field(default=100, alias="MAX_QUEUE_SIZE")
    max_concurrency: int = Field(default=4, alias="MAX_CONCURRENCY")
    initial_workers: int = Field(default=2, alias="INITIAL_WORKERS")
    min_workers: int = Field(default=1, alias="MIN_WORKERS")
    max_workers: int = Field(default=8, alias="MAX_WORKERS")

    scale_up_queue_depth: int = Field(default=20, alias="SCALE_UP_QUEUE_DEPTH")
    scale_up_latency_seconds: float = Field(default=2.0, alias="SCALE_UP_LATENCY_SECONDS")
    scale_down_queue_depth: int = Field(default=5, alias="SCALE_DOWN_QUEUE_DEPTH")
    scale_down_idle_seconds: int = Field(default=180, alias="SCALE_DOWN_IDLE_SECONDS")
    autoscale_interval_seconds: int = Field(default=10, alias="AUTOSCALE_INTERVAL_SECONDS")
    request_timeout_seconds: int = Field(default=120, alias="REQUEST_TIMEOUT_SECONDS")

    rate_limit_requests: int = Field(default=60, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(default=60, alias="RATE_LIMIT_WINDOW_SECONDS")


settings = Settings()
