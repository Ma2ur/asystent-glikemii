from enum import Enum
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any
from .exceptions import InvalidGlucoseValueError, InvalidTimestampError

class RiskLevel(str, Enum):
    HYPOGLYCEMIA = "hypoglycemia"
    NORMAL = "normal"
    ELEVATED = "elevated"
    HYPERGLYCEMIA = "hyperglycemia"
    
class MeasurmentContext(str,Enum):
    FASTING = "fasting"
    BEFORE_MEAL = "before_meal"
    AFTER_MEAL = "after_meal"
    BEDTIME = "bedtime"

class TrendArrow(str, Enum):
    FALLING_FAST = "falling_fast"
    FALLING = "falling"
    STABLE = "stable"
    RISING = "rising"
    RISING_FAST = "rising_fast"

class GlucoseReading(ABC):
    """Abstrakcyjna klasa bazowa reprezentująca pojedynczy pomiar glikemii."""
    MIN_PHYSIOLOGICAL_VALUE = 20.0
    MAX_PHYSIOLOGICAL_VALUE = 600.0

    def __init__(self, value_mg_dl: float,timestamp: datetime,user_id:str="default")->None:
        self._user_id=user_id
        self.value_mg_dl=value_mg_dl
        self.timestamp=timestamp
        
    @property
    def user_id(self) -> str:
        return self._user_id
    
    @property
    def value_mg_dl(self)->float:
        return self._value_mg_dl
    
    @value_mg_dl.setter
    def value_mg_dl(self,value:float)->None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise InvalidGlucoseValueError("Wartość glikemii musi być liczbą.")
        if not (self.MIN_PHYSIOLOGICAL_VALUE <= value <= self.MAX_PHYSIOLOGICAL_VALUE):
            raise InvalidGlucoseValueError(f"Wartość glikemii {value} mg/dL jest poza zakresem fizjologicznym "
                f"({self.MIN_PHYSIOLOGICAL_VALUE}–{self.MAX_PHYSIOLOGICAL_VALUE} mg/dL).")
        self._value_mg_dl = float(value)

    @property
    def timestamp(self)->datetime:
        return self._timestamp

    @timestamp.setter
    def timestamp(self,value:datetime)->None:
        if not isinstance(value,datetime):
            raise InvalidTimestampError("Znacznik czasu musi być obiektem datetime.")
        now = datetime.now(timezone.utc) if value.tzinfo else datetime.now()
        if value > now:
            raise InvalidTimestampError("Data pomiaru nie może być z przyszłości.")
        self._timestamp = value
    @abstractmethod
    def get_risk_level(self)->RiskLevel:
        """Zwraca poziom ryzyka dla danego pomiaru."""

    @abstractmethod
    def get_source_type(self)->str:
        """Zwraca typ źródła pomiaru (np. 'fingerstick' lub 'cgm')."""

    @abstractmethod
    def to_chart_point(self)->dict[str,Any]:
        """Ujednolicony punkt danych do wizualizacji na wykresie czasowym."""
        return {
            "timestamp": self._timestamp.isoformat(),
            "value_mg_dl": self._value_mg_dl,
            "source": self.get_source_type(),
            "risk": self.get_risk_level().value,
        }

class FingerstickReading(GlucoseReading):
    """Pomiar punktowy z glukometru (z kontekstem posiłkowym)."""
    def __init__(self, value_mg_dl:float, timestamp:datetime,context:MeasurmentContext=MeasurmentContext.FASTING,
                 user_id: str="default")->None:
        super().__init__(value_mg_dl,timestamp,user_id)
        self._context=context
    @property
    def context(self)->MeasurmentContext:
        return self._context
    def get_source_type(self)->str:
        return "fingerstick"
    def get_risk_level(self)->RiskLevel:
        if self._value_mg_dl<70:
            return RiskLevel.HYPOGLYCEMIA
        normal_upper=140 if self._context==MeasurmentContext.AFTER_MEAL else 99
        if self._value_mg_dl<=normal_upper:
            return RiskLevel.NORMAL
        if self._value_mg_dl<=180:
            return RiskLevel.ELEVATED
        return RiskLevel.HYPERGLYCEMIA

class CGMReading(GlucoseReading):
    """Pomiar ciągły z sensora CGM (zawiera informację o trendzie)."""
    def __init__(self, value_mg_dl:float, timestamp:datetime, trend:TrendArrow=TrendArrow.STABLE,
                 sensor_id:str="cgm-1",user_id = "default")->None:
        super().__init__(value_mg_dl, timestamp, user_id)
        self._trend=trend
        self._sensor_id=sensor_id
    @property
    def trend(self)->TrendArrow:
        return self._trend
    @property
    def sensor_id(self)->str:
        return self._sensor_id
    def get_source_type(self)->str:
        return "cgm"
    def get_risk_level(self)->RiskLevel:
        if self._value_mg_dl<70 or(self._value_mg_dl<85 and self._trend==TrendArrow.FALLING_FAST):
            return RiskLevel.HYPOGLYCEMIA
        if self._value_mg_dl<=140:
            return RiskLevel.NORMAL
        if self._value_mg_dl<=180:
            return RiskLevel.ELEVATED
        return RiskLevel.HYPERGLYCEMIA

