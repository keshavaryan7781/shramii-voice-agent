import json
from datetime import timedelta

from app import cli, llm, mongo, pg, rag
from app.models import CustomerReply
from app.phone import ScriptedPhone


def test_full_day(monkeypatch):
    day_after = pg.tomorrow() + timedelta(days=1)
    by_start = {
        "Do you give any": {"intent": "question", "question": "Is there a warranty on repairs?"},
        "Okay. The washing": {"problem": "not draining", "landmark": "City Mall", "slot_options": ["09-11"]},
        "फ्रिज": {"problem": "not cooling", "landmark": "Shiv Mandir", "slot_options": ["09-11"], "language": "hi"},
        "Actually": {"intent": "not_home"},
        "Day after": {"problem": "loud noise", "landmark": "post office", "slot_options": ["09-11"], "preferred_date": day_after},
        "Come sometime": {"slot_options": ["14-16", "16-18"]},
        "2 to 4": {"problem": "leaking", "landmark": "Metro Gate 2", "slot_options": ["14-16"]},
        "Tomorrow 9": {"problem": "no flow", "landmark": "Green Park school", "slot_options": ["09-11"], "preferred_date": pg.tomorrow()},
        "Okay, 11": {"slot_options": ["11-13"]},
        "How much": {"intent": "question", "question": "How much will the repair cost?"},
    }

    def fake_extract(reply, *_):
        found = next(v for k, v in by_start.items() if reply.startswith(k))
        return CustomerReply(**{"intent": "give_details", "language": "en", **found})

    monkeypatch.setattr(llm, "extract_reply", fake_extract)
    monkeypatch.setattr(rag, "answer", lambda q, lang: ("30-day warranty." if "warranty" in q else None, []))
    cli.seed()
    scenarios = json.loads(cli.SCENARIOS.read_text())
    state = cli.run_graph([s["visit"] for s in scenarios], ScriptedPhone({s["visit"]: s["replies"] for s in scenarios}),
                          cli.scripted_review, "test")
    cli.print_schedule()

    decisions = {o["visit_id"]: o["decision"] for o in state["outcomes"]}
    assert decisions == {1: "confirm", 2: "confirm", 3: "send_to_human", 4: "reschedule", 5: "reschedule", 6: "reschedule",
                         7: "send_to_human", 8: "send_to_human", 9: "send_to_human", 10: "cancel"}
    assert [c["visit_id"] for c in mongo.human_cases()][0] == 7
    assert {f["customer"] for f in state["fills"] if f["decision"] == "fill_from_waiting_list"} >= {"Anil Kapoor (W)", "Suresh Patil (W)"}
