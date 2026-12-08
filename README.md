# Asystent dla diabetyków i kontroli glikemii

Aplikacja webowa do monitorowania poziomu cukru (pomiary punktowe oraz ciągłe CGM) wraz z wizualizacją na wykresach czasowych, e-teczką na wyniki badań (PDF), bazą wiedzy o łączeniu produktów oraz modułem rekomendacji posiłków opartym na indeksie glikemicznym.

## Funkcjonalności
* Rejestracja i podgląd pomiarów glikemii (punktowych oraz ciągłych CGM) na wykresach czasowych.
* E-teczka do przechowywania i przeglądania wyników badań w formacie PDF.
* Baza wiedzy o łączeniu produktów wpływających na odpowiedź glikemiczną.
* Moduł rekomendacji posiłków oparty na indeksie (IG) i ładunku glikemicznym (ŁG).

## Instrukcja budowania, uruchomienia i testów
*(Do uzupełnienia)

## Diagram klas
*(Do uzupełnienia)

## Mapa koncepcji obiektowych
| Koncepcja | Klasy i pliki | Uzasadnienie |
| :--- | :--- | :--- |
| *(Do uzupełnienia)* | | |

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
