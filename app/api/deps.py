from typing import Annotated

from fastapi import Depends, Request

from app.services.inference import InferenceClient
from app.services.rate_limiter import RateLimiter
from app.services.request_queue import RequestQueue


def get_request_queue(request: Request) -> RequestQueue:
    return request.app.state.request_queue


def get_inference_client(request: Request) -> InferenceClient:
    return request.app.state.inference_client


def get_rate_limiter(request: Request) -> RateLimiter:
    return request.app.state.rate_limiter


RequestQueueDep = Annotated[RequestQueue, Depends(get_request_queue)]
InferenceClientDep = Annotated[InferenceClient, Depends(get_inference_client)]
RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
