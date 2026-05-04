import asyncio
import contextlib
import time

from app.core.config import Settings
from app.services.request_queue import RequestQueue


class MockAutoscaler:
    def __init__(self, settings: Settings, request_queue: RequestQueue) -> None:
        self.settings = settings
        self.request_queue = request_queue
        self._task: asyncio.Task[None] | None = None
        self._low_load_since: float | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(self.settings.autoscale_interval_seconds)
            self.evaluate_once()

    def evaluate_once(self) -> None:
        queue_depth = self.request_queue.queue.qsize()
        average_latency = self.request_queue.metrics.average_latency_seconds

        should_scale_up = (
            queue_depth > self.settings.scale_up_queue_depth
            or average_latency > self.settings.scale_up_latency_seconds
        )
        if should_scale_up:
            self._low_load_since = None
            self.request_queue.add_worker()
            return

        low_load = queue_depth < self.settings.scale_down_queue_depth
        if low_load:
            self._low_load_since = self._low_load_since or time.perf_counter()
        else:
            self._low_load_since = None
            return

        low_load_duration = time.perf_counter() - self._low_load_since
        if low_load_duration >= self.settings.scale_down_idle_seconds:
            if self.request_queue.remove_worker():
                self._low_load_since = time.perf_counter()

