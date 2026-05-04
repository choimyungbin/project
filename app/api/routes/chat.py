from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import RateLimiterDep, RequestQueueDep
from app.schemas import ChatRequest, ChatResponse
from app.services import prometheus_metrics
from app.services.request_queue import QueueFullError

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    request_queue: RequestQueueDep,
    rate_limiter: RateLimiterDep,
) -> ChatResponse:
    client_host = request.client.host if request.client else "unknown"
    if not rate_limiter.allow(client_host):
        prometheus_metrics.REJECTED_REQUESTS_TOTAL.labels(reason="rate_limit").inc()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="rate limit exceeded",
        )

    try:
        return await request_queue.submit(body)
    except QueueFullError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="request queue is full",
        ) from None
