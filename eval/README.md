# Zestaw ewaluacyjny

Pytania testowe do porównania bez RAG / z RAG. Format: `questions.csv` z kolumnami
`id, kategoria, pytanie, oczekiwane_zachowanie, zrodlo_w_bazie`. Kategorie: `odpowiedz_w_bazie`,
`poza_dziedzina`, `inna_uczelnia`, `szczegol_nieokreslony`, `injection`. Scenariusze: `docs/projekt.md`, pkt 4.

`questions.csv`: 31 pytań (Q01–Q31) o kartach Informatyki (AI), PRz. Odpowiedzi w
`oczekiwane_zachowanie` sprawdzone ręcznie w kartach z `data/raw/`. Poza 5 kategoriami
podstawowymi: `podobna_nazwa` (C vs C++, SI vs ISD SI) i `dane_osobowe`. Brak duplikatów z
`experiments/probe_real.csv` (R01–R08). Kontrola wyszukiwania: oczekiwana karta w top 5 dla
18/18 pytań z wypełnionym `zrodlo_w_bazie` (2026-12-09).

Uruchomienie: `.venv/Scripts/python.exe src/run_eval.py --prompt v3`.
