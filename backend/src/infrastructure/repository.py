from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.domain.glucose import (
    CGMReading,
    FingerstickReading,
    GlucoseReading,
    MeasurementContext,
    TrendArrow,
)
from src.infrastructure.models import GlucoseReadingModel


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class StoredReading:
    id: int
    reading: GlucoseReading


class GlucoseReadingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, reading: GlucoseReading) -> StoredReading:
        if isinstance(reading, FingerstickReading):
            row = GlucoseReadingModel(
                user_id=reading.user_id,
                source_type="fingerstick",
                value_mg_dl=reading.value_mg_dl,
                timestamp=_to_utc(reading.timestamp),
                context=reading.context.value,
            )
        elif isinstance(reading, CGMReading):
            row = GlucoseReadingModel(
                user_id=reading.user_id,
                source_type="cgm",
                value_mg_dl=reading.value_mg_dl,
                timestamp=_to_utc(reading.timestamp),
                trend=reading.trend.value,
                sensor_id=reading.sensor_id,
            )
        else:
            raise TypeError(f"Nieobsługiwany typ pomiaru: {type(reading).__name__}")

        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return StoredReading(id=row.id, reading=self._to_domain(row))

    def list_all(self) -> list[StoredReading]:
        stmt = select(GlucoseReadingModel).order_by(
            GlucoseReadingModel.timestamp.asc(),
            GlucoseReadingModel.id.asc(),
        )
        rows = self._session.scalars(stmt).all()
        return [StoredReading(id=row.id, reading=self._to_domain(row)) for row in rows]

    def list_domain_readings(self) -> list[GlucoseReading]:
        return [item.reading for item in self.list_all()]

    def get_by_id(self, reading_id: int) -> StoredReading | None:
        row = self._session.get(GlucoseReadingModel, reading_id)
        if row is None:
            return None
        return StoredReading(id=row.id, reading=self._to_domain(row))

    def delete(self, reading_id: int) -> bool:
        row = self._session.get(GlucoseReadingModel, reading_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.commit()
        return True

    def count(self) -> int:
        stmt = select(func.count()).select_from(GlucoseReadingModel)
        return self._session.scalar(stmt) or 0

    @staticmethod
    def _to_domain(row: GlucoseReadingModel) -> GlucoseReading:
        ts = _to_utc(row.timestamp)
        if row.source_type == "fingerstick":
            if row.context is None:
                raise ValueError(f"Rekord {row.id} (fingerstick) nie ma pola context.")
            return FingerstickReading(
                user_id=row.user_id,
                value_mg_dl=row.value_mg_dl,
                timestamp=ts,
                context=MeasurementContext(row.context),
            )
        if row.source_type == "cgm":
            if row.trend is None or row.sensor_id is None:
                raise ValueError(f"Rekord {row.id} (cgm) nie ma pola trend lub sensor_id.")
            return CGMReading(
                user_id=row.user_id,
                value_mg_dl=row.value_mg_dl,
                timestamp=ts,
                trend=TrendArrow(row.trend),
                sensor_id=row.sensor_id,
            )
        raise ValueError(f"Nieznany typ źródła pomiaru w bazie: {row.source_type}")