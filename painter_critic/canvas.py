import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import BACKGROUND, CANVAS_SIZE, GRID_STEP, VIEW_SCALE


class Canvas:
    def __init__(self, size: int = CANVAS_SIZE):
        self.size = size
        self.reset()

    def reset(self, color=BACKGROUND):
        self.image = Image.new("RGB", (self.size, self.size), color)
        self.draw = ImageDraw.Draw(self.image)

    def save(self, path: Path):
        self.image.save(path)


canvas = Canvas()


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def grid_view(image: Image.Image, step: int = GRID_STEP, scale: int = VIEW_SCALE) -> bytes:
    size = image.width * scale
    margin = 40
    view = Image.new("RGB", (size + margin + 12, size + margin + 12), "white")
    view.paste(image.convert("RGB").resize((size, size), Image.NEAREST), (margin, margin))

    overlay = Image.new("RGBA", view.size, (0, 0, 0, 0))
    lines = ImageDraw.Draw(overlay)
    for value in range(0, image.width + 1, step):
        pos = margin + value * scale
        lines.line([(pos, margin), (pos, margin + size)], fill=(90, 90, 90, 120), width=1)
        lines.line([(margin, pos), (margin + size, pos)], fill=(90, 90, 90, 120), width=1)
    view = Image.alpha_composite(view.convert("RGBA"), overlay).convert("RGB")

    labels = ImageDraw.Draw(view)
    font = ImageFont.load_default(size=13)
    for value in range(0, image.width + 1, step):
        pos = margin + value * scale
        labels.text((pos, margin - 6), str(value), fill="black", font=font, anchor="ms")
        labels.text((margin - 6, pos), str(value), fill="black", font=font, anchor="rm")
    between = margin + size // 2 + step * scale // 2
    labels.text((between, 12), "x", fill="black", font=font, anchor="mm")
    labels.text((10, between), "y", fill="black", font=font, anchor="mm")
    return png_bytes(view)
