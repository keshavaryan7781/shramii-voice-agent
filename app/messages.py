MESSAGES = {
    "menu": {
        "en": "Hello {name}, this is the repair service about your {appliance} visit tomorrow, {slot}. "
              "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
        "hi": "नमस्ते {name}, कल {slot} बजे आपके {appliance} की विज़िट है। "
              "पक्का करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।"},
    "wrong_key": {
        "en": "Sorry, that is not a valid choice. Press 1 to confirm, 2 to cancel, 3 to reschedule.",
        "hi": "माफ़ कीजिए, यह विकल्प सही नहीं है। पक्का करने के लिए 1, रद्द के लिए 2, समय बदलने के लिए 3 दबाएँ।"},
    "ask_confirmed": {
        "en": "Thank you, noted. What is the problem with the appliance, what is a landmark near you, "
              "and does the booked time still suit you?",
        "hi": "धन्यवाद। उपकरण में क्या समस्या है, घर के पास का लैंडमार्क क्या है, और क्या तय समय ठीक है?"},
    "ask_reschedule": {
        "en": "Sure. Which day and time would you prefer, what is the problem, and what is a landmark near you?",
        "hi": "ज़रूर। आपको कौन सा दिन और समय चाहिए, क्या समस्या है, और पास का लैंडमार्क क्या है?"},
    "ask_new_time": {
        "en": "No problem, I have released that slot. Which other day or time would suit you?",
        "hi": "कोई बात नहीं, वह समय हटा दिया है। और कौन सा दिन या समय ठीक रहेगा?"},
    "ask_missing": {"en": "Could you also tell me {fields}?", "hi": "कृपया यह भी बताइए: {fields}।"},
    "offer_vague": {
        "en": "I need an exact slot so the technician is on time. On {day} I have {slots}. Which one?",
        "hi": "मुझे सही समय चाहिए। {day} को {slots} खाली है। कौन सा रखें?"},
    "offer_full": {
        "en": "Sorry, that slot is full. The nearest free slots on {day} are {slots}. Which one?",
        "hi": "माफ़ कीजिए, वह समय भर चुका है। {day} को {slots} खाली है। कौन सा रखें?"},
    "bad_date": {
        "en": "I can book from tomorrow up to 14 days ahead. Which day and time would suit you?",
        "hi": "मैं कल से 14 दिन आगे तक बुक कर सकता हूँ। कौन सा दिन और समय ठीक रहेगा?"},
    "done": {
        "en": "All set: {technician} will visit on {day}, {slot}. Thank you!",
        "hi": "पक्का हो गया: {technician} {day} को {slot} बजे आएँगे। धन्यवाद!"},
    "cancelled": {
        "en": "Your visit is cancelled, with no charge. Thank you for telling us.",
        "hi": "आपकी विज़िट रद्द कर दी गई है, कोई शुल्क नहीं है। बताने के लिए धन्यवाद।"},
    "danger": {
        "en": "Please stop using the appliance. If it is safe to do so, switch it off and unplug it. If there is smoke or "
              "fire, leave and call 112. I am passing this to our team as urgent.",
        "hi": "कृपया उपकरण का इस्तेमाल बंद करें। सुरक्षित हो तो स्विच बंद करके प्लग निकाल दें। धुआँ या आग हो तो बाहर जाएँ "
              "और 112 पर कॉल करें। मैं इसे तुरंत हमारी टीम को भेज रहा हूँ।"},
    "do_not_call": {
        "en": "Understood. We will not call you again. Goodbye.",
        "hi": "समझ गया। हम आपको दोबारा कॉल नहीं करेंगे। नमस्ते।"},
    "unknown_answer": {
        "en": "I do not have that information, so I will not guess. A team member will get back to you.",
        "hi": "मेरे पास यह जानकारी नहीं है, इसलिए अंदाज़ा नहीं लगाऊँगा। हमारी टीम आपसे संपर्क करेगी।"},
    "handoff": {
        "en": "Let me pass this to a team member, who will get back to you.",
        "hi": "मैं यह हमारी टीम को भेज रहा हूँ, वे आपसे संपर्क करेंगे।"},
}

FIELDS = {
    "problem": {"en": "what is wrong with the appliance", "hi": "उपकरण में क्या समस्या है"},
    "landmark": {"en": "a landmark near your home", "hi": "घर के पास का लैंडमार्क"},
    "slot": {"en": "which day and time you prefer", "hi": "कौन सा दिन और समय चाहिए"},
}


def text(key: str, language: str, **values) -> str:
    return MESSAGES[key][language].format(**values)
