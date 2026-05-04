from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.services.autoscaler import MockAutoscaler
from app.services.inference import InferenceClient
from app.services.rate_limiter import RateLimiter
from app.services.request_queue import RequestQueue


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    inference_client = InferenceClient(settings)
    request_queue = RequestQueue(settings, inference_client)
    autoscaler = MockAutoscaler(settings, request_queue)
    rate_limiter = RateLimiter(
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )

    app.state.inference_client = inference_client
    app.state.request_queue = request_queue
    app.state.autoscaler = autoscaler
    app.state.rate_limiter = rate_limiter

    await request_queue.start()
    await autoscaler.start()
    try:
        yield
    finally:
        await autoscaler.stop()
        await request_queue.stop()
        await inference_client.close()


app = FastAPI(title=settings.project_name, lifespan=lifespan)
app.include_router(api_router)
