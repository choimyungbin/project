from fastapi import APIRouter, HTTPException, status

from app.api.deps import RequestQueueDep
from app.schemas import ChatRequest, ChatResponse
from app.services.request_queue import QueueFullError

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request_queue: RequestQueueDep) -> ChatResponse:
    try:
        return await request_queue.submit(body)
    except QueueFullError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="request queue is full",
        ) from None
