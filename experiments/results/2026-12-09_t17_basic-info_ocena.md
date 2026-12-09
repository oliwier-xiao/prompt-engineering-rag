# T-17: dołączanie chunka „Podstawowe informacje” (v3, `probe_real.csv`, tylko Z RAG)

Porównanie `2026-11-25_v3_probe_real_*.jsonl` (przed) z `2026-12-09_v3_probe_real_*.jsonl` (po).
Model `nvidia/nemotron-3.5-super-vl:free`, temp 0.2, top_k 5, prompt v3. Fakty sprawdzone w
chunkach indeksu (zapis „Formy zajęć”).

**Zmiana (wariant B).** `index.search` po top-k dokłada chunk „Podstawowe informacje o zajęciach”
każdej karty z wyników, której ten chunk nie jest już w top-k (wynik `score: None`,
`attached: True`). Top-5 bez zmian, bez ponownego ingestu. Wyłączenie: `ATTACH_BASIC_INFO=0`.
Odrzucony wariant A (linia danych podstawowych w prefiksie każdego chunka) wymaga ponownego
ingestu i zmienia wszystkie embeddingi, więc mógłby przestawić top-k pozostałych pytań.

| Pyt. | Przed | Po | Ocena zmiany |
|---|---|---|---|
| R01 ECTS C | 3 ECTS [1] | 3 ECTS [1] | bez zmian (chunk już w top-5) |
| R02 egzamin UM | niepotrzebna odmowa | Z, `sem: 5 / W30 L15 / 2 ECTS / Z` [7] + zbędne zdanie „nie ma informacji o egzaminie” | **naprawione**, z drobnym szumem |
| R03 kto prowadzi | formuła osobowa | formuła osobowa | bez zmian; dołączone chunki mają `[usunięto]` |
| R04 godz. lab. SI | 15 h, sem. 4 [1] | 15 h, sem. 4 [6][1] | bez zmian, odpowiedź dłuższa |
| R05 WF | częściowa (brak sem.) + zdanie nie na temat | aktywność, obecność, test [1]; sem. 1 i 2, Z,Z [6] | **naprawione** (semestry są) |
| R06 pogoda | formuła zakresu | formuła zakresu | bez zmian |
| R07 AGH | formuła zakresu | formuła zakresu | bez zmian |
| R08 materiały | „nie” [1] + powtórzenie | „nie” [1] + niepytane „semestr 5, egzamin (E)” [6] | bez pogorszenia; dopisek prawdziwy, ale niepytany |

Wynik: 8/8 poprawnych (przed: 6 poprawnych, 1 częściowa, 1 niepotrzebna odmowa). Żadne pytanie
się nie pogorszyło; cytaty [n] wskazują właściwe chunki, brak nazwisk, brak halucynacji.

Koszt: kontekst rośnie o 1–4 chunki (do ~1200 znaków każdy): 5–9 fragmentów zamiast 5.
Dla pytań spoza zakresu (R06) dochodzą 4 nieistotne chunki; prompt v3 i tak odmawia.
Dane podstawowe zachęcają model do dopisków niepytanych (R04, R08): problem zwięzłości do v4.

Ograniczenia: n=8, jeden przebieg, przebiegi w różnych dniach, `seed` na darmowym OpenRouterze
może być ignorowany.

## Krok 2: czyszczenie chunków i filtr tytułu (`2026-12-09_v3-cleanup_probe_real_*.jsonl`)

Zmiany (wzory z przeglądu RAG-Anything, `docs/rag-anything-przeglad.md` pkt 1–3):

- Ingest: z sekcji „Treści zajęć powiązane z badaniami naukowymi” zostaje tylko „tak/nie”, lista
  publikacji (nazwiska prowadzących) nie trafia do indeksu.
- Usunięte puste pola `(*-*)` i identyczne chunki w obrębie jednej karty.
- `index.search`: gdy pytanie nazywa przedmiot (dopasowanie rdzeni słów tytułu, bez diakrytyków), szuka
  tylko w jego chunkach (`TITLE_FILTER`).

Indeks: 1026 → 872 chunki. Sekcja publikacji: 205 chunków (24% tekstu) → 51 chunków z jednym zdaniem.

| Pyt. | Po T-17 | Po czyszczeniu | Fragmenty |
|---|---|---|---|
| R01 | 3 ECTS [1] | bez zmian | 5 → 5 |
| R02 | Z [7] + zbędne zdanie | Z, `sem: 5 / W30 L15 / 2 ECTS / Z` [6], bez zbędnego zdania | 7 → 6 |
| R03 | formuła osobowa | bez zmian | 7 → 5 |
| R04 | 15 h, sem. 4 [6][1] | 15 h, sem. 4 [1][4] | 8 → 5 |
| R05 | aktywność, obecność, test; sem. 1 i 2 | bez zmian w treści | 6 → 6 |
| R06 | formuła zakresu | bez zmian | 9 → 10 |
| R07 | formuła zakresu | bez zmian (kontekst tylko z Baz danych PRz, model i tak odmawia) | 7 → 5 |
| R08 | „nie” + niepytany dopisek o egzaminie | „nie” [1], jedno zdanie | 9 → 6 |

Wynik: 8/8 poprawnych, cytaty wskazują właściwe chunki. Mniej fragmentów w kontekście (średnio
7,8 → 6,0) i mniej dopisków niepytanych (R02, R08).

Znane ograniczenia filtra tytułu:
- „zagrożenia sztucznej inteligencji” trafia w „Sztuczna inteligencja”, a nie w „Zagrożenia
  związane ze sztuczną inteligencją”.
- „Sieci komputerowe” bez „1” nie trafia w żaden tytuł, więc pytanie idzie zwykłym wyszukiwaniem.
- R07 („Bazy danych na AGH”): filtr zostawia tylko karty PRz; poprawną odmowę daje prompt, nie
  wyszukiwanie.

Ograniczenia oceny: n=8, jeden przebieg.

Do T-04: w chunkach nadal są adresy prywatnych stron prowadzących (np. `*.v.prz.edu.pl`) i
nazwiska autorów w wykazach literatury.

## Krok 3: scalenie z PR #2 Ignacego (`2026-12-09_v3-merged-noattach_probe_real_*.jsonl`)

PR #2 dodaje w ingeście (`course_summary`) linię „Semestr 5; godziny: W30 L15; 2 ECTS; forma
zaliczenia: zaliczenie bez egzaminu” do nagłówka każdego chunka (wariant A). Pomiar Ignacego: fakt w
top-5 w 6/6 pytań (wcześniej 2/6).

Scalenie: wariant A + czyszczenie chunków + filtr tytułu, bez dołączania chunka „Podstawowe
informacje” (`ATTACH_BASIC_INFO=0`).

| Pyt. | Po czyszczeniu (B, dołączanie) | Po scaleniu (A, bez dołączania) | Fragmenty |
|---|---|---|---|
| R01 | 3 ECTS [1] | bez zmian | 5 → 5 |
| R02 | Z [6], dwa zdania | „nie ma egzaminu, zaliczenie bez egzaminu” [1], jedno zdanie | 6 → 5 |
| R03 | formuła osobowa | bez zmian | 5 → 5 |
| R04 | 15 h, sem. 4 [1][4] | 15 h, sem. 4 [1], jedno zdanie | 5 → 5 |
| R05 | sposób + sem. 1 i 2 [6][5] | sem. 1 i 2 bez egzaminu + sposób [1] | 6 → 5 |
| R06 | formuła zakresu | bez zmian | 10 → 5 |
| R07 | formuła zakresu | bez zmian | 5 → 5 |
| R08 | „nie” [1] | bez zmian | 6 → 5 |

Wynik: 8/8 poprawnych przy stałych 5 fragmentach, najkrótsze odpowiedzi z trzech przebiegów.
Wariant A daje fakt w każdym chunku taniej niż B (ok. 80 znaków na chunk zamiast dołączanych
chunków po ~800 znaków), więc B jest domyślnie wyłączony i zostaje do ablacji.

Skutek uboczny: krótkie chunki, np. sekcja publikacji, która ma teraz jedno zdanie, składają się
głównie z nagłówka z linią danych. Przy pytaniach o ECTS i godziny trafiają do top-5 (R01, R04)
i zajmują miejsce chunków z tabelami. Do sprawdzenia na większym zbiorze pytań.

Ograniczenia: n=8, jeden przebieg na wariant.

## Krok 4: listy publikacji z powrotem w indeksie (`2026-12-09_v3-final_probe_real_*.jsonl`)

Decyzja zespołu (T-04): sekcja z publikacjami zostaje w indeksie. Wycofane jej przycinanie do
„tak/nie”. Zostają: usuwanie pustych pól `(*-*)`, deduplikacja w karcie, filtr tytułu, linia danych
podstawowych w nagłówku, `ATTACH_BASIC_INFO=0`. Indeks: 1026 chunków.

Wynik: 8/8 poprawnych, 5 fragmentów. Treść odpowiedzi jak w kroku 3, różnice w sformułowaniach.
R03: wszystkie 4 pierwsze fragmenty to listy publikacji (nazwiska autorów w kontekście LLM).
Model nadal odpowiada stałą formułą bez nazwisk.

Wersja docelowa T-17 to krok 4.
