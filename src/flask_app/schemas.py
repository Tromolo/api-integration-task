from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
import re

from pydantic import BaseModel, EmailStr, Field, field_validator


class Actor(BaseModel):
    id: int
    firstName: str
    lastName: str

    streetName: str
    postCode: str
    cityName: str
    countryCode: str = Field(..., min_length=2, max_length=2)
    isPostBox: bool = False

    addressLine1: str
    country: str
    phoneNumber: str
    cellularPhoneNumber: str | None = None
    emailAddress: EmailStr
    dateOfBirth: str
    hasSecretAddress: bool = False
    isReservedAgainstSalesMaterial: bool = False

    @field_validator('dateOfBirth')
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', v):
            raise ValueError('Date must be in YYYY-MM-DD format')

        try:
            year, month, day = v.split('-')
            datetime(int(year), int(month), int(day))
        except ValueError:
            raise ValueError('Invalid date')

        return v

    model_config = {
        "exclude_none": True,
    }


class ProcessRequest(BaseModel):
    actors: List[Actor] = Field(..., min_length=1)


class ProcessResponse(BaseModel):
    status: str = Field(..., pattern="^(queued|failed)$")
    queue: str
    payload: Dict[str, Any]
    queued_at: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
