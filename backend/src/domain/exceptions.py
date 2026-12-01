class DomainError(Exception):
    """Bazowy wyjątek dla wszystkich błędów logiki domenowej."""


class InvalidGlucoseValueError(DomainError):
    """Rzucany, gdy wartość glikemii wykracza poza fizjologiczny zakres."""


class InvalidTimestampError(DomainError):
    """Rzucany, gdy znacznik czasu pomiaru jest niepoprawny (np. w przyszłości)."""


class InvalidGlycemicIndexError(DomainError):
    """Rzucany, gdy indeks glikemiczny nie mieści się w przedziale 0–100."""


class UnsupportedDocumentError(DomainError):
    """Rzucany, gdy przesłany dokument do e-teczki nie jest poprawnym plikiem PDF."""