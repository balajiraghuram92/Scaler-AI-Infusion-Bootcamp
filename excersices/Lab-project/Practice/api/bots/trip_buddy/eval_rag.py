from collections.abc import Callable

from sqlalchemy import func, select

from bots.trip_buddy.rag import EMBED_DIM, TravelTip, _or_query, search_travel_tips
from core.llminfo import get_embeddings
from core.users import SessionLocal


# (query, place_id, expected_doc_ids)
EVAL_CASES: list[tuple[str, str | None, set[str]]] = [
    ("quiet peaceful beaches away from party crowds in Goa", "GOA", {"goa-areas", "goa-nightlife-quiet"}),
    ("is Goa safe to swim in July monsoon", "GOA", {"goa-monsoon-detail", "goa-season"}),
    ("rent a scooter near Madgaon station in Goa", "GOA", {"goa-transport"}),
    ("four beach coastal hike trail Belekan to Kudle", "GOKARNA", {"gokarna-trek", "gokarna-guide"}),
    ("how to book Matrimandir pass in Auroville", "PONDY", {"pondy-auroville"}),
    ("ferry to Paradise Beach from Chunnambar in Pondicherry", "PONDY", {"pondy-beaches"}),
    ("is there a railway station in Coorg or overnight bus from Bengaluru", "COORG", {"coorg-transport"}),
    ("Coorg heavy rain and landslides July August", "COORG", {"coorg-season"}),
    ("book Nilgiri Mountain Railway toy train on IRCTC", "OOTY", {"ooty-toy-train", "ooty-guide"}),
    ("avoid Kalhatti 36 hairpin road self driving Ooty", "OOTY", {"ooty-transport"}),
    ("altitude sickness acclimatize before Atal Tunnel Lahaul", "MANALI", {"manali-altitude"}),
    ("snowfall in December January Rohtang Pass closed Manali", "MANALI", {"manali-winter"}),
    ("Hampi Express train to Hospet Junction auto", "HAMPI", {"hampi-transport"}),
    ("afternoon heat over 40C temple ruins Hampi", "HAMPI", {"hampi-season", "hampi-guide"}),
    ("composite monument ticket save entry fees Amber Fort Jaipur", "JAIPUR", {"jaipur-guide"}),
    ("beginner Grade II vs Grade III white water rafting Shivpuri Rishikesh", "RISHIKESH", {"rishikesh-rafting"}),
    ("Supa Dam water release timings Kali river rafting Dandeli", "DANDELI", {"dandeli-activities"}),
    ("how to split room cost for 5 friends villa vs hotel GST", None, {"money-group-villa", "money-rooms", "money-taxes"}),
]


def vector_only(query:str, _place_id: str | None, k:int = 3) -> list[str]:
    q_vec = get_embeddings(dimensions=EMBED_DIM).embed_query(query)
    with SessionLocal() as db:
        rows = db.scalars(
            select(TravelTip.doc_id)
            .where(TravelTip.embedding.is_not(None))
            .order_by(TravelTip.embedding.cosine_distance(q_vec))
            .limit(k)
        ).all()

    return list(rows)


def keyword_only(query:str, _place_id:str | None, k: int = 3)-> list[str]:
    ts_query = func.to_tsquery("english", _or_query(query))
    with SessionLocal() as db:
        rows = db.scalars(
            select(TravelTip.doc_id)
            .where(TravelTip.tsv.op("@@")(ts_query))
            .order_by(func.ts_rank(TravelTip.tsv, ts_query).desc())
            .limit(k)
        ).all()
    
    return list(rows)

def hybrid_rrf(query:str, _place_id:str | None, k : int = 3) -> list[str]:
    results = search_travel_tips(query=query, place_id=_place_id, k=k)
    return [r["doc_id"] for r in results]

def evaluate_mode(
        name:str,
        fn: Callable[[str, str | None, int], list[str]], k:int = 3,
        ) -> tuple[float,float]:
        hits = 0
        rr_sum = 0.0
        misses : list[str] = []

        for query,place_id, excepted in EVAL_CASES:
            got = fn(query, place_id, k)
            matched_rank = next(
                  (rank for rank, doc_id in enumerate(got, start = 1) if doc_id in excepted), None,
             )
            if matched_rank is not None:
                  hits += 1
                  rr_sum += 1.0 / matched_rank
            else:
                misses.append(f"   MISS: '{query}' -> got {got}, expected of {sorted(excepted)}")

        n = len(EVAL_CASES)
        recall = hits / n
        mrr = rr_sum / n

        print(f"{name:<15} | Recall@{k} : {recall:.2%} ({hits} / {n} )| MRR@{k}:{mrr:.3f}")
        for line in misses:
            print(line)

        return recall, mrr


if __name__ == "__main__":
    print(f"Running RAG retrieval eval across {len(EVAL_CASES)} labeled queries...\n")
    evaluate_mode("Vector-only", vector_only, k=3)
    evaluate_mode("Keyword-only", keyword_only, k=3)
    evaluate_mode("Hybrid RRF", hybrid_rrf, k=3)

        