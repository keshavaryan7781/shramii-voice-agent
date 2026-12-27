class ScriptedPhone:
    def __init__(self, scripts: dict[int, list[str | None]], echo: bool = True):
        self.scripts = {k: list(v) for k, v in scripts.items()}
        self.echo = echo

    def say(self, visit_id: int, text: str) -> None:
        if self.echo:
            print(f"  Agent:    {text}")

    def hear(self, visit_id: int) -> str | None:
        replies = self.scripts.get(visit_id, [])
        reply = replies.pop(0) if replies else None
        if self.echo:
            print(f"  Customer: {reply if reply is not None else '(silence)'}")
        return reply


class KeyboardPhone:
    def say(self, visit_id: int, text: str) -> None:
        print(f"  Agent:    {text}")

    def hear(self, visit_id: int) -> str | None:
        return input("  You:      ").strip() or None
