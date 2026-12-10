import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import BACKGROUND, CANVAS_SIZE, GRID_STEP, VIEW_SCALE

LAYERS = ("back", "front")


class Canvas:
    def __init__(self, size: int = CANVAS_SIZE):
        self.size = size
        self.reset()

    def reset(self):
        self.layers = {
            "back": Image.new("RGBA", (self.size, self.size), BACKGROUND),
            "front": Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0)),
        }
        self.checkpoint()

    def checkpoint(self):
        self.saved = {name: layer.copy() for name, layer in self.layers.items()}

    def rollback(self):
        self.layers = {name: layer.copy() for name, layer in self.saved.items()}

    def fill_back(self, color):
        self.layers["back"] = Image.new("RGBA", (self.size, self.size), color)

    def draw(self, layer: str) -> ImageDraw.ImageDraw:
        return ImageDraw.Draw(self.layers[layer])

    @property
    def image(self) -> Image.Image:
        return Image.alpha_composite(self.layers["back"], self.layers["front"]).convert("RGB")

    @property
    def saved_image(self) -> Image.Image:
        return Image.alpha_composite(self.saved["back"], self.saved["front"]).convert("RGB")

    def save(self, path: Path):
        self.image.save(path)


canvas = Canvas()


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def enlarged(image: Image.Image, scale: int = VIEW_SCALE) -> bytes:
    return png_bytes(image.convert("RGB").resize((image.width * scale, image.height * scale), Image.NEAREST))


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
