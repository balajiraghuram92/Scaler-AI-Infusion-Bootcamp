"""Score a DeskAnswer against the answer key (ADR-002).

Ranking score: share of strictly ordered company pairs that the answer orders correctly.
Pairs tied in the key are left out, so either order inside a key tie scores the same.
Call score: share of companies whose call matches the key.
Total: equal weights, both constants below.
"""

from itertools import combinations

from app.core.schemas import AnswerKey, DeskAnswer, Score

RANKING_WEIGHT = 0.5
CALL_WEIGHT = 0.5


def ranking_score(ranking: list[str], key_groups: list[list[str]]) -> float:
    key_ids = [cid for group in key_groups for cid in group]
    if sorted(ranking) != sorted(key_ids):
        return 0.0
    tier = {cid: index for index, group in enumerate(key_groups) for cid in group}
    position = {cid: index for index, cid in enumerate(ranking)}
    pairs = [(a, b) for a, b in combinations(key_ids, 2) if tier[a] != tier[b]]
    if not pairs:
        return 1.0
    correct = 0
    for a, b in pairs:
        better, worse = (a, b) if tier[a] < tier[b] else (b, a)
        if position[better] < position[worse]:
            correct += 1
    return correct / len(pairs)


def call_score(calls: dict[str, str], key_calls: dict[str, str]) -> float:
    if not key_calls:
        return 1.0
    hits = sum(1 for cid, call in key_calls.items() if calls.get(cid) == call)
    return hits / len(key_calls)


def score_answer(answer: DeskAnswer | None, key: AnswerKey) -> Score:
    if answer is None:
        return Score(ranking=0.0, calls=0.0, total=0.0, notes=["no valid answer"])
    notes: list[str] = []
    key_ids = [cid for group in key.ranking for cid in group]
    if sorted(answer.ranking) != sorted(key_ids):
        notes.append("ranking is not a permutation of the company ids")
    if sorted(answer.calls) != sorted(key.calls):
        notes.append("calls do not cover the company ids")
    ranking = ranking_score(answer.ranking, key.ranking)
    calls = call_score(answer.calls, key.calls)
    total = RANKING_WEIGHT * ranking + CALL_WEIGHT * calls
    return Score(
        ranking=round(ranking, 4),
        calls=round(calls, 4),
        total=round(total, 4),
        notes=notes,
    )
