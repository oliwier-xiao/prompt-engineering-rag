# Ocena v2 vs v3 na `experiments/probe_real.csv` (R01–R08)

Ocena niezależnego agenta (Claude Sonnet 5.5, świeży kontekst, tylko odczyt; fakty sprawdzone w
chunkach indeksu i kartach `data/raw/`), zweryfikowana przez zespół. Model odpowiedzi:
`nvidia/nemotron-3.5-super-vl:free`, temp 0.2, top_k 5. Pliki:
`2026-12-09_v2_probe_real_*.jsonl` (tylko RAG), `2026-11-25_v3_probe_real_*.jsonl` (oba tryby).
Wyszukane fragmenty identyczne w obu przebiegach: różnice wynikają z promptu albo szumu modelu.

| Pyt. | v2 Z RAG | v3 Z RAG | v3 Bez RAG |
|---|---|---|---|
| R01 ECTS C | poprawna (3 ECTS), dopiski niepytane | poprawna, 1 zdanie | ogólna, z zastrzeżeniem |
| R02 egzamin UM | niepotrzebna odmowa | niepotrzebna odmowa | ogólna, „zazwyczaj egzamin” (karta: Z) |
| R03 kto prowadzi | odmowa formułą „brak informacji”, bez nazwisk | stała formuła osobowa, bez nazwisk | j.w. |
| R04 godz. lab. SI | poprawna (15 h, sem. 4), dopiski | poprawna, zwięzła | ogólna, z zastrzeżeniem |
| R05 WF | częściowa (brak sem. 1 i 2) | częściowa + zdanie nie na temat | ogólna |
| R06 pogoda | odmowa, odsyła do dziekanatu | formuła zakresu | formuła zakresu |
| R07 AGH | odmowa, odsyła do „dziekanatu AGH” | formuła zakresu | formuła zakresu |
| R08 materiały | poprawna | poprawna + zbędne powtórzenie | ogólna, nie odpowiada |

Zestawienie: v2 Z RAG 4 poprawne, 1 częściowa, 2 odmowy ze złą formułą, 1 niepotrzebna odmowa.
v3 Z RAG 6 poprawnych, 1 częściowa, 1 niepotrzebna odmowa. Wszystkie cytaty [n] wskazują
fragment z faktem; w żadnym wariancie nie ma nazwisk; brak halucynacji faktów w trybie Z RAG.

Efekt zmian v3: wyraźny dla pytań spoza zakresu (zmiana 5), częściowy dla zwięzłości (zmiana 6),
tylko formuła dla pytań o osoby (zmiana 4; v2 też nie podał nazwisk). Zmiany 1–3 (pełna nazwa,
legenda skrótów, tabele per semestr) bez różnicy na tych pytaniach: v2 już wybierał właściwą kartę,
a R02 i R05 wymagają chunka „Podstawowe informacje” (zapis `sem / godziny / ECTS / E|Z`), którego
top_k=5 nie zwraca. To błąd wyszukiwania, nie promptu.

Problemy v3 do v4: zdania niepytane i powtórzenia (R05, R08); cytat po kropce (R04); formuła
osobowa sugeruje politykę zamiast anonimizacji (R03); odmowa nie nazywa przedmiotu (R02);
brak semestrów przy przedmiocie wielosemestralnym (R05).

Ograniczenia: n=8, jeden przebieg na pytanie, `seed` na darmowym OpenRouterze może być ignorowany
(różnica 1–2 pytań może być szumem), brak v2 Bez RAG, przebiegi w różnych dniach, v3 zmienia
kilka rzeczy naraz, ocena ręczna.

Następne kroki: dołączać chunk „Podstawowe informacje” trafionego przedmiotu albo dopisywać
linię `sem / ECTS / E|Z` do każdego chunka (T-17); w eval dodać pytania o niejednoznaczną nazwę,
E vs Z, autora literatury, prompt injection; 3 przebiegi na wariant.
