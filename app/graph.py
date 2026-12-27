from datetime import date, timedelta
from typing import Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app import llm, mongo, pg, rag, rules
from app.messages import FIELDS, text

MAX_CALL_ATTEMPTS = 2
MAX_WRONG_KEYS = 2
MAX_SLOT_OFFERS = 2
MAX_TURNS = 7
BOOKING_WINDOW_DAYS = 14


class State(TypedDict, total=False):
    queue: list[int]
    outcomes: list[dict]
    fills: list[dict]
    visit: dict
    language: str
    choice: str | None
    needs_new_slot: bool
    prompt: str
    reply: str | None
    details: dict
    wanted_date: date | None
    slot_options: list[str]
    question: str | None
    answer: str
    moved: bool
    turns: int
    slot_offers: int
    transcript: list[dict]
    extracted: list[dict]
    outcome: dict


def _phone(config: RunnableConfig):
    return config["configurable"]["phone"]


def _line(who: str, words: str | None) -> dict:
    return {"speaker": who, "text": words}


def _outcome(decision: str, reason: str, status: str, slot_status: str = "on_hold", human: bool = False,
             priority: str = "normal", say: str | None = None) -> dict:
    return {"decision": decision, "reason": reason, "status": status, "slot_status": slot_status,
            "sent_to_human": human, "priority": priority, "say": say}


def _to_human(reason: str, say: str | None = "handoff", priority: str = "normal") -> Command:
    return Command(goto="human_handoff",
                   update={"outcome": _outcome("send_to_human", reason, "needs_human", human=True,
                                               priority=priority, say=say)})


def next_visit(state: State) -> Command[Literal["call_customer", "human_handoff", "decide_schedule"]]:
    if not state["queue"]:
        return Command(goto="decide_schedule")
    visit = pg.get_visit(state["queue"][0])
    fresh = {"queue": state["queue"][1:], "visit": visit, "language": visit["language"], "choice": None,
             "needs_new_slot": False, "prompt": "", "reply": None, "details": {}, "wanted_date": None,
             "slot_options": [], "question": None, "answer": "", "moved": False, "turns": 0, "slot_offers": 0, "transcript": [],
             "extracted": [], "outcome": {}}
    if visit["do_not_call"]:
        stop = _to_human("Customer is on the do-not-call list, so no call was made.", say=None)
        return Command(goto=stop.goto, update={**fresh, **stop.update})
    return Command(goto="call_customer", update=fresh)


def call_customer(state: State, config: RunnableConfig) -> Command[
        Literal["ask_customer", "understand_reply", "end_call", "human_handoff"]]:
    phone, visit, lang = _phone(config), state["visit"], state["language"]
    log, unanswered, wrong, attempt = list(state["transcript"]), 0, 0, 0
    message = menu = text("menu", lang, name=visit["name"], appliance=visit["appliance"], slot=visit["slot"])

    while True:
        attempt += 1
        phone.say(visit["id"], message)
        heard = phone.hear(visit["id"])
        log += [_line("agent", message), _line("customer", heard)]
        key = (heard or "").strip()

        if not key:
            pg.save_response(visit["id"], attempt, "no_answer", None)
            unanswered += 1
            if unanswered >= MAX_CALL_ATTEMPTS:
                stop = _to_human(f"No answer after {MAX_CALL_ATTEMPTS} attempts, so the visit is unconfirmed.", say=None)
                return Command(goto=stop.goto, update={**stop.update, "transcript": log})
            message = menu
        elif key in ("1", "3"):
            choice = "confirm" if key == "1" else "reschedule"
            pg.save_response(visit["id"], attempt, choice, key)
            prompt = text("ask_confirmed" if key == "1" else "ask_reschedule", lang)
            return Command(goto="ask_customer", update={"choice": choice, "needs_new_slot": key == "3",
                                                        "prompt": prompt, "transcript": log})
        elif key == "2":
            pg.save_response(visit["id"], attempt, "cancel", key)
            return Command(goto="end_call", update={"transcript": log, "outcome": _cancelled()})
        elif any(ch.isalpha() for ch in key):
            pg.save_response(visit["id"], attempt, "speech", key)
            return Command(goto="understand_reply", update={"prompt": message, "reply": key, "transcript": log})
        else:
            pg.save_response(visit["id"], attempt, "wrong_key", key)
            wrong += 1
            if wrong >= MAX_WRONG_KEYS:
                stop = _to_human(f"Pressed a wrong key {MAX_WRONG_KEYS} times, so the choice is unclear.")
                return Command(goto=stop.goto, update={**stop.update, "transcript": log})
            message = text("wrong_key", lang)


def _cancelled() -> dict:
    return _outcome("cancel", "Customer cancelled, so the slot was freed.", "cancelled", say="cancelled")


def ask_customer(state: State, config: RunnableConfig) -> Command[Literal["understand_reply", "human_handoff"]]:
    if state["turns"] >= MAX_TURNS:
        return _to_human(f"Details still incomplete after {MAX_TURNS} questions.")
    phone, visit_id = _phone(config), state["visit"]["id"]
    phone.say(visit_id, state["prompt"])
    heard = phone.hear(visit_id)
    log = state["transcript"] + [_line("agent", state["prompt"]), _line("customer", heard)]
    if not (heard or "").strip():
        stop = _to_human("Customer went silent before giving all details.", say=None)
        return Command(goto=stop.goto, update={**stop.update, "transcript": log})
    return Command(goto="understand_reply", update={"reply": heard, "transcript": log, "turns": state["turns"] + 1})


def understand_reply(state: State) -> Command[
        Literal["answer_question", "arrange_slot", "ask_customer", "end_call", "human_handoff"]]:
    visit, reply = state["visit"], state["reply"]

    danger, no_calls = rules.is_dangerous(reply), rules.wants_no_calls(reply)
    result = None
    if not (danger or no_calls):
        booked = f"{visit['visit_date']} {visit['slot']}" if visit["slot"] else "no slot"
        try:
            result = llm.extract_reply(reply, state["prompt"], visit["appliance"], booked)
        except Exception as error:
            return _to_human(f"The AI model could not process the reply ({type(error).__name__}).")
        danger, no_calls = result.urgent, result.intent == "do_not_call"

    update: dict = {}
    if result:
        update["extracted"] = state["extracted"] + [result.model_dump(mode="json")]
        update["language"] = result.language
        found = {k: v for k, v in (("problem", result.problem), ("landmark", result.landmark)) if v}
        update["details"] = {**state["details"], **found}
        update["slot_options"] = sorted(set(result.slot_options))
        update["wanted_date"] = result.preferred_date or state["wanted_date"]

    def go(command: Command) -> Command:
        return Command(goto=command.goto, update={**update, **(command.update or {})})

    if no_calls:
        pg.set_do_not_call(visit["customer_id"])
    if danger:
        reason = "Possible danger reported (such as burning, smoke or shock); a person must call now."
        if no_calls:
            reason = "Possible danger reported, but the customer also asked for no more calls; a person must decide."
        update["details"] = {**state["details"], "problem": (result and result.problem) or reply}
        return go(_to_human(reason, say="danger", priority="urgent"))
    if no_calls:
        return go(_to_human("Customer asked not to be called again; a person must decide about the visit without calling.",
                            say="do_not_call"))
    if result.intent == "cancel":
        return go(Command(goto="end_call", update={"outcome": _cancelled()}))
    if result.intent == "question" and result.question:
        return go(Command(goto="answer_question", update={"question": result.question}))
    if result.intent == "not_home":
        pg.release(visit["id"])
        update.update(needs_new_slot=True, visit={**visit, "slot": None, "visit_date": None})
        if not result.slot_options:
            return go(Command(goto="ask_customer", update={"prompt": text("ask_new_time", result.language)}))
    if result.intent == "unclear" and not (found or result.slot_options or result.preferred_date):
        return go(_to_human("The reply could not be understood."))
    return go(Command(goto="arrange_slot"))


def answer_question(state: State) -> Command[Literal["arrange_slot", "human_handoff"]]:
    try:
        answer, sources = rag.answer(state["question"], state["language"])
    except Exception as error:
        return _to_human(f"The FAQ lookup failed ({type(error).__name__}).")
    if answer is None:
        return _to_human(f"Question not covered by our FAQ or price list: \"{state['question']}\"", say="unknown_answer")
    mongo.log_decision(state["visit"]["id"], state["visit"]["name"], "answer_from_faq",
                       f"Answer found in our documents for: \"{state['question']}\"", retrieved=sources)
    return Command(goto="arrange_slot", update={"answer": answer + " "})


def arrange_slot(state: State) -> Command[Literal["ask_customer", "end_call", "human_handoff"]]:
    visit, lang, options = state["visit"], state["language"], state["slot_options"]
    day = state["wanted_date"] or visit["visit_date"] or pg.tomorrow()
    needs_new, offers = state["needs_new_slot"], state["slot_offers"]
    moved = state["moved"]

    def ask(message: str, **update) -> Command:
        return Command(goto="ask_customer", update={
            "prompt": state["answer"] + message, "answer": "", "slot_options": [], "visit": visit,
            "needs_new_slot": needs_new, "moved": moved, **update})

    if not pg.tomorrow() <= day <= date.today() + timedelta(days=BOOKING_WINDOW_DAYS):
        if offers >= MAX_SLOT_OFFERS:
            return _to_human("Customer wants a date outside the booking window.")
        return ask(text("bad_date", lang), wanted_date=None, slot_offers=offers + 1)

    if state["wanted_date"] and state["wanted_date"] != visit["visit_date"]:
        needs_new = True

    has_slot_already = visit["slot"] in options and day == visit["visit_date"]
    if options and has_slot_already:
        needs_new = False
    elif options:
        technician = pg.book(visit["id"], day, options[0]) if len(options) == 1 else None
        if technician:
            visit = {**visit, "slot": options[0], "visit_date": day}
            needs_new, moved = False, True
        else:
            if offers >= MAX_SLOT_OFFERS:
                return _to_human(f"No exact free slot agreed after {MAX_SLOT_OFFERS} offers.")
            free = pg.free_slots(day)
            matching = [s for s in options if s in free]
            offered = matching if len(options) > 1 and matching else rules.nearest(options[0], free)
            if not offered:
                return _to_human(f"No free slots at all on {day}.")
            key = "offer_vague" if len(options) > 1 and matching else "offer_full"
            joiner = " या " if lang == "hi" else " or "
            return ask(text(key, lang, day=day, slots=joiner.join(offered)), slot_offers=offers + 1)

    missing = [f for f in ("problem", "landmark") if f not in state["details"]] + (["slot"] if needs_new else [])
    if missing:
        joiner = " और " if lang == "hi" else " and "
        return ask(text("ask_missing", lang, fields=joiner.join(FIELDS[f][lang] for f in missing)))

    decision, status = ("reschedule", "rescheduled") if moved else ("confirm", "confirmed")
    reason = (f"Customer chose {visit['slot']} on {visit['visit_date']} and a technician is free." if moved
              else "Customer confirmed the booked slot and gave all details.")
    outcome = _outcome(decision, reason, status, slot_status="confirmed", say="done")
    return Command(goto="end_call", update={"visit": visit, "outcome": outcome})


def human_handoff(state: State) -> Command[Literal["end_call"]]:
    visit, outcome = state["visit"], state["outcome"]
    mongo.log_decision(visit["id"], visit["name"], outcome["decision"], outcome["reason"], sent_to_human=True,
                       priority=outcome["priority"])
    return Command(goto="end_call")


def end_call(state: State, config: RunnableConfig) -> Command[Literal["next_visit"]]:
    visit, outcome, log = state["visit"], state["outcome"], list(state["transcript"])
    pg.save_outcome(visit["id"], outcome["status"], outcome["slot_status"], outcome["reason"],
                    state["details"].get("problem"), state["details"].get("landmark"))
    if outcome["decision"] == "cancel":
        pg.release(visit["id"])
    if not outcome["sent_to_human"]:
        mongo.log_decision(visit["id"], visit["name"], outcome["decision"], outcome["reason"])
    if outcome["say"]:
        technician = pg.technician_for(visit["id"])
        goodbye = state["answer"] + text(outcome["say"], state["language"], technician=technician, day=visit["visit_date"], slot=visit["slot"])
        _phone(config).say(visit["id"], goodbye)
        log.append(_line("agent", goodbye))
    result = {"visit_id": visit["id"], "customer": visit["name"],
              **{k: outcome[k] for k in ("decision", "reason", "sent_to_human", "priority")}}
    mongo.save_call({**result, "transcript": log, "extracted": state["extracted"], "details": state["details"]})
    return Command(goto="next_visit", update={"outcomes": state.get("outcomes", []) + [result]})


def decide_schedule(state: State) -> Command[Literal["human_review", "__end__"]]:
    fills = pg.fill_from_waiting_list(pg.tomorrow())
    for f in fills:
        mongo.log_decision(f["visit_id"], f["customer"], f["decision"], f["reason"])
    waiting = any(o["sent_to_human"] and not o.get("human_action") for o in state.get("outcomes", []))
    return Command(goto="human_review" if waiting else END, update={"fills": state.get("fills", []) + fills})


def human_review(state: State) -> Command[Literal["decide_schedule", "__end__"]]:
    cases = [o for o in state["outcomes"] if o["sent_to_human"]]
    answers = interrupt({"cases": sorted(cases, key=lambda c: c["priority"] != "urgent")})["answers"]
    outcomes, released = [], False
    for o in state["outcomes"]:
        if o["sent_to_human"]:
            action = answers.get(str(o["visit_id"]), "hold")
            if action == "confirm" and not pg.technician_for(o["visit_id"]):
                action = "hold"
            if action == "release":
                pg.release(o["visit_id"])
                released = True
            elif action == "confirm":
                pg.save_outcome(o["visit_id"], "confirmed", "confirmed", "Confirmed by a team member.")
            mongo.log_decision(o["visit_id"], o["customer"], f"human_{action}", "Decided by a team member in review.")
            o = {**o, "human_action": action}
        outcomes.append(o)
    return Command(goto="decide_schedule" if released else END, update={"outcomes": outcomes})


def build_graph():
    graph = StateGraph(State)
    for node in (next_visit, call_customer, ask_customer, understand_reply, answer_question, arrange_slot,
                 human_handoff, end_call, decide_schedule, human_review):
        graph.add_node(node)
    graph.add_edge(START, "next_visit")
    return graph.compile(checkpointer=InMemorySaver())
