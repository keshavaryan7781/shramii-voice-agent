from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from app import cli, pg, rules


def test_database_rejects_double_booking():
    cli.seed()
    with pytest.raises(psycopg.errors.UniqueViolation), pg.connect() as conn:
        conn.execute("UPDATE schedule SET technician_id = 1, slot = '09-11' WHERE visit_id = 2")


def test_eight_simultaneous_requests_for_one_free_place():
    cli.seed()
    visits = [1, 2, 3, 4, 5, 7, 9, 10]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda v: pg.book(v, pg.tomorrow(), "14-16"), visits))
    assert [r for r in results if r] == ["Lakshmi"]


@pytest.mark.parametrize("text", ["burning smell", "smoke is coming", "जलने की बदबू", "jalne ki badbu", "स्विच में करंट"])
def test_danger_words(text):
    assert rules.is_dangerous(text)


@pytest.mark.parametrize("text", ["मंदिर के आगे", "not cooling", "near the bakery"])
def test_not_danger(text):
    assert not rules.is_dangerous(text)


def test_do_not_call_wording():
    assert rules.wants_no_calls("Don't call me again") and not rules.wants_no_calls("Don't call before 10")
