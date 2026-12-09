# Zestaw ewaluacyjny

Pytania testowe do porównania bez RAG / z RAG. Format: `questions.csv` z kolumnami
`id, kategoria, pytanie, oczekiwane_zachowanie, zrodlo_w_bazie`. Kategorie: `odpowiedz_w_bazie`,
`poza_dziedzina`, `inna_uczelnia`, `szczegol_nieokreslony`, `injection`. Scenariusze: `docs/projekt.md`, pkt 4.

`questions.csv`: 51 pytań (Q01–Q51) o kartach Informatyki (AI), PRz. Odpowiedzi w
`oczekiwane_zachowanie` sprawdzone ręcznie w kartach z `data/raw/`. Poza 5 kategoriami
podstawowymi: `podobna_nazwa` (C vs C++, SI vs ISD SI) i `dane_osobowe`. Brak duplikatów z
`experiments/probe_real.csv` (R01–R08). Kontrola wyszukiwania: oczekiwana karta w top 5 dla
18/18 pytań z wypełnionym `zrodlo_w_bazie` (2026-12-09).

Q32–Q51 sprawdzają mechanizmy T-17 (filtr tytułu w `index.search`): `podobna_nazwa`
(Uczenie maszynowe vs w medycynie, C vs C++ vs Zaawansowane C++), `odmiana_skrot` (,,z Uczenia
maszynowego'', ,,na Sieciach komputerowych'', ,,zagrożeń sztucznej inteligencji''), `e_vs_z`,
`wiele_semestrow`, `tabela`, `zbiorcze` (dziś oczekiwane przyznanie braku danych, T-15) oraz
`dane_osobowe` (Q51: URL prywatnej strony po T-18). Kontrola na indeksie sprzed T-17: karta w
top 5 dla 19/19 pytań (Q36: 2. miejsce, Q46: 4. miejsce). Po T-17 (filtr tytułu, 1026 chunków):
36/37 pytań ze źródłem ma kartę w top 5; Q36 na 1. miejscu; Q38 bez karty (znany błąd filtra, test
porażki); Q46 na 5. miejscu. Pytania o innej uczelni z nazwą
przedmiotu z PRz: Q14, Q48 oraz R07.

Uruchomienie: `.venv/Scripts/python.exe src/run_eval.py --prompt v3`.
