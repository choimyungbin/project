from fastapi import APIRouter

from app.api.routes import chat, health, metrics, queue

api_router = APIRouter()
api_router.include_router(chat.router)
api_router.include_router(health.router)
api_router.include_router(metrics.router)
api_router.include_router(queue.router)

