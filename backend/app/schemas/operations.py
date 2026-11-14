"""Operational lifecycle is separate from project implementation status."""
from typing import Literal
from pydantic import Field
from .raster import Contract
from .pipeline import Job


class OperationalPolicy(Contract):
    aggregate_bytes: int = Field(default=10*1024**3, ge=1024**2, strict=True)
    control_reserve_bytes: int = Field(default=16*1024**2, ge=65536, strict=True)
    max_retained_jobs: int = Field(default=1000, ge=1, strict=True)
    max_attempts: int = Field(default=3, ge=1, le=10, strict=True)
    retention_seconds: float = Field(default=7*86400, ge=0, allow_inf_nan=False)
    lock_timeout_seconds: float = Field(default=10, gt=0, le=60, allow_inf_nan=False)


class DurableJob(Contract):
    schema_version: Literal[1] = 1
    job_id: str = Field(pattern=r'^[0-9a-f]{32}$')
    parameters: Job
    lifecycle: Literal['queued','active','completed','failed','cancelled','interrupted','retiring','retired']
    created_at: float
    updated_at: float
    attempts: list[str] = Field(default_factory=list)
    outcome: dict | None = None
    failure: dict | None = None
    revision: int = 0
