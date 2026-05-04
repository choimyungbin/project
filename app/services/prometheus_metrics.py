from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

QUEUE_DEPTH = Gauge("llm_queue_depth", "Current number of queued chat requests.")
QUEUE_CAPACITY = Gauge("llm_queue_capacity", "Maximum number of queued chat requests.")
INFLIGHT_REQUESTS = Gauge("llm_inflight_requests", "Current number of in-flight inference requests.")
WORKER_COUNT = Gauge("llm_worker_count", "Current number of queue workers.")

REQUESTS_TOTAL = Counter("llm_requests_total", "Total chat requests accepted by the API.")
COMPLETED_REQUESTS_TOTAL = Counter("llm_completed_requests_total", "Total chat requests completed successfully.")
REJECTED_REQUESTS_TOTAL = Counter("llm_rejected_requests_total", "Total chat requests rejected before inference.", ["reason"])
FAILED_REQUESTS_TOTAL = Counter("llm_failed_requests_total", "Total chat requests that failed during processing.")

REQUEST_LATENCY_SECONDS = Histogram(
    "llm_request_latency_seconds",
    "End-to-end /chat request latency, including queue time and inference time.",
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 120),
)
QUEUE_LATENCY_SECONDS = Histogram(
    "llm_queue_latency_seconds",
    "Time spent waiting in the in-memory queue.",
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)
INFERENCE_LATENCY_SECONDS = Histogram(
    "llm_inference_latency_seconds",
    "Time spent waiting for the inference backend.",
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 120),
)

PROMPT_TOKENS_TOTAL = Counter("llm_prompt_tokens_total", "Total prompt tokens reported by vLLM.")
COMPLETION_TOKENS_TOTAL = Counter("llm_completion_tokens_total", "Total completion tokens reported by vLLM.")
TOKENS_TOTAL = Counter("llm_tokens_total", "Total tokens reported by vLLM.")


def render_prometheus_metrics() -> bytes:
    return generate_latest()
