"""Bake the comic photo shown by static/cover.js and static/album.css."""

from io import BytesIO
from math import ceil

from PIL import Image, ImageChops, ImageDraw

EDGE = 192
PAPER = "#fffaf0"
INK = "#41231c"


def _matte(image):
    pixels = image.convert("L")
    foreground = pixels.point(lambda tone: int(tone > 150)).tobytes()
    crown = foreground[: 32 * EDGE]
    area = foreground.count(1)
    if not (
        EDGE**2 * 0.10 <= area <= EDGE**2 * 0.90
        and crown.count(1) >= 260
        and foreground[173 * EDGE :].count(1) >= 580
    ):
        return None
    corners = [
        sum(crown[x : x + 32].count(1) for x in range(i, len(crown), EDGE)) for i in (96, 128, 160)
    ]
    # As in the browser, prefer the rightmost slot in a tie.
    slot = min(range(3), key=lambda i: (corners[i], -i))
    sticker = None
    if corners[slot] < 80:
        seed = sum(i for i, member in enumerate(foreground) if member)
        sticker = (seed // 127) % 3
    alpha = pixels.resize((EDGE * 3, EDGE * 3), Image.Resampling.BILINEAR)
    return alpha.point(lambda tone: (tone - 72) * 2.3), slot, sticker


def _curve(*points):
    """Sample one quadratic or cubic Bézier from the original sticker paths."""
    for i in range(33):
        t = i / 32
        row = points
        while len(row) > 1:
            row = [
                ((1 - t) * x + t * u, (1 - t) * y + t * v) for (x, y), (u, v) in zip(row, row[1:])
            ]
        yield row[0]


def _sticker(kind, size):
    # static/love.svg, spark.svg and kickers.svg, centered in square viewports.
    side, height = [(72, 66), (80, 80), (90, 80)][kind]
    scale = 6
    image = Image.new("RGBA", (side * scale, side * scale))
    draw = ImageDraw.Draw(image)

    def path(points, fill=None, stroke=INK, width=5):
        coords = [(round(x * scale), round((y + (side - height) / 2) * scale)) for x, y in points]
        if fill:
            draw.polygon(coords, fill)
            coords.append(coords[0])
        draw.line(coords, stroke, width=width * scale, joint="curve")
        for x, y in (coords[0], coords[-1]):
            r = width * scale / 2
            draw.ellipse((x - r, y - r, x + r, y + r), stroke)

    if kind == 0:
        path(
            [
                *_curve((35, 61), (-18, 29), (6, -12), (33, 14)),
                *_curve((33, 14), (66, -18), (93, 30), (35, 61)),
            ],
            "#cf4b32",
        )
        path(_curve((16, 24), (16, 18), (22, 18)), stroke="#fff5e4")
    elif kind == 1:
        path(
            [
                *_curve((32, 14), (39, -4), (46, 13)),
                (54, 26),
                *_curve((70, 28), (82, 31), (70, 42)),
                (61, 51),
                *_curve((62, 66), (64, 79), (48, 70)),
                (38, 64),
                *_curve((22, 72), (12, 76), (15, 60)),
                (17, 50),
                *_curve((5, 37), (-2, 25), (18, 26)),
                (26, 25),
            ],
            "#fa9858",
        )
        path([(34, 29), (39, 19)], stroke=PAPER)
    else:
        for triangle in (
            [(50, 72), (2, 61), (11, 45)],
            [(57, 61), (18, 20), (38, 11)],
            [(70, 55), (63, 2), (82, 7)],
        ):
            path(triangle, "#fa9858", width=3)
    return image.rotate(-13, Image.Resampling.BILINEAR).resize(
        (size, size), Image.Resampling.LANCZOS
    )


def _compose(photo, alpha, slot, sticker):
    w, h = photo.size
    # Only the upper 43% receives the scaled rim and lifted foreground.
    top = ceil(0.43 * h)
    result = photo.convert("RGBA")
    base = result.crop((0, 0, w, top))
    # Supersample only the narrow diagonal band, leaving the rest opaque.
    band = ceil(0.23 * h)
    clip = Image.new("L", (w * 4, band * 4))
    ImageDraw.Draw(clip).polygon(
        [(0, 0.23 * h * 4), (w * 4, 0.15 * h * 4), (w * 4, band * 4), (0, band * 4)], 255
    )
    opacity = Image.new("L", (w, top), 255)
    opacity.paste(clip.resize((w, band), Image.Resampling.BOX))
    base.putalpha(opacity)

    def lift(image, scale):
        x, y = image.size
        left = 0.5 * x * (1 - 1 / scale)
        upper = 0.38 * y * (1 - 1 / scale)
        box = (left, upper, x - left, upper + y * top / h / scale)
        return image.resize((w, top), Image.Resampling.BILINEAR, box=box)

    rim = Image.new("RGBA", (w, top), PAPER)
    rim.putalpha(lift(alpha, 1.042))
    front = lift(photo, 1.025)
    front.putalpha(lift(alpha, 1.025))
    rim.alpha_composite(front)
    fade = Image.new("L", (1, top))
    fade.putdata([round(255 * (0.43 - (i + 0.5) / h) / 0.19) for i in range(top)])
    rim.putalpha(ImageChops.multiply(rim.getchannel("A"), fade.resize((w, top))))
    base.alpha_composite(rim)
    result.paste(base, (0, 0))
    if sticker is not None:
        result.alpha_composite(
            _sticker(sticker, max(1, round(w * 0.1))), (round((0.53 + 0.16 * slot) * w), 0)
        )
    return result


def render(photo: bytes, mask: bytes) -> bytes | None:
    """Return a transparent WebP, or None to keep the intact photograph."""
    try:
        with Image.open(BytesIO(mask), formats=["JPEG"]) as matte:
            if matte.size != (EDGE, EDGE):
                return None
            layers = _matte(matte)
            if layers is None:
                return None
        with Image.open(BytesIO(photo), formats=["JPEG"]) as source:
            if max(source.size) > 1440:
                return None
            result = _compose(source.convert("RGB"), *layers)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    limit = 100000 if max(result.size) <= 480 else 600000
    for quality in (86, 72, 52, 32):
        output = BytesIO()
        result.save(output, "WEBP", quality=quality, method=3)
        if output.tell() <= limit:
            return output.getvalue()
    return None
