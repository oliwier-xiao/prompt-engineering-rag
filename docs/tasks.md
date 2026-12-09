# Tablica zadań

Przed pracą sprawdź ten plik i trzymaj się zakresu przypisanego właścicielowi. Zmiany w plikach
wspólnych tylko przez pull request do `main`.

## Zakresy i gałęzie

| Właściciel | Gałąź | Pliki (wyłączny zapis) |
|---|---|---|
| [Oliwier] | `Oliwier-UI` | `src/**`, `prompts/**`, `requirements.txt`, `.env.example`, `experiments/**` |
| [Ignacy] | `Ignacy-data` | `data/raw/**`, `data/manifest.csv`, `scripts/**`, `eval/**` |
| wspólne (PR) | `main` | `docs/**`, `CLAUDE.md`, `README.md`, `raport/**` |

## Flow pracy

1. Praca na swojej gałęzi (`Oliwier-UI` / `Ignacy-data`), przed startem
   `git pull --rebase origin main`.
2. Dziennik promptów: każda osoba pisze tylko we własnym pliku,
   `raport/sections/prompty-oliwier.tex` (wpisy O1, O2, ...) albo
   `raport/sections/prompty-ignacy.tex` (wpisy I1, I2, ...). Wspólny `prompty.tex` tylko je dołącza.
3. Status zadania w tej tablicy zmienia właściciel w tym samym PR, który zamyka zadanie.
4. PR do `main` = mały zakres; przed scaleniem kompilacja raportu
   (`cd raport && latexmk -pdf -outdir=build main.tex`) i ingest na `data/sample/`.
5. Bezpośrednio na `main` tylko zmiany organizacyjne uzgodnione przez obie osoby.

## Zadania

Statusy: `todo`, `w toku`, `gotowe`, `zablokowane`.

| ID | Właściciel | Zadanie | Pliki | Status |
|---|---|---|---|---|
| T-01 | [Oliwier] | Prototyp v0: ingest, chunking, indeks Chroma, tryby bez RAG / z RAG, UI Gradio | `src/**`, `requirements.txt`, `.env.example` | gotowe; LLM sprawdzony 2026-11-25 na `nvidia/nemotron-3.5-super-vl:free` (Gemma `:free`: 429 ze wspólnej puli Google) |
| T-02 | [Oliwier] | Prompt v1 (bazowy) | `prompts/v1.md` | gotowe |
| T-03 | [Ignacy] | Pobranie 51 kart zajęć bloku AI zgodnie z kontraktem niżej, `data/manifest.csv` | `data/raw/**`, `data/manifest.csv`, `scripts/fetch_cards.py` | gotowe (2026-11-25: 51 kart, 0 błędów) |
| T-04 | [Ignacy] | Kontrola danych osobowych: ingest na pełnym zbiorze, ręczny przegląd 5 losowych kart w indeksie | raport w PR | gotowe (2026-12-09, indeks bez sekcji publikacji, 821 chunków: e-mail/telefon 0, URL prywatnych stron 8 -> T-18; autorzy literatury zostają; opis w `raport/sections/05-analiza-bledow.tex`) |
| T-05 | [Ignacy] | Zestaw `eval/questions.csv`: min. po 5 pytań w każdej z 5 kategorii z `eval/README.md` | `eval/**` | gotowe (51 pytań, 12 kategorii; Q32-Q51 pod T-17: podobne nazwy, odmiana, E/Z, tabele, pytania zbiorcze) |
| T-06 | [Oliwier] | Przejście na Ollama: Bielik 11B (zapas 4.5B), aktualizacja `.env.example` i ADR | `.env.example`, `docs/adr-001-stack.md` (PR) | todo |
| T-07 | [Oliwier] | Skrypt wsadowy: pytania z `eval/` w obu trybach, wyniki do `experiments/results/` | `src/**`, `experiments/**` | gotowe (`src/run_eval.py`) |
| T-08 | [Oliwier] | Prompty v2 i v3 z opisem zmian | `prompts/v2.md`, `prompts/v3.md` | gotowe; porównanie w `experiments/results/2026-12-09_v2-vs-v3_probe_real_ocena.md`, wnioski do v4 |
| T-09 | [Ignacy] | Ręczna ocena wyników (skala: poprawna / halucynacja / niepotrzebna odmowa + zgodność cytatu) | `eval/**` | w toku: v3 na `eval/questions.csv`, qwen2.5:14b lokalnie (Ollama), ocena w `experiments/results/2026-12-09_v3_questions_qwen2-5-14b_ocena.md`; Z RAG 42/51 poprawnych, Bez RAG 13 halucynacji; do weryfikacji zespołu i powtórzenia po T-17/T-18 |
| T-10 | [Ignacy] | Lokalny LLM-as-judge po T-06, porównanie z oceną ręczną | `eval/**` | todo |
| T-11 | [Oliwier] | Raport: architektura, strategia promptowania, techniki | `raport/sections/**` (PR) | todo |
| T-12 | [Ignacy] | Raport: dane, ewaluacja, analiza porażek | `raport/sections/**` (PR) | todo |
| T-13 | wspólne | Raport: zagrożenia, wnioski, podział pracy; prezentacja z demo | `raport/sections/**` (PR) | todo |
| T-14 | [Oliwier] | UI: panel źródeł domyślnie zwinięty, czytelny komunikat przy 429, wyższe okno czatu | `src/app.py` | todo |
| T-15 | [Oliwier] | Pytania agregujące (np. ,,który przedmiot ma najwięcej godzin''): top_k=5 nie obejmie 51 kart; metadane ECTS/godzin z ingestu albo opis jako ograniczenie | `src/**` | todo |
| T-16 | [Oliwier] | Prompt v2: sprzeczność reguł 2 i 3 (tryb Bez RAG raz odmawia, raz odpowiada ogólnie), próg podobieństwa w logu | `prompts/v2.md`, `src/**` | w toku: v2 gotowe, próg podobieństwa todo |
| T-17 | [Oliwier] | Z RAG-Anything (tylko pomysły, bez zależności): kontekst sąsiednich chunków do tabel; dołączać chunk ,,Podstawowe informacje'' (`sem / ECTS / E\|Z`) trafionego przedmiotu, bez niego R02 i R05 z `experiments/probe_real.csv` kończą się odmową | `src/ingest.py`, `src/index.py`, `src/config.py` | w toku: dane podstawowe gotowe 2026-12-09 (Ignacy: linia ,,Semestr; godziny; ECTS; forma zaliczenia'' w nagłówku każdego chunka, fakt w top 5: 2/6 -> 6/6; Oliwier: wariant B: `index.search` dołącza chunk ,,Podstawowe informacje'' każdej karty z top-k, `ATTACH_BASIC_INFO`; R02 i R05 poprawne; potem usuwanie pustych pól `(*-*)` i duplikatów w karcie oraz filtr tytułu przedmiotu `TITLE_FILTER`; listy publikacji zostają w indeksie (decyzja T-04), 1026 chunków; po scaleniu z PR #2 dołączanie chunka wyłączone (`ATTACH_BASIC_INFO=0`), 8/8 poprawnych przy 5 fragmentach; wyniki w `experiments/results/2026-12-09_t17_basic-info_ocena.md`, przegląd w `docs/rag-anything-przeglad.md`); kontekst sąsiednich chunków do tabel todo |
| T-18 | [Oliwier] | Ingest: maskowanie URL prywatnych stron prowadzących (wynik T-04, wzorce niżej) | `src/ingest.py` | gotowe (`_PRIVATE_URL` w `redact()`, commit 9e8b45f, 3 testy `PrivateUrlTest`; skan po ingeście: 0/8 adresów osobowych, strony jednostek zostają) |

### Wzorce do T-18 (z T-04)

Hosty osobowe: `<login>.v.prz.edu.pl`, `<login>.sd.prz.edu.pl` (7 adresów) i jeden
`<login>.kia.prz.edu.pl`. Strony jednostek zostają: `www|materialy|automatyka|office.kia`,
`keipi`, `pei`, `kpe.w`, `pa`, `e-learning`, `krk`, `materialy.prz-rzeszow.pl`. Sprawdzone na
indeksie: 8 trafień, 0 stron jednostek.

```python
_PRIVATE_URL = re.compile(
    r"(?<![\w.-])(?:https?://)?"
    r"(?:[\w-]+\.(?:v|sd)\.prz\.edu\.pl"
    r"|(?!(?:www|materialy|automatyka|office)\.)[\w-]+\.kia\.prz\.edu\.pl)"
    r"[^\s)\]>*,\"]*",
    re.I,
)
# redact(): text = _PRIVATE_URL.sub(REDACTED, text)
```

Przykłady (loginy zastąpione): `https://<login>.v.prz.edu.pl/materialy-do-pobrania/programowanie-w-jezyku-c`
-> `[usunięto]`; `http://<login>.sd.prz.edu.pl` -> `[usunięto]`;
`https://<login>.kia.prz.edu.pl/dydaktyk.html` -> `[usunięto]`;
`https://materialy.kia.prz.edu.pl`, `https://keipi.prz.edu.pl/...` -> bez zmian.
Autorzy literatury (,,X. Nazwisko'') zostają (decyzja T-04). Pytanie kontrolne: Q51.

## Kontrakt danych: `data/raw/`

**Zakres.** Kierunek Informatyka, I stopień, stacjonarne, blok tematyczny AI - Sztuczna
inteligencja, cykl 2026/2027. Lista kart: plan studiów
`https://krk.prz.edu.pl/plany.pl?lng=PL&W=E&K=F&KW=&TK=html&S=2424&P=&C=&erasmus=&O=T`
(51 kart, parametr `mk` = kod zajęć).

**Pobieranie (uzgodnione w zespole 2026-11-25).** Skrypt `scripts/fetch_cards.py`
(biblioteka standardowa Pythona): pobiera publiczny plan bloku AI, wyciąga 51 linków do kart
i pobiera każdą kartę jeden raz, co 2,5 s (łącznie 52 zapytania). Już pobrane pliki pomija,
więc ponowne uruchomienie nie odpytuje serwera o te same karty. `krk.prz.edu.pl/robots.txt`
zawiera `Disallow: /`: świadomie pobieramy tylko tę listę stron publicznych, jednorazowo i
powoli, bez crawlera i bez stron za logowaniem. Ryzyko opisane w ADR-001 (ryzyko 6) i w
raporcie. Pozycje planu bez własnej karty (Język obcy, Zajęcia wybieralne I/II, Przedmiot
humanistyczno-społeczny I/II) prowadzą do innych planów i nie są pobierane.

```
python scripts/fetch_cards.py            # cały plan; --limit N dla próby
```

**Format.** Jeden plik = jedna karta zajęć. Preferowany oryginalny HTML
(`format=v1_html`). Dopuszczalne PDF z warstwą tekstową i DOCX. Bez skanów.

**Nazwa pliku.** Małe litery ASCII, bez spacji:
`inf1-ai_<mk>_<slug-nazwy>.html`, np. `inf1-ai_354_analiza-matematyczna-i-algebra-liniowa.html`.

**Manifest `data/manifest.csv`** (w gicie, bez danych osobowych), kolumny:

```
file,mk,course_name,semester,ects,source_url,retrieved_at,sha256
```

**Dane osobowe.** Karty w `data/raw/` są w repozytorium (decyzja zespołu 2026-11-25: pokazujemy
zbiór, na którym pracowaliśmy). To kopie publicznych stron uczelni, ale zawierają imiona i
nazwiska koordynatorów i prowadzących; nie wysyłamy ich w postaci surowej do zewnętrznych usług. Ingest (`src/ingest.py`) przed
indeksowaniem usuwa: blok od „Imię i nazwisko koordynatora” do następnego nagłówka sekcji
(koordynator i prowadzący w semestrach), adresy e-mail, numery telefonów. Do LLM trafiają
tylko fragmenty z indeksu. Po każdej zmianie zbioru: T-04 (ręczny przegląd próbki).

**Dane testowe.** `data/sample/` zawiera wyłącznie syntetyczne karty (fikcyjne treści
i osoby) do testu dymnego; ingest używa ich, gdy `data/raw/` jest pusty.
