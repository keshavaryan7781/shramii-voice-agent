import argparse
import json
import os
import uuid

from langgraph.types import Command

from app import mongo, pg
from app.config import ROOT
from app.graph import build_graph
from app.phone import KeyboardPhone, ScriptedPhone

SCENARIOS = ROOT / "data/scenarios.json"
DEMO_REVIEW = {3: "release"}


def run_graph(queue, phone, review, name):
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4()), "phone": phone}, "recursion_limit": 500,
              "run_name": name, "tags": [name]}
    state = graph.invoke({"queue": queue, "outcomes": [], "fills": []}, config)
    while state.get("__interrupt__"):
        cases = state["__interrupt__"][0].value["cases"]
        answers = {str(visit_id): action for visit_id, action in review(cases).items()}
        state = graph.invoke(Command(resume={"answers": answers}), config)
    return state


def print_cases(cases):
    print("\n=== Paused for a human ===")
    for c in cases:
        print(f"  [{c['priority']}] visit {c['visit_id']} {c['customer']}: {c['reason']}")


def scripted_review(cases):
    print_cases(cases)
    print(f"  Scripted reviewer: {DEMO_REVIEW}, hold the rest")
    return DEMO_REVIEW


def ask_review(cases):
    print_cases(cases)
    answers = {}
    for c in cases:
        choice = input(f"  Visit {c['visit_id']}: confirm / hold / release? [hold] ").strip().lower()
        answers[c["visit_id"]] = choice if choice in ("confirm", "release") else "hold"
    return answers


def seed():
    pg.seed()
    mongo.reset()


def print_schedule():
    print(f"\n=== Schedule for {pg.tomorrow()} (PostgreSQL) ===")
    for r in pg.schedule_by_technician(pg.tomorrow()):
        print(f"  {r['technician']:<8} {r['slot']}  {r['customer']:<17} {r['appliance']:<16} {r['status']:<12} {r['reason'] or ''}")


def cmd_run(args):
    seed()
    scenarios = json.loads(SCENARIOS.read_text())
    state = run_graph([s["visit"] for s in scenarios], ScriptedPhone({s["visit"]: s["replies"] for s in scenarios}),
                      ask_review if args.review else scripted_review, "full-day-run")
    print("\n=== Waiting list decisions ===")
    for f in state["fills"]:
        print(f"  {f['customer']}: {f['decision']} - {f['reason']}")
    print_schedule()
    write_results(scenarios, state)


def write_results(scenarios, state):
    outcomes = {o["visit_id"]: o for o in state["outcomes"]}
    lines = ["# Test case results", "", f"Written by `python -m app.cli run` using `{os.getenv('MODEL')}`.",
             "Customer replies are scripted; everything the agent does is real output.", "",
             "| Case | Decision | Human? | Reason |", "|---|---|---|---|"]
    for s in scenarios:
        o = outcomes[s["visit"]]
        human = o["priority"] if o["sent_to_human"] else "no"
        lines.append(f"| {s['case']} | {o['decision']} | {human} | {o['reason']} |")
    for s in scenarios:
        call = mongo.db().calls.find_one({"visit_id": s["visit"]})
        lines += ["", f"## {s['case']} (visit {s['visit']})", ""]
        lines += [f"- **{t['speaker'].title()}:** {t['text'] or '(no answer)'}" for t in call["transcript"]]
        if call["extracted"]:
            lines += ["", "Extracted JSON:", "```json",
                      *(json.dumps(e, ensure_ascii=False) for e in call["extracted"]), "```"]
    (ROOT / "results/test_cases.md").write_text("\n".join(lines) + "\n")
    print("\nSaved results/test_cases.md")


def cmd_call(args):
    run_graph([args.visit], KeyboardPhone(), ask_review, "interactive-call")
    print_schedule()


def cmd_fail(args):
    from app import llm
    os.environ["MODEL"] = os.environ["MODEL"].split(":")[0] + ":no-such-model"
    seed()
    print("1) In the graph: the error is caught and the customer goes to a human")
    run_graph([1], ScriptedPhone({1: ["1", "The machine is not draining, near City Mall"]}),
              lambda cases: print_cases(cases) or {}, "handled-model-failure")
    print("\n2) The same model call without that safety net (this trace is marked as failed)")
    try:
        llm.extract_reply("The machine is not draining", "What is the problem?", "washing machine", "tomorrow")
    except Exception as error:
        print(f"  Failed as intended: {type(error).__name__}")


def cmd_queries(args):
    print("--- SQL ---\n" + (ROOT / "db/queries.sql").read_text())
    print_schedule()
    print(f"\n--- MongoDB: db.decisions.find({json.dumps(mongo.HUMAN_CASES_QUERY)}) ---")
    for c in mongo.human_cases():
        print(f"  [{c['priority']}] visit {c['visit_id']} {c['customer']}: {c['reason']}")
    print("\n--- One saved call document ---")
    print(json.dumps(mongo.db().calls.find_one({"extracted.0": {"$exists": True}}), default=str, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(required=True)
    sub.add_parser("seed", help="reset both databases to the mock data").set_defaults(func=lambda a: seed())
    run = sub.add_parser("run", help="full day: 10 calls including the 8 test cases")
    run.add_argument("--review", action="store_true", help="make the human decisions yourself")
    run.set_defaults(func=cmd_run)
    call = sub.add_parser("call", help="play the customer for one visit")
    call.add_argument("visit", type=int, choices=range(1, 11))
    call.set_defaults(func=cmd_call)
    sub.add_parser("queries", help="show the demo queries").set_defaults(func=cmd_queries)
    sub.add_parser("fail", help="produce a failed trace").set_defaults(func=cmd_fail)
    args = parser.parse_args()
    if args.func in (cmd_run, cmd_call, cmd_fail) and not os.getenv("MODEL"):
        parser.exit(1, "MODEL is empty. Fill in .env first (see .env.example).\n")
    args.func(args)


if __name__ == "__main__":
    main()
