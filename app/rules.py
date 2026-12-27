import re

from app.config import SLOTS

DANGER = re.compile(
    r"burn(ing|t)|smok(e|ing)|spark|on fire|flames?\b|electric shock|gas (leak|smell)|smell of gas"
    r"|जल(ने|ा हुआ)|धुआ|धुँआ|चिंगारी|आग(?!े)|करंट|गैस"
    r"|jal(ne|a hua) ki|jalne|dhua|chingari|aag lag|current lag", re.IGNORECASE)

STOP_CALLING = re.compile(
    r"(do not|don'?t|don’t|never) (call|phone|ring)( me| us)? (again|any ?more|ever)|stop calling"
    r"|(दोबारा|फिर से|आगे से) (कॉल|फ़ोन|फोन) (मत|न|ना)|(dobara|phir se) (call|phone) (mat|na)\b", re.IGNORECASE)


def is_dangerous(text: str) -> bool:
    return bool(DANGER.search(text))


def wants_no_calls(text: str) -> bool:
    return bool(STOP_CALLING.search(text))


def nearest(slot: str, free: list[str]) -> list[str]:
    i = SLOTS.index(slot)
    return sorted(free, key=lambda s: abs(SLOTS.index(s) - i))[:2]
