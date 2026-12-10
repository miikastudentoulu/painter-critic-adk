from PIL import ImageColor

from .canvas import canvas


def _name(value) -> str:
    return str(value).strip().strip("\"'").strip()


def _color(value) -> tuple:
    return ImageColor.getrgb(_name(value))


def _int(value) -> int:
    return int(round(float(value)))


def _ok(message: str) -> dict:
    return {"status": "ok", "result": message}


def _error(error: Exception) -> dict:
    return {"status": "error", "message": f"{error}. Nothing was drawn, fix the arguments and try again."}


def fill_background(color: str) -> dict:
    """Fills the whole 200x200 canvas with one color. This erases everything drawn so far, so use it only for the very first layer or to restart the picture.

    Args:
        color: Hex color such as "#87ceeb" or a CSS color name such as "skyblue".
    """
    try:
        canvas.reset(_color(color))
        return _ok(f"canvas filled with {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_rectangle(x1: int, y1: int, x2: int, y2: int, color: str) -> dict:
    """Draws a filled axis-aligned rectangle between two opposite corners. Good for large color bands, walls, windows, doors and other boxy parts.

    Args:
        x1: x of the first corner, 0-199.
        y1: y of the first corner, 0-199.
        x2: x of the opposite corner, 0-199.
        y2: y of the opposite corner, 0-199.
        color: Hex color such as "#b22222" or a CSS color name.
    """
    try:
        xa, ya, xb, yb = _int(x1), _int(y1), _int(x2), _int(y2)
        box = [min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)]
        canvas.draw.rectangle(box, fill=_color(color))
        return _ok(f"rectangle ({box[0]},{box[1]})-({box[2]},{box[3]}) in {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_ellipse(center_x: int, center_y: int, radius_x: int, radius_y: int, color: str) -> dict:
    """Draws a filled ellipse. Use the same radius twice for a circle. Good for suns, clouds, bushes and other round parts.

    Args:
        center_x: x of the center, 0-199.
        center_y: y of the center, 0-199.
        radius_x: horizontal radius in pixels, at least 1.
        radius_y: vertical radius in pixels, at least 1.
        color: Hex color such as "#ffa500" or a CSS color name.
    """
    try:
        cx, cy = _int(center_x), _int(center_y)
        rx, ry = max(1, abs(_int(radius_x))), max(1, abs(_int(radius_y)))
        canvas.draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=_color(color))
        return _ok(f"ellipse at ({cx},{cy}) radii {rx}x{ry} in {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_polygon(points: list[int], color: str) -> dict:
    """Draws a filled polygon through the given corner points. Good for roofs, trees, hills, shore lines and any shape that is not a box or a circle.

    Args:
        points: Flat list of corner coordinates x1, y1, x2, y2, x3, y3 ... with at least 3 corners, for example [100, 40, 80, 80, 120, 80] for a triangle.
        color: Hex color such as "#1b4d2e" or a CSS color name.
    """
    try:
        values = [_int(value) for value in points]
        if len(values) < 6 or len(values) % 2:
            raise ValueError("points needs an even number of values and at least 3 corners")
        corners = list(zip(values[0::2], values[1::2]))
        canvas.draw.polygon(corners, fill=_color(color))
        return _ok(f"polygon with {len(corners)} corners in {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


def draw_line(x1: int, y1: int, x2: int, y2: int, color: str, width: int) -> dict:
    """Draws a straight line with a given thickness. Good for frames, edges, posts, trunks, light streaks and outlines.

    Args:
        x1: x of the start point, 0-199.
        y1: y of the start point, 0-199.
        x2: x of the end point, 0-199.
        y2: y of the end point, 0-199.
        color: Hex color such as "#ffffff" or a CSS color name.
        width: Line thickness in pixels, 1-20.
    """
    try:
        thickness = min(20, max(1, _int(width)))
        start, end = (_int(x1), _int(y1)), (_int(x2), _int(y2))
        canvas.draw.line([start, end], fill=_color(color), width=thickness)
        return _ok(f"line {start}-{end} width {thickness} in {_name(color)}")
    except (ValueError, TypeError) as error:
        return _error(error)


PAINTER_TOOLS = [fill_background, draw_rectangle, draw_ellipse, draw_polygon, draw_line]
