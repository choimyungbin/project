from app.core.config import Settings
from app.services.autoscaler import MockAutoscaler


class FakeQueue:
    def __init__(self, size: int) -> None:
        self.size = size

    def qsize(self) -> int:
        return self.size


class FakeMetrics:
    def __init__(self, average_latency_seconds: float = 0.0) -> None:
        self.average_latency_seconds = average_latency_seconds


class FakeRequestQueue:
    def __init__(
        self,
        queue_size: int = 0,
        average_latency_seconds: float = 0.0,
        worker_count: int = 2,
        min_workers: int = 1,
        max_workers: int = 8,
    ) -> None:
        self.queue = FakeQueue(queue_size)
        self.metrics = FakeMetrics(average_latency_seconds)
        self.worker_count = worker_count
        self.min_workers = min_workers
        self.max_workers = max_workers

    def add_worker(self) -> bool:
        if self.worker_count >= self.max_workers:
            return False
        self.worker_count += 1
        return True

    def remove_worker(self) -> bool:
        if self.worker_count <= self.min_workers:
            return False
        self.worker_count -= 1
        return True


def autoscaling_settings() -> Settings:
    settings = Settings()
    settings.scale_up_queue_depth = 20
    settings.scale_up_latency_seconds = 2.0
    settings.scale_down_queue_depth = 5
    settings.scale_down_idle_seconds = 180
    settings.min_workers = 1
    settings.max_workers = 8
    return settings


def test_scales_up_when_queue_depth_is_high() -> None:
    settings = autoscaling_settings()
    request_queue = FakeRequestQueue(queue_size=21, worker_count=2)
    autoscaler = MockAutoscaler(settings, request_queue)

    autoscaler.evaluate_once()

    assert request_queue.worker_count == 3


def test_scales_up_when_average_latency_is_high() -> None:
    settings = autoscaling_settings()
    request_queue = FakeRequestQueue(
        queue_size=0,
        average_latency_seconds=2.1,
        worker_count=2,
    )
    autoscaler = MockAutoscaler(settings, request_queue)

    autoscaler.evaluate_once()

    assert request_queue.worker_count == 3


def test_does_not_scale_up_past_max_workers() -> None:
    settings = autoscaling_settings()
    request_queue = FakeRequestQueue(
        queue_size=21,
        worker_count=settings.max_workers,
        max_workers=settings.max_workers,
    )
    autoscaler = MockAutoscaler(settings, request_queue)

    autoscaler.evaluate_once()

    assert request_queue.worker_count == settings.max_workers


def test_scales_down_after_low_queue_depth_persists(monkeypatch) -> None:
    settings = autoscaling_settings()
    request_queue = FakeRequestQueue(queue_size=0, worker_count=3)
    autoscaler = MockAutoscaler(settings, request_queue)

    monkeypatch.setattr("app.services.autoscaler.time.perf_counter", lambda: 100.0)
    autoscaler.evaluate_once()
    assert request_queue.worker_count == 3

    monkeypatch.setattr("app.services.autoscaler.time.perf_counter", lambda: 281.0)
    autoscaler.evaluate_once()

    assert request_queue.worker_count == 2


def test_does_not_scale_down_below_min_workers(monkeypatch) -> None:
    settings = autoscaling_settings()
    request_queue = FakeRequestQueue(
        queue_size=0,
        worker_count=settings.min_workers,
        min_workers=settings.min_workers,
    )
    autoscaler = MockAutoscaler(settings, request_queue)

    monkeypatch.setattr("app.services.autoscaler.time.perf_counter", lambda: 100.0)
    autoscaler.evaluate_once()
    monkeypatch.setattr("app.services.autoscaler.time.perf_counter", lambda: 281.0)
    autoscaler.evaluate_once()

    assert request_queue.worker_count == settings.min_workers
