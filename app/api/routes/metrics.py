from fastapi import APIRouter
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST

from app.api.deps import RequestQueueDep
from app.schemas import MetricsResponse
from app.services.prometheus_metrics import render_prometheus_metrics

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
async def metrics(request_queue: RequestQueueDep) -> Response:
    request_queue.update_prometheus_gauges()
    return Response(
        content=render_prometheus_metrics(),
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/metrics/json", response_model=MetricsResponse)
async def metrics_json(request_queue: RequestQueueDep) -> MetricsResponse:
    return request_queue.metrics_snapshot()
