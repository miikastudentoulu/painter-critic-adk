import asyncio

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types
from PIL import Image, ImageDraw

from painter_critic.callbacks import add_to_user_message, image_part
from painter_critic.canvas import png_bytes
from painter_critic.model import PROVIDERS, build_model, provider_name

seen = {}


def report_shape(shape: str, color: str) -> dict:
    """Reports what is drawn in the test image.

    Args:
        shape: The shape you see, for example circle, square or triangle.
        color: The main color of that shape.
    """
    seen.update(shape=shape, color=color)
    return {"status": "ok"}


def attach_test_image(callback_context, llm_request):
    image = Image.new("RGB", (200, 200), "white")
    ImageDraw.Draw(image).ellipse([50, 50, 150, 150], fill="red")
    add_to_user_message(llm_request, [types.Part(text="Test image:"), image_part(png_bytes(image))])
    return None


async def main():
    load_dotenv()
    provider = provider_name()
    print(f"Checking {PROVIDERS[provider]['model']} via {provider} ...")
    agent = LlmAgent(
        name="probe",
        model=build_model(),
        instruction="Look at the test image. Call report_shape once with the shape and color you see, then answer with one short sentence.",
        tools=[report_shape],
        before_model_callback=attach_test_image,
    )
    runner = InMemoryRunner(agent=agent, app_name="check")
    session = await runner.session_service.create_session(app_name="check", user_id="student")
    message = types.Content(role="user", parts=[types.Part(text="What is in the test image?")])
    async for event in runner.run_async(user_id="student", session_id=session.id, new_message=message):
        for part in (event.content.parts if event.content else []) or []:
            if part.function_call:
                print(f"tool call: {part.function_call.name}({dict(part.function_call.args or {})})")
            elif part.text and not part.thought:
                print(f"model: {part.text.strip()}")
    vision_ok = "circ" in seen.get("shape", "").lower() and "red" in seen.get("color", "").lower()
    print("Text and tool calling: " + ("OK" if seen else "FAILED, no tool call"))
    print("Vision: " + ("OK" if vision_ok else f"FAILED, model reported {seen or 'nothing'}"))


if __name__ == "__main__":
    asyncio.run(main())
