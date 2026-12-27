import os

os.environ["POSTGRES_URL"] = "postgresql://shramii:shramii@localhost:5433/shramii_test"
os.environ["MONGO_DB"] = "shramii_test"
os.environ["LANGSMITH_TRACING"] = "false"

import psycopg
import pytest

from app import cli, llm, rag
from app.models import CustomerReply
from app.phone import ScriptedPhone


@pytest.fixture(scope="session", autouse=True)
def test_database():
    with psycopg.connect("postgresql://shramii:shramii@localhost:5433/shramii", autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = 'shramii_test'").fetchone():
            conn.execute("CREATE DATABASE shramii_test")


@pytest.fixture
def call(monkeypatch):
    cli.seed()

    def run(visit, replies, llm_replies=None, answer=None, review=None):
        def fake_extract(reply, *_):
            found = (llm_replies or {})[reply]
            if isinstance(found, Exception):
                raise found
            return CustomerReply(**{"intent": "give_details", "language": "en", **found})

        monkeypatch.setattr(llm, "extract_reply", fake_extract)
        monkeypatch.setattr(rag, "answer", lambda q, lang: (answer, []))
        state = cli.run_graph([visit], ScriptedPhone({visit: replies}, echo=False), lambda c: review or {}, "test")
        return state["outcomes"][0]

    return run
