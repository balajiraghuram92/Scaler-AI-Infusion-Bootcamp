"""Pure-Python BM25 over chunk text (Okapi BM25 with the non-negative IDF variant).

The stop-word list is short on purpose. 'not' and 'no' are kept because negation changes meaning.
"""

import math
import re
from collections import Counter
from collections.abc import Sequence

from app.schemas import Chunk, Hit

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "with", "and", "or", "is", "are",
     "be", "it", "if", "my", "i", "do", "can", "how", "what", "does", "you", "your", "we", "our",
     "this", "that", "there"}
)


def tokenize(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text.lower()) if token not in _STOP]


class Bm25Index:
    def __init__(self, chunks: Sequence[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self._chunks = list(chunks)
        self._k1 = k1
        self._b = b
        self._tf = [Counter(tokenize(chunk.text)) for chunk in self._chunks]
        self._length = [sum(tf.values()) for tf in self._tf]
        self._avg_length = sum(self._length) / len(self._length) if self._length else 0.0
        doc_freq: Counter[str] = Counter()
        for tf in self._tf:
            doc_freq.update(tf.keys())
        n = len(self._chunks)
        self._idf = {
            term: math.log((n - count + 0.5) / (count + 0.5) + 1.0) for term, count in doc_freq.items()
        }

    def search(self, query: str, k: int) -> list[Hit]:
        terms = set(tokenize(query))
        hits: list[Hit] = []
        for chunk, tf, length in zip(self._chunks, self._tf, self._length):
            score = 0.0
            norm = self._k1 * (1 - self._b + self._b * length / self._avg_length) if self._avg_length else self._k1
            for term in terms:
                freq = tf.get(term, 0)
                if freq:
                    score += self._idf[term] * freq * (self._k1 + 1) / (freq + norm)
            if score > 0:
                hits.append(Hit(chunk=chunk, score=score))
        hits.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
        return hits[:k]
