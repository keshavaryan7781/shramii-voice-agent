# Flow diagram

```mermaid
flowchart TD
    S([10 visits for tomorrow]) --> N{next_visit<br/>any left?}
    N -- yes --> C[call_customer<br/>Press 1, 2 or 3]
    N -- "on do-not-call list" --> H

    subgraph A1 [1. Calling agent]
        C
    end
    subgraph A2 [2. Detail agent]
        Q[ask_customer] --> U[understand_reply<br/>safety rules, then LLM to JSON]
        U -- question --> R[answer_question<br/>RAG over FAQ and prices]
        U -- details --> L[arrange_slot<br/>book in PostgreSQL]
        R -- found --> L
        U -- "not home: free the slot" --> Q
        L -- "vague, full or missing details" --> Q
    end
    subgraph A3 [3. Decision agent]
        D[decide_schedule<br/>fill free slots from waiting list]
    end

    C -- "1 or 3" --> Q
    C -- "spoke instead" --> U
    C -- 2 --> E
    C -- "no answer x2, wrong key x2" --> H
    U -- cancel --> E
    U -- "urgent, do not call, unclear, model error" --> H
    R -- "not in our documents" --> H
    L -- "no slot agreed" --> H
    L -- complete --> E
    H[human_handoff<br/>add to human queue] --> E[end_call<br/>save to PostgreSQL and MongoDB]
    E --> N
    N -- none left --> D
    D -- "human cases waiting" --> V[/human_review<br/>graph pauses for a person/]
    V -- "slot released" --> D
    V -- "nothing released" --> Z([Final schedule])
    D -- "no cases waiting" --> Z
```
