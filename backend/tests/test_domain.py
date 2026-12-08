from datetime import datetime, timedelta
import pytest

from src.domain.analyzer import GlycemiaAnalyzer
from src.domain.exceptions import InvalidGlucoseValueError, InvalidTimestampError
from src.domain.glucose import (
    CGMReading,
    FingerstickReading,
    GlucoseReading,
    MeasurementContext,
    RiskLevel,
    TrendArrow,
)


def test_cannot_instantiate_abstract_glucose_reading() -> None:
    with pytest.raises(TypeError):
        GlucoseReading(100.0, datetime.now())  # type: ignore[abstract]


@pytest.mark.parametrize("valid_value", [20.0, 95.5, 600.0])
def test_fingerstick_accepts_valid_physiological_values(valid_value: float) -> None:
    reading = FingerstickReading(valid_value, datetime.now())
    assert reading.value_mg_dl == valid_value


@pytest.mark.parametrize("invalid_value", [19.9, 600.1, -10.0, 0.0, True, "120"])
def test_glucose_reading_rejects_invalid_values(invalid_value: object) -> None:
    with pytest.raises(InvalidGlucoseValueError):
        FingerstickReading(invalid_value, datetime.now())  # type: ignore[arg-type]


def test_setter_validates_value_modification() -> None:
    reading = FingerstickReading(100.0, datetime.now())
    with pytest.raises(InvalidGlucoseValueError):
        reading.value_mg_dl = 750.0


def test_future_timestamp_raises_error() -> None:
    future_time = datetime.now() + timedelta(hours=1)
    with pytest.raises(InvalidTimestampError):
        CGMReading(110.0, future_time)

def test_fingerstick_risk_depends_on_meal_context() -> None:
    now = datetime.now()
    fasting = FingerstickReading(115.0, now, context=MeasurementContext.FASTING)
    after_meal = FingerstickReading(115.0, now, context=MeasurementContext.AFTER_MEAL)

    # Ten sam wynik 115 mg/dL na czczo jest podwyższony, ale po posiłku mieści się w normie
    assert fasting.get_risk_level() == RiskLevel.ELEVATED
    assert after_meal.get_risk_level() == RiskLevel.NORMAL

def test_cgm_risk_considers_falling_fast_trend() -> None:
    now = datetime.now()
    stable_cgm = CGMReading(80.0, now, trend=TrendArrow.STABLE)
    falling_cgm = CGMReading(80.0, now, trend=TrendArrow.FALLING_FAST)

    # Przy 80 mg/dL i gwałtownym spadku CGM ostrzega przed hipoglikemią
    assert stable_cgm.get_risk_level() == RiskLevel.NORMAL
    assert falling_cgm.get_risk_level() == RiskLevel.HYPOGLYCEMIA

def test_analyzer_handles_empty_readings_list() -> None:
    analyzer = GlycemiaAnalyzer()

    assert analyzer.calculate_average([]) == 0.0
    assert analyzer.calculate_time_in_range([]) == 0.0
    assert analyzer.build_chart_series([]) == []
    assert analyzer.count_risk_levels([]) == {
        "hypoglycemia": 0,
        "normal": 0,
        "elevated": 0,
        "hyperglycemia": 0,
    }


def test_analyzer_rejects_invalid_target_range() -> None:
    with pytest.raises(InvalidGlucoseValueError):
        GlycemiaAnalyzer(target_min=150.0, target_max=100.0)


def test_analyzer_polymorphism_on_mixed_readings() -> None:
    base_time = datetime(2026, 5, 10, 8, 0)
    # Celowo podajemy pomiary w niechronologicznej kolejności, żeby przetestować sortowanie
    readings = [
        CGMReading(160.0, base_time + timedelta(minutes=30), trend=TrendArrow.RISING),
        FingerstickReading(90.0, base_time, context=MeasurementContext.FASTING),
        CGMReading(65.0, base_time + timedelta(hours=1), trend=TrendArrow.FALLING),
    ]

    analyzer = GlycemiaAnalyzer(target_min=70.0, target_max=140.0)

    # Średnia z (160 + 90 + 65) / 3 = 105.0
    assert analyzer.calculate_average(readings) == 105.0
    # Tylko 1 z 3 pomiarów (90.0) mieści się w 70-140 -> 33.3%
    assert analyzer.calculate_time_in_range(readings) == 33.3

    counts = analyzer.count_risk_levels(readings)
    assert counts["normal"] == 1
    assert counts["elevated"] == 1
    assert counts["hypoglycemia"] == 1
    assert counts["hyperglycemia"] == 0

    chart = analyzer.build_chart_series(readings)
    assert len(chart) == 3
    assert chart[0]["value_mg_dl"] == 90.0
    assert chart[0]["source"] == "fingerstick"
    assert chart[1]["value_mg_dl"] == 160.0
    assert chart[1]["source"] == "cgm"
    assert chart[2]["value_mg_dl"] == 65.0