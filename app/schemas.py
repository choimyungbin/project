from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=16_000)
    max_tokens: int = Field(default=256, ge=1, le=4096)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class ChatResponse(BaseModel):
    text: str
    queued_ms: float
    inference_ms: float
    worker_id: str


class HealthResponse(BaseModel):
    status: str
    inference_backend: str


class MetricsResponse(BaseModel):
    queue_size: int
    inflight_requests: int
    average_latency_seconds: float
    rejected_requests: int
    completed_requests: int
    worker_count: int


class QueueStatusResponse(BaseModel):
    queue_size: int
    max_queue_size: int
    inflight_requests: int
    worker_count: int
    max_concurrency: int

