# Asystent dla diabetyków i kontroli glikemii

Aplikacja webowa do monitorowania poziomu cukru (pomiary punktowe oraz ciągłe CGM) wraz z wizualizacją na wykresach czasowych, e-teczką na wyniki badań (PDF), bazą wiedzy o łączeniu produktów oraz modułem rekomendacji posiłków opartym na indeksie glikemicznym.

## Funkcjonalności (v0.1.0)
* Rejestracja pomiarów punktowych z glukometru (`FingerstickReading`) z uwzględnieniem kontekstu posiłkowego (na czczo, przed posiłkiem, po posiłku, przed snem).
* Rejestracja pomiarów ciągłych z sensora (`CGMReading`) z uwzględnieniem trendu zmiany glikemii.
* Walidacja fizjologicznej poprawności danych medycznych oraz znaczników czasu.
* Polimorficzna analiza glikemii (`GlycemiaAnalyzer`): wyliczanie średniej, wskaźnika *Time in Range* (%), zliczanie poziomów ryzyka oraz generowanie serii czasowej pod wykres.
* Interaktywne REST API (FastAPI + Swagger UI pod `/docs`).

### Nowości (v0.2.0 — trwałość danych)
- Trwałe przechowywanie pomiarów punktowych i CGM w bazie **SQLite** z użyciem **SQLAlchemy** (`backend/data/glycemia.db`, automatyczne tworzenie ścieżki obok pliku `.exe` przy uruchomieniu przez PyInstaller).
- Oddzielenie logiki domenowej od warstwy bazy danych przez wzorzec **Repozytorium** (`GlucoseReadingRepository`).
- Automatyczne inicjalizowanie tabeli i przykładowych danych startowych przy pierwszym uruchomieniu (`lifespan`).
- Nowe endpointy: `GET /api/readings` (lista wszystkich pomiarów z bazy wraz z `id`) oraz `DELETE /api/readings/{reading_id}` (usuwanie pomiaru).

## Instrukcja budowania, uruchomienia i testów
**Docelowa platforma paczki wydania:** Windows 10 / 11 (64-bit).

### 1. Uruchomienie z gotowej paczki wydania (GitHub Releases)
1. Pobierz archiwum `asystent-glikemii-v0.1.0-win64.zip` z zakładki **Releases** i rozpakuj je.
2. Uruchom plik `asystent-glikemii.exe` (klikając dwukrotnie lub z terminala).
3. Otwórz w przeglądarce adres `http://127.0.0.1:8000/docs`, aby korzystać z aplikacji.

### 2. Uruchomienie ze źródeł (deweloperskie)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.main
```

## Uruchomienie testów jednostkowych
```powershell
cd backend
python -m pytest -v
```

## Samodzielne zbudowanie paczki wykonywalnej
```powershell
cd backend
pip install pyinstaller
pyinstaller --onefile --name "asystent-glikemii" --paths . --collect-submodules uvicorn src/main.py
```

## Diagram klas
```mermaid
classDiagram
    class DomainError {
        <<Exception>>
    }
    class InvalidGlucoseValueError
    class InvalidTimestampError
    class InvalidGlycemicIndexError
    class UnsupportedDocumentError

    DomainError <|-- InvalidGlucoseValueError
    DomainError <|-- InvalidTimestampError
    DomainError <|-- InvalidGlycemicIndexError
    DomainError <|-- UnsupportedDocumentError

    class GlucoseReading {
        <<abstract>>
        -_user_id: str
        -_value_mg_dl: float
        -_timestamp: datetime
        +value_mg_dl: float
        +timestamp: datetime
        +get_risk_level()* RiskLevel
        +get_source_type()* str
        +to_chart_point() dict
    }

    class FingerstickReading {
        -_context: MeasurementContext
        +context: MeasurementContext
        +get_risk_level() RiskLevel
        +get_source_type() str
    }

    class CGMReading {
        -_trend: TrendArrow
        -_sensor_id: str
        +trend: TrendArrow
        +sensor_id: str
        +get_risk_level() RiskLevel
        +get_source_type() str
    }

    class GlycemiaAnalyzer {
        -_target_min: float
        -_target_max: float
        +calculate_average(readings) float
        +calculate_time_in_range(readings) float
        +count_risk_levels(readings) dict
        +build_chart_series(readings) list
    }

    GlucoseReading <|-- FingerstickReading
    GlucoseReading <|-- CGMReading
    GlycemiaAnalyzer ..> GlucoseReading : analizuje polimorficznie
    GlucoseReading ..> InvalidGlucoseValueError : rzuca
    GlucoseReading ..> InvalidTimestampError : rzuca
```

## Mapa koncepcji obiektowych
| Koncepcja | Klasy i pliki | Uzasadnienie |
| :--- | :--- | :--- |
| Hermetyzacja | GlucoseReading (backend/src/domain/glucose.py) | Stan pomiaru (_value_mg_dl, _timestamp) jest chroniony konwencją pól prywatnych i modyfikowany wyłącznie przez settery @property, które wymuszają zakres fizjologiczny (20–600 mg/dL) i odrzucają daty z przyszłości. |
| Abstrakcja  | GlucoseReading (backend/src/domain/glucose.py) | Klasa bazowa dziedzicząca po ABC definiuje wspólny kontrakt każdego odczytu cukru oraz wymusza na klasach potomnych implementację metod get_risk_level() i get_source_type().|
|Dziedziczenie| FingerstickReading, CGMReading po GlucoseReading (backend/src/domain/glucose.py) | Dwie wyspecjalizowane klasy pochodne rozszerzają bazowy pomiar o własne atrybuty i reguły kliniczne (glukometr rozróżnia pomiar na czczo i po posiłku, a CGM uwzględnia strzałkę trendu przy ocenie ryzyka hipoglikemii). |
|Polimorfizm| GlycemiaAnalyzer (backend/src/domain/analyzer.py) | Metody count_risk_levels() oraz build_chart_series() operują na wspólnej sekwencji obiektów typu bazowego GlucoseReading, wywołując wirtualne metody bez sprawdzania konkretnego typu urządzenia. |
|Obsługa błędów| DomainError, InvalidGlucoseValueError, InvalidTimestampError (backend/src/domain/exceptions.py) | Spójna hierarchia własnych wyjątków domenowych sygnalizuje naruszenie reguł medycznych w warstwie logiki i jest mapowana na odpowiedzi HTTP 422 w warstwie API (backend/src/main.py). |
| Wzorzec Repozytorium i separacja warstw | `GlucoseReadingRepository`, `GlucoseReadingModel` (`backend/src/infrastructure/`) | Logika domenowa (`src/domain/`) nie zależy od bazy danych. Repozytorium mapuje obiekty `FingerstickReading` / `CGMReading` na tabelę SQLite i z powrotem, ukrywając szczegóły SQLAlchemy przed API i analizatorem. |

## Rejestr użycia LLM
| Plik / fragment | Narzędzie | Do czego użyto i jak zweryfikowano |
| :--- | :--- | :--- |
| `.gitignore`, struktura katalogów | Gemini | Wygenerowano reguły ignorowania plików dla Pythona i Node.js oraz układ folderów projektu; zweryfikowano lokalnie poleceniem `git status`. |
| `backend/requirements.txt` | Gemini | Doradztwo w doborze stosu technologicznego i bibliotek backendowych (FastAPI, SQLAlchemy, pypdf, pytest, httpx) oraz komend inicjalizacji; środowisko zainstalowano i zweryfikowano lokalnie. |
| `frontend/` (konfiguracja początkowa) | Gemini | Podpowiedź komend inicjalizacji szablonu Vite (React + TypeScript) oraz doboru bibliotek (`recharts`, `lucide-react`); projekt utworzono i zweryfikowano lokalnie. |
| `README.md` | Gemini | Wygenerowano szablon dokumentacji zgodny z wymaganiami oraz strukturę tabeli rejestru użycia LLM; zweryfikowano i uzupełniono ręcznie. |
| `backend/src/domain/exceptions.py` | Gemini | Doradztwo przy projektowaniu hierarchii własnych wyjątków domenowych (`DomainError` i wyjątki walidacyjne); kod napisany samodzielnie z regularną weryfikacją w modelu. |
| `backend/src/domain/glucose.py` | Gemini | Omówienie struktury klasy abstrakcyjnej `GlucoseReading`, hermetyzacji (`@property`) oraz klas pochodnych (`FingerstickReading`, `CGMReading`); kod napisany samodzielnie z regularną weryfikacją w modelu. |
| `backend/src/domain/analyzer.py` | Gemini | Omówienie architektury klasy `GlycemiaAnalyzer` realizującej polimorfizm oraz obsługi przypadków brzegowych (pusta lista pomiarów); kod napisany samodzielnie. |
| `backend/tests/test_domain.py`, `backend/src/domain/glucose.py` | Gemini | Wygenerowano szkielet testów jednostkowych (`pytest`) oraz zdiagnozowano błąd dekoratora `@abstractmethod` przy metodzie `to_chart_point()`; testy uzupełniono, uruchomiono i zweryfikowano lokalnie (`17 passed`). |
|`backend/src/main.py`| Gemini | Wygenerowano punkt startowy aplikacji FastAPI spinający warstwę domenową z API oraz obsługą wyjątków; zweryfikowano lokalnie i w pipeline CI. | 
| `.github/workflows/ci.yml`, `.github/workflows/release.yml` | Gemini | Wygenerowano konfigurację GitHub Actions do automatycznego uruchamiania testów na main oraz budowania paczki .zip z .exe na tagach wydania; zweryfikowano w zakładce Actions. | 
| `backend/src/infrastructure/database.py`, `models.py`, `repository.py` | Gemini | Częściowo wygenerowano konfigurację SQLAlchemy/SQLite (z obsługą ścieżki dla PyInstallera), model ORM oraz repozytorium mapujące obiekty domenowe na bazę danych; zweryfikowano i przetestowano lokalnie. |
| `backend/src/main.py` (integracja SQLite) | Gemini | Podłączono `lifespan`, `Depends(get_db)`, endpointy `GET /api/readings` i `DELETE /api/readings/{reading_id}`. Zweryfikowano lokalnie.|