from fastapi import APIRouter

from app.api.deps import InferenceClientDep
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(inference_client: InferenceClientDep) -> HealthResponse:
    return HealthResponse(status="ok", inference_backend=inference_client.backend_name)

