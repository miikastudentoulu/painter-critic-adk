from pathlib import Path

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.tools.tool_context import ToolContext
from google.genai import types
from PIL import Image

from .canvas import canvas, enlarged, grid_view
from .config import GRID_STEP, MAX_OPS_PER_ROUND, VIEW_SCALE

HARD_STOP_OPS = MAX_OPS_PER_ROUND + 5


def image_part(data: bytes) -> types.Part:
    return types.Part(inline_data=types.Blob(mime_type="image/png", data=data))


def add_to_user_message(llm_request: LlmRequest, parts: list[types.Part]):
    for index, content in enumerate(llm_request.contents):
        if content.role == "user" and not any(part.function_response for part in content.parts or []):
            llm_request.contents[index] = types.Content(role="user", parts=[*(content.parts or []), *parts])
            return
    llm_request.contents.insert(0, types.Content(role="user", parts=parts))


def start_painter_round(callback_context: CallbackContext):
    state = callback_context.state
    state["round"] = state.get("round", 0) + 1
    state["ops"] = 0
    canvas.checkpoint()
    return None


def show_canvas_to_painter(callback_context: CallbackContext, llm_request: LlmRequest):
    state = callback_context.state
    if state.get("ops", 0) >= HARD_STOP_OPS:
        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part(text="Drawing budget for this round is used up, ending the round.")],
            )
        )
    add_to_user_message(
        llm_request,
        [
            types.Part(
                text=(
                    f"The canvas as it looks right now, in round {state.get('round')} after {state.get('ops', 0)} "
                    f"drawing calls of this round. It is enlarged {VIEW_SCALE}x with a grid every {GRID_STEP} px. "
                    "Tool coordinates use the 200x200 canvas, so read them from the axis labels."
                )
            ),
            image_part(grid_view(canvas.image)),
        ],
    )
    return None


def count_drawing_call(tool, args: dict, tool_context: ToolContext):
    ops = tool_context.state.get("ops", 0) + 1
    tool_context.state["ops"] = ops
    if ops > MAX_OPS_PER_ROUND:
        return {
            "status": "error",
            "message": "The drawing budget for this round is used up. Nothing was drawn. Stop calling tools and write your short summary.",
        }
    return None


def save_round_image(callback_context: CallbackContext):
    state = callback_context.state
    path = Path(state["out_dir"]) / f"round_{state['round']:03d}.png"
    canvas.save(path)
    state["last_image"] = str(path)
    return None


def show_drawing_to_critic(callback_context: CallbackContext, llm_request: LlmRequest):
    round_no = callback_context.state.get("round")
    path = Path(callback_context.state["last_image"])
    with Image.open(path) as image:
        after = image.convert("RGB")
    add_to_user_message(
        llm_request,
        [
            types.Part(text=f"Image A: the drawing before round {round_no}, enlarged {VIEW_SCALE}x."),
            image_part(enlarged(canvas.saved_image)),
            types.Part(text=f"Image B: {path.name}, the drawing after round {round_no}, enlarged {VIEW_SCALE}x."),
            image_part(enlarged(after)),
            types.Part(text=f"Image C: image B with a coordinate grid every {GRID_STEP} px."),
            image_part(grid_view(after)),
        ],
    )
    return None
