"""Local embeddings (sentence-transformers) and the Chroma vector store."""

import re
import unicodedata
from functools import lru_cache

import chromadb
from sentence_transformers import SentenceTransformer

import config

# Section title Docling gives the card header (semester, hours, ECTS, E/Z).
BASIC_INFO_SECTION = "Podstawowe informacje o zajęciach"

@lru_cache(maxsize=1)
def _embedder() -> SentenceTransformer:
    return SentenceTransformer(config.EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def _client() -> chromadb.api.ClientAPI:
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def _collection():
    # Embeddings are computed here, so the collection gets no embedding function.
    return _client().get_or_create_collection(
        config.COLLECTION,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )


def rebuild(ids: list[str], texts: list[str], metadatas: list[dict]) -> int:
    """Replace the whole collection with the given chunks. Returns the stored count."""
    client = _client()
    if config.COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(config.COLLECTION)
    vectors = _embedder().encode(
        texts, normalize_embeddings=True, show_progress_bar=True
    ).tolist()
    collection = _collection()
    collection.add(ids=ids, embeddings=vectors, documents=texts, metadatas=metadatas)
    return collection.count()


def _basic_info(source_files: list[str]) -> list[dict]:
    """The "Podstawowe informacje" chunk (sem / hours / ECTS / E|Z) of each given card."""
    if not source_files:
        return []
    result = _collection().get(
        where={"$and": [
            {"source_file": {"$in": source_files}},
            {"section": BASIC_INFO_SECTION},
        ]},
        include=["documents", "metadatas"],
    )
    found = {}
    for text, meta in zip(result["documents"], result["metadatas"]):
        current = found.get(meta["source_file"])
        if current is None or meta["chunk"] < current["chunk"]:
            found[meta["source_file"]] = {"text": text, **meta, "score": None, "attached": True}
    return [found[f] for f in source_files if f in found]


def _words(text: str) -> list[str]:
    """Lower-case words without Polish diacritics; keeps "c++" and "c#" as words."""
    text = unicodedata.normalize("NFKD", text.lower().replace("ł", "l"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.findall(r"[a-z0-9]+(?:\+\+|#)?", text)


def _word_matches(title_word: str, query_words: list[str]) -> bool:
    # Short words must match exactly ("c" is not "c++"); longer ones by stem, so inflected
    # forms match ("uczenia maszynowego" -> "uczenie maszynowe").
    if len(title_word) <= 3:
        return title_word in query_words
    stem = title_word[: max(4, len(title_word) - 3)]
    return any(word.startswith(stem) for word in query_words)


@lru_cache(maxsize=1)
def _titles() -> tuple[str, ...]:
    metadatas = _collection().get(include=["metadatas"])["metadatas"]
    return tuple(sorted({m["title"] for m in metadatas}))


def matching_titles(query: str) -> list[str]:
    """Course titles named in the query. A title whose words are all part of another matched
    title is dropped ("Uczenie maszynowe" loses to "Uczenie maszynowe w medycynie" only when
    the query names the longer one)."""
    query_words = _words(query)
    matched = {
        title: set(_words(title)) for title in _titles()
        if all(_word_matches(w, query_words) for w in _words(title))
    }
    return [t for t, words in matched.items()
            if not any(words < other for o, other in matched.items() if o != t)]


def search(query: str, k: int, attach_basic_info: bool | None = None) -> list[dict]:
    """Top-k chunks for the query: text, metadata and cosine similarity.

    With TITLE_FILTER, a query that names a course (see matching_titles) searches only that
    course's chunks, so similar names ("Uczenie maszynowe w medycynie") do not crowd it out.
    With attach_basic_info (default: config.ATTACH_BASIC_INFO, off) the "Podstawowe informacje"
    chunk of every card in the top-k is appended when the top-k lacks it, so questions about
    semester, ECTS or exam vs pass see the card header. Appended chunks have score None.
    """
    if attach_basic_info is None:
        attach_basic_info = config.ATTACH_BASIC_INFO
    titles = matching_titles(query) if config.TITLE_FILTER else []
    vector = _embedder().encode(
        [config.EMBEDDING_QUERY_PREFIX + query], normalize_embeddings=True
    ).tolist()
    result = _collection().query(
        query_embeddings=vector,
        n_results=k,
        where={"title": {"$in": titles}} if titles else None,
        include=["documents", "metadatas", "distances"],
    )
    chunks = [
        {"text": text, **meta, "score": round(1 - distance, 4), "title_filter": bool(titles)}
        for text, meta, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]
    if attach_basic_info:
        have = {c["source_file"] for c in chunks if c["section"] == BASIC_INFO_SECTION}
        missing = list(dict.fromkeys(
            c["source_file"] for c in chunks if c["source_file"] not in have
        ))
        chunks += _basic_info(missing)
    return chunks
