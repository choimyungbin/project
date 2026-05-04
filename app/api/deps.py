from typing import Annotated

from fastapi import Depends, Request

from app.services.inference import InferenceClient
from app.services.request_queue import RequestQueue


def get_request_queue(request: Request) -> RequestQueue:
    return request.app.state.request_queue


def get_inference_client(request: Request) -> InferenceClient:
    return request.app.state.inference_client


RequestQueueDep = Annotated[RequestQueue, Depends(get_request_queue)]
InferenceClientDep = Annotated[InferenceClient, Depends(get_inference_client)]

