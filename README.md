# Uczelniany Asystent Sylabusów i Zasad Zaliczeń (RAG)

Projekt na laboratorium **Prompt Engineering**, temat 12: *Asystent analizy dokumentów typu RAG*
(poziom zaawansowany, ocena bazowa 5,0).

Asystent odpowiada na pytania studentów o zasady zaliczenia **wyłącznie na podstawie wgranych
sylabusów i regulaminów**, cytuje dokument źródłowy i odmawia odpowiedzi, gdy informacji w
dokumentach nie ma.

![Interfejs asystenta: pytanie, odpowiedź i rozwijane źródła](docs/img/ui.png)

*Interfejs Gradio (tryb „Z RAG”, prompt v1, Nemotron `:free`). Zrzut ilustruje UI i źródła, treść odpowiedzi nie jest wzorcowa.*

## Szybki start

Wymagania: Python 3.12, [`uv`](https://docs.astral.sh/uv/), ok. 2 GB na model embeddingów (pobiera się
przy pierwszym uruchomieniu) oraz klucz LLM (OpenRouter) albo lokalna Ollama.

```bash
# 1. Środowisko (jednorazowo)
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. Konfiguracja LLM (patrz niżej): skopiuj szablon i uzupełnij klucz
cp .env.example .env

# 3. Indeks (jednorazowo i po każdej zmianie danych): data/raw/ -> chunki -> data/chroma/
.venv/bin/python src/ingest.py

# 4. Aplikacja
.venv/bin/python src/app.py          # http://127.0.0.1:7860
```

Po ponownym ingeście zrestartuj UI. `data/chroma/` i `.env` są poza gitem.
Bez `data/raw/` ingest użyje syntetycznych kart z `data/sample/`.

## Podpięcie LLM

Kod używa klienta `openai` z dowolnym endpointem zgodnym z OpenAI API. Zmiana modelu lub dostawcy
to wyłącznie zmiana zmiennych w `.env`, bez ruszania kodu. Po zmianie `.env` zrestartuj aplikację.

### Wariant A: OpenRouter (domyślny, modele `:free`)

1. Załóż klucz: <https://openrouter.ai/settings/keys>. W ustawieniach prywatności konta wyłącz
   logowanie promptów.
2. W `.env`:

```ini
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_KEY=sk-or-...            # twój klucz, nie commituj
LLM_MODEL=nvidia/nemotron-3.5-super-vl:free
LLM_TEMPERATURE=0.2
LLM_SEED=42
```

Aktualną listę modeli `:free` weź z <https://openrouter.ai/api/v1/models>, bo zmienia się z dnia
na dzień. Limity: bez zakupionych kredytów ok. 50 zapytań dziennie na kluczu, a pula dostawcy bywa
wspólna i daje `429` (skrypt wsadowy ponawia). Szczegóły w [`docs/adr-001-stack.md`](docs/adr-001-stack.md).

### Wariant B: Ollama lokalnie (docelowo, Bielik)

```bash
ollama serve &                                          # jeśli nie działa jako usługa
ollama pull SpeakLeash/bielik-11b-v3.1-instruct:Q4_K_M
```

W `.env`:

```ini
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama               # dowolny niepusty ciąg, Ollama go nie sprawdza
LLM_MODEL=SpeakLeash/bielik-11b-v3.1-instruct:Q4_K_M
```

Do LLM trafia tylko pytanie i fragmenty z indeksu po anonimizacji (ingest usuwa nazwiska prowadzących).

### Inny dostawca zgodny z OpenAI

Wystarczą trzy zmienne: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.

### Najczęstsze problemy

| Objaw | Przyczyna i rozwiązanie |
|---|---|
| `Ustaw LLM_MODEL i LLM_API_KEY w pliku .env` | Brak `.env` albo pusty klucz/model. Skopiuj `.env.example`. |
| `Błąd: ... 429` | Limit puli `:free`. Odczekaj, zmień model w `.env` albo przejdź na Ollamę. |
| `Błąd: ... 404` / `model not found` | Model zniknął z listy `:free` (OpenRouter) albo nie jest pobrany (`ollama pull`). |
| `Connection refused` na `:11434` | Nie działa `ollama serve`. |
| Odpowiedzi o zły przedmiot / brak źródeł | Indeks pusty lub nieaktualny: uruchom `src/ingest.py` i zrestartuj UI. |
| Port 7860 zajęty | Poprzednia instancja nadal działa. Zatrzymaj ją albo ustaw `GRADIO_SERVER_PORT=7861`. |

## Komendy robocze

```bash
# Pytanie z linii poleceń (bez UI); --no-rag = tryb bez RAG
.venv/bin/python src/generate.py "Czy z Baz danych jest egzamin?" [--no-rag]

# Seria pytań w obu trybach (wyniki JSONL + CSV w experiments/results/)
.venv/bin/python src/run_eval.py --prompt v3                       # eval/questions.csv
.venv/bin/python src/run_eval.py --questions experiments/probe_real.csv --prompt v3

# Wersja promptu systemowego dla UI: PROMPT_VERSION w .env (prompts/v1.md, v2.md, v3.md)
```

Każde zapytanie jest dopisywane do `experiments/results/runs.jsonl` (model, ustawienia, źródła, commit).

> Status: **prototypowanie**. Stack zatwierdzony ([`docs/adr-001-stack.md`](docs/adr-001-stack.md)),
> prototyp v0 w `src/`, zbiór danych: 51 kart zajęć (Informatyka, I st., blok AI) pobranych
> skryptem `scripts/fetch_cards.py`. Podział zadań: [`docs/tasks.md`](docs/tasks.md).

## Cel

Pokazać różnicę między „nagim” LLM-em a modelem uziemionym w kontekście (RAG):

| | Bez RAG | Z RAG |
|---|---|---|
| Pytanie o próg obecności | Ogólnikowa „typowa” norma uczelni | Wartość z konkretnego sylabusa, z cytatem |
| Pytanie o przedmiot spoza bazy | Zgaduje na podstawie wiedzy ogólnej | Odmawia: informacji nie ma w dostarczonych dokumentach |
| Pytanie o szczegół, którego sylabus nie precyzuje | Dopowiada „akademickie” wymówki | Wskazuje brak danych i odsyła do prowadzącego |

## Zakres minimalny (wymóg zaliczeniowy)

1. Przetwarzanie dokumentów (PDF/DOCX sylabusów wybranego kierunku).
2. Fragmentacja (chunking), np. po nagłówkach.
3. Wyszukiwanie kontekstu.
4. Odpowiedzi ze wskazaniem źródeł i ograniczeniem halucynacji.
5. Porównanie odpowiedzi **bez RAG i z RAG**.
6. Min. 3 istotnie różne wersje kluczowego promptu, analiza nieudanych wyników, omówienie ryzyk
   (etyka, prawo, prywatność, bezpieczeństwo), informacja o modelach, ustawieniach i
   ograniczeniach odtwarzalności.

Szczegóły i kryteria oceny: [`docs/wymagania.md`](docs/wymagania.md).
Pełny opis pomysłu i decyzji: [`docs/projekt.md`](docs/projekt.md).

## Struktura repozytorium

```
.
├── README.md             ten plik
├── CLAUDE.md             instrukcje dla agenta (m.in. obowiązkowy dziennik promptów)
├── .claude/              wspólna konfiguracja Claude Code (bez współautorstwa w commitach)
│   └── skills/latex-engineer/   skill do pracy z LaTeX-em (dla całego zespołu)
├── docs/                 wymagania, opis projektu, decyzje (ADR), plan pracy
├── data/
│   ├── raw/              karty zajęć HTML z krk.prz.edu.pl (51 plików)
│   ├── sample/           syntetyczne karty do testu dymnego
│   ├── manifest.csv      opis zbioru: plik, kod mk, przedmiot, semestr, ECTS, URL, SHA-256
│   └── processed/        wynik ekstrakcji i chunkingu (poza gitem)
├── scripts/              fetch_cards.py: pobranie kart z publicznego planu studiów
├── src/                  kod aplikacji RAG (ingest, indeks, generowanie, UI Gradio)
├── prompts/              wersje promptów systemowych (v1, v2, v3 ...) jako pliki
├── eval/                 zestaw pytań testowych (z odpowiedzią i pułapki odmowy)
├── experiments/          logi uruchomień i wyniki porównań (bez RAG / z RAG)
└── raport/               raport końcowy w LaTeX
    ├── main.tex
    ├── preamble.tex
    ├── sections/         rozdziały raportu + dziennik promptów (prompty-oliwier.tex, prompty-ignacy.tex)
    ├── figures/
    └── bib/
```

## Raport (LaTeX)

```bash
cd raport
latexmk -pdf -outdir=build main.tex     # PDF w raport/build/main.pdf
latexmk -C -outdir=build                # sprzątanie
```

Wymaga TeX Live z pakietami `babel-polish`, `listings`, `booktabs`, `biblatex`.
Pliki `.tex` powstają według skilla `latex-engineer` (`.claude/skills/latex-engineer/`), który
Claude Code ładuje automatycznie po sklonowaniu repo.
Dziennik promptów użytych z modelem (z modelem i effortem) prowadzimy na bieżąco, każda osoba
w swoim pliku: [`prompty-oliwier.tex`](raport/sections/prompty-oliwier.tex) i
[`prompty-ignacy.tex`](raport/sections/prompty-ignacy.tex); zasady w [`CLAUDE.md`](CLAUDE.md).

## Plan pracy

Zgodny z przebiegiem zajęć: start, planowanie, prototypowanie, iteracja, finalizacja, zaliczenie.
Rozpisany w [`docs/plan.md`](docs/plan.md).

## Użycie GenAI

Projekt powstaje z udziałem modeli generatywnych. Zgodnie z zasadami przedmiotu dokumentujemy
prompty, iteracje, modele i ustawienia (`raport/sections/prompty-*.tex`), a treści wygenerowane lub
istotnie przekształcone przez AI oznaczamy w raporcie. Wyniki weryfikuje zespół.

## Licencja

Do ustalenia (dane źródłowe: sylabusy uczelni, sprawdzić warunki użycia przed publikacją).
