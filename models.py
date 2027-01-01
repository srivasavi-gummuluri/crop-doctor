from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func

from backend.database import Base


class FarmerQuery(Base):

    __tablename__ = "farmer_queries"

    # Unique ID for every query
    id = Column(Integer, primary_key=True, index=True)

    # Crop details
    crop = Column(String(100), nullable=False)
    crop_age = Column(Integer, nullable=False)

    # Farmer's problem
    message = Column(Text, nullable=False)

    # Selected page language (en / te / hi)
    language = Column(String(10), default="en")

    # Detected language used in the response (en / te / hi)
    response_language = Column(String(10), nullable=True)

    # Primary symptom detected by the 4-layer pipeline
    detected_symptom = Column(String(100), nullable=True)

    # Optional uploaded crop image filename
    image_filename = Column(String(255), nullable=True)

    # Query creation time
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
