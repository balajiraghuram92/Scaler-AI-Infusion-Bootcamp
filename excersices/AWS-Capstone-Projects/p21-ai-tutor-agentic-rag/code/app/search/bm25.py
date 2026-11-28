"""BM25 keyword scoring in plain Python (k1=1.5, b=0.75), with a source filter before ranking.

Tokens keep snake_case names whole (lora_alpha, merge_and_unload), which is why the
site's exact-name questions work. No stemming. Decision and alternatives: ADR-006.
"""

import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-z0-9_]+")
K1 = 1.5
B = 0.75


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


class Bm25Index:
    def __init__(self, docs: list[tuple[str, str, str]]) -> None:
        """docs: (chunk_id, source, search_text) for every chunk."""
        self._ids = [doc[0] for doc in docs]
        self._sources = [doc[1] for doc in docs]
        self._tf = [Counter(tokenize(doc[2])) for doc in docs]
        self._len = [sum(tf.values()) for tf in self._tf]
        self._avg = (sum(self._len) / len(self._len)) if self._len else 0.0
        self._df: Counter[str] = Counter()
        for tf in self._tf:
            self._df.update(tf.keys())
        self._n = len(docs)

    def _idf(self, term: str) -> float:
        df = self._df.get(term, 0)
        return math.log((self._n - df + 0.5) / (df + 0.5) + 1.0)

    def ranked(self, query: str, sources: set[str], limit: int) -> list[str]:
        """Chunk ids with a positive score, best first, from the selected sources only."""
        terms = set(tokenize(query))
        scored: list[tuple[float, str]] = []
        for i, tf in enumerate(self._tf):
            if self._sources[i] not in sources:  # filter before ranking
                continue
            score = 0.0
            for term in terms:
                freq = tf.get(term, 0)
                if freq:
                    norm = K1 * (1 - B + B * self._len[i] / self._avg) if self._avg else K1
                    score += self._idf(term) * freq * (K1 + 1) / (freq + norm)
            if score > 0:
                scored.append((score, self._ids[i]))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [chunk_id for _, chunk_id in scored[:limit]]
