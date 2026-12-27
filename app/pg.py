import json
from datetime import date, timedelta

import psycopg
from psycopg.rows import dict_row

from app.config import POSTGRES_URL, ROOT, SLOTS


def connect():
    return psycopg.connect(POSTGRES_URL, row_factory=dict_row)


def tomorrow() -> date:
    return date.today() + timedelta(days=1)


def seed() -> None:
    data = json.loads((ROOT / "data/seed.json").read_text())
    with connect() as conn, conn.cursor() as cur:
        cur.execute((ROOT / "db/schema.sql").read_text())
        cur.executemany("INSERT INTO technicians VALUES (%s, %s)", data["technicians"])
        cur.executemany("INSERT INTO customers VALUES (%s, %s, %s, %s)", data["customers"])
        for v in data["visits"]:
            cur.execute("INSERT INTO visits (id, customer_id, appliance) VALUES (%s, %s, %s)",
                        (v["id"], v["customer"], v["appliance"]))
            cur.execute("INSERT INTO schedule (visit_id, technician_id, visit_date, slot) VALUES (%s, %s, %s, %s)",
                        (v["id"], v["technician"], tomorrow(), v["slot"]))
        cur.execute("SELECT setval('visits_id_seq', (SELECT max(id) FROM visits))")
        for w in data["waiting_list"]:
            cur.execute("""INSERT INTO waiting_list (id, customer_id, appliance, problem, preferred_slots, joined_at)
                           VALUES (%s, %s, %s, %s, %s, now() - make_interval(hours => %s))""",
                        (w["id"], w["customer"], w["appliance"], w["problem"], w["preferred"], 24 - w["id"]))


def get_visit(visit_id: int) -> dict:
    with connect() as conn:
        return conn.execute("""SELECT v.id, v.customer_id, v.appliance, c.name, c.language, c.do_not_call,
                                      s.slot, s.visit_date
                               FROM visits v JOIN customers c ON c.id = v.customer_id
                               LEFT JOIN schedule s ON s.visit_id = v.id
                               WHERE v.id = %s""", (visit_id,)).fetchone()


def save_response(visit_id: int, attempt: int, response: str, raw: str | None) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO call_responses (visit_id, attempt, response, raw_input) VALUES (%s, %s, %s, %s)",
                     (visit_id, attempt, response, raw))


def set_do_not_call(customer_id: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def save_outcome(visit_id: int, status: str, slot_status: str, reason: str,
                 problem: str | None = None, landmark: str | None = None) -> None:
    with connect() as conn:
        conn.execute("""UPDATE visits SET status = %s, problem = COALESCE(%s, problem),
                        landmark = COALESCE(%s, landmark) WHERE id = %s""", (status, problem, landmark, visit_id))
        conn.execute("UPDATE schedule SET status = %s, reason = %s WHERE visit_id = %s", (slot_status, reason, visit_id))


def technician_for(visit_id: int) -> str | None:
    with connect() as conn:
        row = conn.execute("""SELECT t.name FROM schedule s JOIN technicians t ON t.id = s.technician_id
                              WHERE s.visit_id = %s""", (visit_id,)).fetchone()
    return row["name"] if row else None


def free_slots(day: date) -> list[str]:
    with connect() as conn:
        rows = conn.execute("""SELECT x.slot FROM unnest(%s::text[]) AS x(slot) CROSS JOIN technicians t
                               WHERE NOT EXISTS (SELECT 1 FROM schedule s WHERE s.technician_id = t.id
                                                 AND s.visit_date = %s AND s.slot = x.slot)
                               GROUP BY x.slot ORDER BY x.slot""", (SLOTS, day)).fetchall()
    return [r["slot"] for r in rows]


def _reserve(conn, visit_id: int, day: date, slot: str) -> str | None:
    for tech in conn.execute("SELECT id, name FROM technicians ORDER BY id").fetchall():
        try:
            with conn.transaction():
                conn.execute("""INSERT INTO schedule (visit_id, technician_id, visit_date, slot)
                                VALUES (%s, %s, %s, %s)
                                ON CONFLICT (visit_id) DO UPDATE SET technician_id = EXCLUDED.technician_id,
                                    visit_date = EXCLUDED.visit_date, slot = EXCLUDED.slot""",
                             (visit_id, tech["id"], day, slot))
            return tech["name"]
        except psycopg.errors.UniqueViolation:
            continue
    return None


def book(visit_id: int, day: date, slot: str) -> str | None:
    with connect() as conn:
        return _reserve(conn, visit_id, day, slot)


def release(visit_id: int) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))


def fill_from_waiting_list(day: date) -> list[dict]:
    decisions = []
    with connect() as conn:
        waiting = conn.execute("""SELECT w.*, c.name FROM waiting_list w JOIN customers c ON c.id = w.customer_id
                                  WHERE w.status = 'waiting' ORDER BY w.joined_at FOR UPDATE OF w""").fetchall()
        for w in waiting:
            visit_id = conn.execute("""INSERT INTO visits (customer_id, appliance, problem, status)
                                       VALUES (%s, %s, %s, 'provisional') RETURNING id""",
                                    (w["customer_id"], w["appliance"], w["problem"])).fetchone()["id"]
            for slot in w["preferred_slots"]:
                tech = _reserve(conn, visit_id, day, slot)
                if tech:
                    reason = f"Next on the waiting list who prefers {slot}; needs a confirmation call."
                    conn.execute("UPDATE schedule SET status = 'provisional', reason = %s WHERE visit_id = %s",
                                 (reason, visit_id))
                    conn.execute("UPDATE waiting_list SET status = 'scheduled' WHERE id = %s", (w["id"],))
                    decisions.append({"visit_id": visit_id, "customer": w["name"], "decision": "fill_from_waiting_list",
                                      "reason": reason, "slot": slot, "technician": tech})
                    break
            else:
                conn.execute("DELETE FROM visits WHERE id = %s", (visit_id,))
                decisions.append({"visit_id": None, "customer": w["name"], "decision": "stay_on_waiting_list",
                                  "reason": f"No free technician in preferred slot(s): {', '.join(w['preferred_slots'])}."})
    return decisions


def schedule_by_technician(day: date) -> list[dict]:
    with connect() as conn:
        return conn.execute((ROOT / "db/queries.sql").read_text(), {"tomorrow": day}).fetchall()
