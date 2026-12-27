import json

from app.config import ROOT
from app.models import CustomerReply


def test_finetune_samples_match_our_json_format():
    lines = (ROOT / "data/finetune_samples.jsonl").read_text().splitlines()
    assert len(lines) == 10
    for line in lines:
        answer = json.loads(json.loads(line)["messages"][-1]["content"])
        assert CustomerReply(**answer).model_dump(mode="json") == answer
