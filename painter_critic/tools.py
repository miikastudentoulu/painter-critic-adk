from google.adk.tools.tool_context import ToolContext
from PIL import ImageColor

from .canvas import LAYERS, canvas

ERASE = (0, 0, 0, 0)


def _name(value) -> str:
    return str(value).strip().strip("\"'").strip()


def _layer(value) -> str:
    layer = _name(value).lower()
    if layer not in LAYERS:
        raise ValueError(f"layer must be 'back' or 'front', not '{layer}'")
    return layer


def _fill(color, layer: str) -> tuple:
    name = _name(color)
    if name.lower() in ("erase", "transparent"):
        if layer != "front":
            raise ValueError("erase only works on the front layer, paint over the back layer with a color instead")
        return ERASE
    return ImageColor.getrgb(name)


def _int(value) -> int:
    return int(round(float(value)))


def _ok(message: str) -> dict:
    return {"status": "ok", "result": message}


def _error(error: Exception) -> dict:
    return {"status": "error", "message": f"{error}. Nothing was drawn, fix the arguments and try again."}


def fill_background(color: str) -> dict:
    """Fills the whole back layer with one color. Use it as the first step. Everything on the back layer is replaced and the front layer stays as it is.

    Args:
        color: Hex color such as "#87ceeb" or a CSS color name such as "skyblue".
    """
    try:
        canvas.fill_back(_fill(color, "back"))
        return _ok(f"back layer filled with {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_rectangle(layer: str, x1: int, y1: int, x2: int, y2: int, color: str) -> dict:
    """Draws a filled axis-aligned rectangle between two opposite corners. Good for large color bands, walls, windows, doors and other boxy parts.

    Args:
        layer: "back" or "front". Use "back" for the scenery behind everything such as sky, sun, ground, water and reflections and "front" for objects such as buildings, trees and details. The front layer is always on top.
        x1: x of the first corner, 0-199.
        y1: y of the first corner, 0-199.
        x2: x of the opposite corner, 0-199.
        y2: y of the opposite corner, 0-199.
        color: Hex color such as "#b22222", a CSS color name, or "erase" to clear an area of the front layer.
    """
    try:
        target = _layer(layer)
        xa, ya, xb, yb = _int(x1), _int(y1), _int(x2), _int(y2)
        box = [min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)]
        canvas.draw(target).rectangle(box, fill=_fill(color, target))
        return _ok(f"rectangle ({box[0]},{box[1]})-({box[2]},{box[3]}) in {_name(color)} on the {target} layer")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_ellipse(layer: str, center_x: int, center_y: int, radius_x: int, radius_y: int, color: str) -> dict:
    """Draws a filled ellipse. Use the same radius twice for a circle. Good for suns, clouds, bushes and other round parts.

    Args:
        layer: "back" or "front". Use "back" for the scenery behind everything such as sky, sun, ground, water and reflections and "front" for objects such as buildings, trees and details. The front layer is always on top.
        center_x: x of the center, 0-199.
        center_y: y of the center, 0-199.
        radius_x: horizontal radius in pixels, at least 1.
        radius_y: vertical radius in pixels, at least 1.
        color: Hex color such as "#ffa500", a CSS color name, or "erase" to clear an area of the front layer.
    """
    try:
        target = _layer(layer)
        cx, cy = _int(center_x), _int(center_y)
        rx, ry = max(1, abs(_int(radius_x))), max(1, abs(_int(radius_y)))
        canvas.draw(target).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=_fill(color, target))
        return _ok(f"ellipse at ({cx},{cy}) radii {rx}x{ry} in {_name(color)} on the {target} layer")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_polygon(layer: str, points: list[int], color: str) -> dict:
    """Draws a filled polygon through the given corner points. Good for roofs, trees, hills, shore lines and any shape that is not a box or a circle.

    Args:
        layer: "back" or "front". Use "back" for the scenery behind everything such as sky, sun, ground, water and reflections and "front" for objects such as buildings, trees and details. The front layer is always on top.
        points: Flat list of corner coordinates x1, y1, x2, y2, x3, y3 ... with at least 3 corners, for example [100, 40, 80, 80, 120, 80] for a triangle.
        color: Hex color such as "#1b4d2e", a CSS color name, or "erase" to clear an area of the front layer.
    """
    try:
        target = _layer(layer)
        values = [_int(value) for value in points]
        if len(values) < 6 or len(values) % 2:
            raise ValueError("points needs an even number of values and at least 3 corners")
        corners = list(zip(values[0::2], values[1::2]))
        canvas.draw(target).polygon(corners, fill=_fill(color, target))
        return _ok(f"polygon with {len(corners)} corners in {_name(color)} on the {target} layer")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_line(layer: str, x1: int, y1: int, x2: int, y2: int, color: str, width: int) -> dict:
    """Draws a straight line with a given thickness. Good for frames, edges, posts, trunks, light streaks and outlines.

    Args:
        layer: "back" or "front". Use "back" for the scenery behind everything such as sky, sun, ground, water and reflections and "front" for objects such as buildings, trees and details. The front layer is always on top.
        x1: x of the start point, 0-199.
        y1: y of the start point, 0-199.
        x2: x of the end point, 0-199.
        y2: y of the end point, 0-199.
        color: Hex color such as "#ffffff", a CSS color name, or "erase" to clear an area of the front layer.
        width: Line thickness in pixels, 1-20.
    """
    try:
        target = _layer(layer)
        thickness = min(20, max(1, _int(width)))
        start, end = (_int(x1), _int(y1)), (_int(x2), _int(y2))
        canvas.draw(target).line([start, end], fill=_fill(color, target), width=thickness)
        return _ok(f"line {start}-{end} width {thickness} in {_name(color)} on the {target} layer")
    except (ValueError, TypeError) as error:
        return _error(error)


def reject_changes(reason: str, tool_context: ToolContext) -> dict:
    """Undoes all of the painter's changes from this round, so the drawing goes back to image A, the drawing from before this round. Use it only when the new drawing is clearly worse than image A.

    Args:
        reason: One sentence that says what got worse.
    """
    canvas.rollback()
    tool_context.state["rejected_round"] = tool_context.state.get("round")
    tool_context.state["rejected_reason"] = reason
    return {"status": "ok", "result": "The painter's changes from this round were undone. The drawing is now image A again."}


PAINTER_TOOLS = [fill_background, draw_rectangle, draw_ellipse, draw_polygon, draw_line]
