"""BM25, dense (multilingual-e5-base) and hybrid (reciprocal rank fusion) retrieval.

Configurations:
- "dense"  (a, ablation): cosine similarity of e5 embeddings.
- "hybrid" (b, primary):  RRF over the full BM25 ranking and the full dense ranking.

The index is a numpy matrix cached under .cache/index; no vector database is used.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunker import MAX_TOKENS, Chunk, chunk_corpus

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "corpus"
CACHE_DIR = ROOT / ".cache" / "index"
EMBED_MODEL = "intfloat/multilingual-e5-base"
EMBED_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
RRF_K = 60
BM25_K1, BM25_B = 1.2, 0.75
CONFIGS = ("dense", "hybrid")


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


class BM25:
    def __init__(self, texts: list[str], k1: float = BM25_K1, b: float = BM25_B):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = np.array([sum(d.values()) for d in self.docs], dtype=float)
        self.avgdl = float(self.lengths.mean())
        df = Counter(term for d in self.docs for term in d)
        n = len(texts)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.docs))
        norm = self.k1 * (1 - self.b + self.b * self.lengths / self.avgdl)
        for term in set(tokenize(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            tf = np.array([d.get(term, 0) for d in self.docs], dtype=float)
            out += idf * tf * (self.k1 + 1) / (tf + norm)
        return out


@dataclass
class Hit:
    chunk: Chunk
    score: float  # config's own score: cosine (dense) or RRF score (hybrid)
    dense: float  # cosine similarity, reported for every config
    bm25: float


class Retriever:
    def __init__(self, max_tokens: int = MAX_TOKENS, device: str = "cpu"):
        from sentence_transformers import SentenceTransformer

        self.chunks = chunk_corpus(CORPUS_DIR, max_tokens)
        self.bm25 = BM25([c.text for c in self.chunks])
        self.model = SentenceTransformer(EMBED_MODEL, revision=EMBED_REVISION, device=device)
        self.matrix = self._load_or_build(max_tokens)

    def _load_or_build(self, max_tokens: int) -> np.ndarray:
        key = hashlib.sha256(json.dumps([c.text for c in self.chunks]).encode()).hexdigest()[:16]
        path = CACHE_DIR / f"e5_{max_tokens}_{key}.npy"
        if path.is_file():
            return np.load(path)
        matrix = self.model.encode([f"passage: {c.text}" for c in self.chunks],
                                   normalize_embeddings=True, batch_size=16)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.save(path, matrix)
        (CACHE_DIR / f"chunks_{max_tokens}_{key}.jsonl").write_text(
            "\n".join(json.dumps(c.to_dict(), ensure_ascii=False) for c in self.chunks) + "\n",
            encoding="utf-8")
        return matrix

    def search(self, query: str, config: str, k: int = 10) -> list[Hit]:
        if config not in CONFIGS:
            raise ValueError(f"unknown config {config!r}")
        q = self.model.encode([f"query: {query}"], normalize_embeddings=True)[0]
        dense = self.matrix @ q
        bm25 = self.bm25.scores(query)
        if config == "dense":
            score = dense
        else:
            score = np.zeros(len(self.chunks))
            # A chunk with BM25 score 0 matched no query term: it is not part of the BM25
            # ranking at all (otherwise ties would hand rank credit to chunks by index order).
            bm25_order = np.argsort(-bm25, kind="stable")
            for ranking in (np.argsort(-dense, kind="stable"), bm25_order[bm25[bm25_order] > 0]):
                score[ranking] += 1.0 / (RRF_K + np.arange(1, len(ranking) + 1))
        order = np.argsort(-score, kind="stable")[:k]
        return [Hit(self.chunks[i], float(score[i]), float(dense[i]), float(bm25[i])) for i in order]
