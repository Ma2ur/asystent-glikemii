from datetime import datetime, timedelta
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

from src.domain.analyzer import GlycemiaAnalyzer
from src.domain.exceptions import DomainError
from src.domain.glucose import (
    CGMReading,
    FingerstickReading,
    GlucoseReading,
    MeasurementContext,
    TrendArrow,
)

app = FastAPI(
    title="Asystent dla diabetyków i kontroli glikemii",
    version="0.1.0",
    description="API do monitorowania glikemii (pomiary punktowe i CGM) oraz analizy Time in Range.",
)

analyzer = GlycemiaAnalyzer(target_min=70.0, target_max=140.0)

# Przykładowe pomiary startowe w pamięci (do prezentacji v0.1.0)
base_time = datetime.now() - timedelta(hours=2)
readings_store: list[GlucoseReading] = [
    FingerstickReading(92.0, base_time, context=MeasurementContext.FASTING),
    CGMReading(134.0, base_time + timedelta(hours=1), trend=TrendArrow.RISING),
    CGMReading(118.0, base_time + timedelta(hours=1, minutes=30), trend=TrendArrow.STABLE),
]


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
        "version": "0.1.0",
        "docs": "Otwórz /docs w przeglądarce, aby przetestować API.",
    }


@app.post("/api/readings/fingerstick", status_code=201)
def add_fingerstick_reading(payload: FingerstickCreate) -> dict:
    ts = payload.timestamp or datetime.now()
    reading = FingerstickReading(
        value_mg_dl=payload.value_mg_dl,
        timestamp=ts,
        context=payload.context,
    )
    readings_store.append(reading)
    return reading.to_chart_point()


@app.post("/api/readings/cgm", status_code=201)
def add_cgm_reading(payload: CGMCreate) -> dict:
    ts = payload.timestamp or datetime.now()
    reading = CGMReading(
        value_mg_dl=payload.value_mg_dl,
        timestamp=ts,
        trend=payload.trend,
        sensor_id=payload.sensor_id,
    )
    readings_store.append(reading)
    return reading.to_chart_point()


@app.get("/api/analysis")
def get_glycemia_analysis() -> dict:
    return {
        "total_readings": len(readings_store),
        "average_mg_dl": analyzer.calculate_average(readings_store),
        "time_in_range_percent": analyzer.calculate_time_in_range(readings_store),
        "risk_breakdown": analyzer.count_risk_levels(readings_store),
        "chart_series": analyzer.build_chart_series(readings_store),
    }


if __name__ == "__main__":
    print("Uruchamianie Asystenta Glikemii v0.1.0...")
    print("Dokumentacja i panel testowy API: http://127.0.0.1:8000/docs")
    uvicorn.run(app, host="127.0.0.1", port=8000)