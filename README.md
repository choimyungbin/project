# mini LLM serving system

A compact FastAPI serving stack for demonstrating how an LLM API can sit in front of vLLM with request queueing, bounded concurrency, basic metrics, and mock autoscaling.

## What is included

- `POST /chat`: accepts a prompt and returns generated text.
- `GET /health`: basic app and inference backend status.
- `GET /metrics`: queue size, inflight requests, latency, rejected requests, completed requests, and worker count.
- `GET /queue/status`: queue capacity and worker pool status.
- In-memory `asyncio.Queue` with a configurable max size.
- Worker pool with a semaphore-based concurrency limit.
- Mock autoscaler that adds/removes workers based on queue depth and average latency.
- Docker Compose with an API service and a vLLM OpenAI-compatible service.

## Local development

```bash
uv sync
MOCK_INFERENCE=true uv run fastapi dev app/main.py
```

Then try:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Explain request queues for LLM serving in one paragraph.","max_tokens":128}'
```

## Docker demo

```bash
docker compose up --build
```

The API runs on `http://localhost:8000`. vLLM is exposed on `http://localhost:8001` for direct debugging.

The default compose model is `TinyLlama/TinyLlama-1.1B-Chat-v1.0`. Override it with:

```bash
VLLM_MODEL=your/model docker compose up --build
```

## Configuration

Copy `.env.example` to `.env` if you want a local config file. The most useful knobs are:

- `VLLM_BASE_URL`
- `VLLM_MODEL`
- `MOCK_INFERENCE`
- `MAX_QUEUE_SIZE`
- `MAX_CONCURRENCY`
- `INITIAL_WORKERS`
- `MIN_WORKERS`
- `MAX_WORKERS`
- `SCALE_UP_QUEUE_DEPTH`
- `SCALE_UP_LATENCY_SECONDS`
- `SCALE_DOWN_QUEUE_DEPTH`
- `SCALE_DOWN_IDLE_SECONDS`

## Test

```bash
uv run pytest
```

