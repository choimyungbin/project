# mini LLM serving system

A compact FastAPI serving stack for demonstrating how an LLM API can sit in front of vLLM with request queueing, bounded concurrency, basic metrics, and mock autoscaling.

## What is included

- `POST /chat`: accepts a prompt and returns generated text.
- `GET /health`: basic app and inference backend status.
- `GET /metrics`: Prometheus metrics for queue size, inflight requests, latency histograms, token counters, rejected requests, completed requests, and worker count.
- `GET /metrics/json`: compact JSON metrics for quick debugging.
- `GET /queue/status`: queue capacity and worker pool status.
- In-memory `asyncio.Queue` with a configurable max size.
- Worker pool with a semaphore-based concurrency limit.
- Mock autoscaler that adds/removes workers based on queue depth and average latency.
- Docker Compose for the API, Prometheus, and Grafana, configured to call and observe a remote vLLM OpenAI-compatible endpoint.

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

Set `VLLM_BASE_URL` in `.env` to your remote vLLM endpoint, for example a Cloudflare tunnel URL:

```env
VLLM_BASE_URL=https://your-tunnel.trycloudflare.com/v1
VLLM_MODEL=Qwen/Qwen3-0.6B
MOCK_INFERENCE=false
```

```bash
docker compose up --build
```

The API runs on `http://localhost:8000` and forwards inference calls to `VLLM_BASE_URL`.

Prometheus runs on `http://localhost:9090`. Grafana runs on `http://localhost:3000` with `admin` / `admin`.

Prometheus scrapes both:

- FastAPI: `api:8000/metrics`
- vLLM: the Cloudflare tunnel `/metrics` endpoint configured in `observability/prometheus.yml`

If your Cloudflare tunnel URL changes, update both `.env` and `observability/prometheus.yml`.

Useful PromQL examples:

```promql
histogram_quantile(0.95, rate(llm_inference_latency_seconds_bucket[5m]))
rate(llm_completion_tokens_total[1m])
llm_queue_depth
{job="vllm-remote", __name__=~".*kv.*|.*cache.*|.*gpu.*memory.*"}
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
