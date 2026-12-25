"""Print on the existing light paper. Never cover the four-module quiet zone."""

import base64
import io
from functools import lru_cache

import qrcode
from PIL import Image, ImageDraw


@lru_cache(maxsize=128)
def artwork(target):
    qr = qrcode.QRCode(border=4)
    qr.add_data(target)
    qr.make(fit=True)
    cells = qr.get_matrix()
    side = len(cells)
    # Two samples per printed pixel for smooth corners in the final Canvas image.
    unit = 12
    canvas = Image.new("P", (unit * side,) * 2)
    canvas.putpalette([255, 250, 240, 65, 35, 28, 172, 64, 40])
    pen = ImageDraw.Draw(canvas)
    last = side - 11
    for j, row in enumerate(cells):
        for i, dark in enumerate(row):
            if not dark or ((i < 11 or i >= last) and (j < 11 or j >= last)):
                continue
            x, y = unit * i, unit * j
            right, bottom = x + unit - 1, y + unit - 1
            pen.rounded_rectangle((x, y, right, bottom), radius=5, fill=1)
            # Join adjacent modules without opening seams through timing patterns.
            if row[i + 1]:
                pen.rectangle((x + 6, y, right + 6, bottom), fill=1)
            if cells[j + 1][i]:
                pen.rectangle((x, y + 6, right, bottom + 6), fill=1)
    for i, j in [(4, 4), (last, 4), (4, last)]:
        for inset, color, radius in [(0, 1, 22), (1, 0, 13), (2, 2, 9)]:
            x, y = (i + inset) * unit, (j + inset) * unit
            length = (7 - 2 * inset) * unit - 1
            pen.rounded_rectangle((x, y, x + length, y + length), radius=radius, fill=color)
    buffer = io.BytesIO()
    canvas.save(buffer, format="PNG", transparency=0, bits=2)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
