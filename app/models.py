from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Slot = Literal["09-11", "11-13", "14-16", "16-18"]


class CustomerReply(BaseModel):
    intent: Literal["give_details", "not_home", "cancel", "question", "do_not_call", "unclear"] = Field(
        description="not_home: will be away at the booked time. question: asks us something. "
                    "do_not_call: wants no more calls. unclear: cannot be understood.")
    problem: str | None = Field(None, description="Appliance problem, in short English")
    landmark: str | None = Field(None, description="Address landmark, in English letters")
    preferred_date: date | None = Field(None, description="Only if the customer named a day")
    slot_options: list[Slot] = Field(default_factory=list, description=(
        "Every slot that fits what they said. An exact time gives one slot; a vague time gives several "
        "('after lunch' = 14-16 and 16-18, 'morning' = 09-11 and 11-13). 'Same time' = the current slot. "
        "Empty if no time was mentioned."))
    question: str | None = Field(None, description="The customer's question, translated to English")
    urgent: bool = Field(False, description="Any danger: burning smell, smoke, sparks, fire, shock, gas leak")
    language: Literal["en", "hi"] = Field(description="hi for Hindi in either script, including Hinglish")


class FaqAnswer(BaseModel):
    answerable: bool = Field(description="True only if the context directly states the answer")
    answer: str = Field(description="One or two short sentences; empty if not answerable")
