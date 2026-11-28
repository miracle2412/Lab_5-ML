
"""
Request and response schemas for the
Customer Visit Prediction API.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CustomerFeatures(BaseModel):

    model_config = ConfigDict(extra="forbid")

    recency: int = Field(
        ge=1,
        le=12,
        description="Months since the last purchase"
    )

    history: float = Field(
        ge=0,
        allow_inf_nan=False,
        description="Historical customer spending in USD"
    )

    mens: Literal[0, 1]

    womens: Literal[0, 1]

    newbie: Literal[0, 1]

    zip_code: Literal[
        "Urban",
        "Suburban",
        "Rural"
    ]

    channel: Literal[
        "Web",
        "Phone",
        "Multichannel"
    ]


class PredictionResult(BaseModel):

    visit_probability: float = Field(
        ge=0,
        le=1
    )

    prediction: Literal[0, 1]

    threshold: float = 0.5

    model_version: str = "1.0.0"

    inference_time_ms: float = Field(ge=0)


class TaskResponse(BaseModel):

    task_id: UUID

    status: Literal[
        "queued",
        "processing",
        "completed",
        "failed"
    ]


class TaskResult(BaseModel):

    task_id: UUID

    status: Literal[
        "queued",
        "processing",
        "completed",
        "failed"
    ]

    result: PredictionResult | None = None

    error: str | None = None


class HealthResponse(BaseModel):

    status: str

    model_loaded: bool

    queue_size: int

    service_version: str
