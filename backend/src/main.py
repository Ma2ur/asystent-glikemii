from datetime import datetime, timedelta,timezone
from fastapi import FastAPI, Request, HTTPException, Response, status, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
from src.domain.analyzer import GlycemiaAnalyzer
from src.domain.exceptions import DomainError
from src.domain.glucose import (
    CGMReading,
    FingerstickReading,
    GlucoseReading,
    MeasurementContext,
    TrendArrow,
)
from src.infrastructure.database import SessionLocal, get_db, init_db
from src.infrastructure.repository import GlucoseReadingRepository, StoredReading
analyzer = GlycemiaAnalyzer(target_min=70.0, target_max=140.0)
def _seed_if_empty() -> None:
    with SessionLocal() as session:
        repo = GlucoseReadingRepository(session)
        if repo.count() > 0:
            return
        now = datetime.now(timezone.utc)
        repo.add(
            FingerstickReading(
                value_mg_dl=92.0,
                timestamp=now - timedelta(hours=2),
                context=MeasurementContext.FASTING,
            )
        )
        repo.add(
            CGMReading(
                value_mg_dl=134.0,
                timestamp=now - timedelta(hours=1),
                trend=TrendArrow.RISING,
                sensor_id="cgm-demo-1",
            )
        )
        repo.add(
            CGMReading(
                value_mg_dl=118.0,
                timestamp=now - timedelta(minutes=30),
                trend=TrendArrow.STABLE,
                sensor_id="cgm-demo-1",
            )
        )


def _serialize_stored(item: StoredReading) -> dict:
    r = item.reading
    base = {
        "id": item.id,
        "source_type": r.get_source_type(),
        "value_mg_dl": r.value_mg_dl,
        "timestamp": r.timestamp.isoformat(),
        "risk": r.get_risk_level().value,
    }
    if isinstance(r, FingerstickReading):
        base["context"] = r.context.value
    elif isinstance(r, CGMReading):
        base["trend"] = r.trend.value
        base["sensor_id"] = r.sensor_id
    return base


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    _seed_if_empty()
    yield

app = FastAPI(title="Asystent Glikemii", version="0.2.0", lifespan=lifespan)

@app.exception_handler(DomainError)
async def domain_exception_handler(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


class FingerstickCreate(BaseModel):
    value_mg_dl: float
    timestamp: datetime | None = None
    context: MeasurementContext = MeasurementContext.FASTING


class CGMCreate(BaseModel):
    value_mg_dl: float
    timestamp: datetime | None = None
    trend: TrendArrow = TrendArrow.STABLE
    sensor_id: str = "cgm-1"


@app.get("/")
def root() -> dict[str, str]:
    return {
        "status": "ok",
        "version": "0.2.0",
        "docs": "Otwórz /docs w przeglądarce, aby przetestować API.",
    }


@app.post("/api/readings/fingerstick", status_code=201)
def add_fingerstick_reading(payload: FingerstickCreate,
                            db: Session = Depends(get_db),) -> dict:
    ts = payload.timestamp or datetime.now(timezone.utc)
    reading = FingerstickReading(
        value_mg_dl=payload.value_mg_dl,
        timestamp=ts,
        context=payload.context,
    )
    stored = GlucoseReadingRepository(db).add(reading)
    return _serialize_stored(stored)


@app.post("/api/readings/cgm", status_code=201)
def add_cgm_reading(payload: CGMCreate,
                    db: Session = Depends(get_db),) -> dict:
    ts = payload.timestamp or datetime.now(timezone.utc)
    reading = CGMReading(
        value_mg_dl=payload.value_mg_dl,
        timestamp=ts,
        trend=payload.trend,
        sensor_id=payload.sensor_id,
    )
    stored = GlucoseReadingRepository(db).add(reading)
    return _serialize_stored(stored)

@app.get("/api/readings")
def list_readings(db: Session = Depends(get_db)) -> list[dict]:
    repo = GlucoseReadingRepository(db)
    return [_serialize_stored(item) for item in repo.list_all()]


@app.delete("/api/readings/{reading_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reading(reading_id: int, db: Session = Depends(get_db)) -> Response:
    repo = GlucoseReadingRepository(db)
    if not repo.delete(reading_id):
        raise HTTPException(status_code=404, detail="Nie znaleziono pomiaru.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.get("/api/analysis")
def get_glycemia_analysis(db: Session = Depends(get_db)) -> dict:
    readings = GlucoseReadingRepository(db).list_domain_readings()
    return {
        "total_readings": len(readings),
        "average_mg_dl": analyzer.calculate_average(readings),
        "time_in_range_percent": analyzer.calculate_time_in_range(readings),
        "risk_breakdown": analyzer.count_risk_levels(readings),
        "chart_series": analyzer.build_chart_series(readings),
    }

if __name__ == "__main__":
    print("Uruchamianie Asystenta Glikemii v0.2.0...")
    print("Dokumentacja i panel testowy API: http://127.0.0.1:8000/docs")
    uvicorn.run(app, host="127.0.0.1", port=8000)