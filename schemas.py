from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


SupportedLanguage = Literal["en", "te", "hi"]


class FarmerQueryCreate(BaseModel):

    # Crop name
    crop: str = Field(
        min_length=1,
        max_length=100
    )

    # Crop age in days
    crop_age: int = Field(
        gt=0,
        le=3650
    )

    # Farmer's problem description
    message: str = Field(
        min_length=2,
        max_length=2000
    )

    # Supported page languages: English, Telugu, Hindi
    language: SupportedLanguage = "en"

    # Optional uploaded crop image filename
    image_filename: Optional[str] = Field(
        default=None,
        max_length=255
    )


class FarmerQueryResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    crop: str
    crop_age: int
    message: str
    language: str
    response_language: Optional[str] = None
    detected_symptom: Optional[str] = None
    image_filename: Optional[str] = None
    created_at: Optional[datetime] = None
