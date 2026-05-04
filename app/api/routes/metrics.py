from fastapi import APIRouter

from app.api.deps import RequestQueueDep
from app.schemas import MetricsResponse

router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=MetricsResponse)
async def metrics(request_queue: RequestQueueDep) -> MetricsResponse:
    return request_queue.metrics_snapshot()

