import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types

from painter_critic.agents import build_root_agent
from painter_critic.canvas import canvas
from painter_critic.config import MAX_LLM_CALLS, MAX_ROUNDS, SUBJECT
from painter_critic.log import ConversationLog
from painter_critic.model import PROVIDERS, provider_name

APP_NAME = "painter_critic"
USER_ID = "student"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Painter/Critic multi-agent drawing with Google ADK")
    parser.add_argument("--subject", default=SUBJECT, help="what the painter should draw")
    parser.add_argument("--rounds", type=int, default=MAX_ROUNDS, help=f"maximum rounds, 1-{MAX_ROUNDS}")
    parser.add_argument("--out", default="output", help="folder for round images and the conversation log")
    args = parser.parse_args()
    if not 1 <= args.rounds <= MAX_ROUNDS:
        parser.error(f"--rounds must be between 1 and {MAX_ROUNDS}")
    return args


def prepare_output(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("round_*.png"):
        old.unlink()


async def run(args: argparse.Namespace):
    root_agent = build_root_agent(args.rounds)
    out = Path(args.out)
    prepare_output(out)
    canvas.reset()
    log = ConversationLog(out / "conversation_log.txt")
    provider = provider_name()
    log.write(f"Started {datetime.now():%Y-%m-%d %H:%M:%S}")
    log.write(f"Model: {PROVIDERS[provider]['model']} via {provider}")
    log.write(f"Max rounds: {args.rounds}")
    log.write(f"Subject: {args.subject}")

    runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={"subject": args.subject, "max_rounds": args.rounds, "out_dir": str(out)},
    )
    message = types.Content(role="user", parts=[types.Part(text=f"Draw this subject: {args.subject}")])
    log.write(f"\n[user]\n{message.parts[0].text}")

    error = None
    try:
        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=session.id,
            new_message=message,
            run_config=RunConfig(max_llm_calls=MAX_LLM_CALLS),
        ):
            log.event(event)
    except BaseException as exc:
        error = exc
        raise
    finally:
        if log.stopped_by_critic:
            reason = "the critic stopped the drawing"
        elif error is not None:
            reason = f"an error stopped the run: {type(error).__name__}: {error}"
        else:
            reason = f"the limit of {args.rounds} rounds was reached"
        log.write(f"\nFinished {datetime.now():%Y-%m-%d %H:%M:%S} after {log.rounds} rounds, {reason}.")
        log.write(f"Images and this log are in {out.resolve()}")
        log.close()


def main():
    load_dotenv()
    asyncio.run(run(parse_args()))


if __name__ == "__main__":
    main()
