from typing import Any, Sequence
from datetime import timezone
from .exceptions import InvalidGlucoseValueError
from .glucose import GlucoseReading, RiskLevel


class GlycemiaAnalyzer:
    """Analizuje kolekcję pomiarów glikemii niezależnie od ich źródła (polimorfizm)."""

    def __init__(self, target_min: float = 70.0, target_max: float = 140.0) -> None:
        if target_min >= target_max:
            raise InvalidGlucoseValueError(
                "Dolny próg docelowy musi być mniejszy niż górny."
            )
        self._target_min = target_min
        self._target_max = target_max

    def calculate_average(self, readings: Sequence[GlucoseReading]) -> float:
        if not readings:
            return 0.0
        total = sum(r.value_mg_dl for r in readings)
        return round(total / len(readings), 1)

    def calculate_time_in_range(self, readings: Sequence[GlucoseReading]) -> float:
        if not readings:
            return 0.0
        in_range = 0
        for r in readings:
            if self._target_min <= r.value_mg_dl <= self._target_max:
                in_range += 1
        return round((in_range / len(readings)) * 100, 1)

    def count_risk_levels(self, readings: Sequence[GlucoseReading]) -> dict[str, int]:
        counts = {level.value: 0 for level in RiskLevel}
        for r in readings:
            counts[r.get_risk_level().value] += 1
        return counts

    def build_chart_series(self, readings: Sequence[GlucoseReading]) -> list[dict[str, Any]]:
        sorted_readings = sorted(
            readings,
            key=lambda r: (
                r.timestamp.astimezone(timezone.utc)
                if r.timestamp.tzinfo is not None
                else r.timestamp.replace(tzinfo=timezone.utc)
            ),
        )
        return [reading.to_chart_point() for reading in sorted_readings]