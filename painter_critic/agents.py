from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import exit_loop

from .callbacks import (
    count_drawing_call,
    save_round_image,
    show_canvas_to_painter,
    show_drawing_to_critic,
    start_painter_round,
)
from .config import MAX_ROUNDS
from .model import build_model
from .prompts import critic_instruction, painter_instruction
from .tools import PAINTER_TOOLS, reject_changes


def build_painter(model) -> LlmAgent:
    return LlmAgent(
        name="painter",
        model=model,
        description="Draws and refines the picture on the 200x200 canvas with drawing tools.",
        instruction=painter_instruction,
        tools=PAINTER_TOOLS,
        include_contents="none",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
        before_agent_callback=start_painter_round,
        before_model_callback=show_canvas_to_painter,
        before_tool_callback=count_drawing_call,
        after_agent_callback=save_round_image,
    )


def build_critic(model) -> LlmAgent:
    return LlmAgent(
        name="critic",
        model=model,
        description="Compares the drawing before and after the round, gives structured feedback, can undo a bad round and stops the loop.",
        instruction=critic_instruction,
        tools=[reject_changes, exit_loop],
        include_contents="none",
        output_key="critique",
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
        before_model_callback=show_drawing_to_critic,
    )


def build_root_agent(max_rounds: int = MAX_ROUNDS) -> LoopAgent:
    model = build_model()
    return LoopAgent(
        name="painter_critic_loop",
        description="One iteration is one round: the painter draws, then the critic reviews.",
        sub_agents=[build_painter(model), build_critic(model)],
        max_iterations=max_rounds,
    )
