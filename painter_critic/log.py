import json
from pathlib import Path

from google.adk.events import Event


def _short(value, limit: int = 400) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[:limit] + " ..."


class ConversationLog:
    def __init__(self, path: Path):
        self.path = path
        self.file = path.open("w", encoding="utf-8")
        self.rounds = 0
        self.stopped_by_critic = False

    def write(self, line: str = ""):
        print(line, flush=True)
        self.file.write(line + "\n")
        self.file.flush()

    def event(self, event: Event):
        delta = event.actions.state_delta or {}
        if "round" in delta:
            self.rounds = delta["round"]
            self.write(f"\n==================== ROUND {self.rounds} ====================")
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.thought:
                    continue
                if part.text and part.text.strip():
                    self.write(f"\n[{event.author}]\n{part.text.strip()}\n")
                if part.function_call:
                    args = ", ".join(f"{k}={_short(v)}" for k, v in (part.function_call.args or {}).items())
                    self.write(f"[{event.author}] -> {part.function_call.name}({args})")
                if part.function_response:
                    response = part.function_response.response or {}
                    summary = response.get("result") or response.get("message") or response
                    self.write(f"[{event.author}] <- {part.function_response.name}: {_short(summary)}")
        if "last_image" in delta:
            self.write(f"[system] saved {Path(delta['last_image']).name}, sending it to the critic")
        if event.actions.escalate:
            self.stopped_by_critic = True
            self.write("[system] the critic called exit_loop, the loop stops")

    def close(self):
        self.file.close()
