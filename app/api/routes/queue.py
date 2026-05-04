from fastapi import APIRouter

from app.api.deps import RequestQueueDep
from app.schemas import QueueStatusResponse

router = APIRouter(prefix="/queue", tags=["queue"])


@router.get("/status", response_model=QueueStatusResponse)
async def queue_status(request_queue: RequestQueueDep) -> QueueStatusResponse:
    return request_queue.queue_status()

