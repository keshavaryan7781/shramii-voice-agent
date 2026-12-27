# Integration design: plugging into an existing booking platform

```mermaid
flowchart LR
    BP[Booking platform] -- "webhook: visit.created / visit.changed" --> GW[Agent API]
    GW --> QU[(Job queue)]
    QU --> AG[LangGraph workers]
    AG -- place call --> TP[Telephony: Twilio / Exotel]
    TP -- "webhook: key press, speech, status" --> GW
    AG --> PG[(PostgreSQL)]
    AG --> MG[(MongoDB)]
    PG -- outbox --> BP
    AG -- urgent case --> HU[Human support desk]
    HU -- decision --> GW
```

The booking platform stays the owner of customers and visits. The agent keeps a copy, and reports changes back.

**APIs**

| Direction | Endpoint | Purpose |
|---|---|---|
| Agent → platform | `GET /visits?date=` | Load tomorrow's visits each evening |
| Agent → platform | `PATCH /visits/{id}` | Send back confirmed, moved or cancelled |
| Platform → agent | `POST /call-batches` | Start calls for a date |
| Support desk → agent | `POST /cases/{id}/decision` | confirm / hold / release; resumes the paused graph |

**Webhooks** (all signed; the signature is checked before anything else)

| Event | From | What we do |
|---|---|---|
| `visit.created`, `visit.changed` | Platform | Update our copy; skip the call if the visit was cancelled |
| `call.input`, `call.status` | Telephony | Resume that call's graph with the key, speech or no-answer |
| `case.created` | Agent | Alert the support desk; urgent cases also page someone |

**Database tables.** Existing: `customers`, `visits`, `technicians`, `waiting_list`, `call_responses`, `schedule` (unique on technician + date + slot). To add: `webhook_events` (event ID as primary key), `outbox` (updates still to be sent to the platform). MongoDB: `calls`, `decisions`.

**Failure handling**

| Failure | Handling |
|---|---|
| Same webhook arrives twice | Its ID is already in `webhook_events`, so it is ignored |
| Platform API is down | The change waits in `outbox`, saved in the same transaction as the booking, and is retried with growing delays |
| Two calls want one slot | The unique constraint lets one win; the other customer is offered the nearest free slots |
| LLM is slow or down | Time out, retry, then send to a human; danger and do-not-call rules work without the LLM |
| Worker crashes mid-call | Graph state is saved in PostgreSQL (replacing the demo's in-memory checkpointer), so another worker resumes |
| Call drops or no answer | Retry later within allowed hours, then a human; the technician is not sent |
| Platform and agent disagree | The platform wins; a nightly check lists differences for a person |

**Privacy.** Do-not-call is checked just before every dial and sent back to the platform. Phone numbers are masked in logs and traces, and transcripts are deleted after a set period.
