# mini LLM serving system

A compact FastAPI serving stack that demonstrates how an LLM API can sit in front of vLLM with request queueing, bounded concurrency, mock autoscaling, and Prometheus/Grafana observability.

The project is intentionally small: FastAPI owns request management, queueing, concurrency limits, and serving-layer metrics. vLLM stays focused on model inference and exposes engine metrics through its own `/metrics` endpoint.

## Architecture

```mermaid
flowchart LR
    Client[Client] -->|POST /chat| API[FastAPI API Layer]
    API --> RateLimit[In-memory Rate Limiter]
    RateLimit --> Queue[asyncio.Queue]
    Queue --> Workers[Worker Pool]
    Workers --> Semaphore[Concurrency Semaphore]
    Semaphore -->|OpenAI-compatible HTTP| VLLM[Remote vLLM Server]
    VLLM --> Workers
    Workers --> API
    API --> Client

    API -->|/metrics| Prometheus[Prometheus]
    VLLM -->|/metrics| Prometheus
    Prometheus --> Grafana[Grafana Dashboard]
```

## Request Flow

1. A client sends `POST /chat` with a prompt.
2. FastAPI checks the in-memory rate limit.
3. The request is wrapped as a `ChatJob` and placed into an `asyncio.Queue`.
4. A background worker pulls the job from the queue.
5. A semaphore limits how many inference calls can run at the same time.
6. The worker calls the remote vLLM OpenAI-compatible `/v1/chat/completions` endpoint.
7. The worker records latency, token, queue, and request metrics.
8. The original `/chat` request receives the generated text.

Every request is sent to vLLM with a fixed long prefix in `app/services/request_queue.py`. This makes prefix/KV-cache behavior easier to observe during repeated requests.

## Layers

**API Layer**

- `POST /chat`: accepts prompt requests.
- `GET /health`: reports API health and inference backend type.
- `GET /queue/status`: shows queue capacity, current queue depth, inflight requests, worker count, and concurrency limit.
- `GET /metrics`: exposes Prometheus metrics.
- `GET /metrics/json`: exposes compact debug metrics as JSON.

**Queue Layer**

- Uses an in-memory `asyncio.Queue`.
- `MAX_QUEUE_SIZE` controls how many requests can wait.
- If the queue is full, `/chat` returns `429 Too Many Requests`.

**Concurrency Layer**

- Workers process queued requests in the background.
- `MAX_CONCURRENCY` controls how many vLLM calls can run at once.
- This protects FastAPI and vLLM from unbounded burst traffic.

**Inference Layer**

- `app/services/inference.py` calls vLLM using OpenAI-compatible HTTP.
- Local tests can use `MOCK_INFERENCE=true`.
- Docker Compose is configured to call a remote vLLM endpoint, such as a Colab vLLM server exposed through Cloudflare Tunnel.

**Mock Autoscaling Layer**

- `app/services/autoscaler.py` periodically checks queue depth and average latency.
- If `queue depth > SCALE_UP_QUEUE_DEPTH`, worker count increases.
- If `average latency > SCALE_UP_LATENCY_SECONDS`, worker count increases.
- If `queue depth < SCALE_DOWN_QUEUE_DEPTH` for `SCALE_DOWN_IDLE_SECONDS`, worker count decreases.
- Worker count stays within `MIN_WORKERS` and `MAX_WORKERS`.

## Observability

```mermaid
flowchart LR
    API[FastAPI /metrics] --> Prometheus[Prometheus]
    VLLM[vLLM /metrics] --> Prometheus
    Prometheus --> Grafana[Grafana]

    API --> ServingMetrics[Queue depth<br/>Inflight requests<br/>Request latency<br/>Error rate<br/>Worker count]
    VLLM --> EngineMetrics[Input/output tokens per second<br/>KV cache usage<br/>Prefix cache hit ratio<br/>vLLM process memory]
```

Prometheus scrapes:

- FastAPI: `api:8000/metrics`
- vLLM: the Cloudflare tunnel `/metrics` endpoint configured in `observability/prometheus.yml`

Grafana is provisioned with:

- Prometheus datasource
- `Mini LLM Serving` dashboard

Current dashboard panels:

- Request latency distribution: P50, P95, P99
- Request error rate
- Request rate
- Queue depth, inflight requests, worker count
- vLLM input/output tokens per second
- vLLM KV cache usage
- vLLM prefix cache hit ratio
- Queue wait P95 vs inference P95
- vLLM process memory

GPU utilization and true GPU memory usage are not exposed by the current vLLM `/metrics` endpoint. To show those, add a GPU exporter on the machine running vLLM, such as DCGM exporter or an `nvidia-smi` exporter.
<img width="1440" height="723" alt="스크린샷 2026-05-04 오전 1 46 35" src="https://github.com/user-attachments/assets/eb16964d-5ab1-42d8-aae7-955f1fd80ec5" />

## API

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain request queues for LLM serving in one paragraph.",
    "max_tokens": 128,
    "temperature": 0.2
  }'
```

Health:

```bash
curl http://localhost:8000/health
```

Queue status:

```bash
curl http://localhost:8000/queue/status
```

Prometheus metrics:

```bash
curl http://localhost:8000/metrics
```

JSON debug metrics:

```bash
curl http://localhost:8000/metrics/json
```

## Local Development

Use mock inference when you only want to test FastAPI, queueing, concurrency limits, autoscaling, and metrics without vLLM:

```bash
uv sync
MOCK_INFERENCE=true uv run fastapi dev app/main.py
```

Then send a chat request:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Say hello briefly.","max_tokens":32}'
```

## Docker Demo

Set `VLLM_BASE_URL` in `.env` to your remote vLLM endpoint:

```env
VLLM_BASE_URL=https://your-tunnel.trycloudflare.com/v1
VLLM_MODEL=Qwen/Qwen3-0.6B
MOCK_INFERENCE=false
```

Prometheus also needs the vLLM metrics endpoint. If the Cloudflare tunnel changes, update `observability/prometheus.yml`:

```yaml
scrape_configs:
  - job_name: vllm-remote
    scheme: https
    metrics_path: /metrics
    static_configs:
      - targets:
          - your-tunnel.trycloudflare.com
```

Start the stack:

```bash
docker compose up --build
```

Services:

- FastAPI: `http://localhost:8000`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

Grafana login:

```text
admin / admin
```

## Useful PromQL

Request P95 latency:

```promql
histogram_quantile(0.95, rate(llm_request_latency_seconds_bucket[5m]))
```

Error rate:

```promql
(rate(llm_failed_requests_total[5m]) + sum(rate(llm_rejected_requests_total[5m])))
/
clamp_min(rate(llm_requests_total[5m]) + sum(rate(llm_rejected_requests_total[5m])), 1)
```

vLLM input/output token throughput:

```promql
rate(vllm:prompt_tokens_total{job="vllm-remote"}[1m])
rate(vllm:generation_tokens_total{job="vllm-remote"}[1m])
```

KV cache usage:

```promql
vllm:kv_cache_usage_perc{job="vllm-remote"}
```

Prefix cache hit ratio:

```promql
rate(vllm:prefix_cache_hits_total{job="vllm-remote"}[1m])
/
clamp_min(rate(vllm:prefix_cache_queries_total{job="vllm-remote"}[1m]), 1)
```

## Configuration

Copy `.env.example` to `.env` if needed. The most important knobs are:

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
- `RATE_LIMIT_REQUESTS`
- `RATE_LIMIT_WINDOW_SECONDS`

## Test

```bash
uv run pytest
uv run ruff check .
```
