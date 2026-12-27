from datetime import timedelta

from app import mongo, pg

FULL = {"problem": "not working", "landmark": "City Mall"}


def responses(visit):
    with pg.connect() as conn:
        rows = conn.execute("SELECT response FROM call_responses WHERE visit_id = %s ORDER BY id", (visit,)).fetchall()
    return [r["response"] for r in rows]


def slot_of(visit):
    return pg.get_visit(visit)["slot"]


def test_1_wrong_key_then_recovers(call):
    out = call(1, ["7", "1", "x"], {"x": FULL})
    assert responses(1) == ["wrong_key", "confirm"] and out["decision"] == "confirm"


def test_1_wrong_key_twice_goes_to_human(call):
    assert call(1, ["7", "9"])["sent_to_human"]


def test_2_no_answer_is_saved_and_held(call):
    out = call(3, [None, None])
    assert responses(3) == ["no_answer", "no_answer"] and out["sent_to_human"]
    held = [r for r in pg.schedule_by_technician(pg.tomorrow()) if r["customer"] == "Priya Nair"]
    assert held[0]["status"] == "on_hold"


def test_3_not_home_frees_slot_and_rebooks(call):
    day = pg.tomorrow() + timedelta(days=1)
    out = call(4, ["1", "away", "new"], {"away": {"intent": "not_home"},
                                          "new": {**FULL, "slot_options": ["09-11"], "preferred_date": day}})
    visit = pg.get_visit(4)
    assert out["decision"] == "reschedule" and (visit["slot"], visit["visit_date"]) == ("09-11", day)


def test_3_not_home_then_silence_leaves_slot_free(call):
    out = call(4, ["1", "away", None], {"away": {"intent": "not_home"}})
    assert out["sent_to_human"] and slot_of(4) is None


def test_4_vague_time_gets_exact_offer(call):
    out = call(5, ["1", "vague", "exact"], {"vague": {"slot_options": ["14-16", "16-18"]},
                                             "exact": {**FULL, "slot_options": ["14-16"]}})
    assert out["decision"] == "reschedule" and slot_of(5) == "14-16"


def test_4_always_vague_goes_to_human(call):
    out = call(5, ["1", "v", "v", "v"], {"v": {"slot_options": ["14-16", "16-18"]}})
    assert out["sent_to_human"] and slot_of(5) == "11-13"


def test_5_full_slot_offers_nearest(call):
    out = call(6, ["3", "full", "ok"], {"full": {**FULL, "slot_options": ["09-11"]}, "ok": {"slot_options": ["16-18"]}})
    transcript = mongo.db().calls.find_one({"visit_id": 6})["transcript"]
    assert any("slot is full" in (t["text"] or "") for t in transcript)
    assert out["decision"] == "reschedule" and slot_of(6) == "16-18"


def test_6_burning_smell_is_urgent_without_the_llm(call):
    out = call(7, ["1", "There is a burning smell"])
    assert out["priority"] == "urgent" and mongo.human_cases()[0]["visit_id"] == 7


def test_7_unknown_question_goes_to_human(call):
    out = call(8, ["1", "q"], {"q": {"intent": "question", "question": "How much will the repair cost?"}}, answer=None)
    assert out["sent_to_human"] and "How much will the repair cost?" in out["reason"]


def test_7_known_question_is_answered_and_call_continues(call):
    out = call(1, ["1", "q", "x"], {"q": {"intent": "question", "question": "Warranty?"}, "x": FULL}, answer="30 days.")
    transcript = mongo.db().calls.find_one({"visit_id": 1})["transcript"]
    assert out["decision"] == "confirm" and sum("30 days." in (t["text"] or "") for t in transcript) == 1


def test_8_do_not_call_blocks_the_next_call(call):
    assert call(9, ["1", "Do not call me again"])["sent_to_human"]
    again = call(9, ["1"])
    assert "do-not-call" in again["reason"] and responses(9) == ["confirm"]


def test_model_failure_goes_to_human(call):
    out = call(1, ["1", "x"], {"x": TimeoutError()})
    assert out["sent_to_human"] and "TimeoutError" in out["reason"]


def test_cancel_fills_slot_from_waiting_list(call):
    call(10, ["2"])
    filled = [r for r in pg.schedule_by_technician(pg.tomorrow()) if r["status"] == "provisional"]
    assert slot_of(10) is None and len(filled) == 2


def test_human_release_refills_from_waiting_list(call):
    call(3, [None, None], review={3: "release"})
    rows = pg.schedule_by_technician(pg.tomorrow())
    assert any(r["customer"].startswith("Suresh") and r["slot"] == "09-11" for r in rows)
