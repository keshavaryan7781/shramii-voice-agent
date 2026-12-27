from datetime import datetime, timezone
from functools import lru_cache

from pymongo import MongoClient

from app.config import MONGO_DB, MONGO_URL


@lru_cache
def db():
    return MongoClient(MONGO_URL, serverSelectionTimeoutMS=3000)[MONGO_DB]


def reset() -> None:
    db().calls.drop()
    db().decisions.drop()


def save_call(doc: dict) -> None:
    db().calls.insert_one({**doc, "at": datetime.now(timezone.utc)})


def log_decision(visit_id: int | None, customer: str, decision: str, reason: str,
                 sent_to_human: bool = False, priority: str = "normal", **extra) -> None:
    db().decisions.insert_one({"visit_id": visit_id, "customer": customer, "decision": decision, "reason": reason,
                               "sent_to_human": sent_to_human, "priority": priority,
                               "at": datetime.now(timezone.utc), **extra})


HUMAN_CASES_QUERY = {"sent_to_human": True}


def human_cases() -> list[dict]:
    return list(db().decisions.find(HUMAN_CASES_QUERY, {"_id": 0}).sort([("priority", -1), ("at", 1)]))
