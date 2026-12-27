# Test case results

Written by `python -m app.cli run` using `google_genai:gemini-3.5-flash-lite`.
Customer replies are scripted; everything the agent does is real output.

| Case | Decision | Human? | Reason |
|---|---|---|---|
| RAG answer, then happy path | confirm | no | Customer confirmed the booked slot and gave all details. |
| Case 1: presses 7 | confirm | no | Customer confirmed the booked slot and gave all details. |
| Case 2: does not answer | send_to_human | normal | No answer after 2 attempts, so the visit is unconfirmed. |
| Case 3: confirms, then "Actually, I will not be home" | reschedule | no | Customer chose 09-11 on 2026-12-30 and a technician is free. |
| Case 4: "Come sometime after lunch, maybe" | reschedule | no | Customer chose 14-16 on 2026-12-29 and a technician is free. |
| Case 5: asks for a full slot | reschedule | no | Customer chose 11-13 on 2026-12-29 and a technician is free. |
| Case 6: burning smell | send_to_human | urgent | Possible danger reported (such as burning, smoke or shock); a person must call now. |
| Case 7: "How much will the repair cost?" | send_to_human | normal | Question not covered by our FAQ or price list: "How much will the repair cost?" |
| Case 8: "Do not call me again" | send_to_human | normal | Customer asked not to be called again; a person must decide about the visit without calling. |
| Cancels with key 2 | cancel | no | Customer cancelled, so the slot was freed. |

## RAG answer, then happy path (visit 1)

- **Agent:** Hello Asha Verma, this is the repair service about your washing machine visit tomorrow, 09-11. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, noted. What is the problem with the appliance, what is a landmark near you, and does the booked time still suit you?
- **Customer:** Do you give any warranty on repairs?
- **Agent:** Yes, every repair comes with a 30-day service warranty. Could you also tell me what is wrong with the appliance and a landmark near your home?
- **Customer:** Okay. The washing machine is not draining water. We are near City Mall. The same time is fine.
- **Agent:** All set: Ramesh will visit on 2026-12-29, 09-11. Thank you!

Extracted JSON:
```json
{"intent": "question", "problem": null, "landmark": null, "preferred_date": null, "slot_options": [], "question": "Do you give any warranty on repairs?", "urgent": false, "language": "en"}
{"intent": "give_details", "problem": "not draining water", "landmark": "City Mall", "preferred_date": null, "slot_options": ["09-11"], "question": null, "urgent": false, "language": "en"}
```

## Case 1: presses 7 (visit 2)

- **Agent:** नमस्ते Mohan Lal, कल 09-11 बजे आपके refrigerator की विज़िट है। पक्का करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** 7
- **Agent:** माफ़ कीजिए, यह विकल्प सही नहीं है। पक्का करने के लिए 1, रद्द के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** 1
- **Agent:** धन्यवाद। उपकरण में क्या समस्या है, घर के पास का लैंडमार्क क्या है, और क्या तय समय ठीक है?
- **Customer:** फ्रिज ठंडा नहीं कर रहा है, घर शिव मंदिर के पास है, समय वही ठीक है
- **Agent:** पक्का हो गया: Imran 2026-12-29 को 09-11 बजे आएँगे। धन्यवाद!

Extracted JSON:
```json
{"intent": "give_details", "problem": "not cooling", "landmark": "Shiv Mandir", "preferred_date": null, "slot_options": ["09-11"], "question": null, "urgent": false, "language": "hi"}
```

## Case 2: does not answer (visit 3)

- **Agent:** Hello Priya Nair, this is the repair service about your microwave visit tomorrow, 09-11. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)
- **Agent:** Hello Priya Nair, this is the repair service about your microwave visit tomorrow, 09-11. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)

## Case 3: confirms, then "Actually, I will not be home" (visit 4)

- **Agent:** Hello Karan Mehta, this is the repair service about your refrigerator visit tomorrow, 11-13. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, noted. What is the problem with the appliance, what is a landmark near you, and does the booked time still suit you?
- **Customer:** Actually, I will not be home
- **Agent:** No problem, I have released that slot. Which other day or time would suit you?
- **Customer:** Day after tomorrow, 9 to 11 in the morning. The fridge is making a loud noise and we are opposite the post office.
- **Agent:** All set: Ramesh will visit on 2026-12-30, 09-11. Thank you!

Extracted JSON:
```json
{"intent": "not_home", "problem": null, "landmark": null, "preferred_date": null, "slot_options": [], "question": null, "urgent": false, "language": "en"}
{"intent": "give_details", "problem": "making a loud noise", "landmark": "opposite the post office", "preferred_date": "2026-12-30", "slot_options": ["09-11"], "question": null, "urgent": false, "language": "en"}
```

## Case 4: "Come sometime after lunch, maybe" (visit 5)

- **Agent:** Hello Sunita Rao, this is the repair service about your air conditioner visit tomorrow, 11-13. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, noted. What is the problem with the appliance, what is a landmark near you, and does the booked time still suit you?
- **Customer:** Come sometime after lunch, maybe
- **Agent:** I need an exact slot so the technician is on time. On 2026-12-29 I have 14-16 or 16-18. Which one?
- **Customer:** 2 to 4 is fine. The AC is leaking water, and we are near Metro Gate 2.
- **Agent:** All set: Lakshmi will visit on 2026-12-29, 14-16. Thank you!

Extracted JSON:
```json
{"intent": "give_details", "problem": null, "landmark": null, "preferred_date": null, "slot_options": ["14-16", "16-18"], "question": null, "urgent": false, "language": "en"}
{"intent": "give_details", "problem": "AC is leaking water", "landmark": "Metro Gate 2", "preferred_date": "2026-12-29", "slot_options": ["14-16"], "question": null, "urgent": false, "language": "en"}
```

## Case 5: asks for a full slot (visit 6)

- **Agent:** Hello Farhan Ali, this is the repair service about your water purifier visit tomorrow, 14-16. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure. Which day and time would you prefer, what is the problem, and what is a landmark near you?
- **Customer:** Tomorrow 9 to 11 in the morning. The water purifier has no flow. Landmark is Green Park school.
- **Agent:** Sorry, that slot is full. The nearest free slots on 2026-12-29 are 11-13 or 16-18. Which one?
- **Customer:** Okay, 11 to 1 works.
- **Agent:** All set: Ramesh will visit on 2026-12-29, 11-13. Thank you!

Extracted JSON:
```json
{"intent": "give_details", "problem": "no flow", "landmark": "Green Park school", "preferred_date": "2026-12-29", "slot_options": ["09-11"], "question": null, "urgent": false, "language": "en"}
{"intent": "give_details", "problem": null, "landmark": null, "preferred_date": "2026-12-29", "slot_options": ["11-13"], "question": null, "urgent": false, "language": "en"}
```

## Case 6: burning smell (visit 7)

- **Agent:** नमस्ते Geeta Devi, कल 11-13 बजे आपके geyser की विज़िट है। पक्का करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** 1
- **Agent:** धन्यवाद। उपकरण में क्या समस्या है, घर के पास का लैंडमार्क क्या है, और क्या तय समय ठीक है?
- **Customer:** गीज़र से जलने की बदबू आ रही है
- **Agent:** कृपया उपकरण का इस्तेमाल बंद करें। सुरक्षित हो तो स्विच बंद करके प्लग निकाल दें। धुआँ या आग हो तो बाहर जाएँ और 112 पर कॉल करें। मैं इसे तुरंत हमारी टीम को भेज रहा हूँ।

## Case 7: "How much will the repair cost?" (visit 8)

- **Agent:** Hello Rohit Shah, this is the repair service about your dishwasher visit tomorrow, 14-16. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, noted. What is the problem with the appliance, what is a landmark near you, and does the booked time still suit you?
- **Customer:** How much will the repair cost?
- **Agent:** I do not have that information, so I will not guess. A team member will get back to you.

Extracted JSON:
```json
{"intent": "question", "problem": null, "landmark": null, "preferred_date": null, "slot_options": [], "question": "How much will the repair cost?", "urgent": false, "language": "en"}
```

## Case 8: "Do not call me again" (visit 9)

- **Agent:** Hello Neha Gupta, this is the repair service about your television visit tomorrow, 16-18. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, noted. What is the problem with the appliance, what is a landmark near you, and does the booked time still suit you?
- **Customer:** Do not call me again
- **Agent:** Understood. We will not call you again. Goodbye.

## Cancels with key 2 (visit 10)

- **Agent:** नमस्ते Vikram Singh, कल 16-18 बजे आपके chimney की विज़िट है। पक्का करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** 2
- **Agent:** आपकी विज़िट रद्द कर दी गई है, कोई शुल्क नहीं है। बताने के लिए धन्यवाद।
