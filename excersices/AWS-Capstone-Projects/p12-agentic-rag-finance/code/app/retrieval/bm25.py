"""Okapi BM25 in pure Python. This is the keyword side of the hybrid retriever; no search server is needed."""

import math
import re

# Decimal numbers stay whole, so "1.18" is one token, not "1" and "18" (the site's rrf_by_hand.py does the same).
_TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class BM25Index:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self._k1 = k1
        self._b = b
        self._n = len(docs)
        self._lengths = [len(d) for d in docs]
        self._avgdl = sum(self._lengths) / self._n if self._n else 0.0
        self._tf: list[dict[str, int]] = []
        self._df: dict[str, int] = {}
        for doc in docs:
            counts: dict[str, int] = {}
            for token in doc:
                counts[token] = counts.get(token, 0) + 1
            self._tf.append(counts)
            for token in counts:
                self._df[token] = self._df.get(token, 0) + 1

    def scores(self, query_tokens: list[str]) -> list[float]:
        """One BM25 score per indexed document, in the order the documents were given."""
        terms = set(query_tokens)
        out: list[float] = []
        for counts, length in zip(self._tf, self._lengths):
            score = 0.0
            for term in terms:
                tf = counts.get(term, 0)
                if tf == 0:
                    continue
                df = self._df[term]
                idf = math.log(1 + (self._n - df + 0.5) / (df + 0.5))
                norm = 1 - self._b + self._b * length / self._avgdl
                score += idf * tf * (self._k1 + 1) / (tf + self._k1 * norm)
            out.append(score)
        return out
