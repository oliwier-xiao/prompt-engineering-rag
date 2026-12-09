"""T-04 check of the Chroma index built by src/ingest.py: stats, PII scan, sample review.

Read-only. Prints lecturer names that leaked into chunks (local console only; do not paste
the output into the report or external services).
Usage: .venv/Scripts/python.exe scripts/check_chunks.py
"""

import html
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import chromadb

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
raw = root / "data" / "raw"
client = chromadb.PersistentClient(path=str(root / "data" / "chroma"))
col = client.get_collection("syllabi")
data = col.get(include=["documents", "metadatas"])
docs, metas = data["documents"], data["metadatas"]

by_file = defaultdict(list)
for doc, meta in zip(docs, metas):
    by_file[meta["source_file"]].append((meta.get("chunk", 0), meta["section"], doc))

print(f"== Statystyki\nchunki: {len(docs)}, pliki w indeksie: {len(by_file)}")
counts = [len(v) for v in by_file.values()]
lengths = [len(d) for d in docs]
print(f"chunki na kartę: min {min(counts)}, mediana {statistics.median(counts)}, max {max(counts)}")
print(f"długość chunka (znaki, z nagłówkiem): min {min(lengths)}, mediana {statistics.median(lengths)}, max {max(lengths)}")
print(f"chunki > 1200 znaków (z nagłówkiem): {sum(l > 1200 for l in lengths)}")
raw_files = sorted(p.name for p in raw.glob("*.html"))
print(f"karty bez chunków: {[f for f in raw_files if f not in by_file]}")
print("sekcje (top 15):")
for sec, n in Counter(m["section"] for m in metas).most_common(15):
    print(f"  {n:4d}  {sec}")

# PII: names from section 1 labels of each raw card.
LABEL = re.compile(
    r'<span class="infoval">(Imię i nazwisko koordynatora|semestr \d+):</span></div>\s*'
    r'<div[^>]*><b>([^<]+)</b>', re.S)
TITLES = re.compile(r"\b(prof\.?|dr|hab\.?|inż\.?|mgr|PRz|n\.|zw\.)\b|,", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\b(?:tel\.?|telefon)[:\s]*\+?[\d()][\d\s()-]{6,}\d", re.I)

names_by_file = {}
for f in raw_files:
    text = (raw / f).read_text(encoding="utf-8")
    names = set()
    for _, value in LABEL.findall(text):
        tokens = [
            t for t in TITLES.sub(" ", html.unescape(value)).split()
            if len(t) > 2 and t[0].isupper() and t.replace("-", "").isalpha()
        ]
        names.update(tokens)  # first names and surnames as separate tokens
    names_by_file[f] = names

print("\n== Dane osobowe")
hits = Counter()
leaked = defaultdict(set)
for f, chunks in by_file.items():
    surnames = {n for n in names_by_file.get(f, set())}
    for _, sec, doc in chunks:
        for n in surnames:
            if re.search(rf"\b{re.escape(n)}\b", doc):
                hits[f] += 1
                leaked[f].add(f"{n} [{sec}]")
print(f"karty z nazwiskami: {len(names_by_file)} (tokenów imion/nazwisk: {sum(map(len, names_by_file.values()))})")
print(f"trafienia imion/nazwisk prowadzących w chunkach: {sum(hits.values())} w {len(hits)} plikach")
for f, n in hits.most_common():
    print(f"  {n:3d}  {f}: {sorted(leaked[f])}")
print(f"e-maile w chunkach: {sum(bool(EMAIL.search(d)) for d in docs)}, telefony: {sum(bool(PHONE.search(d)) for d in docs)}")
# Same rule as T-18 in src/ingest.py, kept separate so the check does not trust the code it checks.
PRIVATE_HOST = re.compile(
    r"(?<![\w.-])[\w-]+\.(?:v|sd)\.prz\.edu\.pl"
    r"|(?<![\w.-])(?!(?:www|materialy|automatyka|office)\.)[\w-]+\.kia\.prz\.edu\.pl", re.I)
UNIT_HOST = re.compile(r"(?:materialy|www\.automatyka|office)\.kia\.prz\.edu\.pl|keipi\.prz|pei\.prz|kpe\.w\.prz", re.I)
private = [m for d in docs for m in PRIVATE_HOST.findall(d)]
print(f"adresy prywatnych stron (.v/.sd/osobowe kia): {len(private)}, "
      f"chunki ze stronami jednostek: {sum(bool(UNIT_HOST.search(d)) for d in docs)}")

print("\n== Śmieci")
for label, pat in [("xsl-if", r"xsl-if"), ("javascript", r"javascript:"), ("(-)", r"\(\s*-\s*\)"),
                   ("[usunięto]", r"\[usunięto\]")]:
    print(f"  {label}: {sum(bool(re.search(pat, d)) for d in docs)} chunków")

random.seed(42)
sample = random.sample(sorted(by_file), 5)
print("\n== Próbka 5 kart:", sample)
for f in sample:
    chunks = sorted(by_file[f])
    secs = [s for _, s, _ in chunks]
    print(f"\n#### {f}: {len(chunks)} chunków, sekcje: {secs}")
    for n, sec, doc in chunks:
        if "ocen" in sec.lower() or n < 2:
            print(f"--- chunk {n} [{sec}] ({len(doc)} zn.)\n{doc[:1500]}")
