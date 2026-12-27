# Voice AI agent for repair visit confirmation

Calls 10 customers (simulated in text), confirms tomorrow's repair visits, collects details in Hindi or English, answers questions from an FAQ, and builds the schedule for 3 technicians. Anything urgent or unclear goes to a person.

- [Flow diagram](docs/flow.md)
- [Integration design](docs/integration.md)
- Test case results: `results/test_cases.md`, written by the `run` command
- [Fine-tuning samples](data/finetune_samples.jsonl)

## Setup

Needs Docker and Python 3.11 or newer.

```bash
docker compose up -d --wait
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`: one provider key, `LANGSMITH_API_KEY`, and `MODEL` in `provider:model` form, for example `google_genai:gemini-3.5-flash-lite`. Set `LANGSMITH_ENDPOINT` to match your LangSmith region (US by default). The first FAQ question downloads a small embedding model.

## Commands

| Command | What it does |
|---|---|
| `.venv/bin/python -m app.cli run` | Resets the data, makes all 10 calls, builds the schedule, saves the results |
| `.venv/bin/python -m app.cli run --review` | Same, but you decide the human cases |
| `.venv/bin/python -m app.cli call 5` | You play the customer for visit 5 (run `seed` first for fresh data) |
| `.venv/bin/python -m app.cli queries` | Shows the SQL query, the MongoDB query and one saved document |
| `.venv/bin/python -m app.cli fail` | Resets the data and makes a deliberately failed LangSmith trace |
| `.venv/bin/python -m app.cli seed` | Resets both databases to the mock data |
| `.venv/bin/python -m pytest` | Tests, using separate databases and a fake LLM (no key needed) |

## How it works

| File | Role |
|---|---|
| `app/graph.py` | The LangGraph flow and all routing |
| `app/llm.py`, `app/models.py` | LangChain prompts, model calls and the JSON format |
| `app/rag.py` | FAQ and price list search |
| `app/rules.py` | Danger and do-not-call checks that work without the LLM |
| `app/pg.py`, `app/mongo.py` | Database access |
| `app/phone.py` | Simulated phone line |

**The LLM understands language; plain code makes decisions.** The LLM turns replies into JSON and writes FAQ answers. Routing, booking and the one-line reasons are ordinary Python, so the same input always gives the same decision and each one can be explained.

**What happens in each test case**

| Case | Handling |
|---|---|
| 1. Presses 7 | Saved as a wrong key, menu repeated; a second wrong key goes to a human |
| 2. No answer | Called twice, both saved, then a human; the slot is held and no technician is sent |
| 3. "I will not be home" | Overrides the earlier 1: slot freed at once, new time requested |
| 4. "After lunch, maybe" | Offers the exact free afternoon slots; a human after two failed offers |
| 5. Slot is full | Offers the two nearest free slots |
| 6. Burning smell | Safety advice, then an urgent human case; repair advice is never given |
| 7. Repair cost | Says it does not know and hands over. The price list has only fixed fees, and those must not be passed off as a repair quote |
| 8. "Do not call me again" | Number blocked for future calls; a human decides about the visit |

**RAG.** Each FAQ or price section is one chunk. The three closest go to the LLM, which must say whether they directly answer the question. If not, the customer is told so and the case goes to a human.

## Why two databases

**PostgreSQL** holds customers, visits, technicians, the waiting list, call responses and the schedule. These have fixed fields, refer to each other, and must never contradict. The schema is in [db/schema.sql](db/schema.sql).

**MongoDB** holds transcripts, extracted JSON and decision logs. Their length and fields differ from call to call, each is read as a whole, and they are written once and not joined.

**No double booking.** The `schedule` table has `UNIQUE (technician_id, visit_date, slot)`. The code does not check first and book afterwards, because two calls could both pass the check. It tries to book, and PostgreSQL rejects the loser. `tests/test_booking.py` sends 8 requests for one place at once and exactly one wins.

## Known limits

- Calls are text only, one at a time, with no telephony.
- Customers added from the waiting list are marked `provisional`, since they still need their own confirmation call.
- Technicians are treated as able to repair any appliance, and travel time is ignored.
- A paused run is kept in memory, so it is lost if the program stops during human review.
- Danger words also match "no burning smell". That costs an extra human check, which is the safer mistake.
