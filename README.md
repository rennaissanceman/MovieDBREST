# MovieDBREST

Projekt przedstawia prosty serwis REST API zbudowany z wykorzystaniem
frameworka **FastAPI**.

Aplikacja została przygotowana jako projekt laboratoryjny i demonstruje:
- podstawowe endpointy REST,
- integrację z zewnętrznym API,
- wykorzystanie lokalnej bazy danych SQLite.

---

## Wymagania

- Python 3.10 lub nowszy
- pip
- zależności wymienione w pliku `requirements.txt`

---

## Dostępne polecenia

W katalogu projektu możesz uruchomić:

### `fastapi dev main.py`  ✅ (zalecane)

Uruchamia aplikację w trybie developerskim FastAPI.

Po uruchomieniu aplikacja dostępna jest pod adresami:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs

Serwer automatycznie przeładowuje się po każdej zmianie w kodzie.

---

### `fastapi run main.py`

Uruchamia aplikację przy użyciu FastAPI bez trybu developerskiego
(brak automatycznego przeładowywania).

Tryb ten jest bliższy konfiguracji produkcyjnej.

Dostępne adresy:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs

---

### `uvicorn main:app --reload`

Uruchamia aplikację bezpośrednio przy użyciu **Uvicorn**
z włączonym automatycznym przeładowywaniem.

Jest to równoważna metoda uruchomienia, często stosowana poza CLI FastAPI.

Dostępne adresy:

- http://127.0.0.1:8000/
- http://127.0.0.1:8000/docs

---

## Testowanie API (Swagger + requests.http + seed)

### 1) Swagger UI (`/docs`)
Najprostszy sposób testowania endpointów to wbudowana dokumentacja Swagger:

- http://127.0.0.1:8000/docs

W Swagger możesz:
- podejrzeć wszystkie endpointy i schematy,
- wykonywać zapytania przez przycisk **Try it out**,
- sprawdzić kody odpowiedzi (np. `200`, `201`, `404`, `409`, `422`).

---

### 2) Plik `requests.http` (testy „klikane”)
W projekcie znajduje się plik `requests.http`, który zawiera gotowe zapytania HTTP
do ręcznego testowania API (bez konieczności klikania w Swagger).

- W **PyCharm Professional**: przy każdym zapytaniu pojawia się przycisk ▶ (Run request).
- W **VS Code**: można użyć rozszerzenia **REST Client**.

Plik został przygotowany tak, aby testy dało się uruchamiać w stałej kolejności.

---

### 3) Endpoint `POST /seed` – dane testowe (deterministyczne ID)
Aplikacja udostępnia endpoint:

- `POST /seed`

który:
- czyści tabele (`movie_actor_through`, `actor`, `movie`),
- resetuje liczniki ID (jeśli baza korzysta z `sqlite_sequence`),
- wstawia przykładowe rekordy filmów i aktorów,
- tworzy relacje many-to-many.

Dzięki temu można testować API na powtarzalnych danych i stałych ID (np. `1..3`),
co ułatwia uruchamianie `requests.http` bez ręcznego podmieniania identyfikatorów.

**Zalecany workflow testowania:**
1. uruchom serwer (`fastapi dev main.py`)
2. wykonaj `POST /seed` (Swagger lub `requests.http`)
3. uruchamiaj kolejne zapytania z `requests.http` (GET/PUT/relacje/negatywne)

---

### 4) Czyszczenie danych (bulk delete)
Dostępne są również endpointy czyszczące dane hurtowo:

- `DELETE /actors` – usuwa wszystkich aktorów (czyści też relacje),
- `DELETE /movies` – usuwa wszystkie filmy (czyści też relacje).

Użyteczne na koniec testów lub gdy chcesz zacząć od czystej bazy.

---

## Calculator i Reverse Geocoding (status)

W projekcie zaimplementowano również:
- endpointy kalkulatora (`/sum`, `/subtract`, `/multiply`),
- endpoint reverse geocoding (`/geocode`) oparty o API **Nominatim**.

Na obecnym etapie projektu powyższe endpointy są **zakomentowane / wyłączone**
w kodzie aplikacji w celu:
- poprawy czytelności projektu,
- skupienia się na części bazodanowej (filmy, aktorzy, relacje),
- zachowania przejrzystej struktury API.

Kod tych funkcjonalności pozostaje w pliku źródłowym
i może zostać ponownie włączony w dowolnym momencie.

---

## Reverse Geocoding (Nominatim)

Aplikacja udostępniała endpoint `/geocode`, który wykorzystywał publiczne
API **Nominatim (OpenStreetMap)** do zamiany współrzędnych geograficznych
na czytelny adres.

---

## Baza danych

Aplikacja korzysta z lokalnej bazy danych **SQLite**.

- plik bazy danych musi znajdować się w tym samym katalogu co `main.py`
- baza wykorzystywana jest do przechowywania danych o filmach i aktorach
- model danych obejmuje relacje typu many-to-many pomiędzy filmami i aktorami
