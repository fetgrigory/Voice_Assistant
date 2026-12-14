from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

# Icons are drawn on a 24x24 grid with this supersampling and scaled down, so the lines are smooth
SUPERSAMPLE = 6


def _hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


# Draws lines with round ends on a supersampled canvas using the 24x24 icon grid
class _Pen:
    def __init__(self, size, color, stroke):
        self.k = size * SUPERSAMPLE / 24.0
        self.image = Image.new("RGBA", (size * SUPERSAMPLE, size * SUPERSAMPLE), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)
        self.color = _hex_to_rgb(color) + (255,)
        self.width = max(2, round(stroke * self.k))

    def pts(self, points):
        return [(x * self.k, y * self.k) for x, y in points]

    def line(self, points):
        points = self.pts(points)
        self.draw.line(points, fill=self.color, width=self.width, joint="curve")
        radius = self.width / 2
        for x, y in (points[0], points[-1]):
            self.draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=self.color)

    def rounded_rect(self, box, radius):
        self.draw.rounded_rectangle([v * self.k for v in box], radius=radius * self.k,
                                    outline=self.color, width=self.width)

    def arc(self, box, start, end):
        self.draw.arc([v * self.k for v in box], start, end, fill=self.color, width=self.width)

    def dot(self, center, radius):
        cx, cy = center[0] * self.k, center[1] * self.k
        r = radius * self.k
        self.draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=self.color)

    def result(self, size):
        return self.image.resize((size, size), Image.LANCZOS)


def _draw_icon(name, size, color, stroke=1.9):
    pen = _Pen(size, color, stroke)
    if name == "home":
        pen.line([(3, 11), (12, 3.5), (21, 11)])
        pen.line([(5.5, 9.5), (5.5, 20.5), (18.5, 20.5), (18.5, 9.5)])
        pen.line([(10, 20.5), (10, 14.5), (14, 14.5), (14, 20.5)])
    elif name == "chat":
        # A speech bubble with a tail at the bottom left
        pen.line([(21, 15), (20.41, 16.41), (19, 17), (7, 17), (3, 21), (3, 5), (3.59, 3.59), (5, 3),
                  (19, 3), (20.41, 3.59), (21, 5), (21, 15)])
    elif name == "terminal":
        pen.line([(5, 7), (11, 12), (5, 17)])
        pen.line([(13, 17.5), (19, 17.5)])
    elif name == "mic":
        pen.rounded_rect((9, 3, 15, 14.5), 3)
        pen.arc((5.5, 7.5, 18.5, 19.5), 0, 180)
        pen.line([(12, 19.5), (12, 22)])
        pen.line([(9, 22), (15, 22)])
    elif name == "sliders":
        for y, x in ((7, 9), (12, 15), (17, 8)):
            pen.line([(4, y), (20, y)])
            pen.dot((x, y), 2.3)
    elif name == "grid":
        for x, y in ((4, 4), (13.5, 4), (4, 13.5), (13.5, 13.5)):
            pen.rounded_rect((x, y, x + 6.5, y + 6.5), 1.6)
    elif name == "send":
        pen.line([(12, 19), (12, 5.5)])
        pen.line([(6.5, 11), (12, 5.5), (17.5, 11)])
    elif name == "plus":
        pen.line([(12, 5), (12, 19)])
        pen.line([(5, 12), (19, 12)])
    elif name == "check":
        pen.line([(5, 12.5), (10, 17.5), (19, 7)])
    elif name == "document":
        pen.rounded_rect((5, 3, 19, 21), 2.5)
        pen.line([(8.5, 9), (15.5, 9)])
        pen.line([(8.5, 13), (15.5, 13)])
        pen.line([(8.5, 17), (12.5, 17)])
    elif name == "sidebar":
        pen.rounded_rect((3.5, 4.5, 20.5, 19.5), 3.2)
        pen.line([(9.5, 4.8), (9.5, 19.2)])
    else:
        raise ValueError(f"Unknown icon: {name}")
    return pen.result(size)


# An icon as a CTkImage; color is a (light, dark) pair of hex colors
@lru_cache(maxsize=None)
def icon(name, color, size=20):
    light = _draw_icon(name, size, color[0])
    dark = _draw_icon(name, size, color[1])
    return ctk.CTkImage(light_image=light, dark_image=dark, size=(size, size))