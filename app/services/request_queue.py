import asyncio
import contextlib
import time
from dataclasses import dataclass

from app.core.config import Settings
from app.schemas import ChatRequest, ChatResponse, MetricsResponse, QueueStatusResponse
from app.services.inference import InferenceClient


@dataclass
class ChatJob:
    request: ChatRequest
    future: asyncio.Future[ChatResponse]
    created_at: float


class ServingMetrics:
    def __init__(self) -> None:
        self.inflight_requests = 0
        self.rejected_requests = 0
        self.completed_requests = 0
        self._latency_samples: list[float] = []

    @property
    def average_latency_seconds(self) -> float:
        if not self._latency_samples:
            return 0.0
        return sum(self._latency_samples) / len(self._latency_samples)

    def record_latency(self, latency_seconds: float) -> None:
        self.completed_requests += 1
        self._latency_samples.append(latency_seconds)
        self._latency_samples = self._latency_samples[-100:]


class RequestQueue:
    def __init__(self, settings: Settings, inference_client: InferenceClient) -> None:
        self.settings = settings
        self.inference_client = inference_client
        self.queue: asyncio.Queue[ChatJob] = asyncio.Queue(maxsize=settings.max_queue_size)
        self.metrics = ServingMetrics()
        self._semaphore = asyncio.Semaphore(settings.max_concurrency)
        self._workers: list[asyncio.Task[None]] = []

    @property
    def worker_count(self) -> int:
        return len(self._workers)

    async def submit(self, request: ChatRequest) -> ChatResponse:
        if self.queue.full():
            self.metrics.rejected_requests += 1
            raise QueueFullError("request queue is full")

        loop = asyncio.get_running_loop()
        future: asyncio.Future[ChatResponse] = loop.create_future()
        await self.queue.put(ChatJob(request=request, future=future, created_at=time.perf_counter()))
        return await asyncio.wait_for(future, timeout=self.settings.request_timeout_seconds)

    async def start(self) -> None:
        target = max(self.settings.min_workers, self.settings.initial_workers)
        target = min(target, self.settings.max_workers)
        for _ in range(target):
            self.add_worker()

    async def stop(self) -> None:
        for task in self._workers:
            task.cancel()
        for task in self._workers:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._workers.clear()

    def add_worker(self) -> bool:
        if len(self._workers) >= self.settings.max_workers:
            return False
        worker_id = f"worker-{len(self._workers) + 1}"
        self._workers.append(asyncio.create_task(self._worker_loop(worker_id)))
        return True

    def remove_worker(self) -> bool:
        if len(self._workers) <= self.settings.min_workers:
            return False
        task = self._workers.pop()
        task.cancel()
        return True

    async def _worker_loop(self, worker_id: str) -> None:
        while True:
            job = await self.queue.get()
            queued_ms = (time.perf_counter() - job.created_at) * 1000
            started_at = time.perf_counter()
            inflight_recorded = False
            try:
                async with self._semaphore:
                    self.metrics.inflight_requests += 1
                    inflight_recorded = True
                    text = await self.inference_client.generate(
                        prompt=job.request.prompt,
                        max_tokens=job.request.max_tokens,
                        temperature=job.request.temperature,
                    )
                    inference_ms = (time.perf_counter() - started_at) * 1000
                    self.metrics.record_latency(inference_ms / 1000)
                    if not job.future.cancelled():
                        job.future.set_result(
                            ChatResponse(
                                text=text,
                                queued_ms=queued_ms,
                                inference_ms=inference_ms,
                                worker_id=worker_id,
                            )
                        )
            except Exception as exc:
                if not job.future.cancelled():
                    job.future.set_exception(exc)
            finally:
                if inflight_recorded:
                    self.metrics.inflight_requests -= 1
                self.queue.task_done()

    def metrics_snapshot(self) -> MetricsResponse:
        return MetricsResponse(
            queue_size=self.queue.qsize(),
            inflight_requests=self.metrics.inflight_requests,
            average_latency_seconds=self.metrics.average_latency_seconds,
            rejected_requests=self.metrics.rejected_requests,
            completed_requests=self.metrics.completed_requests,
            worker_count=self.worker_count,
        )

    def queue_status(self) -> QueueStatusResponse:
        return QueueStatusResponse(
            queue_size=self.queue.qsize(),
            max_queue_size=self.settings.max_queue_size,
            inflight_requests=self.metrics.inflight_requests,
            worker_count=self.worker_count,
            max_concurrency=self.settings.max_concurrency,
        )


class QueueFullError(Exception):
    pass
