from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database import Base


class GlucoseReadingModel(Base):
    __tablename__ = "glucose_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    value_mg_dl: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    # Pole specyficzne dla FingerstickReading
    context: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # Pola specyficzne dla CGMReading
    trend: Mapped[str | None] = mapped_column(String(30), nullable=True)
    sensor_id: Mapped[str | None] = mapped_column(String(100), nullable=True)