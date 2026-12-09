# Przegląd RAG-Anything i LightRAG: chunki, baza wektorowa, retrieval

Stan na 2026-12-09: RAG-Anything `97bd0a0` (HKUDS, MIT) i LightRAG, na którym jest zbudowany.
Kod czytały 3 agenty (Claude Sonnet 5.5, tylko odczyt, bez uruchamiania kodu repo), każdy w jednym
obszarze. Odwołania `plik:linia` dotyczą tego commitu. Wnioski dla nas zweryfikował zespół i porównał
z pomiarem naszego indeksu. Synteza przygotowana z pomocą AI (Claude Opus 5.5).

## 1. Chunki

**RAG-Anything nie tnie sam.** Skleja bloki tekstu w jeden string (`raganything/utils.py:719,773`)
i przekazuje go do LightRAG. Domyślny chunker LightRAG (`lightrag/chunker/token_size.py:220`)
tnie co 1200 tokenów z zakładką 100, na granicy znaku, a nie zdania czy nagłówka. Chunker
świadomy nagłówków (`paragraph_semantic.py`) jest opcjonalny i wymaga sidecara bloków z parsera.
Chunki nie dostają prefiksu z tytułem ani sekcją. Nasz `Przedmiot: … / Sekcja: …` daje więcej.

**Co wycinają:** puste chunki, stopki, nagłówki stron i numery stron z MinerU
(`mineru_content.py:23-29`, flaga `include_layout_blocks=False`), opcjonalnie sekcje
„References/Bibliography” (`drop_references`, `lightrag/constants.py:173-186`).
Min. rozmiar chunka: 64 tokeny.

**Czego nie wycinają:** duplikatów treści między dokumentami (ID chunka to `doc_id-chunk-NNN`,
dedup tylko całych dokumentów po md5) i powtarzalnego boilerplate'u.

Tabele i obrazy są osobnymi elementami. Każdy dostaje opis z LLM (1 wywołanie na element) i
kontekst sąsiedni: ±1 strona, do 2000 tokenów, nagłówki sekcji.

## 2. Gdzie jest baza wektorowa i czy Docker

Domyślnie **pliki w katalogu `./rag_storage`, bez serwera** (`lightrag/lightrag.py:889-898`):
NanoVectorDB (`vdb_chunks.json`, `vdb_entities.json`, `vdb_relationships.json`, cała baza w RAM
i zrzucana do JSON), magazyn KV w JSON, graf wiedzy w GraphML przez NetworkX.
Bazy serwerowe są opcjonalne: PGVector, Milvus, Qdrant, Faiss, Mongo, Neo4j, OpenSearch.
Wybiera się je parametrem konstruktora albo `LIGHTRAG_*_STORAGE`. Chroma jest wykomentowana
(`lightrag/kg/__init__.py:34`).

Docker jest **opcjonalny**. `docker-compose.yml` RAG-Anything to jeden kontener wsadowy bez HTTP i
bez osobnej bazy. Dane leżą na wolumenie, limit 8 GB RAM, w obrazie są LibreOffice, tesseract i
ffmpeg. Osobne kontenery baz (pgvector, neo4j, milvus) ma tylko `docker-compose-full.yml` LightRAG.

**Dla nas:** zostajemy przy osadzonym `chromadb.PersistentClient` w `data/chroma/`, czyli w tym
samym modelu co ich domyślny (pliki obok kodu).

Przy 51 kartach, ok. 1000 chunkach i jednym użytkowniku serwer Chroma w Dockerze dodaje drugi
proces i wymaga Dockera u drugiej osoby, a nic nie daje. Zmiana jest prosta, gdyby była potrzebna:
`HttpClient` zamiast `PersistentClient` i obraz `chromadb/chroma`.

Realny problem odtwarzalności to czas ingestu (Docling i duży model embeddingów), nie Docker.

## 3. Retrieval

- Domyślny tryb `mix` (graf i wektory) robi 1 wywołanie LLM na pytanie: ekstrakcja słów
  kluczowych, a z odpowiedzią 2 wywołania. Przy limicie darmowego konta to za drogo.
- Domyślnie `top_k=40`, `chunk_top_k=20`, budżet 30k tokenów, próg cosinusa 0,2 (prawie nic nie
  odcina).
- Reranker tylko przez API (Cohere, Jina), domyślnie wyłączony.
- Prompt odpowiedzi wymusza „Multiple Paragraphs” i sekcję References. To odwrotność naszej
  zwięzłości, nie przejmujemy go.

## 4. Pomiar naszego indeksu (2026-12-09)

1026 chunków, 51 kart, mediana 898 znaków.

| Sekcja | Chunki | Udział tekstu | Uwagi |
|---|---:|---:|---|
| Treści zajęć powiązane z badaniami naukowymi | 205 | 24% | listy publikacji z nazwiskami autorów (prowadzących); całe top-5 dla R03 |
| Treści programowe | 182 | 19% | |
| Efekty uczenia się | 150 | 16% | |
| Wykaz literatury | 110 | 11% | |
| Nakład pracy studenta | 98 | 10% | tabele godzin |
| Przykładowe zadania | 51 | 2% | 45 identycznych treści: puste `(*-*)` + 1 linia o materiałach pomocniczych (R08) |

59 chunków to dokładne kopie treści innych chunków (14 grup).

**Dane osobowe:** sekcja publikacji przechodzi przez `redact()` bez zmian. Nazwiska autorów, w praktyce
prowadzących, trafiają w chunkach do zewnętrznego LLM, wbrew zasadzie „do LLM tylko chunki po
anonimizacji”. Odpowiedzi ich nie podają (R03), ale kontekst je zawiera.

## 5. Co przejąć (bez nowych zależności i bez wywołań LLM)

| # | Pomysł | Wzór | Miejsce u nas | Rozwiązuje |
|---|---|---|---|---|
| 1 | Sekcja publikacji: zostawić tylko „tak/nie”, wyciąć listę | `drop_references` | `ingest.py` | 24% szumu, nazwiska w kontekście, R03 |
| 2 | Usuwać puste `(*-*)` i dedup po hashu treści bez prefiksu | dedup md5, filtr layoutu | `ingest.py` | 45 kopii „Przykładowe zadania” |
| 3 | Dopasowanie tytułu przedmiotu z pytania (51 tytułów) i filtr `where={"title":…}` | encje z `ll_keywords` (u nich przez LLM) | `index.search` | podobne nazwy (UM vs UM w medycynie) |
| 4 | Katalog 51 nagłówków „Podstawowe informacje” dla pytań zbiorczych | tryb `global` | `index.search`, `generate.py` | T-15 (np. „który przedmiot ma najwięcej godzin”) |
| 5 | Budżet znaków zamiast stałego k + próg podobieństwa | `process_chunks_unified`, `_fit_prefix` | `index.search` | 5–9 fragmentów po T-17, dopiski niepytane |
| 6 | Krótkie chunki scalać z poprzednim tej samej sekcji; ścieżka nagłówków H1 > H2 | `_rebalance_small_tail`, `_section_path` | `ingest.py` | drobne chunki bez kontekstu |
| 7 | ID chunka = hash (plik + treść), cache parsowania Docling, model embeddingów w metadanych kolekcji | `compute_mdhash_id`, `parse_cache`, `vector_space_gate` | `ingest.py`, `index.py` | czas ingestu, cicha zmiana modelu |

Opcjonalnie, z lokalnym modelem: reranker cross-encoder 20 → 5 przez `sentence_transformers.CrossEncoder`
(już w zależnościach). Kandydatów nie sprawdziliśmy: `BAAI/bge-reranker-v2-m3`, reranker
`sdadas/polish-reranker-*`. Najpierw punkty 1–5, potem eval.

**Stan 2026-12-09:** wdrożone punkty 2–3 (puste pola, duplikaty, filtr tytułu) i linia danych
podstawowych w nagłówku chunka (PR #2, Ignacy). Punkt 1 odrzucony: listy publikacji zostają w
indeksie (decyzja zespołu w T-04, ryzyko opisane w raporcie). Indeks 1026 chunków, v3 na
`probe_real.csv` 8/8 poprawnych; szczegóły w
`experiments/results/2026-12-09_t17_basic-info_ocena.md`. Punkty 4–7 otwarte.

Nie przejmujemy: grafu wiedzy, opisów tabel i ekstrakcji słów kluczowych przez LLM (ok. 1000
wywołań przy ingeście i +1 na pytanie, przy limicie ok. 50 wywołań dziennie).
