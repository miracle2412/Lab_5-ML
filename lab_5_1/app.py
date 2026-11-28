
"""
Laboratory Work No. 5.1

Asynchronous Customer Visit Prediction API.

FastAPI REST service with background task
processing and HTTP polling.
"""

import asyncio
import logging

from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, HTTPException

from schemas import (
    CustomerFeatures,
    TaskResponse,
    TaskResult,
    HealthResponse
)

from worker import PredictionWorker


# ==========================================
# Logging configuration
# ==========================================

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )
)

logger = logging.getLogger(__name__)

SERVICE_VERSION = "1.0.0"

worker = PredictionWorker(
    max_queue_size=100
)


# ==========================================
# Application lifecycle
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting prediction service.")

    await worker.start()

    try:

        yield

    finally:

        await worker.stop()

        logger.info("Prediction service stopped.")


# ==========================================
# FastAPI application
# ==========================================

app = FastAPI(
    title="Customer Visit Prediction API",
    description=(
        "Asynchronous machine learning microservice "
        "for customer response probability estimation."
    ),
    version=SERVICE_VERSION,
    lifespan=lifespan
)


# ==========================================
# Root endpoint
# ==========================================

@app.get("/", tags=["Service"])
async def root():

    return {
        "service": "Customer Visit Prediction API",
        "version": SERVICE_VERSION,
        "documentation": "/docs",
        "health": "/health"
    }


# ==========================================
# Health check
# ==========================================

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Service"]
)
async def health():

    return {
        "status": "healthy",
        "model_loaded": worker.model is not None,
        "queue_size": worker.queue.qsize(),
        "service_version": SERVICE_VERSION
    }


# ==========================================
# Submit prediction
# ==========================================

@app.post(
    "/predict",
    response_model=TaskResponse,
    status_code=202,
    tags=["Prediction"]
)
@app.post(
    "/submit",
    response_model=TaskResponse,
    status_code=202,
    tags=["Prediction"]
)
async def submit_prediction(
    customer: CustomerFeatures
):

    if worker.model is None:

        raise HTTPException(
            status_code=503,
            detail="ML model is unavailable."
        )

    try:

        task_id = worker.submit(
            customer.model_dump()
        )

    except asyncio.QueueFull:

        raise HTTPException(
            status_code=503,
            detail="Prediction queue is full."
        )

    return {
        "task_id": task_id,
        "status": "queued"
    }


# ==========================================
# Retrieve task result
# ==========================================

@app.get(
    "/result/{task_id}",
    response_model=TaskResult,
    tags=["Prediction"]
)
async def get_prediction_result(
    task_id: UUID
):

    task = worker.get_task(task_id)

    if task is None:

        raise HTTPException(
            status_code=404,
            detail="Task not found."
        )

    return task
